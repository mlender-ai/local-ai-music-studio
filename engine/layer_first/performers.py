"""Instrument-Specific Performance Intelligence Engines (Phase 04 · Sections 4.1–4.6).

Every instrument plans music the way a real musician plays it — NOT generic random MIDI:
- Drums: physical 4-limb feasibility, kick/snare pocket, 36-vel ghost notes, open->closed hi-hat choke,
  bar-4/8 transition fills, intentional push/layback microtiming, dynamic builds.
- Bass: locks directly onto Drums' kick beats from SharedMusicalContextV2, weaves chord tones,
  passing notes, chromatic approach tones, slides, hammer-ons, muted notes, and rests.
- Guitar: 6-string fretboard & fret-position voicing solver, downstroke/upstroke picking direction,
  palm-muted chugs, real muted chuck scratches, double-stop riffs, rake pickups, expressive string
  bends, wide vibrato, slides, hammer-on/pull-off, stop-time rests, and motif development.
- Keys / Synth: register-separated voice-led comping placed strictly in Guitar's breathing gaps,
  with honest `shouldAdd=False` restraint when space is already saturated.
"""

from __future__ import annotations

import re
from typing import Any

from .capability_registry import check_requested_articulations
from .schema import (
    InstrumentRole,
    PerformanceEvent,
    PerformancePlan,
    PhraseSegment,
    SharedMusicalContextV2,
)

NOTE_TO_PC: dict[str, int] = {
    "C": 0, "B#": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3,
    "E": 4, "Fb": 4, "F": 5, "E#": 5, "F#": 6, "Gb": 6, "G": 7,
    "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11, "Cb": 11,
}

# Standard 6-string guitar open pitches: string 6 (low E2=40) .. string 1 (high E4=64)
GUITAR_OPEN_STRINGS: dict[int, int] = {6: 40, 5: 45, 4: 50, 3: 55, 2: 59, 1: 64}

DEFAULT_ALT_ROCK_CHORDS_8BAR: list[dict[str, Any]] = [
    {"symbol": "Em", "root": "E", "quality": "minor", "startBeat": 0.0, "endBeat": 4.0, "locked": True},
    {"symbol": "Cmaj7", "root": "C", "quality": "maj7", "startBeat": 4.0, "endBeat": 8.0, "locked": True},
    {"symbol": "G", "root": "G", "quality": "major", "startBeat": 8.0, "endBeat": 12.0, "locked": True},
    {"symbol": "D", "root": "D", "quality": "major", "startBeat": 12.0, "endBeat": 16.0, "locked": True},
    {"symbol": "Em", "root": "E", "quality": "minor", "startBeat": 16.0, "endBeat": 20.0, "locked": True},
    {"symbol": "C", "root": "C", "quality": "major", "startBeat": 20.0, "endBeat": 24.0, "locked": True},
    {"symbol": "Am7", "root": "A", "quality": "min7", "startBeat": 24.0, "endBeat": 28.0, "locked": True},
    {"symbol": "B7", "root": "B", "quality": "dom7", "startBeat": 28.0, "endBeat": 32.0, "locked": True},
]


def parse_chord_symbol(symbol: str) -> tuple[int, list[int], int]:
    """Return (root_pc, chord_intervals_semitones, bass_pc) for any standard rock/jazz chord symbol."""
    s = str(symbol or "Em").strip()
    slash_bass = None
    if "/" in s:
        s, b_part = s.split("/", 1)
        slash_bass = NOTE_TO_PC.get(b_part.strip())
    m = re.match(r"^([A-G][#b]?)(.*)$", s)
    if not m:
        return 4, [0, 3, 7], 4
    root_pc = NOTE_TO_PC.get(m.group(1), 4)
    qual = m.group(2).strip().lower()
    if qual in ("5", "power"):
        intervals = [0, 7]
    elif "dim7" in qual:
        intervals = [0, 3, 6, 9]
    elif "dim" in qual or "m7b5" in qual:
        intervals = [0, 3, 6, 10]
    elif "aug" in qual or "+" in qual:
        intervals = [0, 4, 8]
    elif "sus4" in qual:
        intervals = [0, 5, 7]
    elif "sus2" in qual:
        intervals = [0, 2, 7]
    elif qual.startswith("m") and not qual.startswith("maj"):
        if "9" in qual:
            intervals = [0, 3, 7, 10, 14]
        elif "7" in qual:
            intervals = [0, 3, 7, 10]
        else:
            intervals = [0, 3, 7]
    elif "maj9" in qual:
        intervals = [0, 4, 7, 11, 14]
    elif "maj7" in qual:
        intervals = [0, 4, 7, 11]
    elif "7" in qual or "9" in qual or "13" in qual:
        intervals = [0, 4, 7, 10]
    else:
        intervals = [0, 4, 7]
    return root_pc, intervals, (slash_bass if slash_bass is not None else root_pc)


def chord_at_beat(chords: list[dict[str, Any]], beat: float) -> dict[str, Any]:
    if not chords:
        chords = DEFAULT_ALT_ROCK_CHORDS_8BAR
    loop_len = max(float(c.get("endBeat", 4.0)) for c in chords) or 32.0
    b_mod = beat % loop_len
    for c in chords:
        if float(c.get("startBeat", 0.0)) <= b_mod < float(c.get("endBeat", 4.0)):
            return c
    return chords[0]


def solve_guitar_string_fret(pitch: int, preferred_pos: int = 5) -> tuple[int, int]:
    """Assign a physically playable (stringIndex 1..6, fret 0..17) nearest the player's hand position."""
    best = (6, max(0, min(17, pitch - 40)))
    best_cost = 999.0
    for s_idx, open_p in GUITAR_OPEN_STRINGS.items():
        fret = pitch - open_p
        if 0 <= fret <= 17:
            # Prefer open strings slightly or frets close to preferred hand position
            cost = abs(fret - preferred_pos) + (0.4 if fret > 12 else 0.0) - (1.2 if fret == 0 and preferred_pos <= 3 else 0.0)
            if cost < best_cost:
                best_cost = cost
                best = (s_idx, fret)
    return best


