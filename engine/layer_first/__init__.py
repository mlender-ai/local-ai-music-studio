"""AI-Native DAW — Layer-First Architecture Package (Phases 01–12).

Five core engines:
1. Music Intelligence & Shared Musical Context V2 (`context_v2.py`, `conflict.py`)
2. Independent Performance Engine & Capability Registry (`capability_registry.py`, `sample_bank.py`, `renderers.py`, `performers.py`)
3. Harmonic Layering & Selective Editing Orchestrator (`orchestrator.py`)
4. Arrangement Intelligence V2 (`arrangement_v2.py`)
5. Non-Destructive Audio-First Session Store & Audio Integrity Gate (`schema.py`, `session_store.py`, `audio_gate.py`)
"""

from .arrangement_v2 import build_arrangement_variations, extend_session_section
from .audio_gate import audit_audio_integrity
from .capability_registry import (
    check_requested_articulations,
    find_session_samples_dir,
    get_layer_first_capability_registry,
    probe_acestep_local,
)
from .conflict import analyze_harmonic_conflicts
from .context_v2 import build_shared_musical_context
from .orchestrator import (
    create_independent_session,
    init_layer_first_project,
    regenerate_session_bars,
    render_project_layers_mix,
    switch_or_restore_session_take,
    update_session_fx_only,
)
from .performers import (
    DEFAULT_ALT_ROCK_CHORDS_8BAR,
    plan_bass_performance,
    plan_drum_performance,
    plan_guitar_performance,
    plan_harmonic_layer_performance,
)
from .renderers import DEFAULT_STUDIO_FX_BY_ROLE, process_session_fx, render_dry_performance
from .schema import (
    EditingContract,
    LayerFirstProjectState,
    PerformanceEvent,
    PerformancePlan,
    SessionAsset,
    SessionProtectionViolationError,
    SharedMusicalContextV2,
    UnsupportedCapabilityError,
)
from .session_store import (
    compute_full_session_fingerprint,
    create_project_snapshot,
    load_layer_first_state,
    recover_cross_agent_project,
    rollback_project_to_snapshot,
    set_session_approval_and_lock,
    snapshot_protected_sessions,
    verify_protected_sessions_intact,
)

__all__ = [
    "DEFAULT_ALT_ROCK_CHORDS_8BAR",
    "DEFAULT_STUDIO_FX_BY_ROLE",
    "EditingContract",
    "LayerFirstProjectState",
    "PerformanceEvent",
    "PerformancePlan",
    "SessionAsset",
    "SessionProtectionViolationError",
    "SharedMusicalContextV2",
    "UnsupportedCapabilityError",
    "analyze_harmonic_conflicts",
    "audit_audio_integrity",
    "build_arrangement_variations",
    "build_shared_musical_context",
    "check_requested_articulations",
    "compute_full_session_fingerprint",
    "create_independent_session",
    "create_project_snapshot",
    "extend_session_section",
    "find_session_samples_dir",
    "get_layer_first_capability_registry",
    "init_layer_first_project",
    "load_layer_first_state",
    "plan_bass_performance",
    "plan_drum_performance",
    "plan_guitar_performance",
    "plan_harmonic_layer_performance",
    "probe_acestep_local",
    "process_session_fx",
    "recover_cross_agent_project",
    "regenerate_session_bars",
    "render_dry_performance",
    "render_project_layers_mix",
    "rollback_project_to_snapshot",
    "set_session_approval_and_lock",
    "snapshot_protected_sessions",
    "switch_or_restore_session_take",
    "update_session_fx_only",
    "verify_protected_sessions_intact",
]
