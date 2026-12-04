"""Phase 06.2 Section 7.3 — Non-Destructive Offline Time-Stretch & Pitch-Shift via Signalsmith Stretch.

Wraps the MIT-licensed Signalsmith Stretch C++11 binary (compiled natively on Apple Silicon with
Apple Accelerate FFT) for offline micro-tempo alignment (1–3%) and ±semitone clip alignment.
Never modifies original audio; always writes to a derived output WAV and runs phase/transient/click QA.
"""

from __future__ import annotations

import dataclasses
import hashlib
import math
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf


def _resolve_default_stretch_bin() -> Path:
    env_bin = os.environ.get("SIGNALSMITH_STRETCH_BIN", "").strip()
    if env_bin:
        return Path(env_bin).expanduser()
    candidates = [
        Path(__file__).resolve().parents[3] / "signalsmith-stretch" / "cmd" / "build" / "stretch",
        Path.home() / ".gemini" / "antigravity" / "scratch" / "signalsmith-stretch" / "cmd" / "build" / "stretch",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    which = shutil.which("stretch")
    return Path(which) if which else candidates[0]


DEFAULT_STRETCH_BIN = _resolve_default_stretch_bin()
MIN_SAFE_TIME_FACTOR = 0.75
MAX_SAFE_TIME_FACTOR = 1.50
MAX_SAFE_SEMITONES = 6.0


@dataclasses.dataclass
class StretchResult:
    input_wav: str
    output_wav: str
    input_sha256_before: str
    input_sha256_after: str
    original_unchanged: bool
    time_factor: float
    semitones: float
    sample_rate: int
    channels: int
    input_duration_sec: float
    expected_duration_sec: float
    actual_duration_sec: float
    duration_error_ms: float
    rms_delta_db: float
    peak_dbfs: float
    clipping_samples: int
    stereo_phase_corr: float | None
    transient_preservation_ratio: float
    elapsed_sec: float
    binary_version: str
    qa_passed: bool
    qa_notes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_signalsmith_stretch(bin_path: Path | str = DEFAULT_STRETCH_BIN) -> dict[str, Any]:
    bp = Path(bin_path)
    if not bp.is_file():
        return {"available": False, "path": str(bp), "version": None}
    res = subprocess.run([str(bp), "-v"], capture_output=True, text=True, check=False)
    ver = res.stdout.strip() if res.returncode == 0 else None
    return {
        "available": res.returncode == 0,
        "path": str(bp),
        "version": ver,
        "license": "MIT",
        "safeTimeRange": [MIN_SAFE_TIME_FACTOR, MAX_SAFE_TIME_FACTOR],
    }


def stretch_wav_offline(
    input_wav: Path | str,
    output_wav: Path | str,
    *,
    time_factor: float = 1.0,
    semitones: float = 0.0,
    block_ms: float = 120.0,
    overlap: float = 4.0,
    tonality_hz: float = 8000.0,
    bin_path: Path | str = DEFAULT_STRETCH_BIN,
    allow_extreme: bool = False,
) -> StretchResult:
    """Apply Signalsmith Stretch offline to create a NEW derived WAV while verifying original immutability and audio QA."""
    in_path = Path(input_wav).resolve()
    out_path = Path(output_wav).resolve()
    if in_path == out_path:
        raise ValueError("Refusing in-place stretch: output_wav must be a separate derived asset path.")
    if not in_path.is_file():
        raise FileNotFoundError(f"Input WAV not found: {in_path}")

    if not allow_extreme:
        if not (MIN_SAFE_TIME_FACTOR <= time_factor <= MAX_SAFE_TIME_FACTOR):
            raise ValueError(
                f"time_factor={time_factor} outside recommended safe range [{MIN_SAFE_TIME_FACTOR}, {MAX_SAFE_TIME_FACTOR}]"
            )
        if abs(semitones) > MAX_SAFE_SEMITONES:
            raise ValueError(f"semitones={semitones} exceeds safe limit +/-{MAX_SAFE_SEMITONES}")

    probe = probe_signalsmith_stretch(bin_path)
    if not probe["available"]:
        raise RuntimeError(f"Signalsmith Stretch binary unavailable at {bin_path}")

    in_sha_before = _sha256(in_path)
    orig, sr = sf.read(in_path, dtype="float64", always_2d=True)
    in_dur = len(orig) / float(sr)
    exp_dur = in_dur * float(time_factor)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(dir=str(out_path.parent)) as tmp:
        # Signalsmith CLI util/wav.h expects standard 16-bit PCM WAV; stage clean copy in temp dir
        tmp_in = Path(tmp) / "in_pcm16.wav"
        tmp_out = Path(tmp) / "out_pcm16.wav"
        sf.write(tmp_in, np.clip(orig, -1.0, 1.0), sr, format="WAV", subtype="PCM_16")

        cmd = [
            str(bin_path),
            str(tmp_in),
            str(tmp_out),
            f"--time={time_factor:.8f}",
            f"--semitones={semitones:.6f}",
            f"--tonality={tonality_hz:.1f}",
            f"--block-ms={block_ms:.1f}",
            f"--overlap={overlap:.2f}",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0 or not tmp_out.is_file():
            raise RuntimeError(f"Signalsmith Stretch failed ({res.returncode}): {res.stderr or res.stdout}")

        stretched, out_sr = sf.read(tmp_out, dtype="float64", always_2d=True)
        sf.write(out_path, stretched, out_sr, format="WAV", subtype="PCM_24")

    elapsed = round(time.perf_counter() - t0, 4)
    in_sha_after = _sha256(in_path)
    if in_sha_before != in_sha_after:
        raise RuntimeError("Original input WAV SHA-256 changed during stretch!")

    act_dur = len(stretched) / float(out_sr)
    dur_err_ms = round(abs(act_dur - exp_dur) * 1000.0, 3)

    rms_in = float(np.sqrt(np.mean(orig ** 2))) + 1e-12
    rms_out = float(np.sqrt(np.mean(stretched ** 2))) + 1e-12
    rms_delta_db = round(float(20.0 * math.log10(rms_out / rms_in)), 2)
    peak = float(np.max(np.abs(stretched)))
    peak_dbfs = round(float(20.0 * math.log10(max(peak, 1e-12))), 2)
    clip_cnt = int(np.sum(np.abs(stretched) >= 0.999))

    stereo_corr: float | None = None
    if stretched.shape[1] >= 2:
        l_ch = stretched[:, 0] - np.mean(stretched[:, 0])
        r_ch = stretched[:, 1] - np.mean(stretched[:, 1])
        denom = float(np.linalg.norm(l_ch) * np.linalg.norm(r_ch))
        if denom > 1e-12:
            stereo_corr = round(float(np.dot(l_ch, r_ch) / denom), 4)

    # Measure transient sharpness preservation via 95th-percentile onset strength ratio
    o_in = librosa.onset.onset_strength(y=orig.mean(axis=1).astype(np.float32), sr=sr)
    o_out = librosa.onset.onset_strength(y=stretched.mean(axis=1).astype(np.float32), sr=out_sr)
    p95_in = float(np.percentile(o_in, 95)) + 1e-6
    p95_out = float(np.percentile(o_out, 95)) + 1e-6
    trans_ratio = round(p95_out / p95_in, 4)

    notes: list[str] = []
    qa_ok = True
    if dur_err_ms > 5.0:
        qa_ok = False
        notes.append(f"Duration error {dur_err_ms} ms > 5.0 ms")
    if abs(rms_delta_db) > 1.5:
        qa_ok = False
        notes.append(f"RMS level drift {rms_delta_db} dB > 1.5 dB")
    if stereo_corr is not None and stereo_corr < -0.2:
        qa_ok = False
        notes.append(f"Stereo phase inversion risk ({stereo_corr})")
    if trans_ratio < 0.60:
        qa_ok = False
        notes.append(f"Transient smearing detected (ratio={trans_ratio})")

    return StretchResult(
        input_wav=str(in_path),
        output_wav=str(out_path),
        input_sha256_before=in_sha_before,
        input_sha256_after=in_sha_after,
        original_unchanged=(in_sha_before == in_sha_after),
        time_factor=float(time_factor),
        semitones=float(semitones),
        sample_rate=out_sr,
        channels=stretched.shape[1],
        input_duration_sec=round(in_dur, 5),
        expected_duration_sec=round(exp_dur, 5),
        actual_duration_sec=round(act_dur, 5),
        duration_error_ms=dur_err_ms,
        rms_delta_db=rms_delta_db,
        peak_dbfs=peak_dbfs,
        clipping_samples=clip_cnt,
        stereo_phase_corr=stereo_corr,
        transient_preservation_ratio=trans_ratio,
        elapsed_sec=elapsed,
        binary_version=str(probe["version"]),
        qa_passed=qa_ok,
        qa_notes=notes,
    )
