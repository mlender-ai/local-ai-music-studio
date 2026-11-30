"""Validate native continuation input and preserve the original WAV prefix."""

from __future__ import annotations

import hashlib
import math
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy import signal

from .schema import load_semantic_token_string, normalize_token_csv_string, verify_token_asset_compatibility


class ContinuationBlocked(ValueError):
    """The requested workflow cannot execute on the supplied parent."""


def trim_semantic_tokens_for_range(
    token_csv: str,
    *,
    source_start_sec: float = 0.0,
    source_end_sec: float | None = None,
    frame_rate_hz: float = 25.0,
) -> tuple[str, float, float, int]:
    normalized, count = normalize_token_csv_string(token_csv)
    if not count or not math.isfinite(frame_rate_hz) or frame_rate_hz <= 0:
        raise ValueError("Empty token stream or invalid frame rate")
    if source_end_sec is None:
        source_end_sec = count / frame_rate_hz
    if not (math.isfinite(source_start_sec) and math.isfinite(source_end_sec)
            and 0 <= source_start_sec < source_end_sec):
        raise ValueError("Invalid continuation token window")
    start = round(source_start_sec * frame_rate_hz)
    end = round(source_end_sec * frame_rate_hz)
    if not 0 <= start < end <= count:
        raise ValueError("Continuation token window is outside the parent stream")
    return ",".join(normalized.split(",")[start:end]), start / frame_rate_hz, end / frame_rate_hz, end - start


def resolve_continuation_source(project, state, metadata, project_dir, model_version):
    """Resolve only the pinned version's token and WAV pair."""
    parent = next((v for v in state.versionTree.versions if v.versionId == metadata.get("parentVersionId")), None)
    if not parent or parent.subjectiveStatus == "REJECTED" or not parent.audioRelativePath or not parent.audioSha256:
        raise ContinuationBlocked("A non-rejected parent version with verified audio is required")
    asset = next((a for a in state.tokenAssets if a.id == parent.tokenAssetId), None)
    requested_id = metadata.get("parentTokenAssetId")
    if not asset or (requested_id is not None and requested_id != parent.tokenAssetId):
        raise ContinuationBlocked("The pinned parent has no matching semantic token asset")
    prepared = verify_token_asset_compatibility(asset, project_id=project.id, current_model_version=model_version)
    if not prepared["compatible"]:
        raise ContinuationBlocked(prepared["reason"])
    wav = (project_dir / parent.audioRelativePath).resolve()
    if not wav.is_relative_to(project_dir.resolve()) or not wav.is_file():
        raise ContinuationBlocked("The pinned parent WAV is missing")
    if hashlib.sha256(wav.read_bytes()).hexdigest() != parent.audioSha256:
        raise ContinuationBlocked("The pinned parent WAV hash has changed")
    if asset.audioSha256:
        if asset.audioSha256 != parent.audioSha256:
            raise ContinuationBlocked("Semantic tokens were registered against different audio")
    elif asset.versionId != parent.versionId or parent.editMethod != "fresh_generation":
        raise ContinuationBlocked("Parent tokens lack verified audio lineage")
    try:
        info = sf.info(wav)
        tokens = load_semantic_token_string(project.id, asset)
        if info.format not in ("WAV", "WAVEX") or info.channels not in (1, 2):
            raise ValueError("Continuation requires a mono or stereo WAV")
        if abs(info.duration - asset.tokenCount / 25) > .04:
            raise ValueError("Parent WAV duration does not match the 25 Hz token timeline")
        source_range = metadata.get("sourceRange") or {}
        _, start, end, _ = trim_semantic_tokens_for_range(
            tokens, source_start_sec=float(source_range.get("startSec", 0.0)),
            source_end_sec=float(source_range["endSec"]) if source_range.get("endSec") is not None else None,
        )
        if end - start < 0.1 or end < 1:
            raise ValueError("Continuation requires a usable context window")
        if abs(end - info.duration) > .04:
            raise ValueError("Extension must start at the end of the parent WAV")
    except (ValueError, OSError, RuntimeError) as exc:
        raise ContinuationBlocked(str(exc)) from exc
    return wav, parent.audioSha256, (tokens, start, end)


