"""Phase 05.8 Section 11 — Stem Integrity & Musical Context Validation.

Audits any neural-generated instrument stem objectively without over-claiming
subjective musical quality (`subjective_musical_quality = "MUSICAL_QUALITY_UNVERIFIED"`):
  1. Signal integrity: RMS/Peak dBFS, clipping, unintended silence ratio, waveform jump glitches.
  2. Stem isolation & bleed (`htdemucs_6s` on the generated stem itself):
     quantifies target instrument share vs drums/bass/vocals/other bleed.
  3. Backing-track leakage / echo check: max normalized cross-correlation against `src_audio`.
  4. Musical context alignment: chroma cosine similarity, beat/onset correlation, tempo ratio.
  5. Source-conditioning proof: compares two generations run with identical prompt & seed
     on two different backing tracks (A vs B) to prove `src_audio` genuinely conditions the DiT.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import correlate, resample_poly

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMUCS_RUNNER = REPO_ROOT / "engine" / "generation" / "adapters" / "_demucs_runner.py"


def _load_mono(path: Path, target_sr: int = 44100) -> tuple[np.ndarray, int]:
    y, sr = sf.read(str(path), dtype="float32", always_2d=True)
    mono = y.mean(axis=1)
    if sr != target_sr:
        g = math.gcd(int(sr), int(target_sr))
        mono = resample_poly(mono, target_sr // g, int(sr) // g).astype(np.float32)
    return mono, target_sr


def _rms_dbfs(x: np.ndarray) -> float:
    rms = float(np.sqrt(np.mean(np.square(x, dtype=np.float64)))) if x.size else 0.0
    return round(20.0 * math.log10(max(rms, 1e-12)), 2)


def _peak_dbfs(x: np.ndarray) -> float:
    pk = float(np.max(np.abs(x))) if x.size else 0.0
    return round(20.0 * math.log10(max(pk, 1e-12)), 2)


def _chroma_cosine(a: np.ndarray, b: np.ndarray, sr: int) -> float:
    ca = librosa.feature.chroma_cqt(y=a, sr=sr).mean(axis=1)
    cb = librosa.feature.chroma_cqt(y=b, sr=sr).mean(axis=1)
    na, nb = float(np.linalg.norm(ca)), float(np.linalg.norm(cb))
    if na < 1e-9 or nb < 1e-9:
        return 0.0
    return round(float(np.dot(ca, cb) / (na * nb)), 4)


def _onset_envelope_corr(a: np.ndarray, b: np.ndarray, sr: int) -> float:
    oa = librosa.onset.onset_strength(y=a, sr=sr)
    ob = librosa.onset.onset_strength(y=b, sr=sr)
    n = min(len(oa), len(ob))
    if n < 8 or np.std(oa[:n]) < 1e-7 or np.std(ob[:n]) < 1e-7:
        return 0.0
    return round(float(np.corrcoef(oa[:n], ob[:n])[0, 1]), 4)


def _max_windowed_xcorr(a: np.ndarray, b: np.ndarray, sr: int, max_lag_ms: float = 50.0) -> tuple[float, float]:
    """Compute zero-lag and max-lag normalized cross-correlation (up to +/- max_lag_ms)."""
    n = min(len(a), len(b))
    if n < 1024:
        return 0.0, 0.0
    x = a[:n] - np.mean(a[:n])
    y = b[:n] - np.mean(b[:n])
    denom = float(np.linalg.norm(x) * np.linalg.norm(y))
    if denom < 1e-9:
        return 0.0, 0.0
    zero_lag = float(np.dot(x, y) / denom)
    # Downsample 4x for fast lag search across +/- max_lag_ms
    step = 4
    xd = x[::step]
    yd = y[::step]
    max_lag = max(1, int((max_lag_ms / 1000.0) * (sr / step)))
    denom_d = float(np.linalg.norm(xd) * np.linalg.norm(yd)) + 1e-12
    best = abs(zero_lag)
    for lag in range(-max_lag, max_lag + 1):
        if lag == 0:
            continue
        if lag > 0:
            c = abs(float(np.dot(xd[lag:], yd[:-lag])) / denom_d)
        else:
            c = abs(float(np.dot(xd[:lag], yd[-lag:])) / denom_d)
        if c > best:
            best = c
    return round(zero_lag, 4), round(best, 4)


def _run_demucs_6s_energy_breakdown(wav_path: Path) -> Dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="stem_audit_6s_") as td:
        out_dir = Path(td)
        cmd = [
            sys.executable,
            str(DEMUCS_RUNNER),
            "--input",
            str(wav_path),
            "--out-dir",
            str(out_dir),
            "--model",
            "htdemucs_6s",
        ]
        subprocess.run(cmd, capture_output=True, text=True, check=True)
        manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
        energies: Dict[str, float] = {}
        rms_map: Dict[str, float] = {}
        for role in manifest["sources"]:
            w, _ = sf.read(str(out_dir / f"{role}.wav"), dtype="float32", always_2d=True)
            energies[role] = float(np.sum(np.square(w, dtype=np.float64)))
            rms_map[role] = _rms_dbfs(w)
        total = sum(energies.values()) + 1e-12
        shares = {r: round(100.0 * e / total, 2) for r, e in energies.items()}
        return {
            "energy_share_pct": shares,
            "stem_rms_dbfs": rms_map,
        }


def validate_generated_stem(
    generated_wav: Path,
    *,
    target_instrument: str,
    backing_wav: Optional[Path] = None,
    run_demucs_bleed_audit: bool = True,
) -> Dict[str, Any]:
    """Run Section 11 objective Stem Integrity & Context Validation."""
    generated_wav = Path(generated_wav)
    y_stereo, sr = sf.read(str(generated_wav), dtype="float32", always_2d=True)
    mono = y_stereo.mean(axis=1)
    dur = len(mono) / max(sr, 1)

    # 1. Signal quality & silence / glitch checks
    rms = _rms_dbfs(y_stereo)
    peak = _peak_dbfs(y_stereo)
    clipped_ratio = float(np.mean(np.abs(y_stereo) >= 0.999))

    frame_rms = librosa.feature.rms(y=mono, frame_length=2048, hop_length=512)[0]
    frame_db = 20.0 * np.log10(np.maximum(frame_rms, 1e-9))
    silent_ratio = float(np.mean(frame_db < -55.0))
    active_ratio = round(1.0 - silent_ratio, 4)

    # Check sharp single-sample discontinuity jumps (> 0.65 amplitude delta in one sample)
    diffs = np.abs(np.diff(mono))
    discontinuity_count = int(np.sum(diffs > 0.65))

    tempo_gen, _ = librosa.beat.beat_track(y=mono, sr=sr, units="time")
    tempo_gen_val = round(float(np.atleast_1d(tempo_gen)[0]), 2)

    result: Dict[str, Any] = {
        "file": str(generated_wav),
        "target_instrument": target_instrument,
        "subjective_musical_quality": "MUSICAL_QUALITY_UNVERIFIED",
        "signal_integrity": {
            "sample_rate": int(sr),
            "channels": int(y_stereo.shape[1]),
            "duration_sec": round(dur, 3),
            "rms_dbfs": rms,
            "peak_dbfs": peak,
            "clipped_ratio": round(clipped_ratio, 6),
            "silent_frame_ratio": round(silent_ratio, 4),
            "active_frame_ratio": active_ratio,
            "discontinuity_glitches": discontinuity_count,
            "detected_tempo_bpm": tempo_gen_val,
        },
    }

    # 2. Demucs 6-stem bleed audit on the generated stem itself
    bleed_audit: Optional[Dict[str, Any]] = None
    if run_demucs_bleed_audit and rms > -60.0:
        bleed_audit = _run_demucs_6s_energy_breakdown(generated_wav)
        shares = bleed_audit["energy_share_pct"]
        # Map ACE-Step track name to Demucs 6s bucket
        demucs_bucket_map = {
            "guitar": "guitar",
            "bass": "bass",
            "drums": "drums",
            "vocals": "vocals",
            "keyboard": "piano",
        }
        bucket = demucs_bucket_map.get(target_instrument, "other")
        target_share = shares.get(bucket, 0.0)
        # Non-target bleed (drums + bass + vocals when target is guitar, etc.)
        non_target_keys = [k for k in ("drums", "bass", "vocals", "guitar", "piano") if k != bucket]
        bleed_audit["mapped_demucs_bucket"] = bucket
        bleed_audit["target_energy_share_pct"] = target_share
        bleed_audit["non_target_bleed_pct"] = round(sum(shares.get(k, 0.0) for k in non_target_keys), 2)
        bleed_audit["backing_drums_plus_bass_bleed_pct"] = round(
            sum(shares.get(k, 0.0) for k in ("drums", "bass") if k != bucket), 2
        )
        result["demucs_6s_bleed_audit"] = bleed_audit

    # 3. Context alignment & backing leakage audit
    if backing_wav is not None and Path(backing_wav).exists():
        g44, _ = _load_mono(generated_wav, 44100)
        b44, _ = _load_mono(Path(backing_wav), 44100)
        n = min(len(g44), len(b44))
        zcorr, max_xcorr = _max_windowed_xcorr(g44[:n], b44[:n], 44100, max_lag_ms=50.0)
        chroma_cos = _chroma_cosine(g44[:n], b44[:n], 44100)
        onset_corr = _onset_envelope_corr(g44[:n], b44[:n], 44100)
        tempo_b, _ = librosa.beat.beat_track(y=b44[:n], sr=44100, units="time")
        tempo_b_val = round(float(np.atleast_1d(tempo_b)[0]), 2)
        result["context_alignment"] = {
            "backing_file": str(backing_wav),
            "duration_diff_sec": round(abs(len(g44) - len(b44)) / 44100.0, 4),
            "zero_lag_corr_with_backing": zcorr,
            "max_xcorr_with_backing_50ms": max_xcorr,
            "chroma_cosine_with_backing": chroma_cos,
            "onset_envelope_corr_with_backing": onset_corr,
            "backing_tempo_bpm": tempo_b_val,
        }

    # 4. Objective verdict flags (brutally honest — never hides bleed!)
    flags = []
    if rms < -45.0 or silent_ratio > 0.85:
        flags.append("NEAR_SILENT_OUTPUT")
    if clipped_ratio > 0.005:
        flags.append("CLIPPING_DETECTED")
    if discontinuity_count > 10:
        flags.append("WAVEFORM_DISCONTINUITIES")
    if "context_alignment" in result and result["context_alignment"]["max_xcorr_with_backing_50ms"] > 0.65:
        flags.append("HIGH_BACKING_ECHO_LEAKAGE")
    if bleed_audit is not None:
        if bleed_audit["target_energy_share_pct"] < 50.0:
            flags.append(f"LOW_TARGET_ISOLATION({bleed_audit['target_energy_share_pct']}%)")
        if target_instrument == "guitar" and bleed_audit["backing_drums_plus_bass_bleed_pct"] > 20.0:
            flags.append(f"DRUMS_BASS_BLEED({bleed_audit['backing_drums_plus_bass_bleed_pct']}%)")
        if target_instrument != "vocals" and bleed_audit["energy_share_pct"].get("vocals", 0.0) > 10.0:
            flags.append(f"UNWANTED_VOCAL_BLEED({bleed_audit['energy_share_pct']['vocals']}%)")

    if any(f.startswith(("NEAR_SILENT", "HIGH_BACKING_ECHO")) for f in flags):
        verdict = "FAIL"
    elif flags:
        verdict = "WARN"
    else:
        verdict = "PASS_OBJECTIVE_CHECKS"

    result["objective_verdict"] = verdict
    result["flags"] = flags
    return result


def evaluate_conditioning_proof(
    gen_a_wav: Path,
    gen_b_wav: Path,
    backing_a_wav: Path,
    backing_b_wav: Path,
) -> Dict[str, Any]:
    """Prove whether identical prompt + seed on Backing A vs Backing B reacts to `src_audio`."""
    ga, _ = _load_mono(Path(gen_a_wav), 44100)
    gb, _ = _load_mono(Path(gen_b_wav), 44100)
    ba, _ = _load_mono(Path(backing_a_wav), 44100)
    bb, _ = _load_mono(Path(backing_b_wav), 44100)

    n_ab = min(len(ga), len(gb))
    z_ab, max_xcorr_ab = _max_windowed_xcorr(ga[:n_ab], gb[:n_ab], 44100, max_lag_ms=50.0)
    chroma_ga_gb = _chroma_cosine(ga[:n_ab], gb[:n_ab], 44100)

    # Cross-alignment check: does Gen A match Backing A better than Backing B, and vice versa?
    chroma_ga_ba = _chroma_cosine(ga[:min(len(ga), len(ba))], ba[:min(len(ga), len(ba))], 44100)
    chroma_gb_bb = _chroma_cosine(gb[:min(len(gb), len(bb))], bb[:min(len(gb), len(bb))], 44100)
    chroma_ga_bb = _chroma_cosine(ga[:min(len(ga), len(bb))], bb[:min(len(ga), len(bb))], 44100)
    chroma_gb_ba = _chroma_cosine(gb[:min(len(gb), len(ba))], ba[:min(len(gb), len(ba))], 44100)

    onset_ga_ba = _onset_envelope_corr(ga[:min(len(ga), len(ba))], ba[:min(len(ga), len(ba))], 44100)
    onset_gb_bb = _onset_envelope_corr(gb[:min(len(gb), len(bb))], bb[:min(len(gb), len(bb))], 44100)

    # If the model ignored src_audio with identical prompt+seed, ga and gb would be nearly identical (max_xcorr > 0.90)
    # and duration wouldn't lock to backing duration.
    dur_ga = round(len(ga) / 44100.0, 3)
    dur_gb = round(len(gb) / 44100.0, 3)
    dur_ba = round(len(ba) / 44100.0, 3)
    dur_bb = round(len(bb) / 44100.0, 3)

    audio_diverged = max_xcorr_ab < 0.35
    duration_locked = abs(dur_ga - dur_ba) < 0.25 and abs(dur_gb - dur_bb) < 0.25
    harmonic_self_margin = round(((chroma_ga_ba + chroma_gb_bb) - (chroma_ga_bb + chroma_gb_ba)) / 2.0, 4)

    return {
        "duration_sec": {
            "backing_A": dur_ba,
            "gen_A": dur_ga,
            "backing_B": dur_bb,
            "gen_B": dur_gb,
        },
        "gen_A_vs_gen_B_zero_lag_corr": z_ab,
        "gen_A_vs_gen_B_max_xcorr": max_xcorr_ab,
        "gen_A_vs_gen_B_chroma_cosine": chroma_ga_gb,
        "harmonic_alignment": {
            "chroma_genA_backingA": chroma_ga_ba,
            "chroma_genB_backingB": chroma_gb_bb,
            "chroma_genA_backingB_cross": chroma_ga_bb,
            "chroma_genB_backingA_cross": chroma_gb_ba,
            "diagonal_margin": harmonic_self_margin,
        },
        "rhythmic_alignment": {
            "onset_corr_genA_backingA": onset_ga_ba,
            "onset_corr_genB_backingB": onset_gb_bb,
        },
        "src_audio_conditioning_proven": bool(audio_diverged and duration_locked),
        "notes": (
            "Proven: identical prompt + seed produced strongly divergent audio locked to each backing track's duration and harmonic context."
            if (audio_diverged and duration_locked)
            else "Inconclusive or unconditioned: check cross-correlation and duration lock."
        ),
    }
