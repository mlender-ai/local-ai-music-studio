"""Deep Rhythm, Tempo Map, Meter, Drum Performance & Harmonic Character Intelligence (Sections 6, 7, 8, 9).

Key advances over baseline Phase 03.2:
- Real dynamic Tempo Map + tempo stability + rubato detection (never forces variable-tempo tracks into rigid BPM)
- Multi-meter candidate scoring (4/4, 3/4, 6/8, 5/4, 7/8) with downbeat phase alignment — never forces non-4/4 blindly to 4/4
- Full-length Drum Performance timeline (snare layback/push-pull ms, kick-bass pocket lock, hi-hat dynamic contour,
  2/4/8-bar variation periodicity, fill/break map, section groove evolution)
- 19-quality sub-bar Chord Timeline + deep Harmonic Character analysis (functional vs modal, chromaticism, borrowed chords,
  secondary dominants, pedal tone / bass-led harmony, intentional tension vs dissonance, modulation candidates)
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

from engine.transcription.chord_tracker import NOTE_NAMES_FLAT, NOTE_NAMES_SHARP, NOTE_TO_PC, extract_chord_timeline
from engine.transcription.drum_transcriber import transcribe_drum_groove

from .schema import EvidenceRecord

# Krumhansl-Schmuckler major/minor + modal pitch-class profiles
_KS_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88], dtype=np.float64)
_KS_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17], dtype=np.float64)
_MODE_PROFILES = {
    "major": _KS_MAJOR,
    "minor": _KS_MINOR,
    "dorian": np.array([6.30, 2.10, 3.70, 5.20, 2.20, 3.80, 2.20, 4.80, 2.40, 4.10, 3.60, 2.30], dtype=np.float64),
    "mixolydian": np.array([6.30, 2.10, 3.60, 2.20, 4.50, 3.90, 2.20, 5.10, 2.20, 3.70, 4.10, 2.20], dtype=np.float64),
}


def _load_mono_slice(
    path: Path, target_sr: int = 22050, start_sec: float | None = None, end_sec: float | None = None
) -> tuple[np.ndarray, int, float, float]:
    info = sf.info(str(path))
    sr = int(info.samplerate)
    orig_dur = info.frames / max(1, sr)
    s0 = max(0.0, float(start_sec or 0.0))
    s1 = min(orig_dur, float(end_sec)) if end_sec is not None else orig_dur
    if s1 <= s0 + 0.1:
        s0, s1 = 0.0, orig_dur
    f0 = int(round(s0 * sr))
    nf = max(1, int(round((s1 - s0) * sr)))
    with sf.SoundFile(str(path)) as fh:
        fh.seek(f0)
        data = fh.read(frames=nf, dtype="float32", always_2d=True)
    mono = np.nan_to_num(data.mean(axis=1), nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
    if sr != target_sr and len(mono) > 16:
        g = math.gcd(sr, target_sr)
        mono = signal.resample_poly(mono, target_sr // g, sr // g).astype(np.float32)
    return mono, target_sr, s0, s1


def _score_time_signature_candidates(
    beat_times: np.ndarray,
    beat_energies: np.ndarray,
    low_beat_energies: np.ndarray,
) -> tuple[list[dict[str, Any]], int, int]:
    """Score 4/4, 3/4, 6/8, 5/4, 7/8 meters via beat-level periodic accent autocorrelation & downbeat phase."""
    if len(beat_times) < 8:
        return (
            [{"meter": "4/4", "beatsPerBar": 4, "confidence": 0.35, "note": "Too few beats to confirm meter"}],
            4,
            0,
        )

    # Combine low-band downbeat weight (bass/kick) + total beat accent energy
    combined = 0.65 * (low_beat_energies / (np.max(low_beat_energies) + 1e-9)) + 0.35 * (
        beat_energies / (np.max(beat_energies) + 1e-9)
    )
    centered = combined - np.mean(combined)
    var = float(np.dot(centered, centered)) + 1e-9

    meter_specs = [
        ("4/4", 4, 0.045),
        ("3/4", 3, 0.020),
        ("6/8", 6, 0.015),
        ("5/4", 5, 0.000),
        ("7/8", 7, 0.000),
    ]
    raw_scores: list[dict[str, Any]] = []
    for label, period, prior in meter_specs:
        if len(centered) <= period + 2:
            continue
        # Autocorrelation at bar lag `period` + phase contrast across beat positions mod `period`
        ac1 = float(np.dot(centered[:-period], centered[period:]) / var)
        ac2 = (
            float(np.dot(centered[: -2 * period], centered[2 * period :]) / var)
            if len(centered) > 2 * period + 2
            else ac1 * 0.8
        )
        phase_means = [float(np.mean(combined[p::period])) for p in range(period)]
        best_phase = int(np.argmax(phase_means))
        phase_contrast = (phase_means[best_phase] - float(np.mean(phase_means))) / (float(np.std(combined)) + 1e-6)
        score = max(0.0, 0.48 * ac1 + 0.22 * ac2 + 0.25 * phase_contrast + prior)
        raw_scores.append(
            {
                "meter": label,
                "beatsPerBar": period,
                "downbeatPhaseIndex": best_phase,
                "rawScore": round(score, 4),
                "barAutocorr": round(ac1, 4),
                "phaseContrast": round(phase_contrast, 4),
            }
        )

    if not raw_scores:
        return ([{"meter": "4/4", "beatsPerBar": 4, "confidence": 0.3}], 4, 0)

    raw_scores.sort(key=lambda x: x["rawScore"], reverse=True)
    # Softmax-like normalized confidence so genuine ambiguity stays honest!
    mx = raw_scores[0]["rawScore"]
    exps = [math.exp((r["rawScore"] - mx) * 4.5) for r in raw_scores]
    tot_e = sum(exps) + 1e-9
    for r, e in zip(raw_scores, exps):
        r["confidence"] = round(min(0.96, max(0.05, e / tot_e)), 3)

    top = raw_scores[0]
    return raw_scores, int(top["beatsPerBar"]), int(top["downbeatPhaseIndex"])


def analyze_deep_rhythm(
    audio_path: Path,
    *,
    drums_stem_path: Path | None = None,
    start_sec: float | None = None,
    end_sec: float | None = None,
) -> dict[str, Any]:
    """Extract real beat grid, downbeats, dynamic tempo map, meter candidates, rubato/stability & swing (Section 6)."""
    src_path = drums_stem_path if (drums_stem_path and drums_stem_path.is_file()) else audio_path
    mono, sr, s0, s1 = _load_mono_slice(src_path, target_sr=22050, start_sec=start_sec, end_sec=end_sec)
    dur_sec = len(mono) / max(1, sr)
    hop = 512

    if dur_sec < 1.5 or float(np.max(np.abs(mono))) < 1e-4:
        return {
            "globalBpm": 120.0,
            "bpmConfidence": 0.0,
            "tempoStability": 0.0,
            "isRubatoOrVariableTempo": True,
            "tempoMap": [],
            "beatGridSec": [],
            "downbeatGridSec": [],
            "timeSignature": "uncertain",
            "timeSignatureConfidence": 0.0,
            "timeSignatureCandidates": [],
            "halfDoubleCandidates": [],
            "swingRatio": 0.5,
            "grooveFeel": "uncertain",
            "beatEnergies": [],
            "evidence": [],
        }

    # Percussive component onset envelope (improves beat accuracy on melodic/ambient mixes)
    y_harm, y_perc = librosa.effects.hpss(mono) if src_path == audio_path else (mono * 0.2, mono)
    onset_env = librosa.onset.onset_strength(y=y_perc, sr=sr, hop_length=hop)
    tempo_arr, beat_frames = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr, hop_length=hop, trim=False)
    global_bpm = float(np.atleast_1d(tempo_arr)[0])
    if not math.isfinite(global_bpm) or global_bpm < 35.0:
        global_bpm = 100.0

    # Octave-tempo (double-time) disambiguation: prevent mid-tempo 70-105 BPM rock/pop tracks from falsely doubling to 145-190 BPM!
    if global_bpm > 142.0 and len(onset_env) > 40:
        half_bpm = global_bpm * 0.5
        if 65.0 <= half_bpm <= 108.0:
            max_lag = min(len(onset_env) - 1, int(round((sr / hop) * 2.5)))
            ac = librosa.autocorrelate(onset_env, max_size=max_lag)
            lag_fast = int(round((60.0 / global_bpm) * (sr / hop)))
            lag_half = int(round((60.0 / half_bpm) * (sr / hop)))
            if 1 <= lag_fast < len(ac) and 1 <= lag_half < len(ac):
                fast_val = float(np.max(ac[max(1, lag_fast - 2) : min(len(ac), lag_fast + 3)]))
                half_val = float(np.max(ac[max(1, lag_half - 2) : min(len(ac), lag_half + 3)]))
                if half_val >= 0.85 * fast_val:
                    t2, bf2 = librosa.beat.beat_track(
                        onset_envelope=onset_env, sr=sr, hop_length=hop, start_bpm=half_bpm, tightness=120.0, trim=False
                    )
                    b2 = float(np.atleast_1d(t2)[0])
                    if 62.0 <= b2 <= 112.0:
                        global_bpm = b2
                        beat_frames = bf2
                    else:
                        global_bpm = half_bpm
                        beat_frames = beat_frames[::2]

    beat_times_local = librosa.frames_to_time(beat_frames, sr=sr, hop_length=hop)
    beat_times = beat_times_local + s0

    # Low-frequency band energy at each beat (for downbeat & meter accent detection)
    sos_low = signal.butter(3, [30.0, 180.0], btype="bandpass", fs=sr, output="sos")
    low_band = signal.sosfilt(sos_low, mono)
    beat_energies: list[float] = []
    low_beat_energies: list[float] = []
    win_half = int(0.06 * sr)
    for bt_loc in beat_times_local:
        c = int(round(bt_loc * sr))
        a, b = max(0, c - win_half), min(len(mono), c + win_half)
        seg = mono[a:b]
        lseg = low_band[a:b]
        beat_energies.append(round(float(np.sqrt(np.mean(seg * seg))) if len(seg) else 0.0, 5))
        low_beat_energies.append(round(float(np.sqrt(np.mean(lseg * lseg))) if len(lseg) else 0.0, 5))

    # Dynamic Tempo Map from inter-beat intervals (IBIs) in 4-beat windows (Section 6: never force rigid BPM!)
    tempo_map: list[dict[str, float]] = []
    ibis = np.diff(beat_times) if len(beat_times) >= 2 else np.array([])
    valid_ibis = ibis[(ibis > 0.22) & (ibis < 1.8)]
    if len(valid_ibis) >= 2:
        inst_bpms = 60.0 / valid_ibis
        median_bpm = float(np.median(inst_bpms))
        # Prefer median IBI BPM when consistent with librosa global estimate
        if abs(median_bpm - global_bpm) <= 8.0:
            global_bpm = round(0.5 * global_bpm + 0.5 * median_bpm, 2)
        else:
            global_bpm = round(global_bpm, 2)
        bpm_std = float(np.std(inst_bpms))
        tempo_stability = round(max(0.0, min(1.0, 1.0 - (bpm_std / max(12.0, global_bpm * 0.16)))), 3)
        # Aggregate into clean 4-beat tempo map segments
        step_b = 4
        for idx in range(0, len(inst_bpms), step_b):
            chunk = inst_bpms[idx : idx + step_b]
            if len(chunk) > 0:
                tempo_map.append(
                    {
                        "timeSec": round(float(beat_times[idx]), 3),
                        "bpm": round(float(np.median(chunk)), 2),
                        "localSpreadBpm": round(float(np.std(chunk)), 2),
                    }
                )
    else:
        tempo_stability = 0.25
        bpm_std = 0.0
        tempo_map.append({"timeSec": round(s0, 3), "bpm": round(global_bpm, 2), "localSpreadBpm": 0.0})

    is_rubato = bool(tempo_stability < 0.52 and bpm_std > 7.5)

    # Time signature & downbeat candidates
    ts_cands, bpb, db_phase = _score_time_signature_candidates(
        beat_times, np.array(beat_energies, dtype=np.float64), np.array(low_beat_energies, dtype=np.float64)
    )
    top_ts = ts_cands[0]
    ts_conf = float(top_ts.get("confidence", 0.35))
    # Never force ambiguous meter blindly to 4/4!
    resolved_ts = str(top_ts["meter"]) if ts_conf >= 0.42 else f"uncertain (candidate: {top_ts['meter']})"
    downbeats = [round(float(beat_times[i]), 3) for i in range(db_phase, len(beat_times), max(1, bpb))]

    # Swing ratio estimation from 8th-note sub-beat onset positions
    swing_ratios: list[float] = []
    onset_frames = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr, hop_length=hop, backtrack=False)
    onset_times = librosa.frames_to_time(onset_frames, sr=sr, hop_length=hop) + s0
    for i in range(len(beat_times) - 1):
        b0, b1 = float(beat_times[i]), float(beat_times[i + 1])
        span = b1 - b0
        if 0.25 <= span <= 1.5:
            mids = onset_times[(onset_times > b0 + 0.30 * span) & (onset_times < b0 + 0.78 * span)]
            if len(mids) > 0:
                # Pick strongest mid-beat onset closest to upbeat
                rel = float((mids[0] - b0) / span)
                swing_ratios.append(rel)
    swing_ratio = round(float(np.median(swing_ratios)), 3) if len(swing_ratios) >= 4 else 0.50
    groove_feel = (
        "rubato / free-flowing"
        if is_rubato
        else (
            "heavy_swing_shuffle"
            if swing_ratio >= 0.60
            else ("laid_back_pocket_swing" if swing_ratio >= 0.55 else "straight_driving")
        )
    )

    # Half-time / double-time candidates
    half_double = [
        {"relation": "primary", "bpm": round(global_bpm, 2)},
        {"relation": "half_time", "bpm": round(global_bpm * 0.5, 2)},
        {"relation": "double_time", "bpm": round(global_bpm * 2.0, 2)},
    ]

    bpm_conf = round(min(0.95, 0.35 + 0.60 * tempo_stability), 3)
    ev = [
        EvidenceRecord(
            feature="rhythm.tempo_and_beats",
            status="MEASURED" if bpm_conf >= 0.65 else "UNCERTAIN",
            model="librosa.beat_track + IBI tempo map",
            modelVersion=librosa.__version__,
            timeRangeSec=[round(s0, 2), round(s1, 2)],
            method="hpss_percussive_onset_strength + local_ibi_windowing",
            value={"globalBpm": round(global_bpm, 2), "tempoStability": tempo_stability, "beatCount": len(beat_times)},
            alternatives=half_double[1:],
            confidence=bpm_conf,
            limitations="Tempo map tracks local beat drift; heavily rubato or drumless ambient tracks may exhibit half/double ambiguity.",
        ),
        EvidenceRecord(
            feature="rhythm.time_signature",
            status="MODEL_ESTIMATED" if ts_conf >= 0.45 else "UNCERTAIN",
            model="beat_accent_autocorrelation_meter",
            modelVersion="0.5.5",
            timeRangeSec=[round(s0, 2), round(s1, 2)],
            method="low_band_plus_full_accent_periodic_autocorrelation",
            value=resolved_ts,
            alternatives=[{"meter": c["meter"], "confidence": c["confidence"]} for c in ts_cands[1:4]],
            confidence=ts_conf,
            limitations="Automated meter estimation compares 4/4, 3/4, 6/8, 5/4, 7/8 accent periodicity; weak downbeats remain uncertain.",
        ),
    ]

    return {
        "globalBpm": round(global_bpm, 2),
        "bpmConfidence": bpm_conf,
        "tempoStability": tempo_stability,
        "bpmStd": round(bpm_std, 2),
        "isRubatoOrVariableTempo": is_rubato,
        "tempoMap": tempo_map,
        "beatGridSec": [round(float(x), 3) for x in beat_times],
        "downbeatGridSec": downbeats,
        "firstDownbeatSec": downbeats[0] if downbeats else (round(float(beat_times[0]), 3) if len(beat_times) else s0),
        "beatsPerBar": bpb,
        "timeSignature": resolved_ts,
        "timeSignatureConfidence": ts_conf,
        "timeSignatureCandidates": ts_cands[:5],
        "halfDoubleCandidates": half_double,
        "swingRatio": swing_ratio,
        "grooveFeel": groove_feel,
        "beatEnergies": beat_energies[:256],
        "evidence": [e.model_dump() for e in ev],
    }


def analyze_drum_performance(
    audio_path: Path,
    *,
    drums_stem_path: Path | None = None,
    rhythm_profile: dict[str, Any] | None = None,
    bass_notes: list[dict[str, Any]] | None = None,
    sections: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Deep full-length Drum Performance Analysis: layback/push-pull, hi-hat dynamics, kick-bass lock, 2/4/8-bar evolution (Section 7)."""
    r = rhythm_profile or {}
    bpm = float(r.get("globalBpm") or 120.0)
    bpb = float(r.get("beatsPerBar") or 4.0)
    beat_offset = float(r.get("firstDownbeatSec") or 0.0)

    src = drums_stem_path if (drums_stem_path and drums_stem_path.is_file()) else audio_path
    src_kind = "demucs_drums_stem" if (drums_stem_path and drums_stem_path.is_file()) else "full_mix_hpss_fallback"
    base = transcribe_drum_groove(src, bpm=bpm, beat_offset_sec=beat_offset, bpb=bpb, source_kind=src_kind)

    events = list(base.get("rawMidiNotes") or [])
    if not base.get("hasDrums") or not events:
        return {
            **base,
            "snareLaybackMs": None,
            "snareFeel": "no_drums_detected",
            "hihatDynamicContour": [],
            "kickBassInteraction": {"measured": False, "note": "No active drum events detected."},
            "phraseVariationPeriodicity": {},
            "sectionGrooveEvolution": [],
            "confidence": 0.0,
        }

    # 1. Snare layback / push-pull timing relative to quantized beat grid
    snare_devs = [float(e.get("timingDeviationMs", 0.0)) for e in events if e.get("drumClass") in ("snare", "rimshot", "clap") and not e.get("isGhostNote")]
    snare_layback_ms = round(float(np.median(snare_devs)), 2) if snare_devs else 0.0
    snare_feel = (
        "laid_back_behind_beat"
        if snare_layback_ms >= 8.0
        else ("pushed_ahead_of_beat" if snare_layback_ms <= -8.0 else "in_the_pocket_centered")
    )

    # 2. Hi-hat velocity contour across 8th-note grid positions in a bar (0..7)
    hat_bins: dict[int, list[float]] = {i: [] for i in range(8)}
    for e in events:
        if e.get("drumClass") in ("closed_hat", "open_hat", "ride"):
            slot = int(round(float(e.get("beatInBar", 0.0)) * 2.0)) % 8
            hat_bins[slot].append(float(e.get("velocityEstimate", 80)))
    hat_contour = [round(float(np.mean(hat_bins[i])), 1) if hat_bins[i] else 0.0 for i in range(8)]
    hat_vel_std = round(float(np.std([v for v in hat_contour if v > 0])), 1) if any(v > 0 for v in hat_contour) else 0.0

    # 3. Kick ↔ Bass lock analysis (how tightly bass note onsets lock to kick hits within ±65 ms!)
    kick_times = sorted(float(e.get("timeSeconds", 0.0)) for e in events if e.get("drumClass") == "kick")
    kb_interaction: dict[str, Any] = {"measured": False}
    if kick_times and bass_notes:
        b_times = sorted(float(n.get("startSec", n.get("timeSeconds", 0.0))) for n in bass_notes)
        if b_times:
            offsets_ms: list[float] = []
            locked_hits = 0
            b_arr = np.array(b_times, dtype=np.float64)
            for kt in kick_times:
                diffs = b_arr - kt
                idx = int(np.argmin(np.abs(diffs)))
                d_ms = float(diffs[idx] * 1000.0)
                if abs(d_ms) <= 65.0:
                    locked_hits += 1
                    offsets_ms.append(d_ms)
            lock_ratio = round(locked_hits / max(1, len(kick_times)), 3)
            kb_interaction = {
                "measured": True,
                "kickCount": len(kick_times),
                "bassNoteCount": len(b_times),
                "kickBassLockRatio": lock_ratio,
                "meanBassOffsetFromKickMs": round(float(np.mean(offsets_ms)), 2) if offsets_ms else None,
                "relationshipCharacter": (
                    "tight_kick_bass_lock"
                    if lock_ratio >= 0.55
                    else ("interlocking_syncopated_counterplay" if lock_ratio >= 0.25 else "independent_bass_and_kick")
                ),
            }

    # 4. 2-bar / 4-bar / 8-bar variation periodicity
    bars_list = list((base.get("variationMap") or {}).get("bars") or [])
    hashes = [str(b.get("patternHash") or "") for b in bars_list]
    periodicity: dict[str, float] = {}
    for p in (2, 4, 8):
        if len(hashes) > p:
            matches = sum(1 for i in range(len(hashes) - p) if hashes[i] == hashes[i + p])
            periodicity[f"repeat_{p}bar_ratio"] = round(matches / max(1, len(hashes) - p), 3)

    # 5. Groove evolution across sections
    sec_evo: list[dict[str, Any]] = []
    for sec in sections or []:
        t0, t1 = float(sec.get("startSec", 0.0)), float(sec.get("endSec", 0.0))
        sec_evs = [e for e in events if t0 <= float(e.get("timeSeconds", 0.0)) < t1]
        dur = max(0.5, t1 - t0)
        sec_evo.append(
            {
                "section": sec.get("label"),
                "startSec": round(t0, 2),
                "endSec": round(t1, 2),
                "hitsPerSec": round(len(sec_evs) / dur, 2),
                "kickCount": sum(1 for e in sec_evs if e.get("drumClass") == "kick"),
                "snareCount": sum(1 for e in sec_evs if e.get("drumClass") in ("snare", "rimshot")),
                "ghostCount": sum(1 for e in sec_evs if e.get("isGhostNote")),
            }
        )

    conf = 0.82 if src_kind == "demucs_drums_stem" else 0.52
    return {
        **base,
        "snareLaybackMs": snare_layback_ms,
        "snareFeel": snare_feel,
        "hihatDynamicContour8th": hat_contour,
        "hihatVelocityVariation": hat_vel_std,
        "kickBassInteraction": kb_interaction,
        "phraseVariationPeriodicity": periodicity,
        "sectionGrooveEvolution": sec_evo,
        "classificationConfidence": conf,
        "honestyNote": (
            "Demucs 드럼 스템 기반 전체 타임라인 분석입니다(자동 타격음 분류 신뢰도 기록)."
            if src_kind == "demucs_drums_stem"
            else "전체 믹스 HPSS 기반 추정치로 스템 분리 대비 분류 정확도가 낮을 수 있습니다."
        ),
    }


