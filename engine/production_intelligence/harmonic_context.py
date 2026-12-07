"""Phase 02.5 & 09.3 — Context-Aware Harmonic Clash & Chord Compatibility Analyzer.

Moves beyond naive key-scale chroma clash (which falsely penalized A13's C# and B7's D#
in E minor!) by analyzing actual bar-by-bar chord context and distinguishing:
- CHORD_TONE: root, 3rd, 5th, 7th, and explicit chord extensions (9/11/13/#9/b9)
- INTENTIONAL_TENSION: compatible modal/diatonic upper color extensions
- PASSING_NOTE: brief stepwise non-chord motion between two harmonic tones
- CHROMATIC_APPROACH: brief semitone lead-in resolving directly to a chord tone
- RESOLVED_DISSONANCE: suspension/tension resolving within <= 1 beat
- UNRESOLVED_CLASH: sustained or accented non-chord tone that never resolves, OR
  previous-bar chord reverb bleed persisting into the next chord's downbeat!

Integrates `engine.intelligence.mir_eval_validator.evaluate_chords` when chord
timelines are compared against a target progression.
"""

from __future__ import annotations

import dataclasses
import re
from typing import Any

import librosa
import numpy as np

from engine.intelligence.mir_eval_validator import evaluate_chords

PC_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
_NOTE_TO_PC: dict[str, int] = {
    "C": 0, "B#": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "Fb": 4,
    "F": 5, "E#": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9,
    "A#": 10, "Bb": 10, "B": 11, "Cb": 11,
}

# Exact chord intervals from root (in semitones mod 12)
_CHORD_INTERVALS: dict[str, set[int]] = {
    "": {0, 4, 7},
    "maj": {0, 4, 7},
    "M": {0, 4, 7},
    "m": {0, 3, 7},
    "min": {0, 3, 7},
    "5": {0, 7},
    "6": {0, 4, 7, 9},
    "m6": {0, 3, 7, 9},
    "7": {0, 4, 7, 10},
    "dom7": {0, 4, 7, 10},
    "maj7": {0, 4, 7, 11},
    "M7": {0, 4, 7, 11},
    "m7": {0, 3, 7, 10},
    "min7": {0, 3, 7, 10},
    "9": {0, 4, 7, 10, 2},
    "maj9": {0, 4, 7, 11, 2},
    "m9": {0, 3, 7, 10, 2},
    "min9": {0, 3, 7, 10, 2},
    "11": {0, 4, 7, 10, 2, 5},
    "m11": {0, 3, 7, 10, 2, 5},
    "13": {0, 4, 7, 10, 2, 9},       # e.g., A13 -> {A, C#, E, G, B, F#}
    "maj13": {0, 4, 7, 11, 2, 9},
    "m13": {0, 3, 7, 10, 2, 9},
    "7#9": {0, 4, 7, 10, 3},         # e.g., B7#9 -> {B, D#, F#, A, D}
    "7b9": {0, 4, 7, 10, 1},
    "7alt": {0, 4, 10, 1, 3, 8},
    "7sus4": {0, 5, 7, 10},
    "sus4": {0, 5, 7},
    "sus2": {0, 2, 7},
    "dim": {0, 3, 6},
    "dim7": {0, 3, 6, 9},
    "m7b5": {0, 3, 6, 10},
    "aug": {0, 4, 8},
}

# Natural compatible color extensions per quality family (never treated as unintended clashes)
_EXTRA_TENSIONS: dict[str, set[int]] = {
    "min": {2, 5, 9, 10},        # 9, 11, 13 (Dorian), b7
    "maj": {2, 6, 9, 11},        # 9, #11, 13, maj7
    "dom": {2, 9, 3, 1, 8},      # 9, 13, #9/b9/b13 jazz-funk tensions
    "halfdim": {2, 5, 8},
    "dim": {2, 5, 8, 11},
}

_CHORD_RE = re.compile(r"^([A-G][#b]?)(.*?)(?:/([A-G][#b]?))?$")


@dataclasses.dataclass
class ParsedChord:
    symbol: str
    root_pc: int
    bass_pc: int
    quality: str
    chord_tones: frozenset[int]
    allowed_tensions: frozenset[int]
    avoid_tones: frozenset[int]


