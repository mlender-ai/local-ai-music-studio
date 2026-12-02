"""Phase 05.9 Section 05 — Performance Development Engine.

Evolves an extracted `GuitarPerformanceIR` & `DrumPerformanceIR` musically while
preserving the original riff identity, key, and human microtiming/expression:
  1. Rhythmic variation (syncopated anticipation on Bar 3-4 accents)
  2. Accent sculpting & dynamics arc (intro punch -> verse pullback -> climax surge)
  3. Density reduction & deliberate musical rests (Bars 5-6 Verse pocket clearance)
  4. Chord-aware harmonic pitch variation (rock upper-voice double-stops on Bars 7-8)
  5. Expressive string bending & vibrato enhancement (climax phrase singing bends)
  6. Targeted phrase replacement (Bar 6 turnaround motif variation)
  7. Drum fill-in variation (Bar 4 & Bar 8 snare/tom fill-ins preserving ghost-note pocket)
"""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Tuple

import librosa

from .schema import (
    DrumHitEvent,
    DrumPerformanceIR,
    GuitarNoteEvent,
    GuitarPerformanceIR,
    PitchBendPoint,
    VibratoProfile,
)

# G major / E minor rock diatonic pitch classes (G, A, B, C, D, E, F#)
G_ROCK_PCS = (7, 9, 11, 0, 2, 4, 6)


def _nearest_harmony_interval(midi_pitch: int, prefer_interval: int = 7) -> int:
    """Return a chord-safe rock double-stop harmony pitch (4th, 5th, or diatonic 3rd above)."""
    cand = midi_pitch + prefer_interval
    if cand % 12 in G_ROCK_PCS:
        return cand
    for alt in (7, 5, 4, 3, 12):
        c2 = midi_pitch + alt
        if c2 % 12 in G_ROCK_PCS:
            return c2
    return midi_pitch + 7


def develop_guitar_performance(ir: GuitarPerformanceIR) -> Tuple[GuitarPerformanceIR, Dict[str, Any]]:
    """Develop an extracted `GuitarPerformanceIR` while keeping original identity intact."""
    dev = copy.deepcopy(ir)
    beat_sec = 60.0 / max(dev.bpm, 60.0)
    sixteenth = beat_sec / 4.0

    ops_log: Dict[str, Any] = {
        "bars_1_2_anchor_preserved": 0,
        "bars_3_4_rhythmic_anticipation_and_accents": 0,
        "bars_5_6_density_pruned_for_rests": 0,
        "bar_6_phrase_turnaround_replaced": 0,
        "bars_7_8_chord_aware_double_stops_added": 0,
        "bars_7_8_bends_and_vibrato_enhanced": 0,
    }

    kept_notes: List[GuitarNoteEvent] = []
    added_notes: List[GuitarNoteEvent] = []

    for note in dev.notes:
        b = note.bar_index
        # Bars 0-1 (Bars 1-2 musical): Preserve iconic YuE2 motif verbatim as identity anchor!
        if b <= 1:
            ops_log["bars_1_2_anchor_preserved"] += 1
            kept_notes.append(note)
            continue

        # Bars 2-3 (Bars 3-4 musical): Rhythmic variation (subtle 16th-note syncopated push on strong accents) + accent boost
        if b in (2, 3):
            if note.accent_score >= 1.15 and 0.4 < note.beat_position < 3.4:
                shift = -sixteenth * 0.45  # push slightly forward into syncopated rock anticipation
                note.onset_sec = round(max(0.0, note.onset_sec + shift), 4)
                note.offset_sec = round(max(note.onset_sec + 0.05, note.offset_sec + shift), 4)
                note.velocity = round(min(1.0, note.velocity * 1.12), 3)
                note.role_tag = "developed_variation"
                ops_log["bars_3_4_rhythmic_anticipation_and_accents"] += 1
            kept_notes.append(note)
            continue

        # Bars 4-5 (Bars 5-6 musical — Verse 1): Reduce density + open deliberate rests for vocals!
        if b in (4, 5):
            # Prune low-velocity filler notes on weak subdivisions to create breathing room & rests
            if note.velocity < 0.62 and (note.beat_position % 1.0) > 0.2:
                ops_log["bars_5_6_density_pruned_for_rests"] += 1
                continue
            # Bar 5 (musical Bar 6) beats 2.5-4.0: targeted phrase turnaround replacement (palm-muted climb)
            if b == 5 and note.beat_position >= 2.5:
                note.is_palm_muted = True
                note.muting_score = max(note.muting_score, 0.72)
                note.duration_sec = round(min(note.duration_sec, 0.16), 4)
                note.offset_sec = round(note.onset_sec + note.duration_sec, 4)
                note.velocity = round(min(1.0, note.velocity * 1.08), 3)
                note.role_tag = "developed_variation"
                ops_log["bar_6_phrase_turnaround_replaced"] += 1
            kept_notes.append(note)
            continue

        # Bars 6-7+ (Bars 7-8 musical — Climax): Chord-aware double-stops + expressive singing bends & wide vibrato!
        if b >= 6:
            note.velocity = round(min(1.0, note.velocity * 1.15), 3)
            # Enhance bends & vibrato on sustained climax notes (>= 0.18s)
            if note.duration_sec >= 0.18 and not note.is_palm_muted:
                if note.pitch_bend_curve:
                    for pt in note.pitch_bend_curve:
                        pt.cents = round(max(-250.0, min(250.0, pt.cents * 1.35)), 1)
                else:
                    # Expressive half-step-to-full-step singing bend into pitch peak
                    note.pitch_bend_curve = [
                        PitchBendPoint(offset_sec=0.0, cents=-35.0),
                        PitchBendPoint(offset_sec=round(note.duration_sec * 0.30, 4), cents=110.0),
                        PitchBendPoint(offset_sec=round(note.duration_sec * 0.72, 4), cents=185.0),
                        PitchBendPoint(offset_sec=round(note.duration_sec * 0.95, 4), cents=165.0),
                    ]
                note.vibrato = VibratoProfile(
                    rate_hz=round(note.vibrato.rate_hz if note.vibrato.detected else 5.6, 2),
                    depth_cents=round(max(note.vibrato.depth_cents * 1.25, 42.0), 1),
                    onset_delay_sec=round(min(0.09, note.duration_sec * 0.25), 3),
                    detected=True,
                )
                note.role_tag = "developed_variation"
                ops_log["bars_7_8_bends_and_vibrato_enhanced"] += 1

            kept_notes.append(note)

            # Add chord-aware rock double-stop voice on accented notes (preserves original microtiming!)
            if note.accent_score >= 1.10 and note.midi_pitch <= 74 and len(added_notes) < 18:
                harm_midi = _nearest_harmony_interval(note.midi_pitch, prefer_interval=7)
                ds = copy.deepcopy(note)
                ds.note_id = f"{note.note_id}_ds"
                ds.midi_pitch = harm_midi
                ds.pitch_hz = round(float(librosa.midi_to_hz(harm_midi)), 2)
                ds.onset_sec = round(note.onset_sec + 0.008, 4)  # realistic 8ms pick-strum stagger
                ds.velocity = round(note.velocity * 0.78, 3)
                ds.role_tag = "developed_double_stop"
                added_notes.append(ds)
                ops_log["bars_7_8_chord_aware_double_stops_added"] += 1

    dev.notes = sorted(kept_notes + added_notes, key=lambda n: (n.onset_sec, n.midi_pitch))
    dev.summary_stats = {
        **dev.summary_stats,
        "developed_total_notes": len(dev.notes),
        "development_operations": ops_log,
    }
    return dev, ops_log


