"""Phase 07 — Common Music Production Intelligence Engine (`engine/production_intelligence/`).

Genre-agnostic production quality recovery, reference intelligence, composition planning,
YuE2 native continuation, vocal compatibility, revision control, and Quality Gate V2.
Extends and reuses existing `engine/` subsystems without duplicating functionality.
"""

from .audio_integrity import scan_audio_integrity
from .composition_plan import (
    CompositionPlan,
    MotifDevelopmentStep,
    SectionArrangement,
    SoloProductionRules,
    audit_audio_dynamic_arc,
    audit_composition_variation,
    audit_score_compliance,
    compile_yue2_abc_and_lyrics,
)
from .continuation_engine import (
    Yue2GenerationArtifact,
    preserve_parent_prefix_sample_exact,
    probe_yue2_runtime_limits,
    run_yue2_native_generation,
)
from .crossfade_guard import (
    audit_splice_boundaries,
    place_section_with_overlap_guard,
    validate_crossfade_context,
)
from .harmonic_context import (
    ParsedChord,
    audit_bar_harmonic_context,
    classify_melodic_notes_against_chords,
    estimate_and_evaluate_chord_progression,
    parse_chord_symbol,
)
from .instrument_tuning import (
    TuningProbeResult,
    audit_rendered_pitch_probes,
    probe_vst3_preset_tuning,
)
from .quality_gate_v2 import evaluate_production_quality_gate_v2
from .reference_v2 import (
    ReferenceFeatureMap,
    ReferenceSourceContribution,
    SectionSpec,
    analyze_reference_audio_v2,
    check_yue2_audio_conditioning_capability,
    validate_yue2_style_prompt,
)
from .revision_guard import (
    RevisionHistoryLedger,
    RevisionRequest,
    compare_parent_vs_candidate,
    enforce_change_budget,
)
from .rhythm_collision import (
    PercussionRoleReport,
    audit_drum_fill_transition,
    audit_rhythm_layer_compatibility,
    classify_percussion_role,
)
from .time_alignment import (
    BlockAlignmentAudit,
    TimeAlignmentAuditReport,
    align_segment_pitch_preserving,
    audit_time_alignment_plan,
    compare_time_alignment_quality,
)
from .vocal_intelligence import (
    audit_instrumental_session_pocket,
    audit_vocal_melodic_contour,
    describe_vocal_asset_honesty,
    evaluate_vocal_compatibility_gate,
    validate_vocal_lyric_spacing,
)

__all__ = [
    "BlockAlignmentAudit",
    "TimeAlignmentAuditReport",
    "audit_time_alignment_plan",
    "compare_time_alignment_quality",
    "align_segment_pitch_preserving",
    "validate_crossfade_context",
    "place_section_with_overlap_guard",
    "audit_splice_boundaries",
    "PercussionRoleReport",
    "classify_percussion_role",
    "audit_rhythm_layer_compatibility",
    "audit_drum_fill_transition",
    "TuningProbeResult",
    "audit_rendered_pitch_probes",
    "probe_vst3_preset_tuning",
    "ParsedChord",
    "parse_chord_symbol",
    "classify_melodic_notes_against_chords",
    "audit_bar_harmonic_context",
    "estimate_and_evaluate_chord_progression",
    "scan_audio_integrity",
    "SectionSpec",
    "analyze_reference_audio_v2",
    "ReferenceSourceContribution",
    "ReferenceFeatureMap",
    "check_yue2_audio_conditioning_capability",
    "validate_yue2_style_prompt",
    "MotifDevelopmentStep",
    "SectionArrangement",
    "SoloProductionRules",
    "CompositionPlan",
    "compile_yue2_abc_and_lyrics",
    "audit_composition_variation",
    "audit_audio_dynamic_arc",
    "audit_score_compliance",
    "Yue2GenerationArtifact",
    "probe_yue2_runtime_limits",
    "preserve_parent_prefix_sample_exact",
    "run_yue2_native_generation",
    "validate_vocal_lyric_spacing",
    "evaluate_vocal_compatibility_gate",
    "describe_vocal_asset_honesty",
    "audit_vocal_melodic_contour",
    "audit_instrumental_session_pocket",
    "RevisionRequest",
    "enforce_change_budget",
    "compare_parent_vs_candidate",
    "RevisionHistoryLedger",
    "evaluate_production_quality_gate_v2",
]
