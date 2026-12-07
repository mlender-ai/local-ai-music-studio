"""Phase 02.1 — Pitch-Preserving Time Alignment & Beat-Grid Warp Audit.

Replaces naive linear-interpolation resampling (`np.interp`, which alters pitch,
smears transients, and degrades high frequencies) with:
1. Strict pre-flight warp auditing (per-block speed ratio, pitch shift in cents,
   boundary tempo jumps, and configurable ±1% initial stretch tolerance).
2. Pitch-preserving offline stretching via existing `engine.dsp.signalsmith_stretch`.
3. Objective before/after DSP quality comparison (pitch drift, transient sharpness,
   HF retention, spectral tilt, and kick-to-snare timing stability).
"""

from __future__ import annotations

import dataclasses
import math
import tempfile
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

from engine.dsp.signalsmith_stretch import (
    DEFAULT_STRETCH_BIN,
    probe_signalsmith_stretch,
    stretch_wav_offline,
)

# Initial experimental tolerance per Phase 07 §2.1 (±1.0% max stretch before regenerate/reject)
DEFAULT_MAX_STRETCH_PCT = 1.0
DEFAULT_MAX_BOUNDARY_JUMP_PCT = 1.0
DEFAULT_MAX_PITCH_SHIFT_CENTS = 12.0


@dataclasses.dataclass
class BlockAlignmentAudit:
    block_index: int
    src_samples: int
    dst_samples: int
    speed_ratio: float
    pct_change: float
    implied_linear_pitch_cents: float
    exceeds_tolerance: bool


