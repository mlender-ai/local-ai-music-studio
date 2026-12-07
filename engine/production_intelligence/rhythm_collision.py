"""Phase 02.3 & 09.2 — Duplicate Rhythm Blocking, Percussion Role Classification & Drum Fill Integrity.

Prevents the v9 catastrophe ("퍼커션 추가해서 비트 기존꺼를 다 잡아먹었잖아") where full
drum breaks (`10 Vintage Breaks`) were layered on top of existing F2 drums, as well as
v7's `-12 dB` muffled band-ducked drum fills and v8's timbrally mismatched external fills.

Reuses `engine.intelligence.mir_eval_validator.evaluate_beats` for beat-grid continuity.
"""

from __future__ import annotations

import dataclasses
import math
from typing import Any

import librosa
import numpy as np
from scipy import signal

from engine.intelligence.mir_eval_validator import evaluate_beats


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)) + 1e-12)


def _db(x: float) -> float:
    return round(20.0 * math.log10(max(x, 1e-12)), 2)


def _bandpass(mono: np.ndarray, sr: int, lo: float, hi: float) -> np.ndarray:
    nyq = sr * 0.5
    hi_c = min(hi, nyq * 0.92)
    if lo >= hi_c:
        return np.zeros_like(mono)
    sos = signal.butter(3, [lo, hi_c], btype="bandpass", fs=sr, output="sos")
    return signal.sosfilt(sos, mono)


@dataclasses.dataclass
class PercussionRoleReport:
    role: str  # "SINGLE_PERCUSSION" | "HYBRID_PERC_WITH_SNARE_BODY" | "FULL_DRUM_BREAK" | "SILENT"
    kick_energy_fraction: float
    snare_body_fraction: float
    high_perc_fraction: float
    kick_onset_rate_hz: float
    snare_onset_rate_hz: float
    spectral_centroid_hz: float
    safe_as_overlay_without_muting_base_drums: bool
    reasons: list[str]

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def classify_percussion_role(audio: np.ndarray, sr: int) -> PercussionRoleReport:
    """Distinguish a clean single percussion layer (shaker/tambourine/conga/chimes)
    from a full drum break containing competing kick and/or snare hits.
    """
    arr = np.asarray(audio, dtype=np.float64)
    mono = arr.mean(axis=1) if arr.ndim == 2 else arr
    dur_sec = max(len(mono) / float(sr), 1e-6)
    tot_rms = _rms(mono)
    if tot_rms < 1e-4:
        return PercussionRoleReport(
            role="SILENT",
            kick_energy_fraction=0.0,
            snare_body_fraction=0.0,
            high_perc_fraction=0.0,
            kick_onset_rate_hz=0.0,
            snare_onset_rate_hz=0.0,
            spectral_centroid_hz=0.0,
            safe_as_overlay_without_muting_base_drums=True,
            reasons=["Audio is effectively silent."],
        )

    kick_sig = _bandpass(mono, sr, 40.0, 130.0)
    snare_sig = _bandpass(mono, sr, 160.0, 420.0)
    hi_sig = _bandpass(mono, sr, 2500.0, 14000.0)

    tot_e = tot_rms ** 2
    kick_frac = (_rms(kick_sig) ** 2) / tot_e
    snare_frac = (_rms(snare_sig) ** 2) / tot_e
    hi_frac = (_rms(hi_sig) ** 2) / tot_e

    # Detect distinct rhythmic kick/snare hits only when band has meaningful energy
    kick_onsets = (
        librosa.onset.onset_detect(y=kick_sig.astype(np.float32), sr=sr, units="time", delta=0.08)
        if kick_frac > 0.04
        else np.array([])
    )
    snare_onsets = (
        librosa.onset.onset_detect(y=snare_sig.astype(np.float32), sr=sr, units="time", delta=0.08)
        if snare_frac > 0.08
        else np.array([])
    )
    k_rate = len(kick_onsets) / dur_sec
    s_rate = len(snare_onsets) / dur_sec

    f, p = signal.welch(mono, fs=sr, nperseg=min(4096, max(256, len(mono))))
    cent = float((f * p).sum() / (p.sum() + 1e-18))

    reasons: list[str] = []
    if kick_frac >= 0.14 and k_rate >= 0.6:
        role = "FULL_DRUM_BREAK"
        safe = False
        reasons.append(
            f"Strong sub-kick content ({kick_frac*100:.1f}% energy in 40-130 Hz, {k_rate:.2f} hits/s) "
            "indicates a full drum break rather than single percussion."
        )
    elif snare_frac >= 0.24 and s_rate >= 0.6 and cent < 2400.0:
        role = "HYBRID_PERC_WITH_SNARE_BODY"
        safe = False
        reasons.append(
            f"Heavy snare-body band energy ({snare_frac*100:.1f}% in 160-420 Hz, {s_rate:.2f} hits/s, "
            f"centroid {cent:.0f} Hz) risks masking base snare."
        )
    else:
        role = "SINGLE_PERCUSSION"
        safe = True
        reasons.append(
            f"Clean percussion profile (kick={kick_frac*100:.1f}%, snareBody={snare_frac*100:.1f}%, "
            f"highs={hi_frac*100:.1f}%, centroid={cent:.0f} Hz)."
        )

    return PercussionRoleReport(
        role=role,
        kick_energy_fraction=round(kick_frac, 4),
        snare_body_fraction=round(snare_frac, 4),
        high_perc_fraction=round(hi_frac, 4),
        kick_onset_rate_hz=round(k_rate, 3),
        snare_onset_rate_hz=round(s_rate, 3),
        spectral_centroid_hz=round(cent, 1),
        safe_as_overlay_without_muting_base_drums=safe,
        reasons=reasons,
    )


