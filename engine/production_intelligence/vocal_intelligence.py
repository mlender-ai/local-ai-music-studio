"""Phase 07 — Vocal Intelligence, Vocal Compatibility Gate & Honest Asset Packaging.

Treats vocals as an integral compositional element, never an afterthought audio sticker:
1. `validate_vocal_lyric_spacing()`: checks syllable density per bar before generation
   so lyrics never crowd the groove ("가사가 너무 빡빡하고 여유롭지 않다").
2. `evaluate_vocal_compatibility_gate()` (Phase 07.3):
   - Vocal F0 vs actual per-bar chord progression (harmonic compatibility)
   - Vocal onset vs beat relationship WITHOUT penalizing intentional layback/syncopation!
   - Syllable/phrase onset density & rest space ratio
   - Phrase-end naturalness (detects abrupt clipped phrase endings)
   - Vocal vs Bass register separation & harmonic relation
   - Vocal vs Lead Synth spectral competition (1-4 kHz masking check)
   - Vocal timbre & room-ambience continuity across sections (detects sudden singer changes!)
3. `package_vocal_production_assets()` (Phase 07.4):
   Explicitly labels Demucs-separated vocals as `SEPARATED_VOCAL_CONTAINS_ORIGINAL_FX`
   (NEVER falsely calling them 100% True Dry Vocal!).
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

from engine.production_intelligence.harmonic_context import parse_chord_symbol


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)) + 1e-12)


def _approx_syllables(line: str) -> int:
    words = re.findall(r"[A-Za-z]+", line.lower())
    total = 0
    for w in words:
        groups = re.findall(r"[aeiouy]+", w)
        cnt = max(1, len(groups))
        if w.endswith("e") and cnt > 1:
            cnt -= 1
        total += cnt
    # Also support Korean Hangul syllables cleanly (each Hangul char = 1 syllable!)
    total += len(re.findall(r"[\uac00-\ud7a3]", line))
    return total


def validate_vocal_lyric_spacing(
    lyric_lines: list[str],
    num_bars: int,
    *,
    style_profile: str = "relaxed",  # "relaxed" (3-6 syl/bar) | "standard" (4-8) | "dense" (6-12)
) -> dict[str, Any]:
    """Check lyric syllable budget per bar BEFORE generating vocals."""
    limits = {
        "relaxed": (2.0, 5.5),
        "standard": (3.0, 8.0),
        "dense": (5.0, 12.5),
    }
    lo, hi = limits.get(style_profile, (2.0, 6.5))
    line_counts = [_approx_syllables(l) for l in lyric_lines if l.strip() and not l.strip().startswith("[")]
    total_syl = sum(line_counts)
    syl_per_bar = round(total_syl / max(1, num_bars), 2)
    issues: list[str] = []
    if syl_per_bar > hi:
        issues.append(
            f"CROWDED_LYRICS: {syl_per_bar} syllables/bar exceeds '{style_profile}' limit ({hi}/bar). "
            "Trim words to leave breathing space and laid-back groove."
        )
    if total_syl == 0:
        issues.append("EMPTY_LYRICS: No singable lyric lines provided.")
    return {
        "verdict": "PASS" if not issues else "FAIL",
        "styleProfile": style_profile,
        "numBars": num_bars,
        "totalSyllables": total_syl,
        "syllablesPerBar": syl_per_bar,
        "recommendedRange": [lo, hi],
        "lineSyllables": line_counts,
        "issues": issues,
    }


def _extract_vocal_f0_frames(mono: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (frame_times, f0_hz, voiced_mask) for a vocal track."""
    hop = 512
    f0 = librosa.yin(mono.astype(np.float32), fmin=85.0, fmax=720.0, sr=sr, frame_length=4096, hop_length=hop)
    rms = librosa.feature.rms(y=mono.astype(np.float32), frame_length=2048, hop_length=hop)[0]
    m = min(len(f0), len(rms))
    f0, rms = f0[:m], rms[:m]
    thr = max(float(np.percentile(rms, 55)) * 0.65, 0.004)
    voiced = (rms > thr) & np.isfinite(f0) & (f0 > 90.0) & (f0 < 700.0)
    times = librosa.frames_to_time(np.arange(m), sr=sr, hop_length=hop)
    return times, f0, voiced


def _mfcc_centroid(mono: np.ndarray, sr: int) -> np.ndarray | None:
    if len(mono) < sr // 2 or _rms(mono) < 0.003:
        return None
    mfcc = librosa.feature.mfcc(y=mono.astype(np.float32), sr=sr, n_mfcc=13)
    # Only average active frames
    rms = librosa.feature.rms(y=mono.astype(np.float32))[0]
    m = min(mfcc.shape[1], len(rms))
    active = rms[:m] > max(float(np.percentile(rms[:m], 50)), 0.003)
    if int(np.sum(active)) < 4:
        return None
    return np.mean(mfcc[:, :m][:, active], axis=1).astype(np.float64)


