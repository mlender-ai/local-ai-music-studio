"""Original Audio Protection & Sample-Exact Splice Engine (Phase 06.0 Section 08 / Gate 03).

Generalizes Phase 05.7's sample-exact continuation protection to arbitrary interior edits:
- Verifies immutable original SHA-256 before and after every write.
- Zero global gain scaling, zero unnecessary resampling, zero re-encoding of untouched audio.
- Blends ONLY across explicit raised-cosine splice boundaries placed strictly inside
  the held-latent zone where old and new VAE decodes represent the exact same latents.
- Re-reads the written WAV from disk and asserts bit-exact / sample-exact equality
  across both the protected prefix and protected suffix.
"""

from __future__ import annotations

import dataclasses
import math
import os
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from .assets import sha256_file

HOP_SAMPLES = 1920
SAMPLE_RATE = 48000
DEFAULT_FADE_SAMPLES = 4800  # 0.10 s at 48 kHz (matches YuE2-ComfyUI ops.FADE_SAMPLES)
DEFAULT_VAE_HALO_FRAMES = 16


@dataclasses.dataclass
class OriginalProtectionReport:
    out_wav_path: str
    out_wav_sha256: str
    original_wav_path: str
    original_sha256_before: str
    original_sha256_after: str
    original_hash_unchanged: bool
    sample_rate: int
    channels: int
    subtype: str

    original_samples: int
    output_samples: int
    sample_shift: int

    protected_prefix_samples: int
    protected_prefix_sec: float
    protected_prefix_exact: bool

    protected_suffix_start_sample: int
    protected_suffix_start_sec: float
    protected_suffix_samples: int
    protected_suffix_exact: bool

    left_fade_samples: list[int] | None
    right_fade_samples: list[int] | None
    audio_modified_range_sec: list[float]

    window_gain_applied: float
    left_overlap_corr: float | None
    right_overlap_corr: float | None
    left_seam_max_jump: float
    right_seam_max_jump: float
    seam_click_detected: bool
    peak_dbfs: float
    clipping_samples: int
    interior_silence_detected: bool
    duplicate_block_detected: bool
    protected_pcm_exact: bool

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def _raised_cosine(length: int) -> np.ndarray:
    idx = np.arange(length, dtype=np.float64) + 0.5
    return (0.5 - 0.5 * np.cos(math.pi * idx / float(length)))[:, None]


def _estimate_overlap_gain(
    orig: np.ndarray,
    win: np.ndarray,
    win_begin_sample: int,
    left_fade: tuple[int, int] | None,
    right_fade: tuple[int, int] | None,
    shift: int,
) -> float:
    """Estimate exact linear scalar gain of decoded window vs normalized legacy WAV inside held overlap."""
    num = 0.0
    den = 0.0
    if left_fade is not None:
        a, b = left_fade
        o_seg = orig[a:b]
        w_seg = win[a - win_begin_sample : b - win_begin_sample]
        if len(o_seg) == len(w_seg) and len(o_seg) > 0:
            num += float(np.sum(o_seg * w_seg))
            den += float(np.sum(w_seg * w_seg))
    if right_fade is not None:
        a, b = right_fade
        o_seg = orig[a + shift : b + shift]
        w_seg = win[a - win_begin_sample : b - win_begin_sample]
        if len(o_seg) == len(w_seg) and len(o_seg) > 0:
            num += float(np.sum(o_seg * w_seg))
            den += float(np.sum(w_seg * w_seg))
    if den < 1e-10:
        return 1.0
    gain = num / den
    return float(np.clip(gain, 0.25, 4.0))


def _pearson_corr(a: np.ndarray, b: np.ndarray) -> float | None:
    if len(a) < 16 or len(a) != len(b):
        return None
    af = a.reshape(-1) - float(np.mean(a))
    bf = b.reshape(-1) - float(np.mean(b))
    denom = float(np.linalg.norm(af) * np.linalg.norm(bf))
    if denom < 1e-12:
        return None
    return round(float(np.dot(af, bf) / denom), 6)