def splice_continuation_preserving_original(
    original_wav: Path,
    generated_full_wav: Path,
    out_wav: Path,
    *,
    join_sec: float,
    source_start_sec: float = 0.0,
    crossfade_ms: float = 40.0,
    target_peak_dbfs: float = -1.2,
    level_match_tail_to_original: bool = True,
    expected_original_sha256: str | None = None,
) -> dict[str, Any]:
    """Splice a prefix-inclusive render with sample-exact protection outside the seam."""
    original_sha = hashlib.sha256(original_wav.read_bytes()).hexdigest()
    if expected_original_sha256 and original_sha != expected_original_sha256:
        raise ValueError("Parent WAV changed during generation")
    info = sf.info(original_wav)
    if info.format not in ("WAV", "WAVEX") or info.subtype not in (
        "PCM_U8", "PCM_16", "PCM_24", "PCM_32", "FLOAT", "DOUBLE"
    ):
        raise ValueError("The parent WAV encoding cannot be preserved losslessly")
    orig, sr = sf.read(original_wav, dtype="float64", always_2d=True)
    gen, gen_rate = sf.read(generated_full_wav, dtype="float64", always_2d=True)
    if not (np.isfinite(orig).all() and np.isfinite(gen).all()):
        raise ValueError("Invalid values in continuation audio")
    if orig.shape[1] == 1:
        gen = gen.mean(axis=1, keepdims=True)
    elif gen.shape[1] == 1:
        gen = np.repeat(gen, orig.shape[1], axis=1)
    elif gen.shape[1] != orig.shape[1]:
        raise ValueError("Incompatible continuation channel layout")
    if sr != gen_rate:
        divisor = math.gcd(sr, gen_rate)
        gen = signal.resample_poly(gen, sr // divisor, gen_rate // divisor, axis=0)

    if not (0 <= source_start_sec < join_sec and 0 < crossfade_ms <= 100 and target_peak_dbfs <= 0):
        raise ValueError("Invalid continuation splice settings")
    join = round(join_sec * sr)
    if not sr <= join <= len(orig) + round(.04 * sr):
        raise ValueError("Original WAV does not cover the join")
    relative_join = round((join_sec - source_start_sec) * sr)
    join = min(join, len(orig))
    tail = gen[relative_join:].copy()
    if len(tail) < round(.5 * sr):
        raise ValueError("Native render did not extend the supplied context")
    width = min(round(crossfade_ms * sr / 1000), join, relative_join)
    if width < 2:
        raise ValueError("Insufficient shared audio for crossfade")
    prefix_end = join - width
    original_fade = orig[prefix_end:join]
    generated_fade = gen[relative_join-width:relative_join]
    gain = 1.0
    if level_match_tail_to_original:
        count = min(join, len(tail), 2 * sr)
        original_rms = np.sqrt(np.mean(orig[join-count:join] ** 2))
        tail_rms = np.sqrt(np.mean(tail[:count] ** 2))
        gain = float(np.clip((original_rms + 1e-7) / (tail_rms + 1e-7), 10**-.2, 10**.2))
    peak = max(float(np.max(abs(tail))), float(np.max(abs(generated_fade))), 1e-12)
    gain = min(gain, 10**(target_peak_dbfs / 20) / peak)
    weight = (.5 - .5 * np.cos(np.linspace(0, np.pi, width)))[:, None]
    seam = original_fade * (1 - weight) + generated_fade * gain * weight
    combined = np.concatenate((orig[:prefix_end], seam, tail * gain))
    differences = abs(np.diff(combined[max(0, prefix_end-sr//20):join+sr//20], axis=0))
    jump = float(np.max(differences))
    baseline = float(np.percentile(abs(np.diff(orig[max(0, prefix_end-sr):join], axis=0)), 99.5))
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out_wav.parent) as directory:
        staged = Path(directory) / "continuation.wav"
        sf.write(staged, combined, sr, format="WAV", subtype=info.subtype)
        written, _ = sf.read(staged, frames=prefix_end, dtype="float64", always_2d=True)
        if not np.array_equal(written, orig[:prefix_end]):
            raise ValueError("Protected prefix differs from the original PCM")
        if hashlib.sha256(original_wav.read_bytes()).hexdigest() != original_sha:
            raise ValueError("Parent WAV changed while writing the continuation")
        out_wav.hardlink_to(staged)
    return {
        "outWavPath": str(out_wav),
        "sampleRate": sr,
        "channels": info.channels,
        "originalDurationSec": info.duration,
        "originalSha256": original_sha,
        "protectedPrefixSec": prefix_end / sr,
        "protectedPrefixFrames": prefix_end,
        "protectedPcmExact": True,
        "joinBoundarySec": join / sr,
        "generatedJoinSec": relative_join / sr,
        "crossfadeMs": width / sr * 1000,
        "newSectionDurationSec": len(tail) / sr,
        "combinedDurationSec": len(combined) / sr,
        "tailLevelMatchDb": round(20 * math.log10(gain), 2),
        "seamMaxSampleJump": round(jump, 5),
        "seamClickDetected": jump > max(.35, baseline * 4.5),
        "peakDbfs": round(20 * math.log10(max(float(np.max(abs(combined))), 1e-12)), 2),
        "clippingSamples": int(np.sum(abs(combined) >= 1)),
    }
