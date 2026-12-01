"""Audio Integrity & Production Quality Gate (Phase 10 · Sections 10.1 & 10.2).

Strictly separates technical/audio integrity verification from subjective musical quality:
- TECHNICAL_PASS / AUDIO_INTEGRITY_PASS / HARMONIC_COMPATIBILITY_PASS never imply USER_APPROVED!
- Always keeps `musicalQualityStatus = MUSICAL_QUALITY_UNVERIFIED` until explicit user feedback.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from engine.daw_workspace import loudness

from .schema import AudioIntegrityReport


def audit_audio_integrity(
    stereo: np.ndarray,
    sr: int = 48000,
    *,
    expect_active_audio: bool = True,
    expected_sr: int = 48000,
) -> AudioIntegrityReport:
    """Inspect real PCM stereo audio for unintended silence, glitches, clipping, phase clash, and loudness jumps."""
    issues: list[str] = []
    if stereo.ndim == 1:
        stereo = np.stack([stereo, stereo], axis=1)
    n = len(stereo)
    dur_sec = round(n / max(1, sr), 4)
    if sr != expected_sr:
        issues.append(f"Sample rate mismatch: {sr} Hz != {expected_sr} Hz")
    if n == 0:
        return AudioIntegrityReport(
            status="AUDIO_INTEGRITY_FAIL",
            sampleRate=sr,
            channels=stereo.shape[1],
            durationSec=0.0,
            unintendedSilenceDetected=True,
            issues=["Empty audio buffer"],
        )
    if not np.all(np.isfinite(stereo)):
        issues.append("Non-finite NaN/Inf samples detected")
        stereo = np.nan_to_num(stereo, nan=0.0, posinf=0.0, neginf=0.0)

    meas = loudness.measure_loudness(stereo, sr)
    lufs = float(meas.get("integratedLufs", -70.0))
    tp = float(meas.get("truePeakDbtp", -70.0))
    crest = float(meas.get("crestFactorDb", 0.0))
    clipped = int(np.sum(np.abs(stereo) >= 0.9995))

    if clipped > 0:
        issues.append(f"Clipping detected: {clipped} samples >= 0.9995")
    if tp > -0.2:
        issues.append(f"True peak ceiling exceeded: {tp:.2f} dBTP")

    # Unintended silence check
    rms_all = float(np.sqrt(np.mean(stereo.astype(np.float64) ** 2) + 1e-12))
    rms_all_db = 20.0 * math.log10(rms_all + 1e-12)
    unintended_silence = bool(expect_active_audio and rms_all_db < -55.0)
    if unintended_silence:
        issues.append(f"Unintended silence detected: overall RMS {rms_all_db:.1f} dBFS")

    # Sample-to-sample glitch/discontinuity check
    max_diff = float(np.max(np.abs(np.diff(stereo, axis=0)))) if n > 1 else 0.0
    glitch = bool(max_diff > 1.25)
    if glitch:
        issues.append(f"Possible digital glitch/click: max sample diff {max_diff:.3f}")

    # Stereo phase correlation (-1 = out of phase, +1 = mono coherent)
    l_ch = stereo[:, 0].astype(np.float64)
    r_ch = stereo[:, 1].astype(np.float64)
    denom = math.sqrt(float(np.sum(l_ch * l_ch) * np.sum(r_ch * r_ch))) + 1e-12
    corr = float(np.sum(l_ch * r_ch) / denom)
    phase_conflict = bool(corr < -0.25 and rms_all_db > -45.0)
    if phase_conflict:
        issues.append(f"Stereo phase cancellation risk: L/R correlation {corr:.3f}")

    # Abnormal 0.5s block loudness jump check (ignoring intentional musical rests & quiet reverb tails < -32 dB)
    win = max(1, int(0.5 * sr))
    block_dbs = []
    for i0 in range(0, max(1, n - win), win):
        b_rms = float(np.sqrt(np.mean(stereo[i0 : i0 + win].astype(np.float64) ** 2) + 1e-12))
        b_db = 20.0 * math.log10(b_rms + 1e-12)
        if b_db > -32.0:
            block_dbs.append(b_db)
    max_jump = float(np.max(np.abs(np.diff(block_dbs)))) if len(block_dbs) > 1 else 0.0
    if max_jump > 24.0:
        issues.append(f"Abnormal active loudness jump: {max_jump:.1f} dB across adjacent 0.5s active blocks")

    status = "AUDIO_INTEGRITY_PASS" if not issues else "AUDIO_INTEGRITY_FAIL"
    return AudioIntegrityReport(
        status=status,
        sampleRate=sr,
        channels=int(stereo.shape[1]),
        durationSec=dur_sec,
        integratedLufs=round(lufs, 2) if np.isfinite(lufs) else -70.0,
        truePeakDbtp=round(tp, 2) if np.isfinite(tp) else -70.0,
        crestFactorDb=round(crest, 2) if np.isfinite(crest) else 0.0,
        clippedSamples=clipped,
        unintendedSilenceDetected=unintended_silence,
        maxSampleDiscontinuity=round(max_diff, 4),
        glitchDetected=glitch,
        stereoPhaseCorrelation=round(corr, 3),
        phaseConflictDetected=phase_conflict,
        abnormalLoudnessJumpDb=round(max_jump, 2),
        issues=issues,
    )