@dataclasses.dataclass
class TimeAlignmentAuditReport:
    method: str
    pitch_preserving: bool
    max_stretch_pct_limit: float
    block_count: int
    max_abs_pct_change: float
    max_abs_pitch_cents: float
    max_boundary_jump_pct: float
    blocks_exceeding_limit: int
    verdict: str  # "PASS" | "WARNING" | "FAIL"
    action: str  # "KEEP" | "STRETCH_WITH_SIGNALSMITH" | "REJECT_REGENERATE"
    reasons: list[str]
    blocks: list[BlockAlignmentAudit]

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def audit_time_alignment_plan(
    src_walls_samples: list[int] | np.ndarray,
    target_block_samples: int,
    *,
    method: str = "signalsmith_stretch",
    max_stretch_pct: float = DEFAULT_MAX_STRETCH_PCT,
    max_boundary_jump_pct: float = DEFAULT_MAX_BOUNDARY_JUMP_PCT,
    allow_exception: bool = False,
) -> TimeAlignmentAuditReport:
    """Audit a piecewise block alignment map BEFORE modifying audio.

    - Explicitly FAILS `linear_resample` / `np.interp` when any non-trivial stretch
      occurs, because linear resampling shifts pitch and degrades transients/HF.
    - Flags any block requiring > `max_stretch_pct` (initial default ±1.0%) as
      `REJECT_REGENERATE` unless an audited exception is explicitly requested.
    """
    walls = [int(w) for w in src_walls_samples]
    if len(walls) < 2:
        return TimeAlignmentAuditReport(
            method=method,
            pitch_preserving=method in ("signalsmith_stretch", "identity", "none"),
            max_stretch_pct_limit=float(max_stretch_pct),
            block_count=0,
            max_abs_pct_change=0.0,
            max_abs_pitch_cents=0.0,
            max_boundary_jump_pct=0.0,
            blocks_exceeding_limit=0,
            verdict="FAIL",
            action="REJECT_REGENERATE",
            reasons=["Fewer than 2 bar/block boundary walls provided; cannot verify tempo alignment."],
            blocks=[],
        )

    pitch_preserving = method in ("signalsmith_stretch", "identity", "none")
    blocks: list[BlockAlignmentAudit] = []
    for idx in range(len(walls) - 1):
        src_len = max(1, walls[idx + 1] - walls[idx])
        speed_ratio = src_len / float(target_block_samples)
        pct_change = (speed_ratio - 1.0) * 100.0
        implied_cents = 1200.0 * math.log2(max(speed_ratio, 1e-6))
        blocks.append(
            BlockAlignmentAudit(
                block_index=idx,
                src_samples=src_len,
                dst_samples=int(target_block_samples),
                speed_ratio=round(speed_ratio, 6),
                pct_change=round(pct_change, 4),
                implied_linear_pitch_cents=round(implied_cents, 2),
                exceeds_tolerance=abs(pct_change) > max_stretch_pct,
            )
        )

    max_abs_pct = max(abs(b.pct_change) for b in blocks)
    max_abs_cents = max(abs(b.implied_linear_pitch_cents) for b in blocks)
    jumps = [abs(blocks[i + 1].pct_change - blocks[i].pct_change) for i in range(len(blocks) - 1)]
    max_jump = max(jumps) if jumps else 0.0
    exceed_cnt = sum(1 for b in blocks if b.exceeds_tolerance)

    reasons: list[str] = []
    verdict = "PASS"
    action = "KEEP" if max_abs_pct < 0.05 else "STRETCH_WITH_SIGNALSMITH"

    if not pitch_preserving:
        verdict = "FAIL"
        action = "REJECT_REGENERATE"
        reasons.append(
            f"Non-pitch-preserving resampling method '{method}' alters pitch up to {max_abs_cents:.1f} cents "
            f"and smears transients/HF. Use Signalsmith Stretch or regenerate."
        )

    if exceed_cnt > 0:
        msg = (
            f"{exceed_cnt}/{len(blocks)} blocks exceed initial ±{max_stretch_pct:.2f}% stretch guard "
            f"(max {max_abs_pct:.3f}%, implied linear pitch shift {max_abs_cents:.1f} cents)."
        )
        if allow_exception and pitch_preserving:
            if verdict == "PASS":
                verdict = "WARNING"
            reasons.append(msg + " Allowed only via audited exception.")
        else:
            verdict = "FAIL"
            action = "REJECT_REGENERATE"
            reasons.append(msg + " Candidate should be regenerated or discarded.")

    if max_jump > max_boundary_jump_pct:
        msg = (
            f"Abrupt tempo step at 4-bar boundary ({max_jump:.3f}% > {max_boundary_jump_pct:.2f}%), "
            f"risking groove lurch across section boundary."
        )
        if verdict == "PASS":
            verdict = "WARNING" if allow_exception else "FAIL"
        if not allow_exception:
            action = "REJECT_REGENERATE"
        reasons.append(msg)

    return TimeAlignmentAuditReport(
        method=method,
        pitch_preserving=pitch_preserving,
        max_stretch_pct_limit=float(max_stretch_pct),
        block_count=len(blocks),
        max_abs_pct_change=round(max_abs_pct, 4),
        max_abs_pitch_cents=round(max_abs_cents, 2),
        max_boundary_jump_pct=round(max_jump, 4),
        blocks_exceeding_limit=exceed_cnt,
        verdict=verdict,
        action=action,
        reasons=reasons,
        blocks=blocks,
    )


def _high_freq_ratio(mono: np.ndarray, sr: int, lo_hz: float = 6000.0, hi_hz: float = 16000.0) -> float:
    nperseg = min(4096, max(256, len(mono)))
    f, p = signal.welch(mono.astype(np.float64), fs=sr, nperseg=nperseg)
    tot = float(np.sum(p)) + 1e-18
    band = float(np.sum(p[(f >= lo_hz) & (f <= min(hi_hz, sr * 0.48))]))
    return band / tot


def _median_pitch_hz(mono: np.ndarray, sr: int) -> float | None:
    if len(mono) < sr // 4:
        return None
    f0 = librosa.yin(mono.astype(np.float32), fmin=55.0, fmax=880.0, sr=sr, frame_length=2048, hop_length=512)
    # Use harmonic energy gate to avoid silent frames
    rms = librosa.feature.rms(y=mono.astype(np.float32), frame_length=2048, hop_length=512)[0]
    n = min(len(f0), len(rms))
    valid = (rms[:n] > float(np.percentile(rms[:n], 35))) & np.isfinite(f0[:n]) & (f0[:n] > 56.0) & (f0[:n] < 870.0)
    if int(np.sum(valid)) < 4:
        return None
    return float(np.median(f0[:n][valid]))


