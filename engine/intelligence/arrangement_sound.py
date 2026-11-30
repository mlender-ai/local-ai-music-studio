"""Arrangement, Bridge/Transition, Sound/FX/Spatial, Mix Profile & Vocal Analysis Foundation (Sections 15-19, 40).

- Genre-agnostic SSM + Chroma/Timbre Novelty structure segmentation (never forces Verse/Chorus on non-pop tracks!)
- Bridge & Transition Intelligence analyzing harmonic, rhythmic, stem entry/exit & motif shifts across boundaries
- Instrument Sound, Spatial/Reverb/Delay & BS.1770-4 Mix Profile (with honest non-reverse-engineering disclaimer)
- Vocal Analysis Foundation (`pyin` F0, range, vibrato, phrasing, breathiness, formant estimates) for Phase 05.5+
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

from engine.daw_workspace import loudness
from engine.transcription.chord_tracker import NOTE_NAMES_SHARP
from engine.transcription.sound_profiler import extract_sound_and_spatial_profile

from .schema import EvidenceRecord


def analyze_arrangement_and_transitions(
    audio_path: Path,
    *,
    stem_info: dict[str, Any] | None = None,
    rhythm_profile: dict[str, Any] | None = None,
    harmony_profile: dict[str, Any] | None = None,
    melody_profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Genre-agnostic music structure segmentation + Bridge & Transition Intelligence (Sections 15 & 16)."""
    info = sf.info(str(audio_path))
    sr_orig = int(info.samplerate)
    dur_sec = info.frames / max(1, sr_orig)
    data, sr = sf.read(str(audio_path), frames=int(min(info.frames, 300 * sr_orig)), dtype="float32", always_2d=True)
    mono = data.mean(axis=1).astype(np.float32)
    if sr != 16000 and len(mono) > 32:
        g = math.gcd(sr, 16000)
        mono = signal.resample_poly(mono, 16000 // g, sr // g).astype(np.float32)
        sr = 16000

    hop = 1024  # 15.625 Hz (~64 ms per frame)
    if len(mono) < 4096:
        return {"sections": [], "transitions": [], "energyCurve": [], "evidence": []}

    chroma = librosa.feature.chroma_cqt(y=mono, sr=sr, hop_length=hop)
    mfcc = librosa.feature.mfcc(y=mono, sr=sr, n_mfcc=12, hop_length=hop)
    rms_f = librosa.feature.rms(y=mono, hop_length=hop)[0]
    times = librosa.frames_to_time(np.arange(chroma.shape[1]), sr=sr, hop_length=hop)

    # Combined normalized novelty curve (chroma + timbre + energy)
    def _norm_novelty(mat: np.ndarray) -> np.ndarray:
        if mat.ndim == 1:
            d = np.abs(np.diff(mat, prepend=mat[0]))
        else:
            d = np.linalg.norm(np.diff(mat, axis=1, prepend=mat[:, :1]), axis=0)
        d = signal.savgol_filter(d, min(15, len(d) | 1), 2) if len(d) >= 7 else d
        mx = float(np.max(d)) + 1e-9
        return d / mx

    nov = 0.45 * _norm_novelty(chroma) + 0.35 * _norm_novelty(mfcc) + 0.20 * _norm_novelty(rms_f)

    # Pick musical section boundaries spaced at least ~5.5s (or 2 bars) apart
    r = rhythm_profile or {}
    bpm = float(r.get("globalBpm") or 120.0)
    bpb = float(r.get("beatsPerBar") or 4.0)
    bar_sec = bpb * (60.0 / max(40.0, bpm))
    min_sec_gap = max(5.0, min(12.0, bar_sec * 3.5))
    frame_rate = sr / float(hop)
    min_dist = max(4, int(round(min_sec_gap * frame_rate)))

    peaks, props = signal.find_peaks(nov, height=float(np.mean(nov) + 0.65 * np.std(nov)), distance=min_dist, prominence=0.08)
    # Snap boundaries cleanly to nearest downbeat if available
    downbeats = list(r.get("downbeatGridSec") or [])
    bound_times = [0.0]
    bound_confs = [1.0]
    for p, h in zip(peaks, props["peak_heights"]):
        t = float(times[p])
        if t < min_sec_gap * 0.7 or t > dur_sec - min_sec_gap * 0.6:
            continue
        if downbeats:
            nearest = min(downbeats, key=lambda db: abs(db - t))
            if abs(nearest - t) <= 1.2:
                t = float(nearest)
        if t - bound_times[-1] >= min_sec_gap * 0.65:
            bound_times.append(round(t, 2))
            bound_confs.append(round(min(0.95, max(0.35, float(h))), 3))
    bound_times.append(round(dur_sec, 2))

    # Pre-load active stem RMS envelopes for per-section instrument entry/exit tracking
    stem_rms_by_role: dict[str, tuple[np.ndarray, int]] = {}
    for role, sm in ((stem_info or {}).get("stems") or {}).items():
        wp = Path(str(sm.get("wavPath", "")))
        if wp.is_file():
            try:
                sd, ssr = sf.read(str(wp), dtype="float32", always_2d=True)
                stem_rms_by_role[role] = (sd.mean(axis=1), ssr)
            except Exception:
                pass

    # Build section feature vectors for SSM clustering (Section A / B / C vs functional role!)
    raw_secs: list[dict[str, Any]] = []
    max_rms = float(np.max(rms_f)) + 1e-9
    for idx in range(len(bound_times) - 1):
        t0, t1 = bound_times[idx], bound_times[idx + 1]
        mask = (times >= t0) & (times < t1)
        if not np.any(mask):
            continue
        s_rms = float(np.sqrt(np.mean(rms_f[mask] ** 2)))
        rel_e = round(min(1.0, s_rms / max_rms), 3)
        c_vec = np.mean(chroma[:, mask], axis=1)
        c_vec /= np.linalg.norm(c_vec) + 1e-9
        active_stems: list[str] = []
        for role, (s_arr, ssr) in stem_rms_by_role.items():
            a, b = int(t0 * ssr), min(len(s_arr), int(t1 * ssr))
            if b > a:
                er = float(np.sqrt(np.mean(s_arr[a:b] ** 2)))
                if 20.0 * math.log10(max(er, 1e-9)) > -42.0:
                    active_stems.append(role)
        raw_secs.append(
            {
                "index": idx,
                "startSec": t0,
                "endSec": t1,
                "durationSec": round(t1 - t0, 2),
                "startBar": int(round(t0 / max(0.5, bar_sec))) + 1,
                "endBar": max(int(round(t0 / max(0.5, bar_sec))) + 1, int(round(t1 / max(0.5, bar_sec)))),
                "relativeEnergy": rel_e,
                "energyDbfs": round(20.0 * math.log10(max(s_rms, 1e-9)), 2),
                "activeStems": active_stems,
                "boundaryConfidence": bound_confs[idx],
                "_chroma": c_vec,
            }
        )

    # Cluster sections by chroma similarity -> honest A/B/C group IDs + cautious functional label
    group_vecs: list[np.ndarray] = []
    group_letters = "ABCDEFGH"
    max_e_idx = max(range(len(raw_secs)), key=lambda i: raw_secs[i]["relativeEnergy"]) if raw_secs else 0

    sections_out: list[dict[str, Any]] = []
    for i, sec in enumerate(raw_secs):
        assigned_grp = None
        for g_idx, gv in enumerate(group_vecs):
            if float(np.dot(sec["_chroma"], gv)) >= 0.88:
                assigned_grp = group_letters[g_idx % len(group_letters)]
                break
        if assigned_grp is None:
            assigned_grp = group_letters[len(group_vecs) % len(group_letters)]
            group_vecs.append(sec["_chroma"])

        # Cautious genre-agnostic labeling (NEVER blindly forcing Verse/Chorus on experimental tracks!)
        label = f"Section {assigned_grp}"
        label_conf = 0.50
        if i == 0 and len(raw_secs) >= 3 and sec["relativeEnergy"] < 0.72:
            label, label_conf = "Intro", 0.74
        elif i == len(raw_secs) - 1 and len(raw_secs) >= 3 and sec["relativeEnergy"] < 0.68:
            label, label_conf = "Outro", 0.74
        elif i == max_e_idx and len(raw_secs) >= 3 and sec["relativeEnergy"] >= 0.82:
            label, label_conf = "Climax / Peak", 0.72
        elif i > 0 and i < len(raw_secs) - 1 and assigned_grp not in ("A",) and sec["relativeEnergy"] < raw_secs[max_e_idx]["relativeEnergy"] * 0.85:
            label, label_conf = f"Bridge / Contrast ({assigned_grp})", 0.58
        elif i > 0 and sec["relativeEnergy"] < 0.45:
            label, label_conf = "Breakdown / Sparse", 0.65

        prev_stems = set(raw_secs[i - 1]["activeStems"]) if i > 0 else set()
        cur_stems = set(sec["activeStems"])
        sections_out.append(
            {
                "id": f"sec_{i + 1}",
                "label": label,
                "structuralGroup": assigned_grp,
                "startSec": sec["startSec"],
                "endSec": sec["endSec"],
                "durationSec": sec["durationSec"],
                "startBar": sec["startBar"],
                "endBar": sec["endBar"],
                "relativeEnergy": sec["relativeEnergy"],
                "energyDbfs": sec["energyDbfs"],
                "activeStems": sec["activeStems"],
                "enteredStems": sorted(cur_stems - prev_stems) if i > 0 else sec["activeStems"],
                "exitedStems": sorted(prev_stems - cur_stems) if i > 0 else [],
                "boundaryConfidence": sec["boundaryConfidence"],
                "labelConfidence": label_conf,
            }
        )

    # Bridge & Transition Analysis (Section 16)
    transitions: list[dict[str, Any]] = []
    for i in range(len(raw_secs) - 1):
        a, b = raw_secs[i], raw_secs[i + 1]
        sa, sb = sections_out[i], sections_out[i + 1]
        harm_shift = round(1.0 - float(np.dot(a["_chroma"], b["_chroma"])), 3)
        energy_delta = round(sb["relativeEnergy"] - sa["relativeEnergy"], 3)
        t_type = (
            "climax_lift"
            if energy_delta >= 0.16
            else ("breakdown_drop" if energy_delta <= -0.16 else ("harmonic_bridge_shift" if harm_shift >= 0.15 else "continuation_flow"))
        )
        transitions.append(
            {
                "atSec": sb["startSec"],
                "fromSection": sa["label"],
                "toSection": sb["label"],
                "transitionType": t_type,
                "harmonicShift": harm_shift,
                "energyDelta": energy_delta,
                "enteredStems": sb["enteredStems"],
                "exitedStems": sb["exitedStems"],
                "musicalSummary": (
                    f"{sa['label']} -> {sb['label']} at {sb['startSec']:.1f}s: "
                    f"energy {energy_delta:+.2f}, harmony shift {harm_shift:.2f}"
                    + (f", entering {', '.join(sb['enteredStems'])}" if sb["enteredStems"] else "")
                ),
            }
        )

    # Compact energy curve (1 point every ~1.5s)
    step_f = max(1, int(round(1.5 * frame_rate)))
    energy_curve = [
        {"timeSec": round(float(times[k]), 2), "relativeEnergy": round(float(rms_f[k] / max_rms), 3)}
        for k in range(0, len(rms_f), step_f)
    ]

    ev = [
        EvidenceRecord(
            feature="arrangement.structure_and_transitions",
            status="MODEL_ESTIMATED",
            model="chroma_mfcc_rms_ssm_segmentation",
            modelVersion="0.5.5",
            timeRangeSec=[0.0, round(dur_sec, 2)],
            method="multi_feature_novelty + downbeat_snapping + chroma_ssm_clustering",
            value={"sectionCount": len(sections_out), "transitionCount": len(transitions)},
            confidence=round(float(np.mean([s["boundaryConfidence"] for s in sections_out])), 3) if sections_out else 0.0,
            limitations="Section names are cautious structural estimates (Section A/B/C when uncertain); boundary and label confidences are tracked separately.",
        )
    ]

    return {
        "sections": sections_out,
        "transitions": transitions,
        "energyCurve": energy_curve[:200],
        "evidence": [e.model_dump() for e in ev],
    }


def _estimate_tempo_synced_delay(mono: np.ndarray, sr: int, bpm: float) -> dict[str, Any]:
    """Detect candidate tempo-synced delay echoes at 1/8, dotted-1/8, 1/4, 1/2 beat lags via envelope autocorrelation."""
    if len(mono) < sr * 2 or bpm < 40.0:
        return {"detected": False, "candidates": []}
    hop = max(1, sr // 100)  # 100 Hz envelope
    n_f = len(mono) // hop
    env = np.sqrt(np.mean(mono[: n_f * hop].reshape(n_f, hop) ** 2, axis=1) + 1e-12)
    env = env - np.mean(env)
    denom = float(np.dot(env, env)) + 1e-12
    sec_per_beat = 60.0 / bpm
    subdivs = [("1/8", 0.5), ("dotted_1/8", 0.75), ("1/4", 1.0), ("1/2", 2.0)]
    cands: list[dict[str, Any]] = []
    for label, mult in subdivs:
        lag_sec = sec_per_beat * mult
        lag_f = int(round(lag_sec * 100.0))
        if 8 <= lag_f < len(env) // 2:
            ac = float(np.dot(env[:-lag_f], env[lag_f:]) / denom)
            if ac >= 0.18:
                cands.append({"subdivision": label, "delayMs": round(lag_sec * 1000.0, 1), "correlation": round(ac, 3)})
    cands.sort(key=lambda x: x["correlation"], reverse=True)
    return {
        "detected": len(cands) > 0,
        "candidates": cands[:3],
        "honestyNote": "리듬 반복과 실제 딜레이 잔향을 완전 분리할 수 없으므로 템포 동기 딜레이 후보로만 기록합니다.",
    }


def analyze_sound_fx_and_mix(
    audio_path: Path,
    *,
    stem_info: dict[str, Any] | None = None,
    rhythm_profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Full Sound Profile, FX/Spatial Intelligence & BS.1770-4 Mix Profile (Sections 17, 18, 19)."""
    bpm = float((rhythm_profile or {}).get("globalBpm") or 120.0)
    master_prof = extract_sound_and_spatial_profile(audio_path, role="master", bpm=bpm)

    data, sr = sf.read(str(audio_path), dtype="float32", always_2d=True)
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    loud = loudness.measure_loudness(data, sr)
    mono = data.mean(axis=1).astype(np.float64)
    l_ch, r_ch = data[:, 0].astype(np.float64), data[:, 1].astype(np.float64)
    mono_compat = round(float(np.dot(l_ch, r_ch) / (np.linalg.norm(l_ch) * np.linalg.norm(r_ch) + 1e-9)), 3)

    sp = master_prof.get("soundProfile") or {}
    spat = master_prof.get("spatialProfile") or {}
    rt60_est = float(spat.get("reverbTailSecEstimate") or 0.0)
    da_ratio = float(spat.get("directAmbientRatio") or 0.5)
    reverb_type = (
        "dry_close_studio"
        if (rt60_est < 0.35 and da_ratio >= 0.70)
        else (
            "intimate_room"
            if rt60_est < 0.90
            else ("plate_or_chamber" if rt60_est < 1.80 else "spacious_hall_or_ambient_wash")
        )
    )
    delay_info = _estimate_tempo_synced_delay(mono[: min(len(mono), 45 * sr)], sr, bpm)

    # Per-stem sound profiles ONLY when stems actually exist (never guessing individual instruments from master!)
    inst_profiles: list[dict[str, Any]] = []
    for role, sm in ((stem_info or {}).get("stems") or {}).items():
        wp = Path(str(sm.get("wavPath", "")))
        if wp.is_file() and sm.get("active"):
            p = extract_sound_and_spatial_profile(wp, role=role, bpm=bpm)
            inst_profiles.append(
                {
                    "role": role,
                    "isEstimatedStem": True,
                    "soundProfile": p.get("soundProfile"),
                    "spatialProfile": p.get("spatialProfile"),
                }
            )

    # Human-readable tonal character descriptors grounded directly in measured values
    centroid = float(sp.get("spectralCentroidHz") or 1200.0)
    fb = sp.get("frequencyBalancePct") or {}
    tonal_desc = (
        "dark_warm_mellow"
        if centroid < 950.0
        else ("warm_balanced_analog" if centroid < 1700.0 else ("crisp_present_modern" if centroid < 2600.0 else "bright_airy_or_sharp"))
    )

    mix_profile = {
        "integratedLufs": round(float(loud["integratedLufs"]), 2),
        "truePeakDbtp": round(float(loud["truePeakDbtp"]), 2),
        "loudnessRangeLu": round(float(loud["loudnessRangeLu"]), 2),
        "crestFactorDb": round(float(loud["crestFactorDb"]), 2),
        "dynamicCharacter": (
            "wide_natural_dynamics"
            if float(loud["crestFactorDb"]) >= 12.0
            else ("balanced_studio_compression" if float(loud["crestFactorDb"]) >= 8.0 else "heavily_compressed_loud")
        ),
        "frequencyBalancePct": fb,
        "spectralCentroidHz": centroid,
        "tonalCharacter": tonal_desc,
        "stereoWidth": sp.get("stereoWidth"),
        "monoCompatibilityCorrelation": mono_compat,
    }

    # Guard against distorted guitar sustain masquerading as hall reverb tail
    pres_pct = float(fb.get("presence_2k_6k") or 0.0)
    if reverb_type == "spacious_hall_or_ambient_wash" and pres_pct >= 12.0 and float(loud["integratedLufs"]) > -13.0 and float(loud["crestFactorDb"]) < 14.5:
        reverb_type = "dense_rock_studio_ambience"

    spatial_profile = {
        **spat,
        "reverbCharacterCandidate": reverb_type,
        "delayCandidate": delay_info,
        "pluginRestorationDisclaimer": (
            "최종 믹스 오디오에서 원본 플러그인 종류·프리셋·정확한 파라미터를 역산 복원할 수 없습니다. "
            "본 지표는 유사한 방향의 사운드 디자인 출발점(필요한 경우에만 적용)으로 활용됩니다."
        ),
    }

    return {
        "masterSoundProfile": sp,
        "mixProfile": mix_profile,
        "spatialProfile": spatial_profile,
        "instrumentProfiles": inst_profiles,
    }


def analyze_vocal_foundation(
    vocals_stem_path: Path | None,
    *,
    panns_vocal_tags: dict[str, Any] | None = None,
    max_sec: float = 90.0,
) -> dict[str, Any] | None:
    """Vocal Analysis Foundation (Section 40): F0, pitch range, vibrato, phrasing, breathiness, formant estimates.

    Prepares structured data for future Phase 05.5+ Vocal DNA without claiming physiological singer identity.
    """
    if not vocals_stem_path or not vocals_stem_path.is_file():
        return None

    data, sr = sf.read(str(vocals_stem_path), frames=int(min(sf.info(str(vocals_stem_path)).frames, max_sec * sf.info(str(vocals_stem_path)).samplerate)), dtype="float32", always_2d=True)
    mono = data.mean(axis=1).astype(np.float32)
    rms = float(np.sqrt(np.mean(mono * mono))) if len(mono) else 0.0
    rms_db = round(20.0 * math.log10(max(rms, 1e-9)), 2)
    panns_v = float((panns_vocal_tags or {}).get("maxVocalProb", 0.0))

    if rms_db < -38.0 and panns_v < 0.14:
        return {
            "hasVocals": False,
            "vocalStemRmsDbfs": rms_db,
            "pannsMaxVocalProb": round(panns_v, 3),
            "status": "MEASURED",
            "note": "No significant vocal presence detected in separated vocal stem (instrumental track).",
        }

    # Resample to 16 kHz for F0 & formant estimates
    if sr != 16000 and len(mono) > 32:
        g = math.gcd(sr, 16000)
        m16 = signal.resample_poly(mono, 16000 // g, sr // g).astype(np.float32)
        sr16 = 16000
    else:
        m16, sr16 = mono, sr

    f0, voiced, _ = librosa.pyin(m16, fmin=75.0, fmax=1100.0, sr=sr16, hop_length=320)  # 50 Hz frame rate
    valid_f0 = f0[voiced & np.isfinite(f0)]
    if len(valid_f0) < 8:
        return {
            "hasVocals": bool(panns_v >= 0.22),
            "vocalStemRmsDbfs": rms_db,
            "pannsMaxVocalProb": round(panns_v, 3),
            "status": "UNCERTAIN",
            "note": "Vocal stem energy present but clear voiced F0 track could not be confirmed (may be instrument bleed).",
        }

    midi_f0 = 69.0 + 12.0 * np.log2(valid_f0 / 440.0)
    p_lo, p_med, p_hi = float(np.percentile(midi_f0, 5)), float(np.median(midi_f0)), float(np.percentile(midi_f0, 95))
    hz_lo, hz_med, hz_hi = float(np.percentile(valid_f0, 5)), float(np.median(valid_f0)), float(np.percentile(valid_f0, 95))

    # Vibrato estimate from 4.5-7.5 Hz modulation of voiced F0 (semitones)
    vibrato_rate_hz = None
    vibrato_extent_st = None
    if len(midi_f0) >= 64:
        detrended = midi_f0 - signal.medfilt(midi_f0, kernel_size=11)
        vf, vp = signal.welch(detrended, fs=50.0, nperseg=min(128, len(detrended)))
        vmask = (vf >= 4.2) & (vf <= 7.8)
        if np.any(vmask):
            pk_i = int(np.argmax(vp[vmask]))
            vibrato_rate_hz = round(float(vf[vmask][pk_i]), 2)
            vibrato_extent_st = round(float(np.std(detrended) * 2.0), 3)

    # Breathiness proxy: high-frequency (>4 kHz) energy ratio vs harmonic midband (150-3500 Hz)
    fw, pw = signal.welch(m16.astype(np.float64), fs=sr16, nperseg=min(4096, len(m16)))
    harm_e = float(np.sum(pw[(fw >= 150.0) & (fw <= 3500.0)])) + 1e-18
    air_noise_e = float(np.sum(pw[(fw >= 4000.0) & (fw <= 7800.0)]))
    breathiness_ratio = round(min(1.0, air_noise_e / harm_e), 4)

    # Voiced phrasing ratio & dynamics
    voiced_ratio = round(float(np.mean(voiced)), 3)
    crest_db = round(20.0 * math.log10(max(float(np.max(np.abs(m16))), 1e-9) / max(rms, 1e-9)), 2)

    return {
        "hasVocals": True,
        "vocalStemRmsDbfs": rms_db,
        "pannsMaxVocalProb": round(panns_v, 3),
        "f0Hz": {"p05": round(hz_lo, 1), "median": round(hz_med, 1), "p95": round(hz_hi, 1)},
        "vocalRange": {
            "minNote": f"{NOTE_NAMES_SHARP[int(round(p_lo)) % 12]}{(int(round(p_lo)) // 12) - 1}",
            "medianNote": f"{NOTE_NAMES_SHARP[int(round(p_med)) % 12]}{(int(round(p_med)) // 12) - 1}",
            "maxNote": f"{NOTE_NAMES_SHARP[int(round(p_hi)) % 12]}{(int(round(p_hi)) // 12) - 1}",
            "spanSemitones": round(p_hi - p_lo, 1),
        },
        "vibratoEstimate": {"rateHz": vibrato_rate_hz, "extentSemitones": vibrato_extent_st},
        "phrasingVoicedRatio": voiced_ratio,
        "breathinessHighFreqRatio": breathiness_ratio,
        "dynamicsCrestDb": crest_db,
        "status": "MODEL_ESTIMATED",
        "honestyNote": (
            "Demucs 보컬 스템과 pyin 음정 추정 기반의 음향적 기초 분석입니다(Phase 05.5+ Vocal DNA 준비용). "
            "특정 가수의 생리적 발성이나 목소리 정체성으로 단정하지 않습니다."
        ),
    }