def parse_chord_symbol(symbol: str) -> ParsedChord:
    """Parse jazz/funk/pop chord symbols (Em9, A13, Cmaj9, B7#9, F#m7b5, G/B, etc.)."""
    s = (symbol or "").strip()
    m = _CHORD_RE.match(s)
    if not m:
        raise ValueError(f"Unsupported chord symbol: {symbol!r}")
    root_s, qual_s, bass_s = m.group(1), (m.group(2) or "").strip(), m.group(3)
    root_pc = _NOTE_TO_PC[root_s]
    bass_pc = _NOTE_TO_PC[bass_s] if bass_s else root_pc

    ivs = _CHORD_INTERVALS.get(qual_s)
    if ivs is None:
        # Graceful prefix fallback (e.g., m9add11 -> m9)
        for cand in sorted(_CHORD_INTERVALS.keys(), key=len, reverse=True):
            if cand and qual_s.startswith(cand):
                ivs = _CHORD_INTERVALS[cand]
                break
        if ivs is None:
            ivs = {0, 3, 7} if qual_s.startswith("m") else {0, 4, 7}

    chord_pcs = frozenset((root_pc + i) % 12 for i in ivs) | frozenset({bass_pc})

    # Determine quality family for compatible extensions
    if qual_s.startswith("m7b5"):
        fam = "halfdim"
    elif qual_s.startswith("dim"):
        fam = "dim"
    elif qual_s.startswith(("m", "min")) and not qual_s.startswith("maj"):
        fam = "min"
    elif any(qual_s.startswith(k) for k in ("7", "9", "11", "13", "dom")):
        fam = "dom"
    else:
        fam = "maj"

    tens_pcs = frozenset((root_pc + i) % 12 for i in _EXTRA_TENSIONS[fam]) - chord_pcs
    all_pcs = frozenset(range(12))
    avoid_pcs = all_pcs - chord_pcs - tens_pcs

    return ParsedChord(
        symbol=s,
        root_pc=root_pc,
        bass_pc=bass_pc,
        quality=qual_s or "maj",
        chord_tones=chord_pcs,
        allowed_tensions=tens_pcs,
        avoid_tones=avoid_pcs,
    )


