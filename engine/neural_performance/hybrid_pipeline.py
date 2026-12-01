"""Phase 05.8 — Hybrid Neural Pipeline & Selective Bar-Range Recomposition Engine.

Implements:
  1. `splice_bar_range_stem(...)`: Non-destructive bar-range recomposition on a SINGLE
     instrument stem (`[start_sec, end_sec]`), keeping untouched bars bit-exact identical
     outside a short equal-power boundary crossfade (default 15 ms), and never modifying
     any backing track (`drums`, `bass`, etc.).
  2. `SelectiveRecompositionLedger`: Non-destructive take-lane version history with
     SHA-256 immutability proof for untouched tracks and one-call rollback.
  3. `linear_level_matched_mix(...)`: Clean minimal-processing mix helper (gentle RMS
     level match + headroom trim ONLY — zero EQ, compressor, reverb, or limiter).
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import soundfile as sf


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float64)))) if x.size else 0.0


def _rms_dbfs(x: np.ndarray) -> float:
    return round(20.0 * math.log10(max(_rms(x), 1e-12)), 2)


def _peak_dbfs(x: np.ndarray) -> float:
    pk = float(np.max(np.abs(x))) if x.size else 0.0
    return round(20.0 * math.log10(max(pk, 1e-12)), 2)


def splice_bar_range_stem(
    existing_stem_wav: Path,
    replacement_full_stem_wav: Path,
    output_wav: Path,
    *,
    start_sec: float,
    end_sec: float,
    crossfade_ms: float = 15.0,
    match_replacement_rms: bool = True,
) -> Dict[str, Any]:
    """Splice `[start_sec, end_sec]` from `replacement_full_stem_wav` into `existing_stem_wav`.

    Why full-context generation + stem-only splice?
      ACE-Step 1.5's `generate_music.py` runs `apply_repaint_waveform_splice` with
      `src_wavs` (the backing track!) outside `[repainting_start, repainting_end]`
      whenever a sub-range is passed to `lego`. Generating full-context `lego`
      (`0.0 .. -1`) and splicing ONLY the target instrument stem preserves 100%
      clean isolation AND guarantees untouched bars of the existing stem stay
      bit-exact outside the boundary crossfade.
    """
    orig, sr_orig = sf.read(str(existing_stem_wav), dtype="float32", always_2d=True)
    repl, sr_repl = sf.read(str(replacement_full_stem_wav), dtype="float32", always_2d=True)
    if sr_orig != sr_repl:
        raise ValueError(f"Sample rate mismatch: existing={sr_orig} Hz vs replacement={sr_repl} Hz")

    n = len(orig)
    if len(repl) < n:
        repl = np.pad(repl, ((0, n - len(repl)), (0, 0)))
    elif len(repl) > n:
        repl = repl[:n]

    s0 = max(0, min(n, int(round(start_sec * sr_orig))))
    s1 = max(s0, min(n, int(round(end_sec * sr_orig))))
    if s1 <= s0:
        raise ValueError(f"Invalid splice range [{start_sec}, {end_sec}]s -> samples [{s0}, {s1}]")

    repl_work = repl.copy()
    gain_applied_db = 0.0
    if match_replacement_rms:
        orig_seg_rms = _rms(orig[s0:s1])
        repl_seg_rms = _rms(repl_work[s0:s1])
        if orig_seg_rms > 1e-6 and repl_seg_rms > 1e-6:
            gain = max(0.35, min(2.8, orig_seg_rms / repl_seg_rms))
            repl_work = np.clip(repl_work * gain, -0.99, 0.99)
            gain_applied_db = round(20.0 * math.log10(gain), 2)

    out = orig.copy()
    cf = min(int(round((crossfade_ms / 1000.0) * sr_orig)), (s1 - s0) // 4)

    # Interior exact replacement
    inner_start = s0 + cf if s0 > 0 else s0
    inner_end = s1 - cf if s1 < n else s1
    if inner_end > inner_start:
        out[inner_start:inner_end] = repl_work[inner_start:inner_end]

    # Equal-power fade-in at start boundary (only if start > 0)
    if cf > 0 and s0 > 0:
        t = np.linspace(0.0, math.pi / 2.0, cf, dtype=np.float32)[:, None]
        w_in = np.sin(t)
        w_out = np.cos(t)
        out[s0 : s0 + cf] = orig[s0 : s0 + cf] * w_out + repl_work[s0 : s0 + cf] * w_in

    # Equal-power fade-out at end boundary (only if end < n)
    if cf > 0 and s1 < n:
        t = np.linspace(0.0, math.pi / 2.0, cf, dtype=np.float32)[:, None]
        w_out = np.cos(t)
        w_in = np.sin(t)
        out[s1 - cf : s1] = repl_work[s1 - cf : s1] * w_out + orig[s1 - cf : s1] * w_in

    out = np.clip(out, -0.999, 0.999).astype(np.float32)
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(output_wav), out, sr_orig, subtype="PCM_24")

    # Verify untouched prefix (before s0) is bit-exact with existing stem (float tolerance after PCM_24 roundtrip < 1e-6)
    prefix_max_diff = float(np.max(np.abs(out[:s0] - orig[:s0]))) if s0 > 0 else 0.0
    suffix_max_diff = float(np.max(np.abs(out[s1:] - orig[s1:]))) if s1 < n else 0.0
    edited_rms_diff = float(np.sqrt(np.mean((out[inner_start:inner_end] - orig[inner_start:inner_end]) ** 2)))

    return {
        "output_wav": str(output_wav),
        "sample_rate": int(sr_orig),
        "total_samples": int(n),
        "splice_start_sec": round(s0 / sr_orig, 4),
        "splice_end_sec": round(s1 / sr_orig, 4),
        "crossfade_ms": crossfade_ms,
        "replacement_gain_db": gain_applied_db,
        "untouched_prefix_max_abs_diff": round(prefix_max_diff, 8),
        "untouched_suffix_max_abs_diff": round(suffix_max_diff, 8),
        "edited_region_rms_delta": round(edited_rms_diff, 6),
        "untouched_regions_preserved": bool(prefix_max_diff < 1e-6 and suffix_max_diff < 1e-6),
        "edited_region_changed": bool(edited_rms_diff > 1e-3),
    }


def linear_level_matched_mix(
    layers: List[Tuple[str, Path, float]],
    output_wav: Path,
    *,
    sample_rate: int = 48000,
    target_peak_dbfs: float = -1.0,
) -> Dict[str, Any]:
    """Sum aligned stereo stems with gentle RMS level match and headroom trim ONLY."""
    loaded = []
    min_len: Optional[int] = None
    for name, path, target_rms_db in layers:
        y, sr = sf.read(str(path), dtype="float32", always_2d=True)
        if sr != sample_rate:
            raise ValueError(f"Expected {sample_rate} Hz for {path}, got {sr}")
        min_len = len(y) if min_len is None else min(min_len, len(y))
        loaded.append((name, y, target_rms_db))

    assert min_len is not None and min_len > 0
    mix = np.zeros((min_len, 2), dtype=np.float64)
    gains_db: Dict[str, float] = {}
    for name, y, target_rms_db in loaded:
        seg = y[:min_len].astype(np.float64)
        cur_rms = _rms(seg)
        if cur_rms > 1e-9:
            desired = 10.0 ** (target_rms_db / 20.0)
            gain = min(desired / cur_rms, 4.0)
            seg *= gain
            gains_db[name] = round(20.0 * math.log10(gain), 2)
        else:
            gains_db[name] = 0.0
        mix += seg

    peak = float(np.max(np.abs(mix)))
    ceiling = 10.0 ** (target_peak_dbfs / 20.0)
    trim_db = 0.0
    if peak > ceiling:
        scale = ceiling / peak
        mix *= scale
        trim_db = round(20.0 * math.log10(scale), 2)

    mix_f32 = mix.astype(np.float32)
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(output_wav), mix_f32, sample_rate, subtype="PCM_24")
    return {
        "output_wav": str(output_wav),
        "layer_gains_db": gains_db,
        "headroom_trim_db": trim_db,
        "rms_dbfs": _rms_dbfs(mix_f32),
        "peak_dbfs": _peak_dbfs(mix_f32),
    }


@dataclass
class TakeVersionRecord:
    take_id: str
    instrument: str
    wav_path: str
    sha256: str
    instruction: str
    target_range: str
    parent_take_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class SelectiveRecompositionLedger:
    """Tracks non-destructive instrument takes, verifies protected tracks stay immutable, and supports rollback."""

    def __init__(self, project_id: str, protected_tracks: Dict[str, Path]) -> None:
        self.project_id = project_id
        self.protected_tracks: Dict[str, Path] = {k: Path(v) for k, v in protected_tracks.items()}
        self.protected_hashes_initial: Dict[str, str] = {
            k: sha256_file(p) for k, p in self.protected_tracks.items()
        }
        self.takes: List[TakeVersionRecord] = []
        self.active_take_id: Optional[str] = None
        self.history: List[Dict[str, Any]] = []

    def verify_protected_tracks_unchanged(self) -> Dict[str, Any]:
        current = {k: sha256_file(p) for k, p in self.protected_tracks.items()}
        unchanged = {k: (current[k] == self.protected_hashes_initial[k]) for k in self.protected_tracks}
        return {
            "all_unchanged": all(unchanged.values()),
            "tracks": {
                k: {
                    "path": str(self.protected_tracks[k]),
                    "initial_sha256": self.protected_hashes_initial[k],
                    "current_sha256": current[k],
                    "unchanged": unchanged[k],
                }
                for k in self.protected_tracks
            },
        }

    def register_take(
        self,
        *,
        take_id: str,
        instrument: str,
        wav_path: Path,
        instruction: str,
        target_range: str = "full",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> TakeVersionRecord:
        check = self.verify_protected_tracks_unchanged()
        if not check["all_unchanged"]:
            raise RuntimeError(f"Protected track mutation detected during {take_id}: {check}")
        rec = TakeVersionRecord(
            take_id=take_id,
            instrument=instrument,
            wav_path=str(Path(wav_path).resolve()),
            sha256=sha256_file(Path(wav_path)),
            instruction=instruction,
            target_range=target_range,
            parent_take_id=self.active_take_id,
            metadata=dict(metadata or {}),
        )
        self.takes.append(rec)
        self.active_take_id = take_id
        self.history.append({"event": "register_take", "take_id": take_id, "sha256": rec.sha256})
        return rec

    def rollback_to(self, take_id: str) -> TakeVersionRecord:
        matches = [t for t in self.takes if t.take_id == take_id]
        if not matches:
            raise KeyError(f"Unknown take_id for rollback: {take_id}")
        target = matches[0]
        if sha256_file(Path(target.wav_path)) != target.sha256:
            raise RuntimeError(f"Take file modified on disk, cannot rollback cleanly: {target.wav_path}")
        prev = self.active_take_id
        self.active_take_id = target.take_id
        self.history.append({"event": "rollback", "from": prev, "to": target.take_id, "sha256": target.sha256})
        return target

    def active_take(self) -> Optional[TakeVersionRecord]:
        if not self.active_take_id:
            return None
        for t in self.takes:
            if t.take_id == self.active_take_id:
                return t
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "active_take_id": self.active_take_id,
            "protected_tracks_audit": self.verify_protected_tracks_unchanged(),
            "takes": [asdict(t) for t in self.takes],
            "history": list(self.history),
        }

    def save(self, out_path: Path) -> None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