def _kick_snare_relative_timing_ms(mono: np.ndarray, sr: int) -> float | None:
    """Measure median interval from kick onset (40-130 Hz) to next snare onset (180-450 Hz) in ms."""
    if len(mono) < sr:
        return None
    sos_k = signal.butter(3, [40.0, 130.0], btype="bandpass", fs=sr, output="sos")
    sos_s = signal.butter(3, [180.0, 450.0], btype="bandpass", fs=sr, output="sos")
    k_sig = signal.sosfilt(sos_k, mono).astype(np.float32)
    s_sig = signal.sosfilt(sos_s, mono).astype(np.float32)
    k_t = librosa.onset.onset_detect(y=k_sig, sr=sr, units="time")
    s_t = librosa.onset.onset_detect(y=s_sig, sr=sr, units="time")
    if len(k_t) < 2 or len(s_t) < 2:
        return None
    deltas: list[float] = []
    for kt in k_t:
        nxt = s_t[s_t > kt + 0.08]
        if len(nxt) > 0 and (nxt[0] - kt) < 1.2:
            deltas.append(float((nxt[0] - kt) * 1000.0))
    return round(float(np.median(deltas)), 2) if deltas else None


def compare_time_alignment_quality(
    original: np.ndarray,
    aligned: np.ndarray,
    sr: int,
    *,
    max_pitch_drift_cents: float = DEFAULT_MAX_PITCH_SHIFT_CENTS,
) -> dict[str, Any]:
    """Compare original vs time-aligned audio across all Phase 02.1 DSP quality dimensions."""
    orig_m = original.mean(axis=1) if original.ndim == 2 else np.asarray(original, dtype=np.float64)
    algn_m = aligned.mean(axis=1) if aligned.ndim == 2 else np.asarray(aligned, dtype=np.float64)

    # 1. Transient preservation ratio
    o_in = librosa.onset.onset_strength(y=orig_m.astype(np.float32), sr=sr)
    o_out = librosa.onset.onset_strength(y=algn_m.astype(np.float32), sr=sr)
    trans_ratio = float((np.percentile(o_out, 95) + 1e-6) / (np.percentile(o_in, 95) + 1e-6))

    # 2. High-frequency retention (6-16 kHz)
    hf_in = _high_freq_ratio(orig_m, sr)
    hf_out = _high_freq_ratio(algn_m, sr)
    hf_delta_db = float(10.0 * math.log10((hf_out + 1e-12) / (hf_in + 1e-12)))

    # 3. Pitch preservation
    f0_in = _median_pitch_hz(orig_m, sr)
    f0_out = _median_pitch_hz(algn_m, sr)
    pitch_shift_cents: float | None = None
    if f0_in and f0_out and f0_in > 0 and f0_out > 0:
        pitch_shift_cents = round(1200.0 * math.log2(f0_out / f0_in), 2)

    # 4. Spectral centroid / vocal-timbre shift
    f_in, p_in = signal.welch(orig_m, fs=sr, nperseg=min(4096, max(256, len(orig_m))))
    f_out, p_out = signal.welch(algn_m, fs=sr, nperseg=min(4096, max(256, len(algn_m))))
    cent_in = float((f_in * p_in).sum() / (p_in.sum() + 1e-18))
    cent_out = float((f_out * p_out).sum() / (p_out.sum() + 1e-18))
    cent_delta_pct = round(((cent_out - cent_in) / max(cent_in, 1.0)) * 100.0, 2)

    # 5. Kick-to-snare relative timing
    ks_in = _kick_snare_relative_timing_ms(orig_m, sr)
    ks_out = _kick_snare_relative_timing_ms(algn_m, sr)
    ks_delta_ms = round(ks_out - ks_in, 2) if (ks_in is not None and ks_out is not None) else None

    issues: list[str] = []
    if pitch_shift_cents is not None and abs(pitch_shift_cents) > max_pitch_drift_cents:
        issues.append(f"Pitch drifted {pitch_shift_cents:+.1f} cents (> ±{max_pitch_drift_cents:.1f} cents).")
    if trans_ratio < 0.72:
        issues.append(f"Transient sharpness degraded (ratio={trans_ratio:.3f} < 0.72).")
    if hf_delta_db < -2.5:
        issues.append(f"High-frequency energy dropped {hf_delta_db:.2f} dB (< -2.5 dB).")
    if abs(cent_delta_pct) > 12.0:
        issues.append(f"Timbral spectral centroid shifted {cent_delta_pct:+.1f}%.")

    return {
        "transientPreservationRatio": round(trans_ratio, 4),
        "hfRetentionDeltaDb": round(hf_delta_db, 2),
        "pitchShiftCents": pitch_shift_cents,
        "centroidDeltaPct": cent_delta_pct,
        "kickSnareIntervalOrigMs": ks_in,
        "kickSnareIntervalAlignedMs": ks_out,
        "kickSnareDeltaMs": ks_delta_ms,
        "passed": len(issues) == 0,
        "issues": issues,
    }


