"""Phase 09 — Production Quality Gate V2.

Unified, honest 4-pillar quality gate integrating all Phase 02–09 detectors and
existing `engine.production.quality_gate` / `engine.continuity.quality_gate` checks:
  1. Audio Integrity (Phase 09.1)
  2. Rhythm Integrity (Phase 09.2)
  3. Harmonic Integrity (Phase 09.3)
  4. Musical Quality (Phase 09.4 — STRICTLY `UNVERIFIED` until real ear verification
     and explicit user approval; NEVER passes on LUFS/BPM/Chroma/PANNs alone!)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from engine.production.quality_gate import evaluate_five_gate_quality
from engine.production_intelligence.audio_integrity import scan_audio_integrity
from engine.production_intelligence.crossfade_guard import audit_splice_boundaries
from engine.production_intelligence.harmonic_context import audit_bar_harmonic_context
from engine.production_intelligence.rhythm_collision import audit_rhythm_layer_compatibility


def evaluate_production_quality_gate_v2(
    audio_path: Path | str,
    *,
    expected_bpm: float,
    bar_chords: list[str],
    start_offset_sec: float = 0.0,
    is_full_mix: bool = True,
    requested_engine: str = "yue2-native",
    actual_engine: str = "yue2-native",
    splice_samples: list[int] | None = None,
    reference_downbeat_samples: list[int] | None = None,
    base_drums_audio: np.ndarray | None = None,
    added_percussion_audio: np.ndarray | None = None,
    instrumental_only: bool = False,
    agent_ear_audited: bool = False,
    agent_ear_notes: str = "",
    user_approved: bool | None = None,
) -> dict[str, Any]:
    """Run Production Quality Gate V2 across all 4 Phase 09 pillars."""
    ap = Path(audio_path)
    arr, sr = sf.read(str(ap), dtype="float64", always_2d=True)
    bar_sec = 4.0 * 60.0 / max(expected_bpm, 40.0)

    # Pillar 1: Audio Integrity (Phase 09.1 + legacy Five-Gate Audio check)
    audio_int = scan_audio_integrity(arr, sr)
    legacy_5g = evaluate_five_gate_quality(
        requested_engine=requested_engine,
        actual_engine=actual_engine,
        expected_bpm=expected_bpm,
        audio_pcm=arr.astype(np.float32),
        sample_rate=sr,
        instrumental_only=instrumental_only,
    )
    p1_status = "FAIL" if (audio_int["verdict"] == "FAIL" or legacy_5g["gates"]["gateA"]["status"] == "FAIL") else "PASS"

    # Pillar 2: Rhythm Integrity (Phase 09.2 — splice attack dips + optional perc collision)
    p2_issues: list[str] = []
    splice_report = None
    if splice_samples:
        splice_report = audit_splice_boundaries(
            arr, sr, splice_samples, reference_downbeat_samples=reference_downbeat_samples
        )
        if splice_report["verdict"] == "FAIL":
            p2_issues.append(f"SPLICE_ATTACK_REGRESSION: {splice_report['failingBoundaryCount']} failing splice boundaries.")

    rhythm_col_report = None
    if base_drums_audio is not None and added_percussion_audio is not None:
        rhythm_col_report = audit_rhythm_layer_compatibility(base_drums_audio, added_percussion_audio, sr, bpm=expected_bpm)
        if rhythm_col_report["verdict"] == "FAIL":
            p2_issues.extend(rhythm_col_report["issues"])
    p2_status = "FAIL" if p2_issues else "PASS"

    # Pillar 3: Harmonic Integrity (Phase 09.3 — context-aware bar chord audit)
    n_bars = max(1, int((len(arr) / float(sr) - start_offset_sec) // bar_sec))
    harm_report = audit_bar_harmonic_context(
        arr, sr, bar_chords, bar_sec,
        start_offset_sec=start_offset_sec,
        max_bars=min(n_bars, 80),
        is_full_mix=is_full_mix,
    )
    p3_status = harm_report["verdict"]

    # Pillar 4: Musical Quality (Phase 09.4 — STRICTLY UNVERIFIED without human listening!)
    if user_approved is True:
        p4_status = "USER_APPROVED"
    elif user_approved is False:
        p4_status = "USER_REJECTED"
    elif agent_ear_audited:
        p4_status = "AGENT_AUDITED_USER_UNVERIFIED"
    else:
        p4_status = "MUSICAL_QUALITY_UNVERIFIED"

    technical_pass = (p1_status == "PASS" and p2_status == "PASS" and p3_status == "PASS")
    if not technical_pass:
        overall = "FAIL"
    elif p4_status == "USER_APPROVED":
        overall = "PASS"
    elif p4_status == "USER_REJECTED":
        overall = "FAIL"
    else:
        overall = "TECHNICAL_PASS_MUSICAL_UNVERIFIED"

    return {
        "schemaVersion": 2,
        "audioPath": str(ap),
        "overallStatus": overall,
        "technicalGatesPassed": technical_pass,
        "pillars": {
            "audioIntegrity": {"status": p1_status, "detail": audio_int},
            "rhythmIntegrity": {
                "status": p2_status,
                "issues": p2_issues,
                "spliceAudit": splice_report,
                "rhythmCollision": rhythm_col_report,
            },
            "harmonicIntegrity": {"status": p3_status, "detail": harm_report},
            "musicalQuality": {
                "status": p4_status,
                "agentEarAudited": agent_ear_audited,
                "agentEarNotes": agent_ear_notes,
                "userApproved": user_approved,
                "honestyNote": (
                    "Musical quality (hook catchiness, groove feel, vocal-band chemistry, "
                    "emotional flow) CANNOT be auto-passed by LUFS/BPM/Chroma/PANNs alone; "
                    "final approval remains UNVERIFIED until the user listens."
                ),
            },
        },
    }
