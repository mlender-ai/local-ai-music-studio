"""Phase 05.8 — Neural Performance Generation, Hybrid Pipeline, and Validation Engine."""

from .adapter import (
    ModelConfig,
    MusicalContext,
    NeuralPerformanceEngine,
    NeuralPerformanceRequest,
    NeuralPerformanceResult,
    TargetRange,
)
from .hybrid_pipeline import (
    SelectiveRecompositionLedger,
    TakeVersionRecord,
    linear_level_matched_mix,
    sha256_file,
    splice_bar_range_stem,
)
from .validator import evaluate_conditioning_proof, validate_generated_stem

__all__ = [
    "ModelConfig",
    "MusicalContext",
    "NeuralPerformanceEngine",
    "NeuralPerformanceRequest",
    "NeuralPerformanceResult",
    "SelectiveRecompositionLedger",
    "TakeVersionRecord",
    "TargetRange",
    "evaluate_conditioning_proof",
    "linear_level_matched_mix",
    "sha256_file",
    "splice_bar_range_stem",
    "validate_generated_stem",
]
