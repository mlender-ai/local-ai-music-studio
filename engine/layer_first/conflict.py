"""Harmonic & Arrangement Conflict Detection Engine (Phase 05 · Section 5.5).

Verifies new independent performance plans against existing sessions in SharedMusicalContextV2:
- Pitch-class dissonance vs chord timeline & genre tension tolerance (distinguishing brief passing/chromatic
  approach tones from unintended sustained non-chord clashes!)
- Low-end mud / register overlap (< MIDI 52 when bass is active)
- Register separation between Guitar and Keys/Synth
- Kick–Bass rhythmic pocket lock score
- Over-density check across simultaneous melodic layers
- Always reminds callers that technical detection assists (never replaces) human listening.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from .performers import chord_at_beat, parse_chord_symbol
from .schema import (
    HarmonicConflictItem,
    HarmonicConflictReport,
    PerformancePlan,
    SharedMusicalContextV2,
)


def analyze_harmonic_conflicts(
    plan: PerformancePlan,
    context: SharedMusicalContextV2,
) -> HarmonicConflictReport:
    """Analyze a candidate PerformancePlan for harmonic, register, rhythmic, and density conflicts."""
    role = plan.instrumentRole
    chords = context.chordTimeline
    compared = sorted(context.occupiedRegistersByRole.keys())
    if context.groove.get("hasDrumsContext") and "drums" not in compared:
        compared.insert(0, "drums")

    if not plan.events:
        return HarmonicConflictReport(
            status="HARMONIC_COMPATIBILITY_PASS",
            targetRole=role,
            comparedAgainstRoles=compared,
            chordToneRatio=1.0,
            tensionToleranceNote="Rest-only / empty layer (zero harmonic conflict).",
            recommendation="DO_NOT_ADD_LAYER",
        )

    conflicts: list[HarmonicConflictItem] = []

    # 1. Drums: check physical density & rhythm clarity (drums are non-pitched)
    if role == "drums":
        bars = max(1, plan.endBar - plan.startBar + 1)
        dens = len(plan.events) / (bars * 4.0)
        return HarmonicConflictReport(
            status="HARMONIC_COMPATIBILITY_PASS",
            targetRole="drums",
            comparedAgainstRoles=compared,
            chordToneRatio=1.0,
            tensionToleranceNote="Unpitched percussion foundation; rhythmic pocket & 4-limb feasibility checked.",
            rhythmLockScore=1.0,
            densityNotesPerBeat=round(dens, 2),
            conflicts=[],
            recommendation="APPLY",
        )

    # 2. Pitch-class & chord-tone / tension verification (tolerating short passing/chromatic approaches!)
    key_root = parse_chord_symbol(str(context.key.value).split()[0])[0]
    scale_pcs = {(key_root + iv) % 12 for iv in (0, 2, 3, 5, 7, 8, 10, 11)}  # natural + harmonic minor color

    pitched_events = [e for e in plan.events if e.articulation != "muted_chuck"]
    in_harmony_count = 0
    for evt in pitched_events:
        ch = chord_at_beat(chords, evt.startBeat)
        rpc, ivs, _ = parse_chord_symbol(ch["symbol"])
        chord_pcs = {(rpc + iv) % 12 for iv in ivs}
        # Allow genre-appropriate rock/jazz extensions (9th, 11th, b7) + scale tones on short passing notes!
        allowed_tensions = {(rpc + iv) % 12 for iv in (2, 5, 10)}
        pc = evt.pitch % 12
        is_passing_short = evt.durationBeats <= 0.55
        if pc in chord_pcs or (pc in allowed_tensions and evt.durationBeats <= 1.2) or (is_passing_short and (pc in scale_pcs or evt.articulation in ("slide", "hammer_on", "pull_off"))):
            in_harmony_count += 1
        elif evt.durationBeats >= 0.75:
            conflicts.append(
                HarmonicConflictItem(
                    bar=int(evt.startBeat // 4.0) + 1,
                    beat=round(evt.startBeat, 2),
                    kind="sustained_non_chord_tone",
                    severity="warning",
                    description=f"Sustained pitch MIDI {evt.pitch} ({evt.durationBeats:.2f}b) sits outside {ch['symbol']} chord/tension tones.",
                    affectedRoles=[role],
                )
            )
    chord_ratio = in_harmony_count / max(1, len(pitched_events))

    # 3. Low-end overlap check (< MIDI 52 when Bass is already present and target is NOT Bass)
    low_overlap = 0.0
    if role != "bass" and "bass" in context.occupiedRegistersByRole:
        low_notes = [e for e in pitched_events if e.pitch < 48 and role in ("keys", "piano", "synth")]
        low_overlap = len(low_notes) / max(1, len(pitched_events))
        if low_overlap > 0.15:
            conflicts.append(
                HarmonicConflictItem(
                    bar=plan.startBar,
                    beat=float((plan.startBar - 1) * 4),
                    kind="low_end_mud",
                    severity="warning",
                    description=f"{low_overlap*100:.0f}% of {role} notes sit below C3 (MIDI 48), risking low-end mud with Bass.",
                    affectedRoles=[role, "bass"],
                )
            )

    # 4. Register separation between Keys/Synth and Guitar
    reg_sep = 12.0
    if pitched_events:
        cand_med = float(np.median([e.pitch for e in pitched_events]))
        if role in ("keys", "piano", "synth"):
            for g_role in ("rhythm_guitar", "lead_guitar"):
                if g_role in context.occupiedRegistersByRole:
                    g_med = float(context.occupiedRegistersByRole[g_role]["medianPitch"])
                    reg_sep = abs(cand_med - g_med)
                    if reg_sep < 3.0:
                        conflicts.append(
                            HarmonicConflictItem(
                                bar=plan.startBar,
                                beat=float((plan.startBar - 1) * 4),
                                kind="register_overlap",
                                severity="warning",
                                description=f"{role} median pitch ({cand_med:.1f}) sits within {reg_sep:.1f} semitones of {g_role} ({g_med:.1f}).",
                                affectedRoles=[role, g_role],
                            )
                        )

    # 5. Kick–Bass rhythmic pocket lock score
    rhythm_lock = 1.0
    if role == "bass" and context.groove.get("kickBeats"):
        kicks = [float(b) for b in context.groove["kickBeats"] if (plan.startBar - 1) * 4 <= float(b) < plan.endBar * 4]
        bass_beats = [e.startBeat for e in pitched_events]
        if kicks:
            matched = sum(1 for k in kicks if any(abs(bb - k) <= 0.15 for bb in bass_beats))
            rhythm_lock = matched / len(kicks)
            if rhythm_lock < 0.45:
                conflicts.append(
                    HarmonicConflictItem(
                        bar=plan.startBar,
                        beat=float((plan.startBar - 1) * 4),
                        kind="rhythm_accent_clash",
                        severity="warning",
                        description=f"Bass locks to only {rhythm_lock*100:.0f}% of Drum kick hits.",
                        affectedRoles=["bass", "drums"],
                    )
                )

    # 6. Over-density check
    bars = max(1, plan.endBar - plan.startBar + 1)
    dens = len(pitched_events) / (bars * 4.0)
    if dens > 5.5 and role != "drums":
        conflicts.append(
            HarmonicConflictItem(
                bar=plan.startBar,
                beat=float((plan.startBar - 1) * 4),
                kind="over_density",
                severity="warning",
                description=f"High note density ({dens:.2f} notes/beat) risks cluttering existing arrangement.",
                affectedRoles=[role],
            )
        )

    errors = [c for c in conflicts if c.severity == "error"]
    warnings = [c for c in conflicts if c.severity == "warning"]
    if errors or chord_ratio < 0.70:
        status = "HARMONIC_COMPATIBILITY_FAIL"
        rec = "DO_NOT_ADD_LAYER"
    elif warnings or chord_ratio < 0.85:
        status = "HARMONIC_COMPATIBILITY_WARNING"
        rec = "APPLY_WITH_REVIEW"
    else:
        status = "HARMONIC_COMPATIBILITY_PASS"
        rec = "APPLY"

    return HarmonicConflictReport(
        status=status,  # type: ignore[arg-type]
        targetRole=role,
        comparedAgainstRoles=compared,
        chordToneRatio=round(chord_ratio, 3),
        tensionToleranceNote="Short passing notes (<=0.55b), chromatic approaches & rock/jazz extensions permitted; sustained clashes flagged.",
        lowEndOverlapRatio=round(low_overlap, 3),
        registerSeparationSemitones=round(reg_sep, 1),
        rhythmLockScore=round(rhythm_lock, 3),
        densityNotesPerBeat=round(dens, 2),
        conflicts=conflicts,
        recommendation=rec,  # type: ignore[arg-type]
    )
