"""Phase 05.5-05.6 Deep Music Intelligence & Reference DNA Data Contracts (Sections 3, 23-29, 32, 37, 40, 42).

Strictly separates:
- Ingestion access states (`LINK_REGISTERED` .. `ANALYSIS_FAILED`)
- Evidence provenance states (`MEASURED`, `MODEL_ESTIMATED`, `AI_INTERPRETED`, `USER_CONFIRMED`, `UNCERTAIN`, `UNSUPPORTED`)
- Reference DNA vs Planned Music DNA vs Observed Music DNA
- Mapping lifecycle states (`ANALYZED` .. `VERIFIED` / `UNSUPPORTED`)
- Feature-specific similarity states (`VERIFIED`, `STRONG_MATCH`, `PARTIAL_MATCH`, `DIFFERENT`, `UNCERTAIN`, `UNSUPPORTED`)
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from engine.daw_workspace.schema import make_id, utc_now_iso

IngestionState = Literal[
    "LINK_REGISTERED",
    "METADATA_AVAILABLE",
    "AUDIO_AVAILABLE",
    "AUDIO_UNAVAILABLE",
    "ANALYSIS_RUNNING",
    "ANALYSIS_COMPLETED",
    "ANALYSIS_PARTIAL",
    "ANALYSIS_FAILED",
]

EvidenceStatus = Literal[
    "MEASURED",
    "MODEL_ESTIMATED",
    "AI_INTERPRETED",
    "USER_CONFIRMED",
    "UNCERTAIN",
    "UNSUPPORTED",
]

FeatureInfluenceState = Literal["LOCKED", "REFERENCE", "FREE", "UNSUPPORTED"]

SimilarityMode = Literal[
    "style_reference",
    "musical_structure_reference",
    "sound_reference",
    "detailed_reinterpretation",
    "authorized_reconstruction",
]

MappingLifecycleStage = Literal[
    "ANALYZED",
    "SELECTED",
    "MAPPED",
    "SENT_TO_ENGINE",
    "OBSERVED_IN_OUTPUT",
    "VERIFIED",
    "UNCERTAIN",
    "UNSUPPORTED",
]

FeatureMatchStatus = Literal[
    "VERIFIED",
    "STRONG_MATCH",
    "PARTIAL_MATCH",
    "DIFFERENT",
    "UNCERTAIN",
    "UNSUPPORTED",
]

ModelRegistryStatus = Literal[
    "RESEARCH_CANDIDATE",
    "NOT_INSTALLED",
    "INSTALLED",
    "READY",
    "VERIFIED",
    "BLOCKED",
    "REJECTED",
]

REFERENCE_FEATURE_KEYS: tuple[str, ...] = (
    "tempo",
    "time_signature",
    "chord_progression",
    "harmonic_character",
    "drum_groove",
    "bass_movement",
    "guitar_performance",
    "piano_performance",
    "melody_character",
    "instrumentation",
    "arrangement",
    "energy_curve",
    "sound_design",
    "spatial_character",
    "vocal_character",
)


class IntelModel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class EvidenceRecord(IntelModel):
    id: str = Field(default_factory=lambda: make_id("ev"))
    feature: str
    status: EvidenceStatus = "MEASURED"
    model: str
    modelVersion: str = "1.0"
    timeRangeSec: list[float] | None = None
    sourceAssetId: str | None = None
    method: str = ""
    value: Any = None
    alternatives: list[Any] = Field(default_factory=list)
    confidence: float | None = None
    limitations: str = ""


class ReferenceSourceInfo(IntelModel):
    type: Literal[
        "youtube_url",
        "youtube_music_url",
        "direct_audio_url",
        "local_audio_file",
        "local_video_file",
        "project_audio",
        "generated_take",
        "isolated_stem",
        "external_url",
    ] = "local_audio_file"
    url: str | None = None
    provider: str | None = None
    title: str | None = None
    artist: str | None = None
    durationSec: float | None = None
    audioAssetId: str | None = None
    audioRelativePath: str | None = None
    audioHash: str | None = None
    accessStatus: IngestionState = "LINK_REGISTERED"
    authorizationNote: str | None = None
    noticeKo: str | None = None
    noticeEn: str | None = None


class CoverageInfo(IntelModel):
    originalDurationSec: float = 0.0
    analyzedRanges: list[dict[str, float]] = Field(default_factory=list)
    analyzedDurationSec: float = 0.0
    coveragePct: float = 0.0
    isFullTrack: bool = True


class ReferenceIdentity(IntelModel):
    genreCandidates: list[dict[str, Any]] = Field(default_factory=list)
    styleDescriptors: list[str] = Field(default_factory=list)
    mood: list[str] = Field(default_factory=list)
    musicalCharacter: str | None = None
    evidenceStatus: EvidenceStatus = "MODEL_ESTIMATED"


class ReferenceMappingItem(IntelModel):
    feature: str
    influence: FeatureInfluenceState = "REFERENCE"
    stage: MappingLifecycleStage = "ANALYZED"
    targetChannel: str = ""  # e.g. "abc_tempo", "abc_chords", "style_prompt", "daw_fx", "unsupported"
    mappedValueSummary: str = ""
    observedInOutput: Any = None
    honestNote: str = ""


class ReferenceDNA(IntelModel):
    """Canonical unified Reference DNA combining all Deep Music Intelligence pillars (Section 23)."""

    schemaVersion: int = 1
    referenceId: str
    createdAt: str = Field(default_factory=utc_now_iso)
    source: ReferenceSourceInfo = Field(default_factory=ReferenceSourceInfo)
    coverage: CoverageInfo = Field(default_factory=CoverageInfo)
    preprocessing: dict[str, Any] = Field(default_factory=dict)
    stems: dict[str, Any] = Field(default_factory=dict)
    identity: ReferenceIdentity = Field(default_factory=ReferenceIdentity)
    rhythm: dict[str, Any] = Field(default_factory=dict)
    harmony: dict[str, Any] = Field(default_factory=dict)
    melody: dict[str, Any] = Field(default_factory=dict)
    instrumentation: list[dict[str, Any]] = Field(default_factory=list)
    performance: dict[str, Any] = Field(default_factory=dict)  # guitar / piano / bass / drums deep profiles
    arrangement: dict[str, Any] = Field(default_factory=dict)
    sound: dict[str, Any] = Field(default_factory=dict)
    relationships: list[dict[str, Any]] = Field(default_factory=list)
    vocalProfile: dict[str, Any] | None = None
    embeddingAssets: list[dict[str, Any]] = Field(default_factory=list)
    understandingReport: dict[str, Any] = Field(default_factory=dict)
    evidence: list[EvidenceRecord] = Field(default_factory=list)
    analysisProvenance: list[dict[str, Any]] = Field(default_factory=list)
    generationMappings: list[ReferenceMappingItem] = Field(default_factory=list)
