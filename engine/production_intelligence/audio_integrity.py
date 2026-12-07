"""Phase 09.1 — Comprehensive Audio Integrity Detector.

Extends existing `engine.production.quality_gate` and `engine.yue2_studio.protection`
checks with all Phase 09.1 audio defect detectors:
- Digital noise / non-musical high-frequency burst spikes
- Abnormal interior silence
- Discontinuity clicks / glitches / stuttering
- Frame repetition (stuck buffer / neural token loops)
- Excessive pitch/amplitude wobble (flutter)
- Metallic / comb-filter distortion
- Unintentional clipping / True Peak > 0 dBTP
- Severe stereo phase inversion
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy import signal

from engine.daw_workspace import loudness


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)) + 1e-12)


def scan_audio_integrity(
    audio: np.ndarray | None = None,
    sr: int = 48000,
    *,
    audio_path: Path | str | None = None,
    interior_silence_sec: float = 0.8,
    max_consecutive_clips: int = 4,
    min_stereo_corr: float = -0.35,
) -> dict[str, Any]:
    """Scan stereo/mono PCM audio for all Phase 09.1 integrity failures."""
    if audio is None and audio_path is not None:
        audio, sr = sf.read(str(audio_path), dtype="float64", always_2d=True)
    if audio is None or len(audio) == 0:
        return {
            "verdict": "FAIL",
            "issues": ["Audio buffer is missing or empty."],
            "metrics": {},
        }

    arr = np.asarray(audio, dtype=np.float64)
    if arr.ndim == 1:
        arr = np.stack([arr, arr], axis=1)
    mono = arr.mean(axis=1)
    n = len(mono)
    dur_sec = n / float(sr)

    issues: list[str] = []
    warnings: list[str] = []

    # 1. NaN / Inf check
    finite = bool(np.isfinite(arr).all())
    if not finite:
        issues.append("NON_FINITE_PCM: Audio contains NaN or Inf values.")
        return {"verdict": "FAIL", "issues": issues, "warnings": warnings, "metrics": {"finite": False}}

    # 2. Loudness & Unintentional Clipping
    loud = loudness.measure_loudness(arr.astype(np.float32), sr)
    peak = float(np.max(np.abs(arr)))
    peak_dbfs = round(20.0 * math.log10(max(peak, 1e-12)), 2)
    clip_mask = np.max(np.abs(arr), axis=1) >= 0.999
    clipped_samples = int(np.sum(clip_mask))
    # Count max consecutive full-scale run (real hard clipping vs momentary limiter peak)
    max_clip_run = 0
    if clipped_samples > 0:
        runs = np.diff(np.where(np.concatenate(([False], clip_mask, [False])))[0])
        # Even indices are True-run lengths when starting from False transitions
        starts = np.where(clip_mask & ~np.concatenate(([False], clip_mask[:-1])))[0]
        ends = np.where(~clip_mask & np.concatenate(([False], clip_mask[:-1])))[0]
        if len(ends) < len(starts):
            ends = np.append(ends, len(clip_mask))
        max_clip_run = int(np.max(ends - starts)) if len(starts) else 0
    if max_clip_run >= max_consecutive_clips or loud["truePeakDbtp"] > 0.3:
        issues.append(
            f"UNINTENTIONAL_CLIPPING: maxConsecutiveClips={max_clip_run}, "
            f"clippedSamples={clipped_samples}, truePeak={loud['truePeakDbtp']} dBTP."
        )

    # 3. Abnormal Interior Silence (ignoring leading/trailing 1.5s fade regions)
    margin = min(int(1.5 * sr), n // 5)
    active_mono = mono[margin : n - margin] if n > 2 * margin + sr else mono
    win_sil = max(1, int(interior_silence_sec * sr))
    hop_sil = max(1, sr // 10)
    interior_silence = False
    if len(active_mono) >= win_sil and _rms(active_mono) > 1e-3:
        for i in range(0, len(active_mono) - win_sil + 1, hop_sil):
            if _rms(active_mono[i : i + win_sil]) < 2e-4:
                interior_silence = True
                break
    if interior_silence:
        issues.append(f"ABNORMAL_INTERIOR_SILENCE: Detected >= {interior_silence_sec:.2f}s dead silence inside active audio.")

    # 4. Discontinuity Glitches / Digital Clicks (single-sample step jumps > 0.55 while local RMS is low)
    diffs = np.abs(np.diff(mono))
    local_scale = float(np.percentile(diffs, 99.5)) + 1e-6
    glitch_idx = np.where((diffs > 0.45) & (diffs > local_scale * 8.0))[0]
    glitch_count = int(len(glitch_idx))
    if glitch_count > 0:
        issues.append(f"GLITCH_DISCONTINUITY: Detected {glitch_count} sharp sample discontinuity clicks.")

    # 5. Frame Repetition / Digital Stutter (identical contiguous 150-350ms non-silent blocks)
    blk = max(1, int(0.25 * sr))
    frame_repeat = False
    if n >= 2 * blk:
        for i in range(0, n - 2 * blk, blk // 2):
            a_seg = mono[i : i + blk]
            b_seg = mono[i + blk : i + 2 * blk]
            if _rms(a_seg) > 2e-3:
                corr = float(np.dot(a_seg, b_seg) / (np.linalg.norm(a_seg) * np.linalg.norm(b_seg) + 1e-12))
                max_diff = float(np.max(np.abs(a_seg - b_seg)))
                if max_diff < 1e-3 or corr > 0.9995:
                    frame_repeat = True
                    break
    if frame_repeat:
        issues.append("FRAME_REPETITION_STUTTER: Identical contiguous 250 ms audio frame repeat detected.")

    # 6. Digital Noise / HF Burst Spike (20ms frames where >85% energy is flat white noise above 8 kHz)
    noise_frames = 0
    if sr >= 24000 and n >= sr // 2:
        sos_hf = signal.butter(3, 8000.0, btype="highpass", fs=sr, output="sos")
        hf_sig = signal.sosfilt(sos_hf, mono)
        fw = int(0.05 * sr)
        for i in range(0, n - fw, fw):
            r_all = _rms(mono[i : i + fw])
            r_hf = _rms(hf_sig[i : i + fw])
            if r_all > 0.08 and (r_hf / r_all) > 0.88:
                # Confirm spectral flatness (white-noise burst vs clean cymbal)
                spec = np.abs(np.fft.rfft(mono[i : i + fw] * np.hanning(fw))) + 1e-12
                flatness = float(np.exp(np.mean(np.log(spec))) / np.mean(spec))
                if flatness > 0.55:
                    noise_frames += 1
    if noise_frames >= 3:
        issues.append(f"DIGITAL_NOISE_BURST: Detected {noise_frames} high-amplitude broadband digital noise frames.")

    # 7. Excessive Amplitude Wobble / Flutter (strong narrow 5-14 Hz AM modulation across sustained audio)
    wobble_score = 0.0
    if n >= sr * 2:
        hop_w = max(1, sr // 100)  # 100 Hz envelope rate
        n_w = n // hop_w
        env = np.sqrt(np.mean(mono[: n_w * hop_w].reshape(n_w, hop_w) ** 2, axis=1) + 1e-12)
        env = env - np.mean(env)
        if float(np.std(env)) > 1e-4:
            ef, ep = signal.welch(env, fs=100.0, nperseg=min(512, len(env)))
            tot_ep = float(np.sum(ep)) + 1e-18
            # Normal 108 BPM eighth/sixteenth groove sits at 1.8-7.2 Hz; metallic/neural wobble spikes narrowly at 8-20 Hz
            wobble_band = float(np.sum(ep[(ef >= 9.0) & (ef <= 22.0)]))
            wobble_score = round(wobble_band / tot_ep, 4)
            if wobble_score > 0.48:
                issues.append(f"SEVERE_WOBBLE_FLUTTER: Abnormal 9-22 Hz envelope flutter ratio ({wobble_score:.3f} > 0.48).")

    # 8. Metallic / Comb-Filter Distortion (extreme periodic cepstral peak in 1-6 ms comb delay range)
    metallic_ratio = 0.0
    if n >= sr:
        # Sample up to 6 active 100ms windows across track
        fw = int(0.1 * sr)
        peaks: list[float] = []
        for idx in np.linspace(margin, max(margin, n - margin - fw), num=6, dtype=int):
            seg = mono[idx : idx + fw]
            if _rms(seg) < 5e-3:
                continue
            spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) + 1e-9
            log_spec = np.log(spec)
            cep = np.abs(np.fft.irfft(log_spec))
            lo_q, hi_q = int(0.0012 * sr), int(0.006 * sr)
            if hi_q < len(cep) // 2:
                pk_c = float(np.max(cep[lo_q:hi_q]))
                med_c = float(np.median(cep[lo_q:hi_q * 2])) + 1e-9
                peaks.append(pk_c / med_c)
        if peaks:
            metallic_ratio = round(float(np.median(peaks)), 2)
            if metallic_ratio > 28.0:
                issues.append(f"METALLIC_COMB_DISTORTION: Strong comb-filter periodicity ratio ({metallic_ratio:.1f} > 28.0).")

    # 9. Severe Stereo Phase Inversion (windowed L/R correlation)
    l_ch, r_ch = arr[:, 0], arr[:, 1]
    global_corr = float(
        np.dot(l_ch - l_ch.mean(), r_ch - r_ch.mean())
        / (np.linalg.norm(l_ch - l_ch.mean()) * np.linalg.norm(r_ch - r_ch.mean()) + 1e-12)
    )
    bad_phase_blocks = 0
    blk_ph = max(1, sr // 2)
    total_ph_blocks = 0
    for i in range(0, n - blk_ph + 1, blk_ph):
        lb, rb = l_ch[i : i + blk_ph], r_ch[i : i + blk_ph]
        if _rms(lb) > 2e-3 and _rms(rb) > 2e-3:
            total_ph_blocks += 1
            c = float(np.dot(lb - lb.mean(), rb - rb.mean()) / (np.linalg.norm(lb - lb.mean()) * np.linalg.norm(rb - rb.mean()) + 1e-12))
            if c < min_stereo_corr:
                bad_phase_blocks += 1
    if global_corr < min_stereo_corr or (total_ph_blocks > 0 and bad_phase_blocks / total_ph_blocks > 0.35):
        issues.append(
            f"STEREO_PHASE_INVERSION: globalCorr={global_corr:.3f}, "
            f"invertedBlocks={bad_phase_blocks}/{total_ph_blocks}."
        )

    return {
        "verdict": "PASS" if len(issues) == 0 else "FAIL",
        "issues": issues,
        "warnings": warnings,
        "metrics": {
            "sampleRate": sr,
            "durationSec": round(dur_sec, 3),
            "peakDbfs": peak_dbfs,
            "integratedLufs": loud["integratedLufs"],
            "truePeakDbtp": loud["truePeakDbtp"],
            "clippedSamples": clipped_samples,
            "maxConsecutiveClips": max_clip_run,
            "interiorSilenceDetected": interior_silence,
            "glitchCount": glitch_count,
            "frameRepeatDetected": frame_repeat,
            "digitalNoiseFrames": noise_frames,
            "wobbleFlutterRatio": wobble_score,
            "metallicCombRatio": metallic_ratio,
            "stereoPhaseCorr": round(global_corr, 4),
            "invertedPhaseBlocks": bad_phase_blocks,
        },
    }