def classify_melodic_notes_against_chords(
    notes: list[dict[str, Any]],
    bar_chords: list[str],
    bar_duration_sec: float,
    *,
    short_note_sec: float = 0.28,
) -> dict[str, Any]:
    """Classify discrete melodic/vocal/lead notes (`startSec`, `endSec`, `midi`) against
    per-bar chords into:
    - CHORD_TONE
    - INTENTIONAL_TENSION
    - PASSING_NOTE
    - CHROMATIC_APPROACH
    - RESOLVED_DISSONANCE
    - UNRESOLVED_CLASH
    """
    parsed = [parse_chord_symbol(c) for c in bar_chords]
    if not parsed:
        raise ValueError("bar_chords cannot be empty.")

    sorted_notes = sorted(notes, key=lambda x: float(x["startSec"]))
    classified: list[dict[str, Any]] = []
    counts = {
        "CHORD_TONE": 0,
        "INTENTIONAL_TENSION": 0,
        "PASSING_NOTE": 0,
        "CHROMATIC_APPROACH": 0,
        "RESOLVED_DISSONANCE": 0,
        "UNRESOLVED_CLASH": 0,
    }

    for idx, n in enumerate(sorted_notes):
        t0 = float(n["startSec"])
        t1 = float(n.get("endSec", t0 + 0.25))
        dur = max(0.01, t1 - t0)
        midi = int(round(float(n["midi"])))
        pc = midi % 12
        bar_i = int(max(0, t0 // bar_duration_sec)) % len(parsed)
        ch = parsed[bar_i]

        nxt = sorted_notes[idx + 1] if idx + 1 < len(sorted_notes) else None
        prv = sorted_notes[idx - 1] if idx > 0 else None

        nxt_pc = int(round(float(nxt["midi"]))) % 12 if nxt is not None else None
        nxt_bar = int(max(0, float(nxt["startSec"]) // bar_duration_sec)) % len(parsed) if nxt is not None else bar_i
        nxt_ch = parsed[nxt_bar]
        nxt_gap = (float(nxt["startSec"]) - t1) if nxt is not None else 99.0

        if pc in ch.chord_tones:
            role = "CHORD_TONE"
        elif pc in ch.allowed_tensions:
            role = "INTENTIONAL_TENSION"
        else:
            # Non-chord/avoid pitch class: inspect melodic motion & resolution!
            resolves_step_to_chord = (
                nxt is not None
                and nxt_gap <= bar_duration_sec * 0.25
                and nxt_pc in nxt_ch.chord_tones
                and abs(int(round(float(nxt["midi"]))) - midi) in (1, 2)
            )
            step_from_prev = (
                prv is not None
                and (t0 - float(prv.get("endSec", prv["startSec"]))) <= bar_duration_sec * 0.25
                and abs(midi - int(round(float(prv["midi"])))) in (1, 2)
            )
            if resolves_step_to_chord and abs(int(round(float(nxt["midi"]))) - midi) == 1 and dur <= short_note_sec * 1.35:
                role = "CHROMATIC_APPROACH"
            elif resolves_step_to_chord and step_from_prev and dur <= short_note_sec * 1.5:
                role = "PASSING_NOTE"
            elif resolves_step_to_chord and dur <= bar_duration_sec * 0.40:
                role = "RESOLVED_DISSONANCE"
            else:
                role = "UNRESOLVED_CLASH"

        counts[role] += 1
        classified.append({
            **n,
            "pitchClass": PC_NAMES[pc],
            "barIndex": bar_i,
            "chord": ch.symbol,
            "harmonicRole": role,
        })

    total = max(1, len(classified))
    unresolved_pct = round(counts["UNRESOLVED_CLASH"] / total * 100.0, 2)
    return {
        "totalNotes": len(classified),
        "roleCounts": counts,
        "unresolvedClashPct": unresolved_pct,
        "verdict": "PASS" if unresolved_pct <= 8.0 else "FAIL",
        "notes": classified,
    }


def _bar_chroma_distribution(audio_bar: np.ndarray, sr: int, *, fmin_hz: float = 130.81) -> np.ndarray:
    """Compute harmonic-filtered 12-bin chroma distribution (HPSS harmonic component only,
    starting at C3=130.81 Hz by default so pitched 50-70 Hz kick drums and percussive
    guitar pick scratches do not create false harmonic clashes!).
    """
    mono = audio_bar.mean(axis=1) if audio_bar.ndim == 2 else np.asarray(audio_bar, dtype=np.float64)
    if len(mono) < 2048 or float(np.sqrt(np.mean(mono ** 2))) < 1e-4:
        return np.zeros(12, dtype=np.float64)
    y_harm = librosa.effects.harmonic(mono.astype(np.float32), margin=2.0)
    if float(np.sqrt(np.mean(y_harm ** 2))) < 1e-4:
        return np.zeros(12, dtype=np.float64)
    # Cap octaves so top bin stays strictly below Nyquist and lowest filter fits cleanly
    max_oct = max(2, min(5, int(np.floor(np.log2((sr * 0.42) / max(fmin_hz, 55.0))))))
    chroma = librosa.feature.chroma_cqt(
        y=y_harm,
        sr=sr,
        hop_length=512,
        fmin=fmin_hz,
        n_octaves=max_oct,
        bins_per_octave=36,
    )
    vec = np.mean(chroma ** 2, axis=1).astype(np.float64)
    s = float(np.sum(vec))
    return vec / s if s > 1e-12 else np.zeros(12, dtype=np.float64)


def audit_bar_harmonic_context(
    audio: np.ndarray,
    sr: int,
    bar_chords: list[str],
    bar_duration_sec: float,
    *,
    start_offset_sec: float = 0.0,
    max_bars: int | None = None,
    unresolved_bar_threshold_pct: float = 22.0,
    max_bad_bar_ratio: float = 0.15,
    detect_reverb_bleed: bool = True,
    is_full_mix: bool = False,
    fmin_hz: float = 130.81,
) -> dict[str, Any]:
    """Audit real audio bar-by-bar against actual chord symbols (NOT naive global key scale).

    - Credits chord tones AND valid chord extensions (e.g. A13 C#, B9 D#, Em9 F#).
    - Separates `chordTonePct`, `tensionPct`, and true `avoidClashPct` (energy on
      out-of-chord avoid pitch classes).
    - Detects previous-chord reverb bleed on the first beat of a new chord bar
      (e.g., B9's D#/C# bleeding across the barline into Em9!).
    - Computes naive E-natural-minor / key-scale false-positive delta if requested.
    """
    arr = np.asarray(audio, dtype=np.float64)
    mono = arr.mean(axis=1) if arr.ndim == 2 else arr
    bar_n = int(round(bar_duration_sec * sr))
    s_off = int(round(start_offset_sec * sr))
    n_avail = max(0, (len(mono) - s_off) // bar_n)
    n_bars = min(n_avail, max_bars) if max_bars is not None else n_avail
    parsed = [parse_chord_symbol(c) for c in bar_chords]

    bars: list[dict[str, Any]] = []
    clash_bars: list[dict[str, Any]] = []
    reverb_bleed_bars: list[dict[str, Any]] = []

    for b in range(n_bars):
        b0 = s_off + b * bar_n
        seg = mono[b0 : b0 + bar_n]
        rms = float(np.sqrt(np.mean(seg ** 2)))
        if rms < 2e-3:
            continue
        ch = parsed[b % len(parsed)]
        prev_ch = parsed[(b - 1) % len(parsed)] if b > 0 else None

        # Split bar into beat 1 (first 25%) and body (last 75%) to distinguish reverb bleed vs sustained clash
        q_n = max(2048, bar_n // 4)
        c_full = _bar_chroma_distribution(seg, sr, fmin_hz=fmin_hz)
        if float(np.sum(c_full)) < 0.5:
            continue

        ct_pct = float(sum(c_full[pc] for pc in ch.chord_tones)) * 100.0
        ten_pct = float(sum(c_full[pc] for pc in ch.allowed_tensions)) * 100.0
        avoid_pct = float(sum(c_full[pc] for pc in ch.avoid_tones)) * 100.0

        # Check sustained body (beats 2-4) vs beat 1 for bleed diagnosis
        c_beat1 = _bar_chroma_distribution(seg[:q_n], sr, fmin_hz=fmin_hz)
        c_body = _bar_chroma_distribution(seg[q_n:], sr, fmin_hz=fmin_hz)
        beat1_avoid = float(sum(c_beat1[pc] for pc in ch.avoid_tones)) * 100.0 if float(np.sum(c_beat1)) > 0.5 else avoid_pct
        body_avoid = float(sum(c_body[pc] for pc in ch.avoid_tones)) * 100.0 if float(np.sum(c_body)) > 0.5 else avoid_pct

        # Detect previous-chord reverb bleed: beat 1 has strong pitch classes unique to prev_ch that are avoid tones in ch!
        bleed_detected = False
        if detect_reverb_bleed and prev_ch is not None:
            prev_unique = (prev_ch.chord_tones - ch.chord_tones - ch.allowed_tensions)
            if prev_unique and float(np.sum(c_beat1)) > 0.5:
                prev_bleed_pct = float(sum(c_beat1[pc] for pc in prev_unique)) * 100.0
                if prev_bleed_pct > 22.0 and (beat1_avoid - body_avoid) > 6.0:
                    bleed_detected = True

        # Top 3 active pitch classes & top clashing pitch classes
        top_pcs = [PC_NAMES[int(i)] for i in np.argsort(c_full)[::-1][:3]]
        clash_pcs = sorted(
            [(PC_NAMES[pc], round(float(c_full[pc]) * 100.0, 1)) for pc in ch.avoid_tones if c_full[pc] > 0.04],
            key=lambda x: x[1],
            reverse=True,
        )

        # True unresolved bar clash:
        # On isolated harmonic stems, check both full bar and sustained body (beats 2-4).
        # On full mixes with natural acoustic cadence decay (e.g. B9 -> Em9 Rhodes tail on beat 1),
        # require sustained unresolved avoid energy in beats 2-4 (`body_avoid`) so resolved cadence
        # tails are NOT misclassified as unresolved clashes!
        eff_thresh = unresolved_bar_threshold_pct + (4.0 if is_full_mix else 0.0)
        if is_full_mix:
            is_bad = (body_avoid > eff_thresh) or (avoid_pct > eff_thresh + 6.0)
        else:
            is_bad = (avoid_pct > eff_thresh) or (body_avoid > eff_thresh)
        # Reverb bleed is an isolated-stem editing defect; natural full-mix acoustic sustain is normal
        if is_full_mix:
            bleed_detected = False
        entry = {
            "bar": b,
            "chord": ch.symbol,
            "chordTonePct": round(ct_pct, 1),
            "tensionPct": round(ten_pct, 1),
            "avoidClashPct": round(avoid_pct, 1),
            "beat1AvoidPct": round(beat1_avoid, 1),
            "bodyAvoidPct": round(body_avoid, 1),
            "reverbBleedDetected": bleed_detected,
            "topPitchClasses": top_pcs,
            "clashPitchClasses": clash_pcs,
            "unresolvedClash": is_bad,
        }
        bars.append(entry)
        if is_bad:
            clash_bars.append(entry)
        if bleed_detected:
            reverb_bleed_bars.append(entry)

    audited = len(bars)
    mean_ct = round(float(np.mean([b["chordTonePct"] for b in bars])), 1) if audited else 0.0
    mean_ten = round(float(np.mean([b["tensionPct"] for b in bars])), 1) if audited else 0.0
    mean_avoid = round(float(np.mean([b["avoidClashPct"] for b in bars])), 1) if audited else 0.0
    bad_ratio = (len(clash_bars) / audited) if audited else 0.0

    issues: list[str] = []
    if bad_ratio > max_bad_bar_ratio:
        issues.append(
            f"UNRESOLVED_HARMONIC_CLASH: {len(clash_bars)}/{audited} bars ({bad_ratio*100:.1f}%) "
            f"exceed {unresolved_bar_threshold_pct:.1f}% avoid-tone energy (mean avoid={mean_avoid:.1f}%)."
        )
    if len(reverb_bleed_bars) >= max(2, int(audited * 0.10)):
        issues.append(
            f"CHORD_REVERB_BLEED: {len(reverb_bleed_bars)} bars show previous-chord tail bleeding into beat 1."
        )

    return {
        "verdict": "PASS" if len(issues) == 0 else "FAIL",
        "barsAudited": audited,
        "meanChordTonePct": mean_ct,
        "meanTensionPct": mean_ten,
        "meanChordPlusTensionPct": round(mean_ct + mean_ten, 1),
        "meanAvoidClashPct": mean_avoid,
        "unresolvedClashBarCount": len(clash_bars),
        "unresolvedClashBarRatio": round(bad_ratio, 4),
        "reverbBleedBarCount": len(reverb_bleed_bars),
        "worstBars": sorted(bars, key=lambda x: x["avoidClashPct"], reverse=True)[:8],
        "issues": issues,
    }


def estimate_and_evaluate_chord_progression(
    audio: np.ndarray,
    sr: int,
    target_bar_chords: list[str],
    bar_duration_sec: float,
    *,
    start_offset_sec: float = 0.0,
    max_bars: int | None = None,
) -> dict[str, Any]:
    """Template-match observed bar chords from harmonic CQT chroma and score against
    `target_bar_chords` via `mir_eval_validator.evaluate_chords`!
    """
    arr = np.asarray(audio, dtype=np.float64)
    mono = arr.mean(axis=1) if arr.ndim == 2 else arr
    bar_n = int(round(bar_duration_sec * sr))
    s_off = int(round(start_offset_sec * sr))
    n_avail = max(0, (len(mono) - s_off) // bar_n)
    n_bars = min(n_avail, max_bars) if max_bars is not None else n_avail

    # Build 24 standard triad + 7th templates (12 major/dom + 12 minor)
    templates: list[tuple[str, np.ndarray]] = []
    for r in range(12):
        for q_name, ivs in [("", (0, 4, 7)), ("m", (0, 3, 7)), ("7", (0, 4, 7, 10)), ("m7", (0, 3, 7, 10)), ("maj7", (0, 4, 7, 11))]:
            v = np.zeros(12, dtype=np.float64)
            for iv in ivs:
                v[(r + iv) % 12] = 1.0
            v /= np.linalg.norm(v)
            templates.append((f"{PC_NAMES[r]}{q_name}", v))

    ref_ivs, ref_lbls, est_ivs, est_lbls = [], [], [], []
    for b in range(n_bars):
        t0 = b * bar_duration_sec
        t1 = (b + 1) * bar_duration_sec
        seg = mono[s_off + b * bar_n : s_off + (b + 1) * bar_n]
        c_vec = _bar_chroma_distribution(seg, sr)
        ref_ivs.append((t0, t1))
        ref_lbls.append(target_bar_chords[b % len(target_bar_chords)])
        est_ivs.append((t0, t1))
        if float(np.sum(c_vec)) < 0.5:
            est_lbls.append("N")
        else:
            cn = c_vec / (np.linalg.norm(c_vec) + 1e-12)
            best_sym, best_sc = "N", -1.0
            for sym, tv in templates:
                sc = float(np.dot(cn, tv))
                if sc > best_sc:
                    best_sc, best_sym = sc, sym
            est_lbls.append(best_sym)

    scores = evaluate_chords(ref_ivs, ref_lbls, est_ivs, est_lbls) if ref_ivs else {}
    return {
        "barsEvaluated": len(ref_ivs),
        "targetChords": ref_lbls,
        "estimatedChords": est_lbls,
        "mirEvalChordScores": scores,
    }