def analyze_deep_harmony(
    audio_path: Path,
    *,
    bass_stem_path: Path | None = None,
    other_stem_path: Path | None = None,
    rhythm_profile: dict[str, Any] | None = None,
    reference_id: str | None = None,
    start_sec: float | None = None,
    end_sec: float | None = None,
) -> dict[str, Any]:
    """Extract 19-quality sub-bar Chord Timeline + Deep Harmonic Character (functional/modal/chromatic/tension/modulation) (Sections 8 & 9)."""
    r = rhythm_profile or {}
    bpm = float(r.get("globalBpm") or 120.0)
    beat_offset = float(r.get("firstDownbeatSec") or 0.0)
    bpb = float(r.get("beatsPerBar") or 4.0)

    # Compute global chroma for multi-key + modal candidates
    harm_src = other_stem_path if (other_stem_path and other_stem_path.is_file()) else audio_path
    mono, sr, s0, s1 = _load_mono_slice(harm_src, target_sr=16000, start_sec=start_sec, end_sec=end_sec)
    if len(mono) < 2048:
        return {
            "key": "Uncertain",
            "keyConfidence": 0.0,
            "keyCandidates": [],
            "chordTimeline": [],
            "harmonicCharacter": {"status": "UNCERTAIN"},
            "evidence": [],
        }

    chroma_cqt = librosa.feature.chroma_cqt(y=mono, sr=sr, hop_length=1024)
    chroma_mean = np.mean(chroma_cqt, axis=1)
    chroma_mean = chroma_mean / (np.linalg.norm(chroma_mean) + 1e-9)

    key_cands: list[dict[str, Any]] = []
    for root_pc in range(12):
        for mode_name, prof in _MODE_PROFILES.items():
            rot = np.roll(prof, root_pc)
            rot = rot / (np.linalg.norm(rot) + 1e-9)
            corr = float(np.dot(chroma_mean, rot))
            # Slight prior for major/minor over modal unless modal profile clearly wins
            adj = corr + (0.015 if mode_name in ("major", "minor") else 0.0)
            use_flat = root_pc in (1, 3, 5, 8, 10) or (root_pc in (0, 2, 7) and mode_name in ("minor", "dorian"))
            r_name = (NOTE_NAMES_FLAT if use_flat else NOTE_NAMES_SHARP)[root_pc]
            key_cands.append(
                {
                    "key": f"{r_name} {mode_name}",
                    "root": r_name,
                    "rootPc": root_pc,
                    "mode": mode_name,
                    "score": round(adj, 4),
                    "rawCorrelation": round(corr, 4),
                }
            )
    key_cands.sort(key=lambda x: x["score"], reverse=True)
    top_k = key_cands[0]
    second_k = key_cands[1] if len(key_cands) > 1 else top_k
    margin = max(0.0, top_k["score"] - second_k["score"])
    key_conf = round(min(0.95, max(0.25, 0.45 + margin * 5.0)), 3)

    # Full 19-quality sub-bar chord timeline via upgraded Viterbi tracker
    raw_chords = extract_chord_timeline(
        audio_path,
        bpm=bpm,
        beat_offset_sec=beat_offset,
        key_hint=top_k["key"],
        source_reference_id=reference_id,
        bass_stem_path=bass_stem_path,
        other_stem_path=other_stem_path,
        slice_beats=1.0,
    )

    sec_per_beat = 60.0 / max(30.0, bpm)
    chord_timeline: list[dict[str, Any]] = []
    for c in raw_chords:
        sb = float(c.get("startBeat", 0.0))
        eb = float(c.get("endBeat", sb + 1.0))
        t0 = round(beat_offset + sb * sec_per_beat, 3)
        t1 = round(beat_offset + eb * sec_per_beat, 3)
        if start_sec is not None and t1 <= start_sec:
            continue
        if end_sec is not None and t0 >= end_sec:
            continue
        bass_n = c.get("bassNote")
        root_n = str(c.get("root") or "C")
        inv_cand = f"slash_inversion ({bass_n} in bass)" if (bass_n and bass_n != root_n) else "root_position"
        chord_timeline.append(
            {
                **c,
                "startSec": t0,
                "endSec": t1,
                "durationBeats": round(eb - sb, 3),
                "inversionCandidate": inv_cand,
                "alternatives": list(c.get("candidates") or [])[1:3],
            }
        )

    # --- Deep Harmonic Character Analysis (Section 9) ---
    root_pc = int(top_k["rootPc"])
    is_minor = top_k["mode"] in ("minor", "dorian")
    diatonic_pcs = {(root_pc + iv) % 12 for iv in ([0, 2, 3, 5, 7, 8, 10] if is_minor else [0, 2, 4, 5, 7, 9, 11])}

    valid_chords = [c for c in chord_timeline if c.get("symbol") not in ("N/C", "uncertain", "")]
    n_valid = len(valid_chords)
    borrowed_chords: list[str] = []
    secondary_dominants: list[str] = []
    chromatic_moves = 0
    extended_count = 0
    tension_qualities = 0
    slash_count = 0
    multi_chord_bars = 0

    bar_chord_counts: dict[int, int] = {}
    for idx, c in enumerate(valid_chords):
        b_idx = int(float(c.get("startBeat", 0.0)) // max(1.0, bpb))
        bar_chord_counts[b_idx] = bar_chord_counts.get(b_idx, 0) + 1
        c_pc = NOTE_TO_PC.get(str(c.get("root", "C")), 0)
        rel_iv = (c_pc - root_pc) % 12
        qual = str(c.get("quality", "major"))
        sym = str(c.get("symbol", ""))
        if c.get("bassNote"):
            slash_count += 1
        if qual in ("dom7", "maj7", "min7", "dom9", "maj9", "min9", "dom11", "min11", "dom13", "add9", "sixth"):
            extended_count += 1
        if qual in ("aug", "dim", "dim7", "half_dim", "sus2", "sus4", "dom11", "dom13"):
            tension_qualities += 1

        # Detect modal interchange / borrowed chords & chromaticism
        if c_pc not in diatonic_pcs:
            if sym not in borrowed_chords:
                borrowed_chords.append(sym)
        elif (not is_minor and rel_iv == 5 and qual in ("minor", "min7")) or (
            is_minor and rel_iv == 5 and qual in ("major", "dom7")
        ):
            # iv in major or IV (Dorian) in minor!
            if sym not in borrowed_chords:
                borrowed_chords.append(sym)
        if qual == "aug":
            if sym not in borrowed_chords:
                borrowed_chords.append(sym)

        # Secondary dominant detection (dominant/major chord resolving down a 5th to next chord!)
        if idx + 1 < n_valid:
            next_pc = NOTE_TO_PC.get(str(valid_chords[idx + 1].get("root", "C")), 0)
            step_iv = (next_pc - c_pc) % 12
            if step_iv in (1, 11):
                chromatic_moves += 1
            if qual in ("dom7", "dom9", "dom13", "major") and (c_pc - next_pc) % 12 == 7 and rel_iv != 7:
                sec_dom = f"{sym} -> {valid_chords[idx + 1].get('symbol')}"
                if sec_dom not in secondary_dominants:
                    secondary_dominants.append(sec_dom)

    multi_chord_bars = sum(1 for cnt in bar_chord_counts.values() if cnt >= 2)

    # Pedal tone / bass-led harmony detection
    bass_notes_seq = [c.get("bassNote") or c.get("root") for c in valid_chords]
    pedal_tone = None
    if len(bass_notes_seq) >= 4:
        most_common_bass = max(set(bass_notes_seq), key=bass_notes_seq.count)
        if bass_notes_seq.count(most_common_bass) / len(bass_notes_seq) >= 0.45 and len({c.get("symbol") for c in valid_chords}) >= 3:
            pedal_tone = most_common_bass

    # Key modulation check (compare first half vs second half chroma key)
    modulation_detected = False
    modulation_note = None
    if chroma_cqt.shape[1] >= 24:
        mid_f = chroma_cqt.shape[1] // 2
        c1 = np.mean(chroma_cqt[:, :mid_f], axis=1)
        c2 = np.mean(chroma_cqt[:, mid_f:], axis=1)
        c1 /= np.linalg.norm(c1) + 1e-9
        c2 /= np.linalg.norm(c2) + 1e-9
        half_sim = float(np.dot(c1, c2))
        if half_sim < 0.78:
            modulation_detected = True
            modulation_note = f"Harmonic center shifts between halves (chroma similarity {half_sim:.2f})."

    chromatic_ratio = round((len(borrowed_chords) + chromatic_moves) / max(1, n_valid), 3)
    extended_ratio = round(extended_count / max(1, n_valid), 3)
    tension_score = round(min(1.0, (tension_qualities * 1.4 + len(borrowed_chords) * 0.9 + chromatic_moves * 0.6) / max(2, n_valid)), 3)

    harmony_style = (
        "chromatic_experimental_tension"
        if (tension_score >= 0.35 or any(c.get("quality") in ("aug", "dim", "half_dim") for c in valid_chords))
        else (
            "extended_jazz_neosoul_harmony"
            if extended_ratio >= 0.45
            else (
                "modal_interchange_harmony"
                if (top_k["mode"] in ("dorian", "mixolydian") or len(borrowed_chords) >= 2)
                else "diatonic_functional_harmony"
            )
        )
    )

    unique_prog: list[str] = []
    for c in valid_chords:
        s = str(c["symbol"])
        if not unique_prog or unique_prog[-1] != s:
            unique_prog.append(s)

    harmonic_char = {
        "harmonyStyle": harmony_style,
        "functionalVsModal": "modal_or_interchange" if (top_k["mode"] in ("dorian", "mixolydian") or len(borrowed_chords) >= 2) else "functional",
        "borrowedAndModalChords": borrowed_chords[:8],
        "secondaryDominants": secondary_dominants[:6],
        "chromaticMovementCount": chromatic_moves,
        "chromaticRatio": chromatic_ratio,
        "extendedChordRatio": extended_ratio,
        "slashInversionCount": slash_count,
        "multiChordBarsCount": multi_chord_bars,
        "pedalToneCandidate": pedal_tone,
        "bassLedHarmony": bool(slash_count >= 2 or pedal_tone is not None),
        "tonalAmbiguity": round(max(0.0, 1.0 - key_conf), 3),
        "harmonicTensionScore": tension_score,
        "intentionalTensionNote": (
            "의도적인 증화음/감화음/반음계적 차용화음으로 긴장감을 형성합니다(단순 불협화음 오류가 아님)."
            if tension_score >= 0.30
            else "비교적 안정적인 화성 중심을 유지합니다."
        ),
        "modulationDetected": modulation_detected,
        "modulationNote": modulation_note,
        "representativeProgression": unique_prog[:12],
    }

    mean_chord_conf = (
        round(float(np.mean([float(c.get("confidence", 0.5)) for c in valid_chords])), 3) if valid_chords else 0.0
    )
    ev = [
        EvidenceRecord(
            feature="harmony.key",
            status="MODEL_ESTIMATED" if key_conf >= 0.55 else "UNCERTAIN",
            model="krumhansl_plus_modal_cqt",
            modelVersion="0.5.5",
            timeRangeSec=[round(s0, 2), round(s1, 2)],
            method="cqt_chroma_profile_correlation",
            value=top_k["key"],
            alternatives=[{"key": c["key"], "score": c["score"]} for c in key_cands[1:4]],
            confidence=key_conf,
        ),
        EvidenceRecord(
            feature="harmony.chord_timeline",
            status="MODEL_ESTIMATED" if mean_chord_conf >= 0.45 else "UNCERTAIN",
            model="viterbi_19quality_chord_tracker",
            modelVersion="0.5.5",
            timeRangeSec=[round(s0, 2), round(s1, 2)],
            method="stem_weighted_chroma_viterbi_1beat",
            value=unique_prog[:8],
            confidence=mean_chord_conf,
            limitations="Template-based 19-quality Viterbi decoder; complex jazz upper extensions (11th/13th) carry higher ambiguity than triads/7ths.",
        ),
    ]

    return {
        "key": top_k["key"],
        "keyConfidence": key_conf,
        "keyCandidates": key_cands[:5],
        "chordTimeline": chord_timeline,
        "harmonicCharacter": harmonic_char,
        "meanChordConfidence": mean_chord_conf,
        "evidence": [e.model_dump() for e in ev],
    }