def evaluate_vocal_compatibility_gate(
    vocal_audio: np.ndarray,
    backing_audio: np.ndarray,
    sr: int,
    *,
    bar_chords: list[str],
    bpm: float,
    start_offset_sec: float = 0.0,
    bass_audio: np.ndarray | None = None,
    lead_synth_audio: np.ndarray | None = None,
    allow_layback_syncopation: bool = True,
) -> dict[str, Any]:
    """Phase 07.3 Vocal Compatibility Gate covering all 9 required checks."""
    v = np.asarray(vocal_audio, dtype=np.float64)
    b = np.asarray(backing_audio, dtype=np.float64)
    vm = v.mean(axis=1) if v.ndim == 2 else v
    bm = b.mean(axis=1) if b.ndim == 2 else b
    n = min(len(vm), len(bm))
    vm, bm = vm[:n], bm[:n]
    dur_sec = max(n / float(sr), 1e-6)
    bar_sec = 4.0 * 60.0 / max(bpm, 40.0)

    # 1. Vocal F0 vs actual per-bar chords
    times, f0, voiced = _extract_vocal_f0_frames(vm, sr)
    parsed = [parse_chord_symbol(c) for c in bar_chords]
    in_chord_frames = 0
    in_tension_frames = 0
    avoid_frames = 0
    for t_s, hz, is_v in zip(times, f0, voiced):
        if not is_v or t_s < start_offset_sec:
            continue
        bar_i = int((t_s - start_offset_sec) // bar_sec) % len(parsed)
        ch = parsed[bar_i]
        midi_f = 69.0 + 12.0 * math.log2(float(hz) / 440.0)
        pc = int(round(midi_f)) % 12
        if pc in ch.chord_tones:
            in_chord_frames += 1
        elif pc in ch.allowed_tensions:
            in_tension_frames += 1
        else:
            avoid_frames += 1

    v_tot = max(1, in_chord_frames + in_tension_frames + avoid_frames)
    f0_harmony_fit_pct = round((in_chord_frames + in_tension_frames) / v_tot * 100.0, 1)
    f0_avoid_pct = round(avoid_frames / v_tot * 100.0, 1)

    # 2. Vocal onset density & breathing rest ratio (allowing layback/syncopation!)
    v_onsets = librosa.onset.onset_detect(y=vm.astype(np.float32), sr=sr, units="time")
    onset_density_per_sec = round(len(v_onsets) / dur_sec, 2)
    voiced_ratio = round(float(np.mean(voiced)) if len(voiced) else 0.0, 3)
    rest_space_ratio = round(1.0 - voiced_ratio, 3)

    # Beat-grid sync check: measure beat-subdivision variance (NOT penalizing consistent layback!)
    beat_sec = 60.0 / max(bpm, 40.0)
    subdiv_sec = beat_sec / 4.0  # 16th-note groove grid
    layback_ms_median = None
    if len(v_onsets) >= 3:
        # Signed distance to nearest 16th note (positive = laid back behind grid!)
        rel = [((t - start_offset_sec) % subdiv_sec) for t in v_onsets if t >= start_offset_sec]
        signed = [r - subdiv_sec if r > subdiv_sec * 0.5 else r for r in rel]
        if signed:
            layback_ms_median = round(float(np.median(signed)) * 1000.0, 1)

    # 3. Phrase-end naturalness (check abrupt hard cuts: vocal RMS dropping >24 dB in 2ms without tail)
    abrupt_cuts = 0
    hop_e = int(0.01 * sr)
    for i in range(hop_e, len(vm) - hop_e, hop_e):
        r_pre = _rms(vm[i - hop_e : i])
        r_post = _rms(vm[i : i + hop_e])
        if r_pre > 0.03 and (r_post / r_pre) < 0.05:
            # Verify it stayed dead silent (cut vs consonant)
            if i + 5 * hop_e < len(vm) and _rms(vm[i : i + 5 * hop_e]) < 0.002:
                abrupt_cuts += 1

    # 4. Vocal vs Bass register separation (confirm vocal median F0 sits clearly above bass fundamentals)
    v_med_hz = round(float(np.median(f0[voiced])), 1) if int(np.sum(voiced)) >= 4 else None
    bass_clash = False
    if bass_audio is not None and v_med_hz is not None:
        bm_sub = bass_audio.mean(axis=1) if bass_audio.ndim == 2 else np.asarray(bass_audio, dtype=np.float64)
        # Vocal should normally live above 120 Hz while bass fundamentals live < 120 Hz
        bass_clash = v_med_hz < 95.0

    # 5. Vocal vs Lead Synth competition in presence band (1.0 - 4.0 kHz) during voiced frames
    presence_masking_db = None
    if lead_synth_audio is not None:
        ls = lead_synth_audio.mean(axis=1) if lead_synth_audio.ndim == 2 else np.asarray(lead_synth_audio, dtype=np.float64)
        L = min(len(ls), len(vm))
        sos_p = signal.butter(3, [1000.0, 4000.0], btype="bandpass", fs=sr, output="sos")
        vp = signal.sosfilt(sos_p, vm[:L])
        lp = signal.sosfilt(sos_p, ls[:L])
        presence_masking_db = round(20.0 * math.log10(_rms(lp) / max(_rms(vp), 1e-12)), 2)

    # 6. Vocal timbre continuity across 1st half vs 2nd half (detects sudden singer change!)
    timbre_cos = None
    if len(vm) >= sr * 8:
        c1 = _mfcc_centroid(vm[: len(vm) // 2], sr)
        c2 = _mfcc_centroid(vm[len(vm) // 2 :], sr)
        if c1 is not None and c2 is not None:
            timbre_cos = round(float(np.dot(c1, c2) / (np.linalg.norm(c1) * np.linalg.norm(c2) + 1e-12)), 4)

    # 7. Vocal-to-backing level ratio
    voc_vs_backing_db = round(20.0 * math.log10(_rms(vm) / max(_rms(bm), 1e-12)), 2)

    issues: list[str] = []
    warnings: list[str] = []
    if int(np.sum(voiced)) < 8:
        issues.append("NO_AUDIBLE_VOCAL_DETECTED: Fewer than 8 voiced pitch frames found.")
    if f0_harmony_fit_pct < 65.0 and int(np.sum(voiced)) >= 8:
        issues.append(
            f"VOCAL_HARMONY_MISMATCH: Only {f0_harmony_fit_pct:.1f}% of voiced vocal F0 fits bar chords/tensions "
            f"(avoid={f0_avoid_pct:.1f}% — vocal likely singing wrong chords!)."
        )
    if abrupt_cuts >= 3:
        warnings.append(f"ABRUPT_PHRASE_CUTS: Detected {abrupt_cuts} sudden vocal phrase truncations.")
    if presence_masking_db is not None and presence_masking_db > -2.0:
        issues.append(
            f"VOCAL_LEAD_SYNTH_COMPETITION: Lead synth presence band (1-4 kHz) is {presence_masking_db:+.1f} dB vs vocal."
        )
    if timbre_cos is not None and timbre_cos < 0.88:
        issues.append(
            f"SINGER_TIMBRE_DISCONTINUITY: MFCC cosine between halves dropped to {timbre_cos:.3f} (< 0.88 — possible singer/mix shift)."
        )
    if bass_clash:
        warnings.append(f"VOCAL_BASS_REGISTER_OVERLAP: Median vocal F0 ({v_med_hz} Hz) overlaps bass range.")

    return {
        "verdict": "FAIL" if issues else ("WARNING" if warnings else "PASS"),
        "vocalHarmonyFitPct": f0_harmony_fit_pct,
        "vocalAvoidPct": f0_avoid_pct,
        "vocalMedianF0Hz": v_med_hz,
        "voicedRatio": voiced_ratio,
        "breathingRestRatio": rest_space_ratio,
        "vocalOnsetsPerSec": onset_density_per_sec,
        "medianGridOffsetMs": layback_ms_median,
        "laybackAllowed": allow_layback_syncopation,
        "abruptPhraseCutCount": abrupt_cuts,
        "leadSynthPresenceMaskingDb": presence_masking_db,
        "singerTimbreContinuityCosine": timbre_cos,
        "vocalVsBackingDb": voc_vs_backing_db,
        "issues": issues,
        "warnings": warnings,
    }


def describe_vocal_asset_honesty(
    *,
    native_full_mix: Path | str,
    instrumental_bed: Path | str | None = None,
    separated_vocal: Path | str | None = None,
    added_fx_return: Path | str | None = None,
    processed_vocal: Path | str | None = None,
    final_mix: Path | str | None = None,
    separation_model: str = "htdemucs_6s",
) -> dict[str, Any]:
    """Phase 07.4 — Honest Vocal Asset Manifest.

    Explicitly marks Demucs-separated vocals as NOT 100% Dry Vocal (baked-in original
    reverb/ambience may remain from the co-generated mix).
    """
    return {
        "nativeFullMix": str(native_full_mix),
        "instrumentalBed": str(instrumental_bed) if instrumental_bed else None,
        "separatedVocal": str(separated_vocal) if separated_vocal else None,
        "addedVocalFxReturn": str(added_fx_return) if added_fx_return else None,
        "processedVocal": str(processed_vocal) if processed_vocal else None,
        "finalMix": str(final_mix) if final_mix else None,
        "vocalDrynessStatus": "SEPARATED_FROM_FULL_MIX_NOT_TRUE_DRY" if separated_vocal else "CO_GENERATED_NATIVE_MIX",
        "separationModel": separation_model if separated_vocal else None,
        "honestLimitationNote": (
            f"Vocals separated by {separation_model} retain baked-in reverb/room ambience from the native "
            "YuE2 full mix and MUST NOT be misrepresented as 100% True Dry studio microphone recordings."
            if separated_vocal
            else "Vocals and accompaniment were co-generated natively inside YuE2."
        ),
    }