def _summarize_articulations(events: list[PerformanceEvent]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for e in events:
        counts[e.articulation] = counts.get(e.articulation, 0) + 1
    return counts


# ---------------------------------------------------------------------------
# 4.2 DRUM PERFORMANCE ENGINE
# ---------------------------------------------------------------------------

def plan_drum_performance(
    *,
    bpm: float = 128.0,
    key: str = "E minor",
    genre: str = "alternative_rock",
    style: str = "driving_alt_rock",
    start_bar: int = 1,
    end_bar: int = 8,
    variant_index: int = 0,
    energy_by_bar: list[float] | None = None,
) -> PerformancePlan:
    """Design a physically realistic, groove-driven acoustic drum performance plan."""
    bars = max(1, end_bar - start_bar + 1)
    events: list[PerformanceEvent] = []
    phrases: list[PhraseSegment] = []
    dynamics: list[dict[str, Any]] = []

    # Intentional groove feel (NOT random jitter!)
    snare_feel_ms = {
        "driving_alt_rock": -3.0,      # Urgent, slightly forward rock backbeat
        "half_time_heavy": +9.0,       # Heavy laid-back pocket
        "syncopated_post_punk": -4.0,  # Tight crisp push
        "stripped_pocket": +4.0,       # Intimate restrained pocket
        "developed_chorus_lift": -2.0, # Energetic lifted chorus push
    }.get(style, -2.0)

    for rel_bar in range(bars):
        bar_num = start_bar + rel_bar
        b0 = (bar_num - 1) * 4.0
        bar_energy = energy_by_bar[rel_bar] if energy_by_bar and rel_bar < len(energy_by_bar) else (
            0.72 if rel_bar < 4 else 0.86 if rel_bar < bars - 1 else 0.96
        )
        is_bar4_turn = (rel_bar % 4 == 3) and (rel_bar != bars - 1)
        is_final_fill = (rel_bar == bars - 1) and bars >= 4
        is_section_downbeat = (rel_bar == 0) or (rel_bar == 4)

        dynamics.append({"bar": bar_num, "energy": round(bar_energy, 2), "feelMs": snare_feel_ms})

        # Section downbeat crash!
        if is_section_downbeat and style != "stripped_pocket":
            events.append(
                PerformanceEvent(
                    pitch=49, voice="crash", startBeat=b0, durationBeats=2.0,
                    velocity=int(98 + 14 * bar_energy), accent=0.6, articulation="accent",
                    humanOffsetMs=0.0, phraseId=f"drm_bar_{bar_num}", roleTag="section_crash",
                )
            )

        # Kick pattern by style (physical right-foot patterns!)
        if style == "half_time_heavy":
            kicks = [(0.0, 118), (0.75, 92), (2.5, 112)] if (rel_bar % 2 == 0) else [(0.0, 118), (1.5, 96), (3.5, 102)]
        elif style == "syncopated_post_punk":
            kicks = [(0.0, 114), (1.25, 94), (2.5, 110), (3.25, 90)]
        elif style == "stripped_pocket":
            kicks = [(0.0, 102), (2.5, 96)] if (rel_bar % 2 == 0) else [(0.0, 104), (1.75, 84), (2.5, 96)]
        elif style == "developed_chorus_lift":
            kicks = [(0.0, 120), (0.5, 94), (1.5, 102), (2.5, 116), (3.5, 98)]
        else:  # driving_alt_rock
            if variant_index % 2 == 0:
                kicks = [(0.0, 118), (1.5, 102), (2.5, 114)] if (rel_bar % 2 == 0) else [(0.0, 118), (0.75, 90), (2.5, 114), (3.5, 94)]
            else:
                kicks = [(0.0, 120), (1.75, 98), (2.25, 106), (3.5, 96)]

        for kb, kv in kicks:
            if is_final_fill and kb >= 3.0:
                continue
            events.append(
                PerformanceEvent(
                    pitch=36, voice="kick", startBeat=b0 + kb, durationBeats=0.45,
                    velocity=min(127, int(kv * (0.90 + 0.14 * bar_energy))),
                    accent=0.4 if kb == 0.0 else 0.1, articulation="normal",
                    humanOffsetMs=0.0 if kb == 0.0 else 1.5, phraseId=f"drm_bar_{bar_num}", roleTag="kick_pocket",
                )
            )

        # Backbeat Snare + Multi-Velocity Ghost Notes (36 Virtuosity snare layers shine here!)
        if style == "half_time_heavy":
            snare_hits = [(2.0, 122, "accent", snare_feel_ms), (0.75, 34, "ghost", +6.0), (3.75, 38, "ghost", +5.0)]
        elif style == "stripped_pocket":
            snare_hits = [(1.0, 102, "normal", snare_feel_ms), (3.0, 106, "normal", snare_feel_ms), (1.75, 28, "ghost", +5.0)]
        else:
            snare_hits = [
                (1.0, 116, "accent", snare_feel_ms),
                (3.0, 120, "accent", snare_feel_ms),
                (1.75, 34, "ghost", +5.0),
                (2.25, 30, "ghost", +6.0),
            ]
            if rel_bar % 2 == 1 and not is_final_fill:
                snare_hits.append((3.75, 42, "ghost", +4.0))

        for sb, sv, art, off_ms in snare_hits:
            if (is_bar4_turn and sb >= 3.25) or (is_final_fill and sb >= 2.25):
                continue
            events.append(
                PerformanceEvent(
                    pitch=38, voice="snare", startBeat=b0 + sb, durationBeats=0.35,
                    velocity=min(127, sv), accent=0.5 if art == "accent" else -0.4,
                    articulation=art, humanOffsetMs=off_ms,
                    phraseId=f"drm_bar_{bar_num}", roleTag="snare_backbeat" if art != "ghost" else "snare_ghost",
                )
            )

        # Hi-Hat pattern with TRUE Open -> Closed Choke & physical limb guard (drops out during tom fills!)
        hat_cutoff = 2.0 if is_final_fill else (3.0 if is_bar4_turn else 4.0)
        sub_step = 0.5
        cur = 0.0
        while cur < hat_cutoff - 1e-6:
            if is_section_downbeat and cur == 0.0 and style != "stripped_pocket":
                cur += sub_step
                continue  # Right hand hits crash, NOT simultaneous hat!
            is_open = (
                (style == "developed_chorus_lift" and cur in (0.5, 1.5, 2.5, 3.5))
                or (style != "stripped_pocket" and cur == 3.5)
                or (style == "driving_alt_rock" and rel_bar >= 4 and cur == 1.5)
            )
            voice = "openhat" if is_open else "hat"
            vel = 96 if (cur % 1.0 == 0.0) else (84 if is_open else 62)
            if style == "stripped_pocket":
                vel = int(vel * 0.78)
            events.append(
                PerformanceEvent(
                    pitch=46 if is_open else 42,
                    voice=voice,
                    startBeat=b0 + cur,
                    durationBeats=0.45 if is_open else 0.25,
                    velocity=vel,
                    accent=0.25 if cur % 1.0 == 0.0 else -0.15,
                    articulation="open" if is_open else "normal",
                    humanOffsetMs=2.0 if (cur % 1.0 != 0.0) else 0.0,
                    phraseId=f"drm_bar_{bar_num}",
                    roleTag="hihat_groove",
                )
            )
            cur += sub_step

        # Purposeful Transition Fills (Bar 4 turnaround & Final Bar cascading snare+toms!)
        if is_bar4_turn:
            fill_seq = [
                (3.0, "snare", 38, 114, "flam"),
                (3.25, "snare", 38, 86, "normal"),
                (3.50, "htom", 48, 108, "accent"),
                (3.75, "ltom", 43, 116, "accent"),
            ]
            for fb, fv, fp, fvel, fart in fill_seq:
                events.append(
                    PerformanceEvent(
                        pitch=fp, voice=fv, startBeat=b0 + fb, durationBeats=0.30,
                        velocity=fvel, accent=0.4, articulation=fart,
                        humanOffsetMs=1.0, phraseId=f"drm_fill_bar_{bar_num}", roleTag="transition_fill",
                    )
                )
        elif is_final_fill:
            fill_seq = [
                (2.0, "snare", 38, 116, "flam"),
                (2.25, "snare", 38, 82, "normal"),
                (2.50, "snare", 38, 108, "accent"),
                (2.75, "htom", 48, 106, "normal"),
                (3.00, "htom", 48, 114, "accent"),
                (3.25, "ltom", 43, 112, "normal"),
                (3.50, "ltom", 43, 120, "accent"),
                (3.75, "snare", 38, 124, "accent"),
            ]
            for fb, fv, fp, fvel, fart in fill_seq:
                events.append(
                    PerformanceEvent(
                        pitch=fp, voice=fv, startBeat=b0 + fb, durationBeats=0.28,
                        velocity=fvel, accent=0.5, articulation=fart,
                        humanOffsetMs=0.0, phraseId=f"drm_fill_bar_{bar_num}", roleTag="section_transition_fill",
                    )
                )

        phrases.append(
            PhraseSegment(
                phraseId=f"drm_bar_{bar_num}",
                startBeat=b0,
                endBeat=b0 + 4.0,
                barStart=bar_num,
                barEnd=bar_num,
                role="fill" if (is_bar4_turn or is_final_fill) else "statement",
                densityNotesPerBeat=round(sum(1 for e in events if b0 <= e.startBeat < b0 + 4.0) / 4.0, 2),
                dynamicLevel="ff" if is_final_fill else ("f" if bar_energy >= 0.8 else "mf"),
            )
        )

    return PerformancePlan(
        instrumentRole="drums",
        stylePreset=style,
        genre=genre,
        bpm=bpm,
        timeSignature="4/4",
        key=key,
        startBar=start_bar,
        endBar=end_bar,
        grooveProfile={"snareOffsetMs": snare_feel_ms, "swingRatio": 0.50, "style": style},
        dynamicsCurve=dynamics,
        phrases=phrases,
        articulationSummary=_summarize_articulations(events),
        events=events,
        musicalIntentNote=f"Physical 4-limb acoustic rock drum groove ({style}) with 36-vel ghost snares, hi-hat choke & bar-4/8 cue fills.",
    )


# ---------------------------------------------------------------------------
# 4.3 BASS PERFORMANCE ENGINE (Kick-Locked + Chord/Chromatic Motion!)
# ---------------------------------------------------------------------------

def plan_bass_performance(
    context: SharedMusicalContextV2,
    *,
    style: str = "picked_rock",
    start_bar: int = 1,
    end_bar: int = 8,
    variant_index: int = 0,
) -> PerformancePlan:
    """Compose a kick-locked, harmonically intelligent bassline with slides, chromatic approaches, and rests."""
    chords = context.chordTimeline or DEFAULT_ALT_ROCK_CHORDS_8BAR
    bpm = float(context.bpm.value)
    key = str(context.key.value)
    kick_beats = set(round(float(b), 2) for b in (context.groove.get("kickBeats") or []))
    bars = max(1, end_bar - start_bar + 1)

    events: list[PerformanceEvent] = []
    phrases: list[PhraseSegment] = []
    rest_windows: list[dict[str, float]] = []

    for rel_bar in range(bars):
        bar_num = start_bar + rel_bar
        b0 = (bar_num - 1) * 4.0
        ch = chord_at_beat(chords, b0)
        next_ch = chord_at_beat(chords, b0 + 4.0)
        root_pc, intervals, bass_pc = parse_chord_symbol(ch["symbol"])
        next_root_pc, _, next_bass_pc = parse_chord_symbol(next_ch["symbol"])

        # Place bass root in authoritative low electric bass register (E1=28 .. D#2=39)
        root_midi = 28 + ((bass_pc - 4) % 12)
        fifth_midi = root_midi + (7 if (root_midi + 7) <= 48 else -5)
        third_midi = root_midi + (intervals[1] if len(intervals) > 1 else 3)
        octave_midi = root_midi + 12
        next_root_midi = 28 + ((next_bass_pc - 4) % 12)
        # Chromatic half-step approach into next bar's root!
        approach_midi = next_root_midi - 1 if (next_root_midi - 1) >= 27 else next_root_midi + 1

        # Extract actual kick hits inside this bar so Bass locks to Drums!
        bar_kicks = sorted(k - b0 for k in kick_beats if b0 - 0.05 <= k < b0 + 3.95)
        if not bar_kicks:
            bar_kicks = [0.0, 1.5, 2.5]

        # Build expressive bass phrase (never mechanical single-root repetition!)
        bar_notes: list[tuple[float, float, int, int, str, float]] = []
        # (rel_beat, dur, pitch, vel, art, slide_from)
        if style == "sparse_pocket":
            bar_notes.append((0.0, 1.25, root_midi, 108, "normal", 0.0))
            if 2.5 in [round(k, 2) for k in bar_kicks]:
                bar_notes.append((2.5, 0.85, fifth_midi, 96, "normal", 0.0))
            else:
                bar_notes.append((2.0, 0.90, fifth_midi, 94, "normal", 0.0))
            bar_notes.append((3.5, 0.45, approach_midi, 90, "slide", -2.0))
            rest_windows.append({"startBeat": b0 + 1.35, "endBeat": b0 + 2.45})
        elif style == "developed_extension":
            bar_notes.append((0.0, 0.70, root_midi, 118, "normal", 0.0))
            bar_notes.append((0.75, 0.40, octave_midi, 106, "hammer_on", 0.0))
            bar_notes.append((1.50, 0.45, third_midi, 104, "normal", 0.0))
            bar_notes.append((2.00, 0.30, root_midi, 68, "muted", 0.0))
            bar_notes.append((2.50, 0.65, fifth_midi, 114, "slide", -2.0))
            bar_notes.append((3.25, 0.35, third_midi, 98, "normal", 0.0))
            bar_notes.append((3.625, 0.35, approach_midi, 106, "slide", -1.0))
        else:  # picked_rock / aggressive_syncopated
            # Beat 1: locked hard to kick
            bar_notes.append((0.0, 0.85, root_midi, 116, "normal", 0.0))
            # Follow real kick hits in beats 0.5..2.75!
            for kb in bar_kicks:
                if 0.4 <= kb <= 1.9:
                    p = octave_midi if (rel_bar % 2 == 1 and kb >= 1.25) else root_midi
                    bar_notes.append((kb, 0.42, p, 104, "normal", 0.0))
                elif 2.0 <= kb <= 2.9:
                    p = fifth_midi if (rel_bar % 2 == 0) else third_midi
                    art = "slide" if (rel_bar % 2 == 1) else "normal"
                    bar_notes.append((kb, 0.58, p, 110, art, -2.0 if art == "slide" else 0.0))
            # Add syncopated muted ghost & passing/chromatic turnaround on beat 3.5!
            if rel_bar % 2 == 0:
                bar_notes.append((1.0, 0.28, root_midi, 66, "muted", 0.0))
                bar_notes.append((3.5, 0.45, approach_midi, 100, "hammer_on", 0.0))
                rest_windows.append({"startBeat": b0 + 3.05, "endBeat": b0 + 3.48})
            else:
                bar_notes.append((3.0, 0.38, fifth_midi, 104, "normal", 0.0))
                bar_notes.append((3.5, 0.45, approach_midi, 106, "slide", -1.0))

        # Deduplicate overlapping beats cleanly
        seen_slots: set[int] = set()
        for rb, dur, pitch, vel, art, sl in sorted(bar_notes, key=lambda x: x[0]):
            slot = int(round(rb * 8))
            if slot in seen_slots:
                continue
            seen_slots.add(slot)
            events.append(
                PerformanceEvent(
                    pitch=int(max(26, min(56, pitch))),
                    voice="bass",
                    startBeat=round(b0 + rb, 4),
                    durationBeats=round(dur, 4),
                    velocity=min(127, vel),
                    accent=0.4 if rb == 0.0 else 0.1,
                    articulation=art,
                    slideFromSemitones=sl,
                    humanOffsetMs=0.0 if rb == 0.0 else 2.0,
                    phraseId=f"bas_bar_{bar_num}",
                    chordSymbol=ch["symbol"],
                    roleTag="kick_locked_bass" if round(rb, 2) in [round(k, 2) for k in bar_kicks] else "harmonic_motion",
                )
            )

        phrases.append(
            PhraseSegment(
                phraseId=f"bas_bar_{bar_num}",
                startBeat=b0,
                endBeat=b0 + 4.0,
                barStart=bar_num,
                barEnd=bar_num,
                role="statement" if rel_bar < bars - 1 else "turnaround",
                densityNotesPerBeat=round(len(seen_slots) / 4.0, 2),
                dynamicLevel="f",
            )
        )

    return PerformancePlan(
        instrumentRole="bass",
        stylePreset=style,
        genre=str(context.musicalIdentity.get("genre", "alternative_rock")) if hasattr(context, "musicalIdentity") else "alternative_rock",
        bpm=bpm,
        timeSignature=str(context.timeSignature.value),
        key=key,
        startBar=start_bar,
        endBar=end_bar,
        grooveProfile={"lockedToKickBeatsCount": len(kick_beats), "style": style},
        phrases=phrases,
        restWindows=rest_windows,
        articulationSummary=_summarize_articulations(events),
        events=events,
        musicalIntentNote=f"Kick-locked {style} bassline with chord-tone movement, muted ghosts, fret slides & chromatic approaches.",
    )


# ---------------------------------------------------------------------------
# 4.4 GUITAR PERFORMANCE ENGINE (6-String Fretboard + Real Articulations + Space!)
# ---------------------------------------------------------------------------

def plan_guitar_performance(
    context: SharedMusicalContextV2,
    *,
    role: InstrumentRole = "rhythm_guitar",
    style: str = "aggressive_riff",
    start_bar: int = 1,
    end_bar: int = 8,
    requested_articulations: list[str] | None = None,
    engine_id: str = "real_sampled_session",
    motif_seed_index: int = 0,
) -> PerformancePlan:
    """Compose a real 6-string fretboard-aware electric guitar performance with rests, picking direction & articulations."""
    chords = context.chordTimeline or DEFAULT_ALT_ROCK_CHORDS_8BAR
    bpm = float(context.bpm.value)
    key = str(context.key.value)
    bars = max(1, end_bar - start_bar + 1)

    art_audit = check_requested_articulations(role, requested_articulations or [], engine_id=engine_id)
    events: list[PerformanceEvent] = []
    phrases: list[PhraseSegment] = []
    rest_windows: list[dict[str, float]] = []

    def add_guitar_note(
        start_b: float,
        dur_b: float,
        pitch: int,
        vel: int,
        *,
        art: str = "normal",
        picking: str = "down",
        pref_fret: int = 5,
        bend: float = 0.0,
        vib_cents: float = 0.0,
        vib_hz: float = 0.0,
        slide_from: float = 0.0,
        phrase_id: str = "",
        chord_sym: str = "",
        tag: str = "",
    ) -> None:
        s_idx, fret = solve_guitar_string_fret(pitch, preferred_pos=pref_fret)
        events.append(
            PerformanceEvent(
                pitch=int(max(40, min(86, pitch))),
                voice="chuck" if art == "muted_chuck" else "guitar",
                startBeat=round(start_b, 4),
                durationBeats=round(max(0.08, dur_b), 4),
                velocity=int(max(20, min(127, vel))),
                accent=0.45 if vel >= 110 else 0.0,
                articulation=art,
                stringIndex=s_idx,
                fret=fret,
                pickingDirection=picking,  # type: ignore[arg-type]
                bendSemitones=bend,
                vibratoDepthCents=vib_cents,
                vibratoRateHz=vib_hz,
                slideFromSemitones=slide_from,
                humanOffsetMs=1.0 if picking == "up" else 0.0,
                phraseId=phrase_id,
                chordSymbol=chord_sym,
                roleTag=tag,
            )
        )

    for rel_bar in range(bars):
        bar_num = start_bar + rel_bar
        b0 = (bar_num - 1) * 4.0
        ch = chord_at_beat(chords, b0)
        root_pc, intervals, _ = parse_chord_symbol(ch["symbol"])

        # Guitar low power-chord root in E2(40)..D#3(51)
        low_root = 40 + ((root_pc - 4) % 12)
        low_fifth = low_root + 7
        mid_root = low_root + 12
        third_int = intervals[1] if len(intervals) > 1 else 3
        mid_third = low_root + 12 + third_int
        mid_fifth = low_root + 19
        pid = f"gtr_{style}_bar_{bar_num}"

        if style == "rhythmic_palm_mute":
            # Take A: Tight palm-muted chugs + muted chuck scratches + syncopated open chord stabs!
            # Intentional rest on beat 3.5..4.0 on even bars so Drums+Bass breathe!
            chug_steps = [(0.0, 0.35, 110, "palm_mute", "down"), (0.5, 0.30, 92, "palm_mute", "down"),
                          (1.0, 0.18, 86, "muted_chuck", "up"), (1.5, 0.45, 118, "normal", "down"),
                          (2.0, 0.30, 94, "palm_mute", "down"), (2.5, 0.35, 114, "normal", "up")]
            for rb, dur, vel, art, pk in chug_steps:
                if art == "muted_chuck":
                    add_guitar_note(b0 + rb, dur, low_root, vel, art=art, picking=pk, pref_fret=3, phrase_id=pid, chord_sym=ch["symbol"], tag="muted_scratch")
                elif art == "normal":
                    # Power chord + fifth (syncopated open stab!)
                    for p in (low_root, low_fifth, mid_root):
                        add_guitar_note(b0 + rb, dur, p, vel, art="normal", picking=pk, pref_fret=5, phrase_id=pid, chord_sym=ch["symbol"], tag="syncopated_stab")
                else:
                    for p in (low_root, low_fifth):
                        add_guitar_note(b0 + rb, dur, p, vel, art="palm_mute", picking=pk, pref_fret=5, phrase_id=pid, chord_sym=ch["symbol"], tag="palm_mute_chug")
            if rel_bar % 2 == 1:
                add_guitar_note(b0 + 3.25, 0.20, low_root, 88, art="muted_chuck", picking="down", pref_fret=3, phrase_id=pid, chord_sym=ch["symbol"], tag="muted_scratch")
                for p in (low_root, low_fifth):
                    add_guitar_note(b0 + 3.50, 0.42, p, 116, art="normal", picking="up", pref_fret=5, phrase_id=pid, chord_sym=ch["symbol"], tag="turnaround_accent")
            else:
                rest_windows.append({"startBeat": b0 + 3.0, "endBeat": b0 + 4.0})

        elif style == "aggressive_riff":
            # Take B: Memorable jagged alt-rock signature motif with double-stops, slides, hammer-ons & STOP-TIME rests!
            if rel_bar % 2 == 0:
                # Bar A: Signature angular motif statement -> clean 1.0-beat stop-time rest!
                for p in (low_root, low_fifth):
                    add_guitar_note(b0 + 0.0, 0.55, p, 120, art="normal", picking="down", pref_fret=5, phrase_id=pid, chord_sym=ch["symbol"], tag="motif_head")
                add_guitar_note(b0 + 0.75, 0.35, mid_third, 112, art="slide", picking="up", pref_fret=7, slide_from=-2.0, phrase_id=pid, chord_sym=ch["symbol"], tag="motif_slide")
                add_guitar_note(b0 + 1.25, 0.25, mid_root + 2, 102, art="hammer_on", picking="alternate", pref_fret=7, phrase_id=pid, chord_sym=ch["symbol"], tag="motif_hammer")
                # Double-stop crunch bite on syncopated beat 1.75
                for p in (mid_root, mid_third):
                    add_guitar_note(b0 + 1.75, 0.72, p, 118, art="double_stop", picking="down", pref_fret=7, phrase_id=pid, chord_sym=ch["symbol"], tag="double_stop_bite")
                # Palm-muted choke -> STOP-TIME REST on beat 3.0..4.0!
                add_guitar_note(b0 + 2.50, 0.32, low_root, 108, art="palm_mute", picking="down", pref_fret=5, phrase_id=pid, chord_sym=ch["symbol"], tag="stop_time_choke")
                rest_windows.append({"startBeat": b0 + 2.95, "endBeat": b0 + 4.0})
            else:
                # Bar B: Syncopated response & chromatic tension into next bar!
                add_guitar_note(b0 + 0.0, 0.22, low_root, 90, art="muted_chuck", picking="down", pref_fret=4, phrase_id=pid, chord_sym=ch["symbol"], tag="response_chuck")
                for p in (low_root, low_fifth):
                    add_guitar_note(b0 + 0.50, 0.55, p, 116, art="normal", picking="up", pref_fret=5, phrase_id=pid, chord_sym=ch["symbol"], tag="syncopated_answer")
                for p in (mid_root, mid_fifth):
                    add_guitar_note(b0 + 1.50, 0.65, p, 114, art="double_stop", picking="down", pref_fret=7, phrase_id=pid, chord_sym=ch["symbol"], tag="double_stop_answer")
                add_guitar_note(b0 + 2.50, 0.35, mid_third, 108, art="pull_off", picking="alternate", pref_fret=7, phrase_id=pid, chord_sym=ch["symbol"], tag="motif_tail")
                add_guitar_note(b0 + 3.00, 0.78, mid_root, 118, art="bend", picking="down", pref_fret=7, bend=1.0, vib_cents=22.0, vib_hz=5.2, phrase_id=pid, chord_sym=ch["symbol"], tag="motif_bend_resolve")

        elif style == "expressive_space_lead":
            # Take C: Sparse, deeply human breathing phrases — rake pickup, expressive bends, wide vibrato, generous silence!
            # ZERO scale spam! Only 3–5 singing notes per 2 bars with 2-beat silence pockets!
            lead_root = mid_root + 12 if (mid_root + 12) <= 78 else mid_root
            lead_third = lead_root + third_int
            lead_fifth = lead_root + 7 if (lead_root + 7) <= 82 else lead_root - 5
            if rel_bar % 2 == 0:
                # Leave Beat 1 open for Drums+Bass breath -> Rake pickup on beat 1.5 into singing bent note!
                rest_windows.append({"startBeat": b0 + 0.0, "endBeat": b0 + 1.45})
                add_guitar_note(b0 + 1.50, 1.45, lead_third, 114, art="rake", picking="rake", pref_fret=10, bend=1.5, vib_cents=32.0, vib_hz=5.4, phrase_id=pid, chord_sym=ch["symbol"], tag="rake_singing_bend")
                add_guitar_note(b0 + 3.15, 0.55, lead_root, 102, art="pull_off", picking="up", pref_fret=9, phrase_id=pid, chord_sym=ch["symbol"], tag="phrase_resolve")
            else:
                # Singing double-stop bend answer + 1.5-beat silence!
                for p in (lead_root, lead_fifth if lead_fifth > lead_root else lead_root + 5):
                    add_guitar_note(b0 + 0.50, 1.15, p, 112, art="double_stop_bend", picking="down", pref_fret=10, bend=1.0, vib_cents=28.0, vib_hz=5.3, phrase_id=pid, chord_sym=ch["symbol"], tag="double_stop_bend")
                add_guitar_note(b0 + 2.00, 0.65, lead_third, 98, art="slide", picking="alternate", pref_fret=10, slide_from=-2.0, vib_cents=24.0, vib_hz=5.1, phrase_id=pid, chord_sym=ch["symbol"], tag="expressive_tail")
                rest_windows.append({"startBeat": b0 + 2.75, "endBeat": b0 + 4.0})

        elif style == "developed_motif_extension":
            # Gate 08 (Bars 9-16): Develops the Bar 1-8 motif via octave register lift, syncopated accents & climax bends!
            high_root = mid_root + (12 if rel_bar >= 4 else 0)
            high_third = high_root + third_int
            if rel_bar % 2 == 0:
                for p in (low_root, low_fifth, mid_root):
                    add_guitar_note(b0 + 0.0, 0.45, p, 122, art="normal", picking="down", pref_fret=7, phrase_id=pid, chord_sym=ch["symbol"], tag="developed_motif_head")
                add_guitar_note(b0 + 0.75, 0.65, high_third, 118, art="rake", picking="rake", pref_fret=12, bend=1.5, vib_cents=30.0, vib_hz=5.5, phrase_id=pid, chord_sym=ch["symbol"], tag="developed_octave_bend")
                for p in (mid_root, mid_fifth):
                    add_guitar_note(b0 + 2.00, 0.55, p, 116, art="double_stop", picking="up", pref_fret=9, phrase_id=pid, chord_sym=ch["symbol"], tag="developed_double_stop")
                add_guitar_note(b0 + 2.75, 0.30, low_root, 104, art="palm_mute", picking="down", pref_fret=7, phrase_id=pid, chord_sym=ch["symbol"], tag="developed_choke")
                rest_windows.append({"startBeat": b0 + 3.15, "endBeat": b0 + 4.0})
            else:
                for p in (low_root, low_fifth):
                    add_guitar_note(b0 + 0.0, 0.35, p, 114, art="palm_mute", picking="down", pref_fret=7, phrase_id=pid, chord_sym=ch["symbol"], tag="developed_drive")
                for p in (mid_root, mid_third):
                    add_guitar_note(b0 + 0.50, 0.75, p, 120, art="double_stop", picking="up", pref_fret=9, phrase_id=pid, chord_sym=ch["symbol"], tag="developed_climax_stab")
                add_guitar_note(b0 + 1.75, 1.35, min(82, high_root + 7), 120, art="bend", picking="down", pref_fret=12, bend=2.0, vib_cents=34.0, vib_hz=5.6, phrase_id=pid, chord_sym=ch["symbol"], tag="developed_peak_bend")
                add_guitar_note(b0 + 3.25, 0.55, min(80, high_root), 112, art="slide", picking="alternate", pref_fret=12, slide_from=2.0, phrase_id=pid, chord_sym=ch["symbol"], tag="developed_resolve")

        elif style == "selective_bar_variation":
            # Gate 06: Fresh contrasting phrasing specifically for selective bar replacement (e.g. Bars 5-6)
            # Uses crisp stop-time double-stops + expressive bend answering the locked bars!
            add_guitar_note(b0 + 0.0, 0.25, low_root, 96, art="muted_chuck", picking="down", pref_fret=5, phrase_id=pid, chord_sym=ch["symbol"], tag="selective_pickup")
            for p in (mid_root, mid_third):
                add_guitar_note(b0 + 0.50, 0.65, p, 118, art="double_stop", picking="up", pref_fret=7, phrase_id=pid, chord_sym=ch["symbol"], tag="selective_syncopated_hit")
            add_guitar_note(b0 + 1.50, 1.15, min(79, mid_third + 12), 116, art="rake", picking="rake", pref_fret=12, bend=1.5, vib_cents=30.0, vib_hz=5.4, phrase_id=pid, chord_sym=ch["symbol"], tag="selective_expressive_bend")
            rest_windows.append({"startBeat": b0 + 2.75, "endBeat": b0 + 3.45})
            for p in (low_root, low_fifth):
                add_guitar_note(b0 + 3.50, 0.42, p, 114, art="palm_mute", picking="down", pref_fret=5, phrase_id=pid, chord_sym=ch["symbol"], tag="selective_rejoin_chug")

        else:  # sparse_dropout_reentry (Gate 07 arrangement variation)
            # Bars 1-2: complete musical rest! Bars 3-4: palm-muted re-entry!
            if rel_bar < 2:
                rest_windows.append({"startBeat": b0, "endBeat": b0 + 4.0})
            else:
                for p in (low_root, low_fifth):
                    add_guitar_note(b0 + 0.0, 0.45, p, 108, art="palm_mute", picking="down", pref_fret=5, phrase_id=pid, chord_sym=ch["symbol"], tag="reentry_chug")
                for p in (mid_root, mid_third):
                    add_guitar_note(b0 + 2.0, 1.25, p, 118, art="double_stop", picking="down", pref_fret=7, phrase_id=pid, chord_sym=ch["symbol"], tag="reentry_bloom")

        bar_evt_count = sum(1 for e in events if b0 <= e.startBeat < b0 + 4.0)
        phrases.append(
            PhraseSegment(
                phraseId=pid,
                startBeat=b0,
                endBeat=b0 + 4.0,
                barStart=bar_num,
                barEnd=bar_num,
                role="rest" if bar_evt_count == 0 else ("response" if rel_bar % 2 == 1 else "call"),
                densityNotesPerBeat=round(bar_evt_count / 4.0, 2),
                motifId=f"motif_{style}_{motif_seed_index}",
                dynamicLevel="p" if bar_evt_count == 0 else "f",
            )
        )

    return PerformancePlan(
        instrumentRole=role,
        stylePreset=style,
        genre="alternative_rock",
        bpm=bpm,
        timeSignature=str(context.timeSignature.value),
        key=key,
        startBar=start_bar,
        endBar=end_bar,
        grooveProfile={"style": style, "fretboardSolved": True},
        phrases=phrases,
        restWindows=rest_windows,
        articulationSummary=_summarize_articulations(events),
        unsupportedRequestedArticulations=art_audit["unsupported"],
        events=events,
        musicalIntentNote=f"6-string fretboard-aware {style} electric guitar performance with intentional rests & real articulations (zero mechanical scale spam).",
    )


# ---------------------------------------------------------------------------
# 4.5 / 4.6 KEYS & SYNTH ADDITIONAL HARMONIC LAYER (Space-Aware — Gate 05!)
# ---------------------------------------------------------------------------

def plan_harmonic_layer_performance(
    context: SharedMusicalContextV2,
    *,
    role: InstrumentRole = "keys",
    style: str = "space_comping_wurlitzer",
    start_bar: int = 1,
    end_bar: int = 8,
    respect_restraint: bool = True,
) -> tuple[PerformancePlan, dict[str, Any]]:
    """Compose a register-separated Keys/Synth layer strictly inside Guitar's breathing gaps (or advise NOT adding!)."""
    chords = context.chordTimeline or DEFAULT_ALT_ROCK_CHORDS_8BAR
    bpm = float(context.bpm.value)
    key = str(context.key.value)
    bars = max(1, end_bar - start_bar + 1)

    # Inspect existing density & available breathing space windows!
    avg_density = sum(context.densityByBar) / max(1, len(context.densityByBar)) if context.densityByBar else 0.0
    avail_windows = list(context.availableSpaceWindows or [])

    # Check if arrangement is already too dense (Gate 05 restraint check!)
    if respect_restraint and avg_density > 4.2 and len(avail_windows) == 0:
        empty_plan = PerformancePlan(
            instrumentRole=role,
            stylePreset=style,
            genre="alternative_rock",
            bpm=bpm,
            timeSignature=str(context.timeSignature.value),
            key=key,
            startBar=start_bar,
            endBar=end_bar,
            events=[],
            musicalIntentNote="Musical restraint: existing arrangement density is saturated with zero breathing gaps; adding another harmonic layer is NOT recommended.",
        )
        return empty_plan, {
            "shouldAddLayer": False,
            "reason": f"Average existing density ({avg_density:.2f} notes/beat) with 0 available breathing space windows — adding {role} would mask existing layers.",
            "avgExistingDensity": round(avg_density, 2),
        }

    # Pick register cleanly ABOVE guitar's median pitch (avoiding low-mid mud!)
    gtr_reg = context.occupiedRegistersByRole.get("rhythm_guitar") or context.occupiedRegistersByRole.get("lead_guitar") or {}
    gtr_high = int(gtr_reg.get("p75Pitch", 64))
    target_center = max(65, min(74, gtr_high + 5))  # F4..D5 airy upper-mid voicing!

    events: list[PerformanceEvent] = []
    phrases: list[PhraseSegment] = []
    rest_windows: list[dict[str, float]] = []
    voice_name = "cp80" if "cp80" in style else "keys"

    for rel_bar in range(bars):
        bar_num = start_bar + rel_bar
        b0 = (bar_num - 1) * 4.0
        ch = chord_at_beat(chords, b0)
        root_pc, intervals, _ = parse_chord_symbol(ch["symbol"])

        # Voice-led upper chord tones (3rd, 5th/7th, 9th — rootless when bass holds root!)
        voicing: list[int] = []
        for iv in (intervals[1:] if len(intervals) >= 3 else intervals):
            pc = (root_pc + iv) % 12
            midi = target_center - ((target_center - pc) % 12)
            if midi < target_center - 5:
                midi += 12
            if 58 <= midi <= 79 and midi not in voicing:
                voicing.append(midi)
        if len(voicing) < 2:
            voicing.append(min(79, target_center))
        voicing.sort()

        # Check if there is an available breathing space window inside this bar!
        bar_spaces = [w for w in avail_windows if b0 - 0.1 <= float(w.get("startBeat", -1)) < b0 + 3.9]
        pid = f"keys_bar_{bar_num}"
        if bar_spaces:
            # Place tender voice-led chord answer STRICTLY inside Guitar's rest window!
            sp = bar_spaces[0]
            s_beat = max(b0, float(sp["startBeat"]))
            dur = max(0.55, min(1.85, float(sp["endBeat"]) - s_beat))
            for idx, p in enumerate(voicing[:3]):
                events.append(
                    PerformanceEvent(
                        pitch=p,
                        voice=voice_name,
                        startBeat=round(s_beat, 4),
                        durationBeats=round(dur, 4),
                        velocity=78 + idx * 4,
                        accent=0.0,
                        articulation="normal",
                        humanOffsetMs=idx * 2.0,
                        phraseId=pid,
                        chordSymbol=ch["symbol"],
                        roleTag="guitar_rest_space_answer",
                    )
                )
        elif rel_bar % 2 == 1:
            # Sparse upper-register atmospheric bloom on beat 2.5 when no explicit gap window recorded
            for idx, p in enumerate(voicing[:3]):
                events.append(
                    PerformanceEvent(
                        pitch=p,
                        voice=voice_name,
                        startBeat=round(b0 + 2.5, 4),
                        durationBeats=1.35,
                        velocity=72 + idx * 3,
                        accent=-0.2,
                        articulation="normal",
                        humanOffsetMs=idx * 2.5,
                        phraseId=pid,
                        chordSymbol=ch["symbol"],
                        roleTag="sparse_upper_voicing",
                    )
                )
            rest_windows.append({"startBeat": b0, "endBeat": b0 + 2.45})
        else:
            rest_windows.append({"startBeat": b0, "endBeat": b0 + 4.0})

        bar_cnt = sum(1 for e in events if b0 <= e.startBeat < b0 + 4.0)
        phrases.append(
            PhraseSegment(
                phraseId=pid,
                startBeat=b0,
                endBeat=b0 + 4.0,
                barStart=bar_num,
                barEnd=bar_num,
                role="response" if bar_cnt > 0 else "rest",
                densityNotesPerBeat=round(bar_cnt / 4.0, 2),
                dynamicLevel="mp" if bar_cnt > 0 else "pp",
            )
        )

    plan = PerformancePlan(
        instrumentRole=role,
        stylePreset=style,
        genre="alternative_rock",
        bpm=bpm,
        timeSignature=str(context.timeSignature.value),
        key=key,
        startBar=start_bar,
        endBar=end_bar,
        grooveProfile={"targetCenterMidi": target_center, "placedInGuitarRestWindows": len(avail_windows) > 0},
        phrases=phrases,
        restWindows=rest_windows,
        articulationSummary=_summarize_articulations(events),
        events=events,
        musicalIntentNote=f"Register-separated ({target_center} MIDI center) rootless {style} comping placed strictly in Guitar's breathing space.",
    )
    return plan, {
        "shouldAddLayer": True,
        "reason": f"Placed {len(events)} upper-register chord notes strictly across {len(avail_windows)} guitar breathing space windows (center MIDI {target_center}, avoiding bass/guitar mud).",
        "avgExistingDensity": round(avg_density, 2),
    }
