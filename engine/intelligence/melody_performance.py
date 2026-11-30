"""Melody, Motif/Hook, Guitar, Piano/Keys & Bass Performance Intelligence (Sections 10, 11, 12, 13, 14).

Uses Spotify Basic Pitch ONNX (cached local model) + PANNs AudioSet instrument probabilities +
multi-band DSP descriptors (HPSS, polyphony, sustain, spectral roughness, chord-voicing spread)
with strict honesty tagging whenever analysis comes from a mixed Demucs `other` stem vs an isolated stem.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

from engine.transcription.basic_pitch_transcriber import extract_melody_topline, transcribe_audio_basic_pitch
from engine.transcription.chord_tracker import NOTE_NAMES_SHARP, NOTE_TO_PC
from engine.transcription.sound_profiler import analyze_bass_performance

from .schema import EvidenceRecord


def _midi_to_note_name(midi: int) -> str:
    return f"{NOTE_NAMES_SHARP[midi % 12]}{(midi // 12) - 1}"


def _classify_contour(pitches: list[int]) -> str:
    if len(pitches) < 2:
        return "static"
    first, mid, last = pitches[0], pitches[len(pitches) // 2], pitches[-1]
    span = max(pitches) - min(pitches)
    if span <= 2:
        return "static_recitative"
    if mid > first + 2 and mid > last + 2:
        return "arch_rise_and_fall"
    if mid < first - 2 and mid < last - 2:
        return "inverted_arch_dip_and_lift"
    if last >= first + 3:
        return "ascending"
    if last <= first - 3:
        return "descending"
    return "undulating_wave"


def analyze_melody_and_motifs(
    audio_path: Path,
    *,
    other_stem_path: Path | None = None,
    rhythm_profile: dict[str, Any] | None = None,
    use_basic_pitch: bool = True,
    max_sec: float = 180.0,
) -> dict[str, Any]:
    """Extract melody events, rest-bounded phrases, pitch contour, and timestamped self-similarity motifs (Sections 10 & 11)."""
    r = rhythm_profile or {}
    bpm = float(r.get("globalBpm") or 120.0)
    bpb = float(r.get("beatsPerBar") or 4.0)
    beat_offset = float(r.get("firstDownbeatSec") or 0.0)
    sec_per_beat = 60.0 / max(35.0, bpm)

    src = other_stem_path if (other_stem_path and other_stem_path.is_file()) else audio_path
    src_kind = "demucs_other_stem" if (other_stem_path and other_stem_path.is_file()) else "full_mix_polyphonic"

    poly_notes: list[dict[str, Any]] = []
    topline_notes: list[dict[str, Any]] = []
    transcription_method = "pyin_f0_fallback"

    if use_basic_pitch:
        try:
            bp = transcribe_audio_basic_pitch(
                src,
                bpm=bpm,
                beat_offset_sec=beat_offset,
                min_freq_hz=130.0,
                max_freq_hz=2200.0,
                max_sec=max_sec,
            )
            poly_notes = list(bp.get("notes") or [])
            topline_notes = extract_melody_topline(poly_notes) if poly_notes else []
            transcription_method = "spotify_basic_pitch_onnx"
        except Exception:
            poly_notes = []
            topline_notes = []

    # Lightweight F0 topline fallback if Basic Pitch yielded very few notes
    if len(topline_notes) < 4:
        try:
            data, sr = sf.read(str(src), frames=int(min(sf.info(str(src)).frames, max_sec * sf.info(str(src)).samplerate)), dtype="float32", always_2d=True)
            mono = data.mean(axis=1)
            if sr != 16000 and len(mono) > 32:
                g = math.gcd(sr, 16000)
                mono = signal.resample_poly(mono, 16000 // g, sr // g).astype(np.float32)
                sr = 16000
            f0, voiced, _ = librosa.pyin(mono, fmin=130.0, fmax=1600.0, sr=sr, hop_length=512)
            times = librosa.frames_to_time(np.arange(len(f0)), sr=sr, hop_length=512)
            cur_p: int | None = None
            cur_t0 = 0.0
            for t, hz, v in zip(times, f0, voiced):
                if v and hz is not None and math.isfinite(hz) and hz > 0:
                    midi = int(round(69.0 + 12.0 * math.log2(hz / 440.0)))
                    if cur_p is None:
                        cur_p, cur_t0 = midi, float(t)
                    elif abs(midi - cur_p) >= 1:
                        if float(t) - cur_t0 >= 0.12:
                            sb = max(0.0, (cur_t0 - beat_offset) / sec_per_beat)
                            dur_b = max(0.25, (float(t) - cur_t0) / sec_per_beat)
                            topline_notes.append(
                                {
                                    "pitch": cur_p,
                                    "startSec": round(cur_t0, 3),
                                    "endSec": round(float(t), 3),
                                    "startBeat": round(sb, 3),
                                    "durationBeats": round(dur_b, 3),
                                    "velocity": 85,
                                    "confidence": 0.65,
                                }
                            )
                        cur_p, cur_t0 = midi, float(t)
                else:
                    if cur_p is not None and float(t) - cur_t0 >= 0.12:
                        sb = max(0.0, (cur_t0 - beat_offset) / sec_per_beat)
                        dur_b = max(0.25, (float(t) - cur_t0) / sec_per_beat)
                        topline_notes.append(
                            {
                                "pitch": cur_p,
                                "startSec": round(cur_t0, 3),
                                "endSec": round(float(t), 3),
                                "startBeat": round(sb, 3),
                                "durationBeats": round(dur_b, 3),
                                "velocity": 85,
                                "confidence": 0.65,
                            }
                        )
                    cur_p = None
            transcription_method = "librosa_pyin_f0"
        except Exception:
            pass

    # Normalize timestamps on topline notes
    norm_top: list[dict[str, Any]] = []
    for n in topline_notes:
        sb = float(n.get("startBeat", 0.0))
        db = float(n.get("durationBeats", 0.5))
        t0 = float(n.get("startSec", beat_offset + sb * sec_per_beat))
        t1 = float(n.get("endSec", t0 + db * sec_per_beat))
        norm_top.append(
            {
                "pitch": int(n["pitch"]),
                "noteName": _midi_to_note_name(int(n["pitch"])),
                "startSec": round(t0, 3),
                "endSec": round(t1, 3),
                "startBeat": round(sb, 3),
                "durationBeats": round(db, 3),
                "velocity": int(n.get("velocity", 85)),
                "confidence": round(float(n.get("confidence", 0.7)), 3),
            }
        )
    norm_top.sort(key=lambda x: x["startSec"])

    if not norm_top:
        return {
            "sourceKind": src_kind,
            "transcriptionMethod": transcription_method,
            "noteCount": 0,
            "polyphonicNoteCount": len(poly_notes),
            "register": None,
            "intervalDistribution": {},
            "phrases": [],
            "motifs": [],
            "melodicContour": [],
            "callAndResponsePairs": [],
            "polyNotes": poly_notes[:400],
            "toplineNotes": [],
            "confidence": 0.0,
            "evidence": [],
        }

    # Segment into rest-bounded Phrases (gap >= 0.45s or >= 1.5 beats, or max 10 notes per phrase)
    phrases: list[dict[str, Any]] = []
    cur_ph: list[dict[str, Any]] = [norm_top[0]]
    for n in norm_top[1:]:
        gap = n["startSec"] - cur_ph[-1]["endSec"]
        span_beats = n["startBeat"] - cur_ph[0]["startBeat"]
        if gap >= 0.45 or span_beats >= bpb * 2.5 or len(cur_ph) >= 10:
            phrases.append(_summarize_phrase(len(phrases) + 1, cur_ph))
            cur_ph = [n]
        else:
            cur_ph.append(n)
    if cur_ph:
        phrases.append(_summarize_phrase(len(phrases) + 1, cur_ph))

    # Interval distribution across topline
    pitches = [n["pitch"] for n in norm_top]
    ivs = [pitches[i + 1] - pitches[i] for i in range(len(pitches) - 1)]
    stepwise = sum(1 for iv in ivs if 0 < abs(iv) <= 2)
    leaps = sum(1 for iv in ivs if abs(iv) >= 3)
    repeated = sum(1 for iv in ivs if iv == 0)
    n_iv = max(1, len(ivs))
    interval_dist = {
        "stepwiseRatio": round(stepwise / n_iv, 3),
        "leapRatio": round(leaps / n_iv, 3),
        "repeatedRatio": round(repeated / n_iv, 3),
        "meanAbsIntervalSemitones": round(float(np.mean([abs(iv) for iv in ivs])), 2) if ivs else 0.0,
    }

    # Self-Similarity Motif & Hook Detection across phrases (Section 11 — with exact timestamp evidence!)
    motifs: list[dict[str, Any]] = []
    call_response: list[dict[str, Any]] = []
    matched_indices: set[int] = set()
    for i in range(len(phrases)):
        if i in matched_indices or len(phrases[i]["intervals"]) < 2:
            continue
        p_a = phrases[i]
        occ = [{"phraseId": p_a["id"], "startSec": p_a["startSec"], "endSec": p_a["endSec"], "similarity": 1.0}]
        va = np.array(p_a["intervals"][:6], dtype=np.float64)
        for j in range(i + 1, len(phrases)):
            p_b = phrases[j]
            if len(p_b["intervals"]) < 2:
                continue
            L = min(len(va), len(p_b["intervals"]))
            if L < 2:
                continue
            vb = np.array(p_b["intervals"][:L], dtype=np.float64)
            va_c = va[:L]
            denom = float(np.linalg.norm(va_c) * np.linalg.norm(vb))
            sim = float(np.dot(va_c, vb) / denom) if denom > 1e-6 else (1.0 if np.allclose(va_c, vb) else 0.0)
            if sim >= 0.72:
                occ.append(
                    {
                        "phraseId": p_b["id"],
                        "startSec": p_b["startSec"],
                        "endSec": p_b["endSec"],
                        "similarity": round(sim, 3),
                        "isVariation": sim < 0.95,
                    }
                )
                matched_indices.add(j)
        if len(occ) >= 2:
            matched_indices.add(i)
            periods = [round(occ[k + 1]["startSec"] - occ[k]["startSec"], 2) for k in range(len(occ) - 1)]
            motifs.append(
                {
                    "motifId": f"motif_{len(motifs) + 1}",
                    "firstOccurrenceSec": [p_a["startSec"], p_a["endSec"]],
                    "occurrenceCount": len(occ),
                    "occurrences": occ[:8],
                    "repetitionPeriodSec": round(float(np.median(periods)), 2) if periods else None,
                    "phraseLengthBeats": p_a["durationBeats"],
                    "intervalSignature": p_a["intervals"][:8],
                    "contour": p_a["contour"],
                    "hasVariations": any(o.get("isVariation") for o in occ[1:]),
                    "evidenceNote": f"Detected {len(occ)} occurrences starting at {p_a['startSec']:.1f}s-{p_a['endSec']:.1f}s (contour: {p_a['contour']}).",
                }
            )

    # Call & Response detection (adjacent contrasting phrases separated by short breath 0.25-1.5s)
    for i in range(len(phrases) - 1):
        a, b = phrases[i], phrases[i + 1]
        gap = b["startSec"] - a["endSec"]
        if 0.20 <= gap <= 1.80 and a["contour"] != b["contour"]:
            call_response.append(
                {
                    "callSec": [a["startSec"], a["endSec"]],
                    "callContour": a["contour"],
                    "responseSec": [b["startSec"], b["endSec"]],
                    "responseContour": b["contour"],
                    "breathGapSec": round(gap, 2),
                }
            )

    # If no exact phrase repeat was detected, expose the most salient opening melodic phrase as primary motif candidate
    if not motifs and phrases:
        p0 = max(phrases[:6], key=lambda p: p["noteCount"])
        motifs.append(
            {
                "motifId": "motif_primary_candidate",
                "firstOccurrenceSec": [p0["startSec"], p0["endSec"]],
                "occurrenceCount": 1,
                "occurrences": [{"phraseId": p0["id"], "startSec": p0["startSec"], "endSec": p0["endSec"], "similarity": 1.0}],
                "repetitionPeriodSec": None,
                "phraseLengthBeats": p0["durationBeats"],
                "intervalSignature": p0["intervals"][:8],
                "contour": p0["contour"],
                "hasVariations": False,
                "evidenceNote": f"Primary salient phrase at {p0['startSec']:.1f}s-{p0['endSec']:.1f}s (non-repeating / through-composed candidate).",
            }
        )

    reg_info = {
        "pitchMin": int(min(pitches)),
        "pitchMax": int(max(pitches)),
        "medianPitch": int(np.median(pitches)),
        "noteRange": f"{_midi_to_note_name(min(pitches))}–{_midi_to_note_name(max(pitches))}",
        "spanSemitones": int(max(pitches) - min(pitches)),
    }
    conf = 0.74 if (transcription_method == "spotify_basic_pitch_onnx" and src_kind == "demucs_other_stem") else 0.55

    ev = [
        EvidenceRecord(
            feature="melody.transcription_and_motifs",
            status="MODEL_ESTIMATED",
            model=transcription_method,
            modelVersion="0.5.5",
            timeRangeSec=[norm_top[0]["startSec"], norm_top[-1]["endSec"]],
            method=f"{src_kind}_topline_and_phrase_self_similarity",
            value={"noteCount": len(norm_top), "phraseCount": len(phrases), "motifCount": len(motifs), "register": reg_info["noteRange"]},
            confidence=conf,
            limitations=(
                "Extracted from Demucs `other` stem (polyphonic instruments grouped); multi-instrument mixes reduce exact single-line note certainty."
                if src_kind == "demucs_other_stem"
                else "Extracted from full stereo mix; treat as estimated melodic contour rather than authoritative sheet music."
            ),
        )
    ]

    return {
        "sourceKind": src_kind,
        "transcriptionMethod": transcription_method,
        "noteCount": len(norm_top),
        "polyphonicNoteCount": len(poly_notes),
        "register": reg_info,
        "intervalDistribution": interval_dist,
        "phrases": phrases[:40],
        "motifs": motifs[:8],
        "melodicContour": [{"timeSec": n["startSec"], "pitch": n["pitch"], "note": n["noteName"]} for n in norm_top[:160]],
        "callAndResponsePairs": call_response[:8],
        "polyNotes": poly_notes[:600],
        "toplineNotes": norm_top[:240],
        "confidence": conf,
        "evidence": [e.model_dump() for e in ev],
    }


def _summarize_phrase(idx: int, notes: list[dict[str, Any]]) -> dict[str, Any]:
    pitches = [n["pitch"] for n in notes]
    ivs = [pitches[i + 1] - pitches[i] for i in range(len(pitches) - 1)]
    return {
        "id": f"phr_{idx}",
        "startSec": notes[0]["startSec"],
        "endSec": notes[-1]["endSec"],
        "durationBeats": round(max(0.5, notes[-1]["startBeat"] + notes[-1]["durationBeats"] - notes[0]["startBeat"]), 2),
        "noteCount": len(notes),
        "pitchRange": f"{_midi_to_note_name(min(pitches))}–{_midi_to_note_name(max(pitches))}",
        "intervals": ivs,
        "contour": _classify_contour(pitches),
        "rhythmDensityNotesPerSec": round(len(notes) / max(0.25, notes[-1]["endSec"] - notes[0]["startSec"]), 2),
    }


def analyze_guitar_intelligence(
    audio_path: Path,
    *,
    guitar_or_other_stem: Path | None = None,
    panns_tags: dict[str, float] | None = None,
    poly_notes: list[dict[str, Any]] | None = None,
    rhythm_profile: dict[str, Any] | None = None,
    is_isolated_guitar_stem: bool = False,
) -> dict[str, Any]:
    """Estimate Guitar playing style, tone/FX character & musical role with strict stem honesty (Section 12)."""
    tags = panns_tags or {}
    g_prob = max(
        float(tags.get("Electric guitar", 0.0)),
        float(tags.get("Guitar", 0.0)),
        float(tags.get("Acoustic guitar", 0.0)),
        float(tags.get("Plucked string instrument", 0.0)),
        float(tags.get("Strum", 0.0)),
    )
    elec_prob = float(tags.get("Electric guitar", 0.0))
    ac_prob = float(tags.get("Acoustic guitar", 0.0))
    strum_prob = float(tags.get("Strum", 0.0))
    dist_prob = float(tags.get("Distortion", 0.0))

    detected = bool(is_isolated_guitar_stem or g_prob >= 0.08)
    if not detected:
        return {
            "detected": False,
            "detectionProbability": round(g_prob, 3),
            "sourceStem": "isolated_guitar_stem" if is_isolated_guitar_stem else "mixed_other_or_full",
            "playingStyleCandidates": [],
            "toneProfile": {},
            "musicalRole": "not_detected",
            "status": "UNCERTAIN",
            "honestyNote": "PANNs 및 스템 분석에서 뚜렷한 기타 활동이 감지되지 않았습니다.",
        }

    src = guitar_or_other_stem if (guitar_or_other_stem and guitar_or_other_stem.is_file()) else audio_path
    data, sr = sf.read(str(src), frames=int(min(sf.info(str(src)).frames, 90 * sf.info(str(src)).samplerate)), dtype="float32", always_2d=True)
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    mono = data.mean(axis=1).astype(np.float32)
    if sr != 22050 and len(mono) > 32:
        g = math.gcd(sr, 22050)
        mono = signal.resample_poly(mono, 22050 // g, sr // g).astype(np.float32)
        sr_m = 22050
    else:
        sr_m = sr

    y_h, y_p = librosa.effects.hpss(mono)
    hp_ratio = float(np.sum(y_p * y_p) / (np.sum(y_h * y_h) + np.sum(y_p * y_p) + 1e-9))
    onsets = librosa.onset.onset_detect(y=mono, sr=sr_m, units="time")
    onset_rate = len(onsets) / max(1.0, len(mono) / sr_m)

    f, psd = signal.welch(mono.astype(np.float64), fs=sr_m, nperseg=min(4096, max(256, len(mono))))
    tot = float(np.sum(psd)) + 1e-18
    centroid = float(np.sum(f * psd) / tot)
    high_grit = float(np.sum(psd[(f >= 2500.0) & (f <= 7500.0)]) / tot)

    # Stereo width & chorus/ambient hint
    mid = 0.5 * (data[:, 0].astype(np.float64) + data[:, 1].astype(np.float64))
    side = 0.5 * (data[:, 0].astype(np.float64) - data[:, 1].astype(np.float64))
    stereo_w = round(float(np.sqrt(np.mean(side * side)) / (np.sqrt(np.mean(mid * mid)) + 1e-9)), 3)

    # Polyphony ratio from Basic Pitch notes in guitar register (E2=40..E5=76)
    g_notes = [n for n in (poly_notes or []) if 40 <= int(n.get("pitch", 0)) <= 78]
    simultaneous = 0
    for i in range(len(g_notes) - 1):
        if abs(float(g_notes[i + 1].get("startBeat", 0.0)) - float(g_notes[i].get("startBeat", 0.0))) < 0.12:
            simultaneous += 1
    poly_ratio = round(simultaneous / max(1, len(g_notes)), 3) if g_notes else 0.0

    # Playing style candidates (honestly ranked, never falsely asserting certainty on mixed stems!)
    styles: list[str] = []
    if strum_prob >= 0.10 or (poly_ratio >= 0.35 and ac_prob >= elec_prob):
        styles.append("strumming")
    if onset_rate >= 3.2 and hp_ratio >= 0.28:
        styles.append("funk_comping_or_palm_mute")
    if 1.2 <= onset_rate <= 4.0 and poly_ratio < 0.30:
        styles.append("arpeggio_or_riff")
    if onset_rate < 1.4 and stereo_w >= 0.35:
        styles.append("atmospheric_ambient_texture")
    if not styles:
        styles.append("melodic_riff_or_chord_accompaniment")

    # Tone character
    tone = (
        "overdrive_or_distortion"
        if (dist_prob >= 0.10 or high_grit >= 0.26)
        else ("warm_crunch_or_edge_of_breakup" if high_grit >= 0.16 else ("acoustic_natural" if ac_prob > elec_prob * 1.2 else "clean_tube_tone"))
    )
    fx_hints: list[str] = []
    if stereo_w >= 0.38:
        fx_hints.append("wide_stereo_or_chorus_layering")
    if hp_ratio < 0.18:
        fx_hints.append("reverb_or_delay_ambience")

    role = "lead_riff" if (g_prob >= 0.35 and onset_rate >= 1.5) else ("atmosphere" if stereo_w >= 0.40 and onset_rate < 1.5 else "harmonic_rhythm_accompaniment")
    conf = 0.78 if is_isolated_guitar_stem else round(min(0.68, 0.35 + g_prob * 0.6), 3)

    return {
        "detected": True,
        "detectionProbability": round(g_prob, 3),
        "guitarTypeCandidate": "acoustic_guitar" if ac_prob > elec_prob * 1.15 else "electric_guitar",
        "sourceStem": "isolated_guitar_stem" if is_isolated_guitar_stem else "demucs_other_stem_estimated",
        "playingStyleCandidates": styles,
        "toneCharacter": tone,
        "fxHints": fx_hints,
        "musicalRole": role,
        "metrics": {
            "onsetRatePerSec": round(onset_rate, 2),
            "percussiveAttackRatio": round(hp_ratio, 3),
            "polyphonyRatio": poly_ratio,
            "spectralCentroidHz": round(centroid, 1),
            "stereoWidth": stereo_w,
        },
        "confidence": conf,
        "status": "MODEL_ESTIMATED" if is_isolated_guitar_stem else "UNCERTAIN",
        "honestyNote": (
            "독립 기타 스템 기반 연주 특성 분석입니다."
            if is_isolated_guitar_stem
            else "Demucs `other` 스템(기타·피아노·신스 혼재)과 PANNs 태그 기반 추정치이므로 세부 주법은 확정값이 아닙니다."
        ),
    }


def analyze_piano_keys_intelligence(
    audio_path: Path,
    *,
    piano_or_other_stem: Path | None = None,
    panns_tags: dict[str, float] | None = None,
    poly_notes: list[dict[str, Any]] | None = None,
    guitar_profile: dict[str, Any] | None = None,
    is_isolated_piano_stem: bool = False,
) -> dict[str, Any]:
    """Analyze Piano / Rhodes / Organ / Synth Keys voicing spread, touch, sustain & role (Section 13)."""
    tags = panns_tags or {}
    p_prob = float(tags.get("Piano", 0.0))
    ep_prob = float(tags.get("Electric piano", 0.0))
    org_prob = float(tags.get("Organ", 0.0))
    syn_prob = float(tags.get("Synthesizer", 0.0))
    best_prob = max(p_prob, ep_prob, org_prob, syn_prob)

    detected = bool(is_isolated_piano_stem or best_prob >= 0.08)
    if not detected:
        return {
            "detected": False,
            "detectionProbability": round(best_prob, 3),
            "instrumentCandidate": "none",
            "voicingStyle": "not_detected",
            "status": "UNCERTAIN",
        }

    inst_cand = (
        "electric_piano_rhodes"
        if ep_prob >= max(p_prob, org_prob, syn_prob) and ep_prob >= 0.08
        else (
            "acoustic_piano"
            if p_prob >= max(ep_prob, org_prob, syn_prob)
            else ("organ" if org_prob >= syn_prob else "synth_keys")
        )
    )

    k_notes = [n for n in (poly_notes or []) if 36 <= int(n.get("pitch", 0)) <= 90]
    chord_spans: list[int] = []
    chord_sizes: list[int] = []
    vels = [int(n.get("velocity", 80)) for n in k_notes]
    durs = [float(n.get("durationBeats", 0.5)) for n in k_notes]

    # Group near-simultaneous notes (within 0.15 beats) to inspect chord voicing spread!
    sorted_k = sorted(k_notes, key=lambda x: float(x.get("startBeat", 0.0)))
    i = 0
    while i < len(sorted_k):
        grp = [sorted_k[i]]
        t0 = float(sorted_k[i].get("startBeat", 0.0))
        j = i + 1
        while j < len(sorted_k) and float(sorted_k[j].get("startBeat", 0.0)) - t0 <= 0.15:
            grp.append(sorted_k[j])
            j += 1
        if len(grp) >= 2:
            ps = [int(x["pitch"]) for x in grp]
            chord_spans.append(max(ps) - min(ps))
            chord_sizes.append(len(grp))
        i = j

    median_span = int(np.median(chord_spans)) if chord_spans else 0
    mean_dur = round(float(np.mean(durs)), 2) if durs else 0.0
    vel_range = (max(vels) - min(vels)) if len(vels) >= 2 else 0

    voicing_style = (
        "spread_open_voicing"
        if median_span >= 14
        else (
            "close_block_or_rootless_comping"
            if (len(chord_spans) >= 4 and median_span >= 5)
            else ("arpeggiated_or_melodic_lines" if len(k_notes) >= 6 else "sparse_sustained_chords")
        )
    )
    dynamic_touch = "highly_expressive_dynamic" if vel_range >= 45 else ("nuanced_moderate" if vel_range >= 22 else "even_controlled")
    sustain_char = "long_resonant_sustain" if mean_dur >= 2.0 else ("medium_legato" if mean_dur >= 0.85 else "staccato_percussive_comping")

    # Guitar <-> Piano relationship check
    gp_rel = "standalone_keyboard_lead"
    if guitar_profile and guitar_profile.get("detected"):
        gp_rel = "interlocking_harmonic_and_melodic_space_with_guitar"

    return {
        "detected": True,
        "detectionProbability": round(best_prob, 3),
        "instrumentCandidate": inst_cand,
        "sourceStem": "isolated_piano_stem" if is_isolated_piano_stem else "demucs_other_stem_estimated",
        "voicingStyle": voicing_style,
        "medianVoicingSpreadSemitones": median_span,
        "dynamicTouch": dynamic_touch,
        "velocityRange": vel_range,
        "sustainCharacter": sustain_char,
        "meanNoteDurationBeats": mean_dur,
        "registerNoteRange": f"{_midi_to_note_name(min(int(n['pitch']) for n in k_notes))}–{_midi_to_note_name(max(int(n['pitch']) for n in k_notes))}" if k_notes else None,
        "guitarPianoRelationship": gp_rel,
        "confidence": 0.78 if is_isolated_piano_stem else round(min(0.72, 0.35 + best_prob * 0.6), 3),
        "status": "MODEL_ESTIMATED" if is_isolated_piano_stem else "UNCERTAIN",
    }


def analyze_bass_intelligence(
    audio_path: Path,
    *,
    bass_stem_path: Path | None = None,
    rhythm_profile: dict[str, Any] | None = None,
    chord_timeline: list[dict[str, Any]] | None = None,
    use_basic_pitch: bool = True,
    max_sec: float = 180.0,
) -> dict[str, Any]:
    """Full-length Bass Intelligence: note timeline, root vs independent melodic riff, octave/passing/syncopation (Section 14)."""
    r = rhythm_profile or {}
    bpm = float(r.get("globalBpm") or 120.0)
    beat_offset = float(r.get("firstDownbeatSec") or 0.0)
    sec_per_beat = 60.0 / max(35.0, bpm)

    src = bass_stem_path if (bass_stem_path and bass_stem_path.is_file()) else audio_path
    src_kind = "demucs_bass_stem" if (bass_stem_path and bass_stem_path.is_file()) else "full_mix_low_band"

    bass_notes: list[dict[str, Any]] = []
    if use_basic_pitch:
        try:
            bp = transcribe_audio_basic_pitch(
                src,
                bpm=bpm,
                beat_offset_sec=beat_offset,
                min_freq_hz=30.0,
                max_freq_hz=300.0,
                max_sec=max_sec,
            )
            for n in bp.get("notes") or []:
                sb = float(n.get("startBeat", 0.0))
                db = float(n.get("durationBeats", 0.5))
                t0 = float(n.get("startSec", beat_offset + sb * sec_per_beat))
                bass_notes.append(
                    {
                        "pitch": int(n["pitch"]),
                        "noteName": _midi_to_note_name(int(n["pitch"])),
                        "startSec": round(t0, 3),
                        "startBeat": round(sb, 3),
                        "durationBeats": round(db, 3),
                        "velocity": int(n.get("velocity", 90)),
                    }
                )
        except Exception:
            bass_notes = []

    perf = analyze_bass_performance(bass_notes, bpm=bpm)

    if not bass_notes:
        return {
            "sourceKind": src_kind,
            "detected": bool(perf.get("active", False)),
            "noteCount": 0,
            "playingCharacter": "pedal_or_sub_bass_untranscribed",
            "bassEvents": [],
            "performanceMetrics": perf,
            "confidence": 0.35 if perf.get("active") else 0.0,
        }

    # Measure root-anchored vs passing/melodic riff vs octave movement
    pitches = [n["pitch"] for n in bass_notes]
    ivs = [abs(pitches[i + 1] - pitches[i]) for i in range(len(pitches) - 1)]
    octave_leaps = sum(1 for iv in ivs if iv in (11, 12, 13))
    stepwise_runs = sum(1 for iv in ivs if 1 <= iv <= 2)
    syncopated_hits = sum(1 for n in bass_notes if abs((n["startBeat"] % 1.0) - 0.5) <= 0.18 or abs((n["startBeat"] % 1.0) - 0.75) <= 0.15)

    # Compare bass note pitch classes to chord roots when chord timeline exists
    root_matches = 0
    chord_checked = 0
    for n in bass_notes:
        sb = n["startBeat"]
        ch = next((c for c in (chord_timeline or []) if float(c.get("startBeat", 0.0)) <= sb < float(c.get("endBeat", 0.0))), None)
        if ch and ch.get("root") in NOTE_TO_PC:
            chord_checked += 1
            if (n["pitch"] % 12) == NOTE_TO_PC[str(ch["root"])]:
                root_matches += 1
    root_anchor_ratio = round(root_matches / max(1, chord_checked), 3) if chord_checked >= 3 else None

    sync_ratio = round(syncopated_hits / max(1, len(bass_notes)), 3)
    oct_ratio = round(octave_leaps / max(1, len(ivs)), 3) if ivs else 0.0
    step_ratio = round(stepwise_runs / max(1, len(ivs)), 3) if ivs else 0.0

    character = (
        "independent_melodic_bass_riff"
        if (root_anchor_ratio is not None and root_anchor_ratio < 0.52 and step_ratio >= 0.32)
        else (
            "walking_passing_bass"
            if step_ratio >= 0.45
            else (
                "syncopated_octave_pocket_bass"
                if (sync_ratio >= 0.30 or oct_ratio >= 0.15)
                else "root_anchored_foundation_bass"
            )
        )
    )

    return {
        "sourceKind": src_kind,
        "detected": True,
        "noteCount": len(bass_notes),
        "pitchRange": f"{_midi_to_note_name(min(pitches))}–{_midi_to_note_name(max(pitches))}",
        "playingCharacter": character,
        "rootAnchorRatio": root_anchor_ratio,
        "syncopationRatio": sync_ratio,
        "octaveLeapRatio": oct_ratio,
        "passingStepRatio": step_ratio,
        "bassEvents": bass_notes[:300],
        "performanceMetrics": perf,
        "confidence": 0.80 if src_kind == "demucs_bass_stem" else 0.52,
    }