def audit_rhythm_layer_compatibility(
    base_drums: np.ndarray,
    added_layer: np.ndarray,
    sr: int,
    *,
    bpm: float | None = None,
    max_perc_rel_drums_db: float = -7.5,
    max_kick_band_rel_db: float = -12.0,
    max_snare_band_rel_db: float = -4.0,
) -> dict[str, Any]:
    """Audit whether `added_layer` enhances `base_drums` or collides/masks the beat.

    Analyzes all Phase 02.3 items:
    - Percussion vs Full Drum Break classification
    - Kick onset collision & low-end energy conflict (40-130 Hz)
    - Snare onset collision & snare-body masking (160-420 Hz)
    - Hi-hat/percussion level balance vs base drums
    - Groove phase correlation (envelope correlation & lag)
    - Cumulative beat drift (via mir_eval beat F1 / CMLt when `bpm` provided)
    """
    b = np.asarray(base_drums, dtype=np.float64)
    a = np.asarray(added_layer, dtype=np.float64)
    bm = b.mean(axis=1) if b.ndim == 2 else b
    am = a.mean(axis=1) if a.ndim == 2 else a
    n = min(len(bm), len(am))
    bm, am = bm[:n], am[:n]

    role = classify_percussion_role(am, sr)

    b_rms, a_rms = _rms(bm), _rms(am)
    full_rel_db = round(20.0 * math.log10(a_rms / max(b_rms, 1e-12)), 2)

    bk, ak = _bandpass(bm, sr, 40.0, 130.0), _bandpass(am, sr, 40.0, 130.0)
    bs, as_ = _bandpass(bm, sr, 160.0, 420.0), _bandpass(am, sr, 160.0, 420.0)
    kick_rel_db = round(20.0 * math.log10(_rms(ak) / max(_rms(bk), 1e-12)), 2)
    snare_rel_db = round(20.0 * math.log10(_rms(as_) / max(_rms(bs), 1e-12)), 2)

    # Onset counts & flam/collision analysis
    bk_t = librosa.onset.onset_detect(y=bk.astype(np.float32), sr=sr, units="time")
    ak_t = librosa.onset.onset_detect(y=ak.astype(np.float32), sr=sr, units="time") if kick_rel_db > -24.0 else np.array([])
    bs_t = librosa.onset.onset_detect(y=bs.astype(np.float32), sr=sr, units="time")
    as_t = librosa.onset.onset_detect(y=as_.astype(np.float32), sr=sr, units="time") if snare_rel_db > -18.0 else np.array([])

    # Flam collisions: added hit landing 12-75 ms away from a base hit (creates sloppy double hit!)
    def _flam_count(base_t: np.ndarray, add_t: np.ndarray) -> int:
        if len(base_t) == 0 or len(add_t) == 0:
            return 0
        cnt = 0
        for t in add_t:
            d = float(np.min(np.abs(base_t - t)))
            if 0.012 <= d <= 0.075:
                cnt += 1
        return cnt

    kick_flams = _flam_count(bk_t, ak_t)
    snare_flams = _flam_count(bs_t, as_t)

    # Groove phase correlation using 10ms onset envelopes
    b_env = librosa.onset.onset_strength(y=bm.astype(np.float32), sr=sr, hop_length=512)
    a_env = librosa.onset.onset_strength(y=am.astype(np.float32), sr=sr, hop_length=512)
    m = min(len(b_env), len(a_env))
    b_e, a_e = b_env[:m] - np.mean(b_env[:m]), a_env[:m] - np.mean(a_env[:m])
    groove_corr = float(np.dot(b_e, a_e) / (np.linalg.norm(b_e) * np.linalg.norm(a_e) + 1e-12)) if m > 8 else 0.0

    # Cumulative beat drift check against regular BPM grid (or base beat grid)
    beat_eval = None
    if bpm and bpm > 40.0 and n >= sr * 4:
        _, b_beats = librosa.beat.beat_track(y=bm.astype(np.float32), sr=sr, bpm=bpm, units="time")
        _, a_beats = librosa.beat.beat_track(y=am.astype(np.float32), sr=sr, bpm=bpm, units="time")
        if len(b_beats) >= 4 and len(a_beats) >= 4:
            beat_eval = evaluate_beats(b_beats, a_beats)

    # Masking score: does adding `am` reduce base drum transient clarity?
    mix_env = librosa.onset.onset_strength(y=(bm + am).astype(np.float32), sr=sr, hop_length=512)[:m]
    mix_vs_base_corr = float(
        np.dot(b_e, mix_env - np.mean(mix_env))
        / (np.linalg.norm(b_e) * np.linalg.norm(mix_env - np.mean(mix_env)) + 1e-12)
    ) if m > 8 else 1.0

    issues: list[str] = []
    if role.role == "FULL_DRUM_BREAK":
        issues.append("DUPLICATE_DRUM_BREAK_BLOCKED: Added layer is a full drum break, not single percussion.")
    if kick_rel_db > max_kick_band_rel_db:
        issues.append(f"KICK_LOWEND_COLLISION: Added kick band is {kick_rel_db:+.2f} dB vs base drums (limit {max_kick_band_rel_db:+.1f} dB).")
    if snare_rel_db > max_snare_band_rel_db:
        issues.append(f"SNARE_BAND_MASKING: Added snare band is {snare_rel_db:+.2f} dB vs base drums (limit {max_snare_band_rel_db:+.1f} dB).")
    if full_rel_db > max_perc_rel_drums_db:
        issues.append(f"BEAT_MASKING_OVERLOUD: Added percussion is {full_rel_db:+.2f} dB vs base drums (limit {max_perc_rel_drums_db:+.1f} dB).")
    if mix_vs_base_corr < 0.72:
        issues.append(f"GROOVE_IDENTITY_DEGRADED: Base drum onset envelope correlation dropped to {mix_vs_base_corr:.3f} after overlay (< 0.72).")
    if snare_flams >= max(6, int(len(bs_t) * 0.25)) and snare_rel_db > -8.0:
        issues.append(f"SNARE_FLAM_COLLISION: {snare_flams} competing snare-band hits landing 12-75 ms off base snare.")

    return {
        "verdict": "PASS" if len(issues) == 0 else "FAIL",
        "autoApplyAllowed": len(issues) == 0,
        "percussionRole": role.to_dict(),
        "fullLevelRelBaseDb": full_rel_db,
        "kickBandRelBaseDb": kick_rel_db,
        "snareBandRelBaseDb": snare_rel_db,
        "baseKickOnsets": int(len(bk_t)),
        "addedKickOnsets": int(len(ak_t)),
        "baseSnareOnsets": int(len(bs_t)),
        "addedSnareOnsets": int(len(as_t)),
        "kickFlamCount": int(kick_flams),
        "snareFlamCount": int(snare_flams),
        "grooveEnvelopeCorrelation": round(groove_corr, 4),
        "baseDrumRetentionCorrelation": round(mix_vs_base_corr, 4),
        "mirEvalBeatCompatibility": beat_eval,
        "issues": issues,
    }


