"""Phase 06.2 Section 7.2 — Independent Music Intelligence Evaluation Layer via mir_eval 0.8.2.

Strictly an independent dev/evaluation layer (never replaces analyzers or generation models).
Evaluates Beat F1, Beat Continuity (CMLc/CMLt/AMLc/AMLt), Duration-Weighted Chord Accuracy
(respecting chord order, bar duration, and timestamp alignment — not just symbol set overlap),
and Melody transcription metrics.
"""

from __future__ import annotations

import re
from typing import Any

import mir_eval
import numpy as np

# Map analyzer / jazz-funk chord notation (e.g. Am9, D9, Fmaj7, G13, Dm7b5, Ebaug, Dbdim)
# to standard Harte notation accepted by mir_eval.chord (root:quality/bass).
_CHORD_PARSE_RE = re.compile(r"^([A-G])([#b]?)(.*?)(?:/([A-G][#b]?))?$")

_QUALITY_TO_HARTE: dict[str, str] = {
    "": "maj",
    "maj": "maj",
    "M": "maj",
    "m": "min",
    "min": "min",
    "-": "min",
    "7": "7",
    "dom7": "7",
    "maj7": "maj7",
    "M7": "maj7",
    "m7": "min7",
    "min7": "min7",
    "-7": "min7",
    "9": "9",
    "dom9": "9",
    "maj9": "maj9",
    "M9": "maj9",
    "m9": "min9",
    "min9": "min9",
    "-9": "min9",
    "11": "11",
    "m11": "min11",
    "13": "13",
    "maj13": "maj13",
    "m13": "min13",
    "6": "maj6",
    "maj6": "maj6",
    "m6": "min6",
    "min6": "min6",
    "dim": "dim",
    "dim7": "dim7",
    "m7b5": "hdim7",
    "hdim7": "hdim7",
    "aug": "aug",
    "sus2": "sus2",
    "sus4": "sus4",
    "7sus4": "7(4)",
    "5": "5",
}


def to_harte_chord(symbol: str) -> tuple[str, bool]:
    """Convert analyzer chord symbol into mir_eval Harte label. Returns (harte_label, supported)."""
    s = (symbol or "").strip()
    if not s or s.upper() in ("N", "N.C.", "NC", "NONE"):
        return "N", True
    if ":" in s:
        # Already Harte format; validate directly
        try:
            mir_eval.chord.validate_chord_label(s)
            return s, True
        except Exception:
            return "N", False
    m = _CHORD_PARSE_RE.match(s)
    if not m:
        return "N", False
    root = m.group(1) + (m.group(2) or "")
    qual_raw = (m.group(3) or "").strip()
    bass = m.group(4)

    harte_qual = _QUALITY_TO_HARTE.get(qual_raw)
    if harte_qual is None:
        return "N", False

    # Note: mir_eval Harte bass uses scale degree or inversion; keep root:quality cleanly and record bass separately if needed
    candidate = f"{root}:{harte_qual}"
    try:
        mir_eval.chord.validate_chord_label(candidate)
        return candidate, True
    except Exception:
        # Fallback for extensions like 13 -> 9 -> 7 if strict validator rejects
        for fb in ("9", "7", "maj", "min"):
            fb_cand = f"{root}:{fb}"
            try:
                mir_eval.chord.validate_chord_label(fb_cand)
                return fb_cand, False
            except Exception:
                continue
        return "N", False


