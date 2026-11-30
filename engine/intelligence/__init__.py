"""Phase 05.5-05.6 Deep Music Intelligence & Reference-Conditioned Production Engine."""

from .arrangement_sound import (
    analyze_arrangement_and_transitions,
    analyze_sound_fx_and_mix,
    analyze_vocal_foundation,
)
from .compiler_similarity import (
    build_music_dna_from_reference_dna,
    compare_audio_to_reference,
    compile_reference_to_yue2,
    plan_analysis_driven_refinement,
)
from .ingestion import (
    analyze_stem_intelligence,
    preprocess_reference_audio,
    register_reference_url_v2,
    resolve_reference_audio_v2,
)
from .melody_performance import (
    analyze_bass_intelligence,
    analyze_guitar_intelligence,
    analyze_melody_and_motifs,
    analyze_piano_keys_intelligence,
)
from .registry import get_model_capability_registry
from .rhythm_harmony import analyze_deep_harmony, analyze_deep_rhythm, analyze_drum_performance
from .schema import (
    REFERENCE_FEATURE_KEYS,
    EvidenceRecord,
    ReferenceDNA,
    ReferenceIdentity,
    ReferenceMappingItem,
    ReferenceSourceInfo,
)
from .semantic_dna import (
    analyze_musical_relationships,
    analyze_reference_deep,
    build_reference_understanding_report,
    detect_multi_reference_conflicts,
    extract_music_embeddings,
    validate_reference_influences,
)
from .service import (
    analyze_reference_music_service,
    analyze_reference_range_service,
    compare_generated_audio_to_reference_service,
    compare_references_service,
    compile_reference_to_yue2_service,
    create_reference_production_plan_service,
    generate_reference_conditioned_music_service,
    get_model_capability_registry_service,
    get_reference_dna_service,
    get_reference_evidence_service,
    get_reference_profile_service,
    get_reference_stems_service,
    refine_reference_conditioned_music_service,
    register_reference_url_service,
    resolve_reference_audio_service,
)

__all__ = [
    "EvidenceRecord",
    "REFERENCE_FEATURE_KEYS",
    "ReferenceDNA",
    "ReferenceIdentity",
    "ReferenceMappingItem",
    "ReferenceSourceInfo",
    "analyze_arrangement_and_transitions",
    "analyze_bass_intelligence",
    "analyze_deep_harmony",
    "analyze_deep_rhythm",
    "analyze_drum_performance",
    "analyze_guitar_intelligence",
    "analyze_melody_and_motifs",
    "analyze_musical_relationships",
    "analyze_piano_keys_intelligence",
    "analyze_reference_deep",
    "analyze_reference_music_service",
    "analyze_reference_range_service",
    "analyze_sound_fx_and_mix",
    "analyze_stem_intelligence",
    "analyze_vocal_foundation",
    "build_music_dna_from_reference_dna",
    "build_reference_understanding_report",
    "compare_audio_to_reference",
    "compare_generated_audio_to_reference_service",
    "compare_references_service",
    "compile_reference_to_yue2",
    "compile_reference_to_yue2_service",
    "create_reference_production_plan_service",
    "detect_multi_reference_conflicts",
    "extract_music_embeddings",
    "generate_reference_conditioned_music_service",
    "get_model_capability_registry",
    "get_model_capability_registry_service",
    "get_reference_dna_service",
    "get_reference_evidence_service",
    "get_reference_profile_service",
    "get_reference_stems_service",
    "plan_analysis_driven_refinement",
    "preprocess_reference_audio",
    "refine_reference_conditioned_music_service",
    "register_reference_url_service",
    "register_reference_url_v2",
    "resolve_reference_audio_service",
    "resolve_reference_audio_v2",
    "validate_reference_influences",
]