def align_segment_pitch_preserving(
    audio: np.ndarray,
    sr: int,
    target_samples: int,
    *,
    max_stretch_pct: float = DEFAULT_MAX_STRETCH_PCT,
    allow_exception: bool = False,
    bin_path: Path | str = DEFAULT_STRETCH_BIN,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Stretch a stereo/mono audio segment to `target_samples` using Signalsmith Stretch.

    Refuses stretches exceeding ±`max_stretch_pct` (initial default 1.0%) unless
    `allow_exception=True`, and never uses pitch-shifting `np.interp`.
    """
    arr = np.asarray(audio, dtype=np.float64)
    was_1d = arr.ndim == 1
    if was_1d:
        arr = np.stack([arr, arr], axis=1)

    src_n = len(arr)
    if src_n <= 0 or target_samples <= 0:
        raise ValueError("Source and target sample lengths must be positive.")

    time_factor = float(target_samples) / float(src_n)
    pct_change = (time_factor - 1.0) * 100.0

    if abs(pct_change) > max_stretch_pct and not allow_exception:
        raise ValueError(
            f"Requested stretch {pct_change:+.3f}% exceeds initial ±{max_stretch_pct:.2f}% guard. "
            "Regenerate or discard candidate instead of forcing extreme warp."
        )

    # Tiny sub-sample tolerance: exact trim/pad without DSP coloration
    if abs(target_samples - src_n) <= max(2, int(0.0005 * sr)):
        out = arr[:target_samples].copy() if src_n >= target_samples else np.pad(arr, ((0, target_samples - src_n), (0, 0)))
        meta = {
            "method": "identity_exact",
            "timeFactor": round(time_factor, 6),
            "pctChange": round(pct_change, 4),
            "quality": compare_time_alignment_quality(arr, out, sr),
        }
        return (out[:, 0] if was_1d else out), meta

    probe = probe_signalsmith_stretch(bin_path)
    if not probe["available"]:
        raise RuntimeError(f"Signalsmith Stretch binary unavailable at {bin_path}; refusing np.interp fallback.")

    with tempfile.TemporaryDirectory() as tmp:
        in_p = Path(tmp) / "seg_in.wav"
        out_p = Path(tmp) / "seg_out.wav"
        sf.write(in_p, arr, sr, format="WAV", subtype="PCM_24")
        res = stretch_wav_offline(
            in_p,
            out_p,
            time_factor=time_factor,
            semitones=0.0,
            bin_path=bin_path,
            allow_extreme=allow_exception,
        )
        stretched, out_sr = sf.read(out_p, dtype="float64", always_2d=True)
        assert out_sr == sr

    if len(stretched) > target_samples:
        stretched = stretched[:target_samples]
    elif len(stretched) < target_samples:
        stretched = np.pad(stretched, ((0, target_samples - len(stretched)), (0, 0)))

    qual = compare_time_alignment_quality(arr, stretched, sr)
    meta = {
        "method": "signalsmith_stretch",
        "timeFactor": round(time_factor, 6),
        "pctChange": round(pct_change, 4),
        "signalsmithQaPassed": res.qa_passed,
        "signalsmithNotes": res.qa_notes,
        "quality": qual,
    }
    return (stretched[:, 0] if was_1d else stretched), meta
