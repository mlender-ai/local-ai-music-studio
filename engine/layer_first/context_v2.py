"""Shared Musical Context V2 (Phase 05 · Section 5.2).

Extracts a unified Timing, Harmonic, Melodic, and Arrangement Context from the DAW project's
approved & active independent sessions — strictly distinguishing `user_approved`, `analyzed`,
`estimated`, and `default` facts with explicit confidence scores.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from engine.daw_workspace.schema import Project

from .performers import DEFAULT_ALT_ROCK_CHORDS_8BAR, parse_chord_symbol
from .schema import (
    PROTECTED_APPROVAL_STATES,
    ContextFact,
    LayerFirstProjectState,
    PerformancePlan,
    SharedMusicalContextV2,
)
from .session_store import load_performance_plan_file


def _find_available_space_windows(
    plans_by_role: dict[str, PerformancePlan],
    total_bars: int,
    beats_per_bar: float = 4.0,
) -> list[dict[str, Any]]:
    """Find musical breathing spaces (>= 0.75 beats) where Guitar/Lead/Vocal are resting."""
    melodic_roles = [r for r in ("rhythm_guitar", "lead_guitar", "acoustic_guitar", "vocal") if r in plans_by_role]
    if not melodic_roles:
        return []
    total_beats = int(round(total_bars * beats_per_bar))
    # 16th-note occupancy grid (4 slots per beat)
    grid_len = total_beats * 4
    occupied = np.zeros(grid_len, dtype=bool)
    for role in melodic_roles:
        plan = plans_by_role[role]
        for evt in plan.events:
            if evt.articulation == "muted_chuck":
                continue
            i0 = max(0, min(grid_len, int(round(evt.startBeat * 4))))
            i1 = max(i0 + 1, min(grid_len, int(round((evt.startBeat + evt.durationBeats) * 4))))
            occupied[i0:i1] = True

    windows: list[dict[str, Any]] = []
    in_gap = False
    gap_start = 0
    for idx in range(grid_len):
        if not occupied[idx] and not in_gap:
            in_gap = True
            gap_start = idx
        elif occupied[idx] and in_gap:
            in_gap = False
            dur_beats = (idx - gap_start) / 4.0
            if dur_beats >= 0.75:
                windows.append(
                    {
                        "startBeat": round(gap_start / 4.0, 3),
                        "endBeat": round(idx / 4.0, 3),
                        "durationBeats": round(dur_beats, 3),
                        "bar": int((gap_start / 4.0) // beats_per_bar) + 1,
                        "sourceRolesSilent": melodic_roles,
                    }
                )
    if in_gap:
        dur_beats = (grid_len - gap_start) / 4.0
        if dur_beats >= 0.75:
            windows.append(
                {
                    "startBeat": round(gap_start / 4.0, 3),
                    "endBeat": round(grid_len / 4.0, 3),
                    "durationBeats": round(dur_beats, 3),
                    "bar": int((gap_start / 4.0) // beats_per_bar) + 1,
                    "sourceRolesSilent": melodic_roles,
                }
            )
    return windows


def build_shared_musical_context(
    project: Project,
    state: LayerFirstProjectState,
    *,
    exclude_track_id: str | None = None,
) -> SharedMusicalContextV2:
    """Build SharedMusicalContextV2 from live DAW project and persisted independent session plans."""
    bpm = float(project.bpm or 128.0)
    beats_per_bar = float(project.timeSignature.beats_per_bar)
    ts_str = f"{project.timeSignature.numerator}/{project.timeSignature.denominator}"
    key_str = str(state.musicalIdentity.get("key") or "E minor")
    scale_str = "natural_minor" if "minor" in key_str.lower() else "major"

    # Load active PerformancePlans for all existing sessions (excluding target if regenerating)
    plans_by_role: dict[str, PerformancePlan] = {}
    approved_sids: list[str] = []
    locked_tids: list[str] = []
    max_bar = 8

    for tid, sid in state.activeSessionByTrack.items():
        sess = state.sessions.get(sid)
        if not sess:
            continue
        max_bar = max(max_bar, sess.endBar)
        if sess.approvalState in PROTECTED_APPROVAL_STATES:
            approved_sids.append(sid)
        if sess.lockState != "unlocked" or sess.approvalState == "Locked":
            locked_tids.append(tid)
        if tid == exclude_track_id:
            continue
        plan = load_performance_plan_file(project.id, sess.performancePlanPath)
        if plan is not None:
            plans_by_role[sess.instrumentRole] = plan

    # Chord timeline with honest provenance!
    if project.chordTrack:
        chords = [c.model_dump() for c in project.chordTrack]
        chord_prov = "user_approved" if project.chordTrackLocked else "analyzed"
    else:
        chords = [dict(c) for c in DEFAULT_ALT_ROCK_CHORDS_8BAR]
        chord_prov = "default"

    chord_voicings: dict[str, list[int]] = {}
    borrowed: list[str] = []
    key_root_pc = parse_chord_symbol(key_str.split()[0])[0]
    diatonic_minor = {(key_root_pc + iv) % 12 for iv in (0, 2, 3, 5, 7, 8, 10)}
    for ch in chords:
        sym = str(ch.get("symbol", "Em"))
        rpc, ivs, _ = parse_chord_symbol(sym)
        chord_voicings[sym] = [(rpc + iv) % 12 for iv in ivs]
        if rpc not in diatonic_minor and sym not in borrowed:
            borrowed.append(sym)

    # Groove extraction from Drums session (actual kick/snare positions & microtiming!)
    kick_beats: list[float] = []
    snare_beats: list[float] = []
    snare_offset_ms = 0.0
    if "drums" in plans_by_role:
        dplan = plans_by_role["drums"]
        kick_beats = sorted(e.startBeat for e in dplan.events if e.voice == "kick")
        snare_beats = sorted(e.startBeat for e in dplan.events if e.voice == "snare" and e.articulation != "ghost")
        snare_offset_ms = float(dplan.grooveProfile.get("snareOffsetMs", 0.0))

    # Bass movement extraction
    bass_movement: list[dict[str, Any]] = []
    if "bass" in plans_by_role:
        for e in plans_by_role["bass"].events[:64]:
            bass_movement.append({"beat": e.startBeat, "pitch": e.pitch, "articulation": e.articulation})

    # Occupied pitch registers, motif, and per-bar density/energy
    occupied_registers: dict[str, dict[str, Any]] = {}
    signature_motif: list[dict[str, Any]] = []
    lead_phrases: list[dict[str, Any]] = []
    activity_matrix: dict[str, list[dict[str, Any]]] = {}
    density_by_bar = [0.0 for _ in range(max_bar)]
    energy_by_bar = [0.0 for _ in range(max_bar)]

    for role, plan in plans_by_role.items():
        pitches = [e.pitch for e in plan.events if role != "drums" and e.articulation != "muted_chuck"]
        if pitches:
            arr = np.array(pitches, dtype=np.float32)
            occupied_registers[role] = {
                "minPitch": int(np.min(arr)),
                "p25Pitch": int(np.percentile(arr, 25)),
                "medianPitch": int(np.median(arr)),
                "p75Pitch": int(np.percentile(arr, 75)),
                "maxPitch": int(np.max(arr)),
                "eventCount": len(pitches),
            }
        if "guitar" in role and not signature_motif:
            # First 2 bars of guitar define the signature motif!
            for e in plan.events:
                if e.startBeat < 8.0 and e.articulation != "muted_chuck":
                    signature_motif.append(
                        {"beat": e.startBeat, "pitch": e.pitch, "dur": e.durationBeats, "art": e.articulation}
                    )
            lead_phrases = [p.model_dump() for p in plan.phrases]

        bar_rows = []
        for bar_idx in range(max_bar):
            b0 = bar_idx * beats_per_bar
            b1 = b0 + beats_per_bar
            bar_evts = [e for e in plan.events if b0 <= e.startBeat < b1]
            dens = len(bar_evts) / beats_per_bar
            avg_vel = (sum(e.velocity for e in bar_evts) / len(bar_evts) / 127.0) if bar_evts else 0.0
            density_by_bar[bar_idx] += dens
            energy_by_bar[bar_idx] = max(energy_by_bar[bar_idx], avg_vel)
            bar_rows.append({"bar": bar_idx + 1, "active": len(bar_evts) > 0, "density": round(dens, 2)})
        activity_matrix[role] = bar_rows

    avail_spaces = _find_available_space_windows(plans_by_role, max_bar, beats_per_bar)
    beat_sec = 60.0 / max(40.0, bpm)
    beat_grid = [round(i * beat_sec, 4) for i in range(int(max_bar * beats_per_bar) + 1)]
    bar_bounds = [round(i * beats_per_bar, 2) for i in range(max_bar + 1)]

    return SharedMusicalContextV2(
        projectId=project.id,
        baseRevision=project.revision,
        bpm=ContextFact(value=bpm, provenance="user_approved", confidence=1.0),
        tempoMap=[{"bar": 1, "beat": 0.0, "bpm": bpm}],
        timeSignature=ContextFact(value=ts_str, provenance="user_approved", confidence=1.0),
        beatGridSec=beat_grid,
        barBoundariesBeats=bar_bounds,
        groove={
            "kickBeats": kick_beats,
            "snareBeats": snare_beats,
            "snareOffsetMs": snare_offset_ms,
            "swingRatio": 0.50,
            "hasDrumsContext": "drums" in plans_by_role,
        },
        key=ContextFact(value=key_str, provenance=chord_prov, confidence=0.95 if chord_prov != "default" else 0.7),
        scale=ContextFact(value=scale_str, provenance=chord_prov, confidence=0.95 if chord_prov != "default" else 0.7),
        chordTimeline=chords,
        chordVoicings=chord_voicings,
        bassMovement=bass_movement,
        harmonicTension=round(min(1.0, len(borrowed) / max(1, len(chords)) + 0.25), 2),
        borrowedChords=borrowed,
        signatureMotif=signature_motif,
        leadPhrases=lead_phrases,
        occupiedRegistersByRole=occupied_registers,
        availableSpaceWindows=avail_spaces,
        totalBars=max_bar,
        sections=[s.model_dump() for s in project.sections],
        instrumentActivityMatrix=activity_matrix,
        energyCurveByBar=[round(x, 2) for x in energy_by_bar],
        densityByBar=[round(x, 2) for x in density_by_bar],
        approvedSessionIds=approved_sids,
        lockedTrackIds=locked_tids,
    )