def evaluate_beats(
    ref_beats_sec: list[float] | np.ndarray,
    est_beats_sec: list[float] | np.ndarray,
    *,
    f_measure_window_sec: float = 0.07,
) -> dict[str, Any]:
    """Evaluate beat grid with mir_eval.beat (F-measure + CML/AML continuity)."""
    ref = np.asarray(ref_beats_sec, dtype=np.float64)
    est = np.asarray(est_beats_sec, dtype=np.float64)
    ref = np.sort(ref[ref >= 0.0])
    est = np.sort(est[est >= 0.0])

    if len(ref) < 2 or len(est) < 2:
        return {
            "mirEvalVersion": mir_eval.__version__,
            "fMeasureWindowSec": f_measure_window_sec,
            "fMeasure": 0.0,
            "cmlc": 0.0,
            "cmlt": 0.0,
            "amlc": 0.0,
            "amlt": 0.0,
            "refBeatCount": int(len(ref)),
            "estBeatCount": int(len(est)),
        }

    f1 = float(mir_eval.beat.f_measure(ref, est, f_measure_threshold=f_measure_window_sec))
    cmlc, cmlt, amlc, amlt = mir_eval.beat.continuity(ref, est)
    return {
        "mirEvalVersion": mir_eval.__version__,
        "fMeasureWindowSec": f_measure_window_sec,
        "fMeasure": round(f1, 4),
        "cmlc": round(float(cmlc), 4),
        "cmlt": round(float(cmlt), 4),
        "amlc": round(float(amlc), 4),
        "amlt": round(float(amlt), 4),
        "refBeatCount": int(len(ref)),
        "estBeatCount": int(len(est)),
    }


def evaluate_chords(
    ref_intervals: list[tuple[float, float]] | np.ndarray,
    ref_labels: list[str],
    est_intervals: list[tuple[float, float]] | np.ndarray,
    est_labels: list[str],
) -> dict[str, Any]:
    """Evaluate duration-weighted chord timeline accuracy with mir_eval.chord."""
    ref_iv = np.asarray(ref_intervals, dtype=np.float64).reshape(-1, 2)
    est_iv = np.asarray(est_intervals, dtype=np.float64).reshape(-1, 2)

    unsupported_symbols: list[str] = []
    ref_harte: list[str] = []
    for lbl in ref_labels:
        h, ok = to_harte_chord(lbl)
        if not ok:
            unsupported_symbols.append(lbl)
        ref_harte.append(h)

    est_harte: list[str] = []
    for lbl in est_labels:
        h, ok = to_harte_chord(lbl)
        if not ok:
            unsupported_symbols.append(lbl)
        est_harte.append(h)

    scores = mir_eval.chord.evaluate(ref_iv, ref_harte, est_iv, est_harte)
    return {
        "mirEvalVersion": mir_eval.__version__,
        "root": round(float(scores["root"]), 4),
        "thirds": round(float(scores["thirds"]), 4),
        "triads": round(float(scores["triads"]), 4),
        "tetrads": round(float(scores["tetrads"]), 4),
        "majmin": round(float(scores["majmin"]), 4),
        "sevenths": round(float(scores["sevenths"]), 4),
        "mirex": round(float(scores["mirex"]), 4),
        "overseg": round(float(scores["overseg"]), 4),
        "underseg": round(float(scores["underseg"]), 4),
        "seg": round(float(scores["seg"]), 4),
        "unsupportedSymbols": sorted(set(unsupported_symbols)),
        "refCount": len(ref_harte),
        "estCount": len(est_harte),
    }


def evaluate_melody(
    ref_times: list[float] | np.ndarray,
    ref_freqs_hz: list[float] | np.ndarray,
    est_times: list[float] | np.ndarray,
    est_freqs_hz: list[float] | np.ndarray,
) -> dict[str, Any]:
    """Evaluate melody pitch & voicing accuracy using mir_eval.melody."""
    scores = mir_eval.melody.evaluate(
        np.asarray(ref_times, dtype=np.float64),
        np.asarray(ref_freqs_hz, dtype=np.float64),
        np.asarray(est_times, dtype=np.float64),
        np.asarray(est_freqs_hz, dtype=np.float64),
    )
    return {
        "mirEvalVersion": mir_eval.__version__,
        "voicingRecall": round(float(scores["Voicing Recall"]), 4),
        "voicingFalseAlarm": round(float(scores["Voicing False Alarm"]), 4),
        "rawPitchAccuracy": round(float(scores["Raw Pitch Accuracy"]), 4),
        "rawChromaAccuracy": round(float(scores["Raw Chroma Accuracy"]), 4),
        "overallAccuracy": round(float(scores["Overall Accuracy"]), 4),
    }