def develop_drum_performance(ir: DrumPerformanceIR) -> Tuple[DrumPerformanceIR, Dict[str, Any]]:
    """Develop DrumPerformanceIR by adding expressive Bar 4 & Bar 8 fill-in variations while preserving groove pocket."""
    dev = copy.deepcopy(ir)
    beat_sec = 60.0 / max(dev.bpm, 60.0)
    fill_added = 0

    if len(dev.beat_times_sec) >= 16:
        # Insert crisp rock snare/tom fill-in on final beat of Bar 4 (beat 15->16) & Bar 8 (beat 31->32)
        for fill_bar, beat_idx in ((3, 15), (7, 31)):
            if beat_idx < len(dev.beat_times_sec):
                t_base = dev.beat_times_sec[beat_idx]
                # Remove sparse hihat hits during fill beat for realistic 4-limb drummer physics
                dev.hits = [
                    h
                    for h in dev.hits
                    if not (h.drum_class == "hihat" and t_base - 0.03 <= h.onset_sec <= t_base + beat_sec)
                ]
                pattern = [
                    ("snare", 0.00, 0.72),
                    ("snare", 0.25, 0.84),
                    ("tom", 0.50, 0.88),
                    ("tom", 0.75, 0.94),
                ]
                for step_i, (cls, frac, vel) in enumerate(pattern):
                    t_hit = t_base + frac * beat_sec + (dev.groove_pocket.snare_mean_layback_ms / 1000.0) * 0.5
                    dev.hits.append(
                        DrumHitEvent(
                            hit_id=f"dfill_{fill_bar}_{step_i}",
                            drum_class=cls,
                            onset_sec=round(t_hit, 4),
                            velocity=vel,
                            peak_dbfs=-6.0,
                            is_ghost_note=False,
                            microtiming_ms=round(dev.groove_pocket.snare_mean_layback_ms * 0.5, 2),
                            bar_index=fill_bar,
                            beat_position=round(3.0 + frac, 3),
                            is_fill_in=True,
                        )
                    )
                    fill_added += 1

    dev.hits.sort(key=lambda h: h.onset_sec)
    ops = {"drum_fill_hits_added": fill_added, "groove_pocket_preserved": True}
    dev.summary_stats = {**dev.summary_stats, "development_operations": ops}
    return dev, ops
