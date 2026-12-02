"""Phase 05.9 Section 03 — High-Fidelity YuE2 Guitar & Drum Performance Extractor.

Extracts a continuous `GuitarPerformanceIR` and `DrumPerformanceIR` from isolated
YuE2 stems (`htdemucs_6s` `guitar.wav` and `drums.wav`), explicitly separating:
  - DIRECTLY_EXTRACTED parameters (onsets, offsets, polyphonic pitches, continuous F0/bend/vibrato,
    RMS dynamics, microtiming vs beat grid, rests, phrases, motifs, drum class hits, ghost notes, pocket).
  - ESTIMATED_HEURISTICALLY parameters (picking attack ms, palm-muting score, 6-string fretboard position).
  - UNEXTRACTABLE_FROM_AUDIO parameters (physical pick angle, exact left-hand fingerings, amp knob vs pickup state).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, find_peaks, hilbert, sosfiltfilt

from .schema import (
    DrumHitEvent,
    DrumPerformanceIR,
    GroovePocketProfile,
    GuitarNoteEvent,
    GuitarPerformanceIR,
    PhraseUnit,
    PitchBendPoint,
    VibratoProfile,
)

# Standard 6-string guitar open string MIDI notes (E2, A2, D3, G3, B3, E4)
GUITAR_OPEN_STRINGS = (40, 45, 50, 55, 59, 64)


def _solve_guitar_fretboard(midi_pitch: int, prev_fret: int = 5) -> Tuple[int, int]:
    """Heuristic 6-string fretboard position minimizing hand jump from `prev_fret`."""
    best = (0, max(0, min(22, midi_pitch - 40)))
    best_cost = 999.0
    for s_idx, open_midi in enumerate(GUITAR_OPEN_STRINGS):
        fret = midi_pitch - open_midi
        if 0 <= fret <= 22:
            cost = abs(fret - prev_fret) + (0.25 * fret if fret > 14 else 0.0)
            if cost < best_cost:
                best_cost = cost
                best = (s_idx, fret)
    return best


def _extract_beat_grid(wav_mono: np.ndarray, sr: int, bpm_hint: Optional[float] = None) -> Tuple[float, List[float]]:
    dur = len(wav_mono) / float(sr)
    tempo, beats = librosa.beat.beat_track(
        y=wav_mono,
        sr=sr,
        start_bpm=bpm_hint or 90.0,
        units="time",
    )
    bpm = float(np.atleast_1d(tempo)[0])
    if bpm_hint and abs(bpm / 2.0 - bpm_hint) < abs(bpm - bpm_hint):
        bpm /= 2.0
    elif bpm_hint and abs(bpm * 2.0 - bpm_hint) < abs(bpm - bpm_hint):
        bpm *= 2.0

    beat_list = [float(b) for b in beats]
    step = float(np.median(np.diff(beat_list))) if len(beat_list) >= 4 else (60.0 / max(bpm, 60.0))
    # Guard against octave-doubled beat spacing
    target_step = 60.0 / max(bpm, 60.0)
    if step < target_step * 0.65:
        beat_list = beat_list[::2]
        step = target_step
    elif step > target_step * 1.5:
        step = target_step

    if not beat_list:
        beat_list = [0.0]
    # Extrapolate cleanly backward to ~0.0s and forward across full clip duration!
    while beat_list[0] - step >= -0.02:
        beat_list.insert(0, beat_list[0] - step)
    while beat_list[-1] + step <= dur + 0.05:
        beat_list.append(beat_list[-1] + step)

    return round(bpm, 2), [round(max(0.0, b), 4) for b in beat_list]


def _microtiming_vs_grid_ms(t_sec: float, beat_times: List[float], subdivisions: int = 4) -> Tuple[float, int, float]:
    """Return (signed_ms_offset_from_nearest_subdivision, bar_index, beat_in_bar)."""
    if len(beat_times) < 2:
        return 0.0, 0, 0.0
    bt = np.asarray(beat_times, dtype=np.float64)
    # Build subdivision grid between consecutive beats
    grid = []
    for i in range(len(bt) - 1):
        b0, b1 = bt[i], bt[i + 1]
        for s in range(subdivisions):
            grid.append(b0 + (b1 - b0) * (s / subdivisions))
    grid.append(bt[-1])
    grid_arr = np.asarray(grid, dtype=np.float64)
    idx = int(np.argmin(np.abs(grid_arr - t_sec)))
    signed_ms = (t_sec - float(grid_arr[idx])) * 1000.0

    # Bar & beat position relative to first beat
    beat_float = idx / float(subdivisions)
    bar_idx = int(beat_float // 4.0)
    beat_in_bar = round(beat_float % 4.0, 3)
    return round(float(signed_ms), 2), bar_idx, beat_in_bar


def _extract_pitch_bend_and_vibrato(
    seg: np.ndarray,
    sr: int,
    base_midi: int,
) -> Tuple[List[PitchBendPoint], VibratoProfile]:
    """Track continuous F0 over a note segment to extract pitch bend curve (cents) & vibrato."""
    dur = len(seg) / sr
    if dur < 0.06 or len(seg) < 1024:
        return [], VibratoProfile()

    base_hz = float(librosa.midi_to_hz(base_midi))
    fmin = max(65.0, base_hz * 0.72)
    fmax = min(2200.0, base_hz * 1.45)
    hop = 256
    try:
        f0, voiced_flag, _ = librosa.pyin(
            seg,
            fmin=fmin,
            fmax=fmax,
            sr=sr,
            frame_length=2048,
            hop_length=hop,
        )
    except Exception:
        return [], VibratoProfile()

    if f0 is None or len(f0) < 3:
        return [], VibratoProfile()

    times = librosa.frames_to_time(np.arange(len(f0)), sr=sr, hop_length=hop)
    valid = np.isfinite(f0) & (f0 > 0)
    if np.sum(valid) < 2:
        return [], VibratoProfile()

    cents = np.full(len(f0), np.nan, dtype=np.float64)
    cents[valid] = 1200.0 * np.log2(f0[valid] / base_hz)
    # Clamp obvious octave jump outliers to +/- 350 cents (3.5 semitones max realistic bend)
    cents = np.where(np.abs(cents) <= 350.0, cents, np.nan)
    valid2 = np.isfinite(cents)
    if np.sum(valid2) < 2:
        return [], VibratoProfile()

    # Subsample bend curve cleanly (max ~16 points per note)
    valid_idx = np.where(valid2)[0]
    step = max(1, len(valid_idx) // 16)
    curve = [
        PitchBendPoint(offset_sec=round(float(times[k]), 4), cents=round(float(cents[k]), 1))
        for k in valid_idx[::step]
    ]

    # Vibrato estimation on sustained notes (>= 0.28s): detrend cents & check 3.5-8.5 Hz spectral peak
    vib = VibratoProfile()
    if dur >= 0.28 and len(valid_idx) >= 12:
        # Interpolate valid cents uniformly
        t_u = times[valid_idx[0] : valid_idx[-1] + 1]
        c_u = np.interp(t_u, times[valid_idx], cents[valid_idx])
        fs_f0 = sr / float(hop)
        # Detrend linear bend slope
        x_lin = np.linspace(0.0, 1.0, len(c_u))
        poly = np.polyfit(x_lin, c_u, 1)
        resid = c_u - np.polyval(poly, x_lin)
        spec = np.abs(np.fft.rfft(resid * np.hanning(len(resid))))
        freqs = np.fft.rfftfreq(len(resid), d=1.0 / fs_f0)
        band = (freqs >= 3.5) & (freqs <= 8.5)
        if np.any(band):
            band_freqs = freqs[band]
            band_spec = spec[band]
            peak_i = int(np.argmax(band_spec))
            peak_rate = float(band_freqs[peak_i])
            # Convert residual RMS to peak-to-peak half-depth in cents
            depth_cents = float(np.sqrt(2.0) * np.std(resid))
            if depth_cents >= 12.0 and band_spec[peak_i] > 1.8 * float(np.median(spec) + 1e-6):
                vib = VibratoProfile(
                    rate_hz=round(peak_rate, 2),
                    depth_cents=round(min(depth_cents, 95.0), 1),
                    onset_delay_sec=round(min(0.12, dur * 0.25), 3),
                    detected=True,
                )
    return curve, vib


def extract_guitar_performance(
    guitar_wav: Path,
    *,
    backing_wav: Optional[Path] = None,
    bpm_hint: float = 89.3,
) -> GuitarPerformanceIR:
    """Extract high-fidelity continuous `GuitarPerformanceIR` from isolated YuE2 guitar audio."""
    guitar_wav = Path(guitar_wav)
    y, sr = sf.read(str(guitar_wav), dtype="float32", always_2d=True)
    mono = y.mean(axis=1)
    dur = len(mono) / float(sr)

    # Beat grid anchored on backing track if provided (exact bar alignment!)
    if backing_wav is not None and Path(backing_wav).exists():
        yb, srb = sf.read(str(backing_wav), dtype="float32", always_2d=True)
        bpm, beat_times = _extract_beat_grid(yb.mean(axis=1), srb, bpm_hint=bpm_hint)
    else:
        bpm, beat_times = _extract_beat_grid(mono, sr, bpm_hint=bpm_hint)

    # Estimate key from guitar chroma
    chroma = librosa.feature.chroma_cqt(y=mono, sr=sr).mean(axis=1)
    notes_names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    maj_t = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    min_t = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    key_est, best_c = "G major", -1.0
    for sh in range(12):
        for mode, tmpl in (("major", maj_t), ("minor", min_t)):
            c = float(np.corrcoef(chroma, np.roll(tmpl, sh))[0, 1])
            if c > best_c:
                best_c = c
                key_est = f"{notes_names[sh]} {mode}"

    # 1. Polyphonic note extraction via Basic Pitch ONNX (explicit nmp.onnx path -> zero TF fallback!)
    raw_notes: List[Tuple[float, float, int, float]] = []
    transcription_backend = "basic_pitch_onnx"
    try:
        from basic_pitch import ICASSP_2022_MODEL_PATH
        from basic_pitch.inference import predict

        onnx_path = Path(ICASSP_2022_MODEL_PATH).parent / "nmp.onnx"
        model_arg = str(onnx_path) if onnx_path.exists() else ICASSP_2022_MODEL_PATH
        _, _, note_events = predict(
            str(guitar_wav),
            model_or_model_path=model_arg,
            onset_threshold=0.48,
            frame_threshold=0.30,
            minimum_note_length=55.0,
            minimum_frequency=75.0,
            maximum_frequency=1400.0,
        )
        for ev in note_events:
            st, et, pitch, amp = float(ev[0]), float(ev[1]), int(ev[2]), float(ev[3])
            if 40 <= pitch <= 86 and (et - st) >= 0.045:
                raw_notes.append((st, et, pitch, amp))
    except Exception:
        transcription_backend = "librosa_onset_yin_fallback"
        onsets = librosa.onset.onset_detect(y=mono, sr=sr, units="time")
        for i, st in enumerate(onsets):
            et = float(onsets[i + 1]) if i + 1 < len(onsets) else dur
            seg = mono[int(st * sr) : int(min(dur, et) * sr)]
            f0 = librosa.yin(seg, fmin=80.0, fmax=1200.0, sr=sr)
            med_hz = float(np.median(f0[np.isfinite(f0)])) if len(f0) else 196.0
            midi = int(round(librosa.hz_to_midi(max(80.0, med_hz))))
            raw_notes.append((float(st), float(et), midi, 0.7))

    raw_notes.sort(key=lambda x: (x[0], x[2]))

    # Precompute peak RMS per note for calibrated dynamics & accent normalization
    note_peaks = []
    for st, et, pitch, amp in raw_notes:
        s0 = max(0, int(round(st * sr)))
        s1 = min(len(mono), max(s0 + 256, int(round(et * sr))))
        seg = mono[s0:s1]
        pk = float(np.max(np.abs(seg))) if seg.size else 1e-6
        rms = float(np.sqrt(np.mean(seg**2))) if seg.size else 1e-6
        note_peaks.append((pk, rms))

    ref_rms = float(np.percentile([r for _, r in note_peaks], 90)) if note_peaks else 0.1
    med_rms = float(np.median([r for _, r in note_peaks])) if note_peaks else 0.05

    # Build GuitarNoteEvent list with continuous bend, vibrato, attack, muting, microtiming
    events: List[GuitarNoteEvent] = []
    prev_fret = 5
    for idx, ((st, et, pitch, amp), (pk, rms)) in enumerate(zip(raw_notes, note_peaks)):
        s0 = max(0, int(round(st * sr)))
        s1 = min(len(mono), max(s0 + 512, int(round(et * sr))))
        seg = mono[s0:s1]
        note_dur = max(0.04, et - st)

        # Picking attack rise time (10% -> 90% of local Hilbert envelope peak within first 45ms)
        attack_win = seg[: min(len(seg), int(0.05 * sr))]
        env = np.abs(hilbert(attack_win)) if len(attack_win) >= 32 else np.abs(attack_win)
        e_max = float(np.max(env)) + 1e-9
        i10 = int(np.argmax(env >= 0.10 * e_max))
        i90 = int(np.argmax(env >= 0.90 * e_max))
        attack_ms = round(max(1.0, (max(i90, i10 + 1) - i10) * 1000.0 / sr), 2)

        # Muting / palm-mute heuristic: short decay + lower spectral centroid + rapid tail drop
        cent = float(np.mean(librosa.feature.spectral_centroid(y=seg, sr=sr))) if len(seg) >= 512 else 2000.0
        half = len(seg) // 2
        rms_first = float(np.sqrt(np.mean(seg[: max(1, half)] ** 2))) + 1e-9
        rms_second = float(np.sqrt(np.mean(seg[half:] ** 2))) + 1e-9
        decay_ratio = rms_second / rms_first
        mute_score = 0.0
        if note_dur < 0.22:
            mute_score += 0.35
        if decay_ratio < 0.55:
            mute_score += 0.35
        if cent < 1750.0:
            mute_score += 0.30
        mute_score = round(min(1.0, mute_score), 3)
        is_pm = mute_score >= 0.55
        is_chuck = is_pm and note_dur < 0.11 and rms < med_rms * 0.75

        bend_curve, vib = _extract_pitch_bend_and_vibrato(seg, sr, pitch)
        micro_ms, bar_idx, beat_pos = _microtiming_vs_grid_ms(st, beat_times, subdivisions=4)
        s_idx, fret_idx = _solve_guitar_fretboard(pitch, prev_fret=prev_fret)
        prev_fret = fret_idx

        vel = round(float(np.clip((rms / max(ref_rms, 1e-6)) * 0.75 + amp * 0.25, 0.12, 1.0)), 3)
        accent = round(float(rms / max(med_rms, 1e-6)), 3)
        pk_db = round(20.0 * math.log10(max(pk, 1e-9)), 2)

        events.append(
            GuitarNoteEvent(
                note_id=f"g_{idx:04d}",
                onset_sec=round(st, 4),
                offset_sec=round(et, 4),
                duration_sec=round(note_dur, 4),
                midi_pitch=pitch,
                pitch_hz=round(float(librosa.midi_to_hz(pitch)), 2),
                velocity=vel,
                peak_dbfs=pk_db,
                accent_score=accent,
                microtiming_ms=micro_ms,
                picking_attack_ms=attack_ms,
                muting_score=mute_score,
                is_palm_muted=is_pm,
                is_dead_chuck=is_chuck,
                pitch_bend_curve=bend_curve,
                vibrato=vib,
                bar_index=bar_idx,
                beat_position=beat_pos,
                string_index=s_idx,
                fret_index=fret_idx,
            )
        )

    # 2. Segment into Phrases & Rests (gaps > 0.18s between active note spans)
    phrases: List[PhraseUnit] = []
    if events:
        cur_start = events[0].onset_sec
        cur_end = events[0].offset_sec
        cur_indices = [0]
        p_id = 0

        def _flush(pid: int, st_p: float, et_p: float, idxs: List[int], prev_end: float) -> PhraseUnit:
            for k in idxs:
                events[k].phrase_id = pid
            bars_in = [events[k].bar_index for k in idxs]
            pk_p = max(events[k].peak_dbfs for k in idxs)
            return PhraseUnit(
                phrase_id=pid,
                start_sec=round(st_p, 4),
                end_sec=round(et_p, 4),
                bar_start=min(bars_in),
                bar_end=max(bars_in),
                note_count=len(idxs),
                rest_before_sec=round(max(0.0, st_p - prev_end), 4),
                rest_after_sec=0.0,
                peak_dbfs=pk_p,
            )

        prev_phrase_end = 0.0
        for i in range(1, len(events)):
            # Split phrase on genuine rest gap (> 0.16s) OR long inter-onset pause (> 0.45s) OR 2-bar structural boundary
            gap_silence = events[i].onset_sec - cur_end
            gap_onset = events[i].onset_sec - events[i - 1].onset_sec
            crossed_2bar = (events[i].bar_index // 2) != (events[i - 1].bar_index // 2)
            if gap_silence > 0.16 or gap_onset > 0.45 or crossed_2bar:
                ph = _flush(p_id, cur_start, cur_end, cur_indices, prev_phrase_end)
                phrases.append(ph)
                prev_phrase_end = cur_end
                p_id += 1
                cur_start = events[i].onset_sec
                cur_end = events[i].offset_sec
                cur_indices = [i]
            else:
                cur_end = max(cur_end, events[i].offset_sec)
                cur_indices.append(i)
        phrases.append(_flush(p_id, cur_start, cur_end, cur_indices, prev_phrase_end))
        for i in range(len(phrases) - 1):
            phrases[i].rest_after_sec = round(max(0.0, phrases[i + 1].start_sec - phrases[i].end_sec), 4)
        phrases[-1].rest_after_sec = round(max(0.0, dur - phrases[-1].end_sec), 4)

    # 3. Riff Motif Discovery (bar-level pitch-class + onset histogram cosine similarity >= 0.78)
    n_bars = max(1, (max((e.bar_index for e in events), default=7) + 1))
    bar_vecs = np.zeros((n_bars, 16), dtype=np.float64)  # 12 pitch classes + 4 beat-quarter densities
    for e in events:
        if 0 <= e.bar_index < n_bars:
            bar_vecs[e.bar_index, e.midi_pitch % 12] += e.velocity * e.duration_sec
            q = min(3, int(e.beat_position))
            bar_vecs[e.bar_index, 12 + q] += 0.4 * e.velocity

    motif_groups: List[List[int]] = []
    visited = set()
    for b1 in range(n_bars):
        if b1 in visited or np.linalg.norm(bar_vecs[b1]) < 1e-6:
            continue
        grp = [b1]
        visited.add(b1)
        for b2 in range(b1 + 1, n_bars):
            if b2 in visited or np.linalg.norm(bar_vecs[b2]) < 1e-6:
                continue
            sim = float(np.dot(bar_vecs[b1], bar_vecs[b2]) / (np.linalg.norm(bar_vecs[b1]) * np.linalg.norm(bar_vecs[b2]) + 1e-9))
            if sim >= 0.78:
                grp.append(b2)
                visited.add(b2)
        if len(grp) >= 2:
            motif_groups.append(grp)

    extractability = {
        "DIRECTLY_EXTRACTED": [
            "polyphonic_note_onset_offset_and_midi_pitch (Basic Pitch ONNX)",
            "continuous_pitch_bend_curve_cents (pYIN F0 contour)",
            "vibrato_rate_hz_and_depth_cents (3.5-8.5 Hz F0 residual spectrum)",
            "note_dynamics_velocity_and_accent_score (RMS envelope)",
            "microtiming_ms_relative_to_beat_grid",
            "phrase_boundaries_rests_and_bar_level_riff_motif_clusters",
        ],
        "ESTIMATED_HEURISTICALLY": [
            "picking_attack_ms (Hilbert 10%-90% onset rise time)",
            "palm_muting_and_dead_chuck_probability (centroid + tail decay heuristic)",
            "six_string_fretboard_position (minimum hand-jump solver)",
        ],
        "UNEXTRACTABLE_FROM_SEPARATED_AUDIO": [
            "true_physical_pick_angle_and_up_down_stroke_direction",
            "exact_left_hand_fingerings_and_alternate_string_timbre",
            "separate_dry_DI_pickup_tone_vs_amp_gain_vs_speaker_mic_placement",
            "exact_pinch_harmonic_pick_thumb_node_vs_overdrive_overtones",
        ],
    }

    bend_count = sum(1 for e in events if any(abs(p.cents) >= 35.0 for p in e.pitch_bend_curve))
    vib_count = sum(1 for e in events if e.vibrato.detected)
    pm_count = sum(1 for e in events if e.is_palm_muted)

    return GuitarPerformanceIR(
        source_wav=str(guitar_wav),
        sample_rate=int(sr),
        duration_sec=round(dur, 3),
        bpm=bpm,
        key_estimate=key_est,
        bars=n_bars,
        beat_times_sec=beat_times,
        notes=events,
        phrases=phrases,
        riff_motif_bars=motif_groups,
        extractability_audit=extractability,
        summary_stats={
            "transcription_backend": transcription_backend,
            "total_notes": len(events),
            "total_phrases": len(phrases),
            "notes_with_bend_gt35c": bend_count,
            "notes_with_vibrato": vib_count,
            "palm_muted_notes": pm_count,
            "mean_abs_microtiming_ms": round(float(np.mean([abs(e.microtiming_ms) for e in events])) if events else 0.0, 2),
            "mean_picking_attack_ms": round(float(np.mean([e.picking_attack_ms for e in events])) if events else 0.0, 2),
        },
    )


def extract_drum_performance(
    drums_wav: Path,
    *,
    bpm_hint: float = 89.3,
) -> DrumPerformanceIR:
    """Extract Kick/Snare/Hi-hat/Crash/Tom events, ghost notes, pocket layback, and fill-ins."""
    drums_wav = Path(drums_wav)
    y, sr = sf.read(str(drums_wav), dtype="float32", always_2d=True)
    mono = y.mean(axis=1)
    dur = len(mono) / float(sr)
    bpm, beat_times = _extract_beat_grid(mono, sr, bpm_hint=bpm_hint)

    def _band(lo: float, hi: float) -> np.ndarray:
        sos = butter(3, [lo, min(hi, sr * 0.47)], btype="bandpass", fs=sr, output="sos")
        return sosfiltfilt(sos, mono).astype(np.float32)

    low_kick = _band(38.0, 125.0)
    snare_body = _band(180.0, 420.0)
    snare_snap = _band(1600.0, 5200.0)
    high_cym = _band(6500.0, 15500.0)

    hop = 256
    frame_sec = hop / float(sr)

    def _env_rms(sig: np.ndarray) -> np.ndarray:
        return librosa.feature.rms(y=sig, frame_length=1024, hop_length=hop)[0]

    e_kick = _env_rms(low_kick)
    e_sbody = _env_rms(snare_body)
    e_ssnap = _env_rms(snare_snap)
    e_snare = np.sqrt(e_sbody * e_ssnap)
    e_hat = _env_rms(high_cym)

    def _detect_hits(env: np.ndarray, min_dist_sec: float, rel_prom: float) -> List[Tuple[float, float]]:
        flux = np.maximum(0.0, np.diff(env, prepend=env[0]))
        p95 = float(np.percentile(flux, 95)) + 1e-9
        peaks, _ = find_peaks(
            flux,
            distance=max(1, int(round(min_dist_sec / frame_sec))),
            prominence=rel_prom * p95,
            height=rel_prom * 0.8 * p95,
        )
        out = []
        max_e = float(np.max(env)) + 1e-9
        for p in peaks:
            t = float(p * frame_sec)
            local_pk = float(np.max(env[p : min(len(env), p + 4)]))
            out.append((t, local_pk / max_e))
        return out

    kick_raw = _detect_hits(e_kick, min_dist_sec=0.14, rel_prom=0.38)
    snare_raw = _detect_hits(e_snare, min_dist_sec=0.11, rel_prom=0.22)
    hat_raw = _detect_hits(e_hat, min_dist_sec=0.10, rel_prom=0.28)

    hits: List[DrumHitEvent] = []
    hid = 0

    for t, norm_v in kick_raw:
        micro, bar_i, bpos = _microtiming_vs_grid_ms(t, beat_times, subdivisions=4)
        s0 = int(t * sr)
        pk = float(np.max(np.abs(low_kick[s0 : min(len(mono), s0 + 2400)]))) + 1e-9
        hits.append(
            DrumHitEvent(
                hit_id=f"d_{hid:04d}",
                drum_class="kick",
                onset_sec=round(t, 4),
                velocity=round(float(np.clip(norm_v, 0.2, 1.0)), 3),
                peak_dbfs=round(20.0 * math.log10(pk), 2),
                is_ghost_note=False,
                microtiming_ms=micro,
                bar_index=bar_i,
                beat_position=bpos,
            )
        )
        hid += 1

    # Snare hits + Ghost note classification (off-backbeat & vel < 0.45)
    for t, norm_v in snare_raw:
        micro, bar_i, bpos = _microtiming_vs_grid_ms(t, beat_times, subdivisions=4)
        is_backbeat = min(abs(bpos - 1.0), abs(bpos - 3.0)) < 0.25
        is_ghost = (not is_backbeat) and (norm_v < 0.45)
        s0 = int(t * sr)
        pk = float(np.max(np.abs(snare_body[s0 : min(len(mono), s0 + 2400)]))) + 1e-9
        hits.append(
            DrumHitEvent(
                hit_id=f"d_{hid:04d}",
                drum_class="snare",
                onset_sec=round(t, 4),
                velocity=round(float(np.clip(norm_v, 0.14, 1.0)), 3),
                peak_dbfs=round(20.0 * math.log10(pk), 2),
                is_ghost_note=is_ghost,
                microtiming_ms=micro,
                bar_index=bar_i,
                beat_position=bpos,
            )
        )
        hid += 1

    # Hi-hat vs Crash classification (long high-band sustain after onset -> crash!)
    for t, norm_v in hat_raw:
        micro, bar_i, bpos = _microtiming_vs_grid_ms(t, beat_times, subdivisions=4)
        s0 = int(t * sr)
        tail = high_cym[min(len(mono), s0 + int(0.18 * sr)) : min(len(mono), s0 + int(0.45 * sr))]
        head = high_cym[s0 : min(len(mono), s0 + int(0.08 * sr))]
        tail_ratio = (float(np.sqrt(np.mean(tail**2))) + 1e-9) / (float(np.sqrt(np.mean(head**2))) + 1e-9) if tail.size and head.size else 0.0
        d_cls = "crash" if (tail_ratio > 0.52 and norm_v > 0.55 and bpos < 0.35) else "hihat"
        pk = float(np.max(np.abs(head))) + 1e-9 if head.size else 1e-6
        hits.append(
            DrumHitEvent(
                hit_id=f"d_{hid:04d}",
                drum_class=d_cls,
                onset_sec=round(t, 4),
                velocity=round(float(np.clip(norm_v, 0.18, 1.0)), 3),
                peak_dbfs=round(20.0 * math.log10(pk), 2),
                is_ghost_note=False,
                microtiming_ms=micro,
                bar_index=bar_i,
                beat_position=bpos,
            )
        )
        hid += 1

    hits.sort(key=lambda h: h.onset_sec)
    n_bars = max(1, (max((h.bar_index for h in hits), default=7) + 1))

    # Fill-in detection: bar-end (beat >= 2.5) kick+snare density spike >= 1.45x median bar-end density
    bar_end_counts = [
        sum(1 for h in hits if h.bar_index == b and h.beat_position >= 2.5 and h.drum_class in ("snare", "kick"))
        for b in range(n_bars)
    ]
    med_end = float(np.median(bar_end_counts)) if bar_end_counts else 2.0
    fill_bars = [b for b, c in enumerate(bar_end_counts) if c >= max(3, int(math.ceil(med_end * 1.4)))]
    for h in hits:
        if h.bar_index in fill_bars and h.beat_position >= 2.5:
            h.is_fill_in = True

    snare_backbeats = [h.microtiming_ms for h in hits if h.drum_class == "snare" and not h.is_ghost_note]
    kick_offsets = [h.microtiming_ms for h in hits if h.drum_class == "kick"]

    pocket = GroovePocketProfile(
        bpm=bpm,
        snare_mean_layback_ms=round(float(np.mean(snare_backbeats)) if snare_backbeats else 0.0, 2),
        snare_timing_std_ms=round(float(np.std(snare_backbeats)) if snare_backbeats else 0.0, 2),
        kick_mean_offset_ms=round(float(np.mean(kick_offsets)) if kick_offsets else 0.0, 2),
        kick_timing_std_ms=round(float(np.std(kick_offsets)) if kick_offsets else 0.0, 2),
        ghost_note_count=sum(1 for h in hits if h.is_ghost_note),
        fill_in_bars=fill_bars,
    )

    extractability = {
        "DIRECTLY_EXTRACTED": [
            "kick_snare_hihat_crash_onset_times (multi-band transient flux)",
            "calibrated_hit_velocities_and_ghost_notes",
            "snare_layback_push_and_kick_microtiming_ms",
            "bar_end_fill_in_clusters",
        ],
        "ESTIMATED_HEURISTICALLY": [
            "hihat_vs_crash_distinction (high-band sustain decay ratio)",
            "ghost_note_threshold (< 45% off-backbeat snare velocity)",
        ],
        "UNEXTRACTABLE_FROM_SEPARATED_AUDIO": [
            "exact_hihat_pedal_openness_percentage",
            "individual_tom_tuning_during_dense_cymbal_wash",
            "room_mic_vs_close_mic_bleed_ratios",
        ],
    }

    return DrumPerformanceIR(
        source_wav=str(drums_wav),
        sample_rate=int(sr),
        duration_sec=round(dur, 3),
        bpm=bpm,
        bars=n_bars,
        beat_times_sec=beat_times,
        hits=hits,
        groove_pocket=pocket,
        extractability_audit=extractability,
        summary_stats={
            "total_hits": len(hits),
            "kick_hits": sum(1 for h in hits if h.drum_class == "kick"),
            "snare_hits": sum(1 for h in hits if h.drum_class == "snare"),
            "ghost_notes": pocket.ghost_note_count,
            "hihat_hits": sum(1 for h in hits if h.drum_class == "hihat"),
            "crash_hits": sum(1 for h in hits if h.drum_class == "crash"),
            "fill_in_bars": fill_bars,
        },
    )