def audit_drum_fill_transition(
    mix_audio: np.ndarray,
    sr: int,
    fill_start_sample: int,
    fill_end_sample: int,
    *,
    max_energy_drop_db: float = -3.0,
    max_hf_muffle_drop_db: float = -3.5,
    max_hf_timbre_jump_db: float = 3.5,
) -> dict[str, Any]:
    """Audit a drum fill window for BOTH v7 muffling/band-ducking AND v8 external-sample timbre jump."""
    arr = np.asarray(mix_audio, dtype=np.float64)
    mono = arr.mean(axis=1) if arr.ndim == 2 else arr
    dur = fill_end_sample - fill_start_sample
    if dur <= 0 or fill_start_sample < dur or fill_end_sample + dur > len(mono):
        raise ValueError("Invalid fill sample range for transition audit.")

    pre = mono[fill_start_sample - dur : fill_start_sample]
    fill = mono[fill_start_sample:fill_end_sample]
    post = mono[fill_end_sample : fill_end_sample + dur]

    pre_db, fill_db, post_db = _db(_rms(pre)), _db(_rms(fill)), _db(_rms(post))
    delta_db = round(fill_db - pre_db, 2)

    pre_hi = _db(_rms(_bandpass(pre, sr, 2500.0, 10000.0)))
    fill_hi = _db(_rms(_bandpass(fill, sr, 2500.0, 10000.0)))
    hi_delta_db = round(fill_hi - pre_hi, 2)

    # Low-end bass continuity check (50-220 Hz) to catch band-wide ducking (v7 `* 0.25`)
    pre_lo = _db(_rms(_bandpass(pre, sr, 50.0, 220.0)))
    fill_lo = _db(_rms(_bandpass(fill, sr, 50.0, 220.0)))
    lo_delta_db = round(fill_lo - pre_lo, 2)

    issues: list[str] = []
    if delta_db < max_energy_drop_db:
        issues.append(f"FILL_ENERGY_DROP: Overall level dropped {delta_db:+.2f} dB during fill (< {max_energy_drop_db} dB).")
    if lo_delta_db < -4.5:
        issues.append(f"BAND_DUCKING_DETECTED: Low-end/bass dropped {lo_delta_db:+.2f} dB during fill (band ducking forbidden).")
    if hi_delta_db < max_hf_muffle_drop_db:
        issues.append(f"FILL_MUFFLED: High-frequency brightness (2.5-10 kHz) dropped {hi_delta_db:+.2f} dB.")
    if hi_delta_db > max_hf_timbre_jump_db:
        issues.append(
            f"FILL_TIMBRE_MISMATCH: High-frequency brightness jumped {hi_delta_db:+.2f} dB "
            f"(> +{max_hf_timbre_jump_db} dB — likely bright external sample mismatched to band kit)."
        )

    return {
        "verdict": "PASS" if len(issues) == 0 else "FAIL",
        "preDb": pre_db,
        "fillDb": fill_db,
        "postDb": post_db,
        "deltaDb": delta_db,
        "lowBandDeltaDb": lo_delta_db,
        "hiFreqDeltaDb": hi_delta_db,
        "issues": issues,
    }