def _scan_edit_anomalies(
    combined: np.ndarray,
    sr: int,
    mod_start: int,
    mod_stop: int,
) -> tuple[bool, bool]:
    """Scan edited span for unexpected >=1.0s interior silence or 250ms stuck duplicate blocks."""
    seg = combined[max(0, mod_start) : min(len(combined), mod_stop)]
    if len(seg) < sr:
        return False, False
    mono = np.mean(seg, axis=1)

    # Interior 1.0s dead silence check
    win_1s = sr
    hop_100ms = sr // 10
    silence_found = False
    for i in range(0, max(0, len(mono) - win_1s), hop_100ms):
        rms = float(np.sqrt(np.mean(mono[i : i + win_1s] ** 2)))
        if rms < 1e-4:
            silence_found = True
            break

    # Contiguous 250ms identical non-silent block check (digital stutter/loop)
    blk = sr // 4
    dup_found = False
    for i in range(0, max(0, len(mono) - 2 * blk), blk // 2):
        a = mono[i : i + blk]
        b = mono[i + blk : i + 2 * blk]
        if float(np.sqrt(np.mean(a ** 2))) > 1e-3:
            if float(np.max(np.abs(a - b))) < 1e-4:
                dup_found = True
                break
    return silence_found, dup_found


def splice_window_preserving_original(
    original_wav: Path | str,
    decoded_window_wav: Path | str,
    out_wav: Path | str,
    *,
    decode_low_frame: int,
    total_new_frames: int,
    changed_start_frame: int,
    changed_stop_frame: int,
    region_start_frame: int,
    region_stop_frame: int,
    chosen_frames: int,
    vae_halo_frames: int = DEFAULT_VAE_HALO_FRAMES,
    fade_samples: int = DEFAULT_FADE_SAMPLES,
    expected_original_sha256: str | None = None,
    match_legacy_window_gain: bool = False,
) -> OriginalProtectionReport:
    """Lay a local VAE-decoded window into an immutable original WAV with sample-exact protection.

    Exact math port of YuE2-ComfyUI inpaint/core.py:splice() with disk round-trip PCM verification.
    """
    orig_path = Path(original_wav).resolve()
    win_path = Path(decoded_window_wav).resolve()
    out_path = Path(out_wav).resolve()

    orig_sha_before = sha256_file(orig_path)
    if expected_original_sha256 and orig_sha_before != expected_original_sha256:
        raise ValueError("Immutable original WAV SHA-256 mismatch before splice!")

    info = sf.info(orig_path)
    if info.format not in ("WAV", "WAVEX") or info.subtype not in (
        "PCM_U8",
        "PCM_16",
        "PCM_24",
        "PCM_32",
        "FLOAT",
        "DOUBLE",
    ):
        raise ValueError(f"Unsupported original WAV encoding for lossless protection: {info.format}/{info.subtype}")

    orig, sr = sf.read(orig_path, dtype="float64", always_2d=True)
    win, win_sr = sf.read(win_path, dtype="float64", always_2d=True)
    if sr != win_sr or sr != SAMPLE_RATE:
        raise ValueError(f"Sample-rate mismatch (forbidden resampling): orig={sr}, win={win_sr}")
    if orig.shape[1] != win.shape[1]:
        raise ValueError(f"Channel mismatch: orig={orig.shape[1]}, win={win.shape[1]}")
    if not (np.isfinite(orig).all() and np.isfinite(win).all()):
        raise ValueError("Non-finite samples detected in original or decoded window audio")

    removed_frames = region_stop_frame - region_start_frame
    shift = (removed_frames - chosen_frames) * HOP_SAMPLES
    out_samples = len(orig) - shift
    if out_samples < HOP_SAMPLES:
        raise ValueError(f"Invalid output sample count: {out_samples}")

    # Exact fade windows placed strictly outside changed +/- halo (in held-latent zone)
    left_edge = (changed_start_frame - vae_halo_frames) * HOP_SAMPLES
    left_fade = (left_edge - fade_samples, left_edge) if left_edge - fade_samples >= 0 else None

    right_edge = (changed_stop_frame + vae_halo_frames) * HOP_SAMPLES
    right_fade = (right_edge, right_edge + fade_samples) if right_edge + fade_samples <= out_samples else None

    win_begin = decode_low_frame * HOP_SAMPLES
    win_end = win_begin + len(win)

    inner_start = 0 if left_fade is None else left_fade[1]
    inner_stop = out_samples if right_fade is None else right_fade[0]

    req_lo = 0 if left_fade is None else left_fade[0]
    req_hi = out_samples if right_fade is None else right_fade[1]
    if req_lo < win_begin or req_hi > win_end:
        raise ValueError(
            f"Decoded window [{win_begin}, {win_end}) does not cover required splice span [{req_lo}, {req_hi})"
        )

    # Optional constant gain match ONLY for legacy normalized PCM_16/PCM_24 originals
    window_gain = 1.0
    if match_legacy_window_gain and info.subtype != "FLOAT":
        window_gain = _estimate_overlap_gain(orig, win, win_begin, left_fade, right_fade, shift)
        win = win * window_gain

    result = np.empty((out_samples, orig.shape[1]), dtype=np.float64)
    result[inner_start:inner_stop] = win[inner_start - win_begin : inner_stop - win_begin]

    ramp = _raised_cosine(fade_samples)
    left_corr: float | None = None
    right_corr: float | None = None

    if left_fade is not None:
        a, b = left_fade
        result[:a] = orig[:a]
        orig_l = orig[a:b]
        win_l = win[a - win_begin : b - win_begin]
        left_corr = _pearson_corr(orig_l, win_l)
        result[a:b] = orig_l * (1.0 - ramp) + win_l * ramp

    if right_fade is not None:
        a, b = right_fade
        orig_r = orig[a + shift : b + shift]
        win_r = win[a - win_begin : b - win_begin]
        right_corr = _pearson_corr(orig_r, win_r)
        result[a:b] = win_r * (1.0 - ramp) + orig_r * ramp
        result[b:] = orig[b + shift :]

    # Seam click & baseline jump analysis
    def _seam_jump(pos: int | None) -> float:
        if pos is None:
            return 0.0
        lo = max(0, pos - sr // 20)
        hi = min(out_samples, pos + sr // 20)
        if hi - lo < 4:
            return 0.0
        return float(np.max(np.abs(np.diff(result[lo:hi], axis=0))))

    left_jump = _seam_jump(left_fade[0] if left_fade else None)
    right_jump = _seam_jump(right_fade[1] if right_fade else None)
    baseline_jump = float(np.percentile(np.abs(np.diff(orig[: min(len(orig), sr * 5)], axis=0)), 99.5))
    click_detected = max(left_jump, right_jump) > max(0.35, baseline_jump * 4.5)

    mod_start = 0 if left_fade is None else left_fade[0]
    mod_stop = out_samples if right_fade is None else right_fade[1]
    silence_found, dup_found = _scan_edit_anomalies(result, sr, mod_start, mod_stop)

    # Atomic write preserving exact original subtype (never re-quantizing FLOAT -> PCM16 or vice versa)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(out_path.parent)) as tmp_dir:
        staged = Path(tmp_dir) / "spliced.wav"
        sf.write(staged, result, sr, format="WAV", subtype=info.subtype)

        # Read back from disk and verify sample-exact equality on protected prefix & suffix
        written, _ = sf.read(staged, dtype="float64", always_2d=True)
        prefix_n = 0 if left_fade is None else left_fade[0]
        suffix_start = out_samples if right_fade is None else right_fade[1]
        suffix_n = out_samples - suffix_start

        prefix_exact = True
        if prefix_n > 0:
            prefix_exact = bool(np.array_equal(written[:prefix_n], orig[:prefix_n]))
        suffix_exact = True
        if suffix_n > 0:
            suffix_exact = bool(np.array_equal(written[suffix_start:], orig[suffix_start + shift :]))

        if not (prefix_exact and suffix_exact):
            raise RuntimeError(
                f"ORIGINAL AUDIO PROTECTION VIOLATION: prefix_exact={prefix_exact}, suffix_exact={suffix_exact}"
            )
        os.replace(staged, out_path)

    orig_sha_after = sha256_file(orig_path)
    out_sha = sha256_file(out_path)
    if orig_sha_after != orig_sha_before:
        raise RuntimeError("ORIGINAL AUDIO PROTECTION VIOLATION: original WAV modified during splice!")

    peak = float(np.max(np.abs(result)))
    peak_dbfs = round(20.0 * math.log10(max(peak, 1e-12)), 2)
    clip_cnt = int(np.sum(np.abs(result) >= 1.0)) if info.subtype != "FLOAT" else int(np.sum(np.abs(result) > 1.05))

    return OriginalProtectionReport(
        out_wav_path=str(out_path),
        out_wav_sha256=out_sha,
        original_wav_path=str(orig_path),
        original_sha256_before=orig_sha_before,
        original_sha256_after=orig_sha_after,
        original_hash_unchanged=(orig_sha_before == orig_sha_after),
        sample_rate=sr,
        channels=orig.shape[1],
        subtype=info.subtype,
        original_samples=len(orig),
        output_samples=out_samples,
        sample_shift=shift,
        protected_prefix_samples=prefix_n,
        protected_prefix_sec=round(prefix_n / float(sr), 6),
        protected_prefix_exact=prefix_exact,
        protected_suffix_start_sample=suffix_start,
        protected_suffix_start_sec=round(suffix_start / float(sr), 6),
        protected_suffix_samples=suffix_n,
        protected_suffix_exact=suffix_exact,
        left_fade_samples=list(left_fade) if left_fade else None,
        right_fade_samples=list(right_fade) if right_fade else None,
        audio_modified_range_sec=[round(mod_start / float(sr), 6), round(mod_stop / float(sr), 6)],
        window_gain_applied=round(window_gain, 6),
        left_overlap_corr=left_corr,
        right_overlap_corr=right_corr,
        left_seam_max_jump=round(left_jump, 5),
        right_seam_max_jump=round(right_jump, 5),
        seam_click_detected=click_detected,
        peak_dbfs=peak_dbfs,
        clipping_samples=clip_cnt,
        interior_silence_detected=silence_found,
        duplicate_block_detected=dup_found,
        protected_pcm_exact=(prefix_exact and suffix_exact and orig_sha_before == orig_sha_after),
    )


def verify_protected_regions(
    original_wav: Path | str,
    edited_wav: Path | str,
    *,
    protected_prefix_samples: int,
    protected_suffix_start_sample: int,
    sample_shift: int = 0,
) -> dict[str, Any]:
    """Independent auditor confirming sample-exact PCM protection between two WAVs on disk."""
    orig, sr1 = sf.read(original_wav, dtype="float64", always_2d=True)
    edit, sr2 = sf.read(edited_wav, dtype="float64", always_2d=True)
    if sr1 != sr2 or orig.shape[1] != edit.shape[1]:
        return {"protectedPcmExact": False, "reason": "sample rate or channel mismatch"}

    pref_diff = (
        float(np.max(np.abs(edit[:protected_prefix_samples] - orig[:protected_prefix_samples])))
        if protected_prefix_samples > 0
        else 0.0
    )
    pref_exact = (
        bool(np.array_equal(edit[:protected_prefix_samples], orig[:protected_prefix_samples]))
        if protected_prefix_samples > 0
        else True
    )

    suf_n = len(edit) - protected_suffix_start_sample
    suf_diff = (
        float(
            np.max(
                np.abs(
                    edit[protected_suffix_start_sample:]
                    - orig[protected_suffix_start_sample + sample_shift :]
                )
            )
        )
        if suf_n > 0
        else 0.0
    )
    suf_exact = (
        bool(
            np.array_equal(
                edit[protected_suffix_start_sample:],
                orig[protected_suffix_start_sample + sample_shift :],
            )
        )
        if suf_n > 0
        else True
    )
    return {
        "protectedPrefixSamples": protected_prefix_samples,
        "protectedPrefixMaxAbsDiff": pref_diff,
        "protectedPrefixExact": pref_exact,
        "protectedSuffixStartSample": protected_suffix_start_sample,
        "protectedSuffixSamples": suf_n,
        "protectedSuffixMaxAbsDiff": suf_diff,
        "protectedSuffixExact": suf_exact,
        "protectedPcmExact": pref_exact and suf_exact,
    }
