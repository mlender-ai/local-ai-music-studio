"""YuE2 Native Studio & Selective Music Editing engine (Phase 06.0)."""

from .assets import (
    ApprovalState,
    EditContract,
    EditScopeReport,
    SelectiveEditAsset,
    SongAsset,
    YuE2StudioStore,
    sha256_file,
)
from .bar_alignment import BarAlignmentEngine, BarAlignmentMap, ResolvedEditRegion
from .editing_engine import YuE2EditingEngine, parse_edit_contract, probe_studio_runtime
from .protection import OriginalProtectionReport, splice_window_preserving_original, verify_protected_regions

__all__ = [
    "ApprovalState",
    "BarAlignmentEngine",
    "BarAlignmentMap",
    "EditContract",
    "EditScopeReport",
    "OriginalProtectionReport",
    "ResolvedEditRegion",
    "SelectiveEditAsset",
    "SongAsset",
    "YuE2EditingEngine",
    "YuE2StudioStore",
    "parse_edit_contract",
    "probe_studio_runtime",
    "sha256_file",
    "splice_window_preserving_original",
    "verify_protected_regions",
]
