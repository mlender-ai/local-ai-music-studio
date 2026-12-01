"""Audio-First Layer-First Architecture Data Schemas (Phase 02–10).

Defines strict, unit-explicit Pydantic models for:
- Independent `SessionAsset` (Section 2.2) with separate dry/processed audio, performance plan,
  articulation/phrase maps, approval & lock states, and separated quality verdicts (Section 10.2).
- Common `PerformancePlan` & `PerformanceEvent` (Section 4.1) cleanly decoupled from audio rendering.
- Explicit `EditingContract` (Section 7.2) required before every AI mutation.
- `SharedMusicalContextV2` (Section 5.2) separating analyzed, user-approved, and estimated facts.
- `CapabilityEntry` & `EngineCapabilityRegistry` (Section 3.3).
- `HarmonicConflictReport` (Section 5.5) & `AudioIntegrityReport` (Section 10.1).
- `LayerFirstProjectState` for zero-chat-history Cross-Agent Persistence (Section 9.3).
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from engine.daw_workspace.schema import make_id, utc_now_iso

InstrumentRole = Literal[
    "drums",
    "bass",
    "rhythm_guitar",
    "lead_guitar",
    "acoustic_guitar",
    "piano",
    "keys",
    "synth",
    "percussion",
    "vocal",
    "texture",
]

ApprovalState = Literal[
    "Draft",
    "Generated",
    "Audition",
    "Approved",
    "Locked",
    "Rejected",
    "Archived",
]

LockState = Literal["unlocked", "clip_locked", "track_locked"]

CapabilityStatus = Literal[
    "VERIFIED",
    "PARTIALLY_SUPPORTED",
    "RESEARCH_CANDIDATE",
    "UNSUPPORTED",
    "UNAVAILABLE",
]

SourceType = Literal[
    "real_sampled_session",
    "hybrid_performance",
    "neural_isolated",
    "audio_sample_library",
    "pro_synth",
    "soundfont_baseline",
]

TechnicalGateStatus = Literal["TECHNICAL_PASS", "TECHNICAL_FAIL", "PENDING"]
AudioIntegrityStatus = Literal["AUDIO_INTEGRITY_PASS", "AUDIO_INTEGRITY_FAIL", "PENDING"]
HarmonicCompatibilityStatus = Literal[
    "HARMONIC_COMPATIBILITY_PASS",
    "HARMONIC_COMPATIBILITY_WARNING",
    "HARMONIC_COMPATIBILITY_FAIL",
    "PENDING",
]
MusicalQualityStatus = Literal[
    "MUSICAL_QUALITY_UNVERIFIED",
    "USER_APPROVED",
    "USER_REJECTED",
]

PROTECTED_APPROVAL_STATES = frozenset(("Approved", "Locked"))


class LayerFirstModel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class SessionProtectionViolationError(RuntimeError):
    """Raised whenever a protected/locked session or region is mutated without explicit unlock."""

    def __init__(self, message: str, violations: list[dict[str, Any]] | None = None):
        super().__init__(message)
        self.violations = violations or []


class UnsupportedCapabilityError(ValueError):
    """Raised when a requested generation or articulation capability is unsupported/unavailable."""

    def __init__(self, message: str, capability: str, status: str, alternatives: list[str] | None = None):
        super().__init__(message)
        self.capability = capability
        self.status = status
        self.alternatives = alternatives or []


# ---------------------------------------------------------------------------
# Phase 04 — Decoupled Instrument Performance Plan
# ---------------------------------------------------------------------------

class PerformanceEvent(LayerFirstModel):
    id: str = Field(default_factory=lambda: make_id("evt"))
    pitch: int = Field(ge=0, le=127)
    voice: str = "main"  # e.g. kick, snare, hat, openhat, htom, ltom, crash, bass, guitar, chuck, keys
    startBeat: float = Field(ge=0.0)
    durationBeats: float = Field(gt=0.0, le=128.0)
    velocity: int = Field(default=96, ge=1, le=127)
    accent: float = Field(default=0.0, ge=-1.0, le=1.0)
    articulation: str = "normal"  # normal, ghost, palm_mute, muted_chuck, slide, hammer_on, pull_off, bend, double_stop, rake, open, choke, flam, rim
    humanOffsetMs: float = Field(default=0.0, ge=-80.0, le=80.0)
    phraseId: str | None = None
    # Guitar-specific real fretboard/picking structure (Section 4.4)
    stringIndex: int | None = Field(default=None, ge=1, le=6)  # 6=low E, 1=high E
    fret: int | None = Field(default=None, ge=0, le=24)
    pickingDirection: Literal["down", "up", "alternate", "finger", "rake", "none"] = "none"
    bendSemitones: float = Field(default=0.0, ge=-4.0, le=4.0)
    vibratoDepthCents: float = Field(default=0.0, ge=0.0, le=100.0)
    vibratoRateHz: float = Field(default=0.0, ge=0.0, le=12.0)
    slideFromSemitones: float = Field(default=0.0, ge=-12.0, le=12.0)
    damping: float = Field(default=0.0, ge=0.0, le=1.0)
    chordSymbol: str | None = None
    roleTag: str = ""


class PhraseSegment(LayerFirstModel):
    phraseId: str
    startBeat: float
    endBeat: float
    barStart: int
    barEnd: int
    role: str = "statement"  # statement, call, response, fill, rest, climax, turnaround
    densityNotesPerBeat: float = 0.0
    motifId: str | None = None
    dynamicLevel: str = "mf"


class PerformancePlan(LayerFirstModel):
    planId: str = Field(default_factory=lambda: make_id("ppl"))
    instrumentRole: InstrumentRole
    stylePreset: str
    genre: str = "alternative_rock"
    bpm: float = 128.0
    timeSignature: str = "4/4"
    key: str = "E minor"
    startBar: int = 1
    endBar: int = 8
    grooveProfile: dict[str, Any] = Field(default_factory=dict)
    dynamicsCurve: list[dict[str, Any]] = Field(default_factory=list)
    phrases: list[PhraseSegment] = Field(default_factory=list)
    restWindows: list[dict[str, float]] = Field(default_factory=list)
    articulationSummary: dict[str, int] = Field(default_factory=dict)
    unsupportedRequestedArticulations: list[dict[str, Any]] = Field(default_factory=list)
    events: list[PerformanceEvent] = Field(default_factory=list)
    musicalIntentNote: str = ""
    createdAt: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# Phase 10 — Separated Quality Gate & Audio Integrity Models
# ---------------------------------------------------------------------------

class AudioIntegrityReport(LayerFirstModel):
    status: AudioIntegrityStatus = "PENDING"
    sampleRate: int = 48000
    channels: int = 2
    durationSec: float = 0.0
    integratedLufs: float = -70.0
    truePeakDbtp: float = -70.0
    crestFactorDb: float = 0.0
    clippedSamples: int = 0
    unintendedSilenceDetected: bool = False
    maxSampleDiscontinuity: float = 0.0
    glitchDetected: bool = False
    stereoPhaseCorrelation: float = 1.0
    phaseConflictDetected: bool = False
    abnormalLoudnessJumpDb: float = 0.0
    issues: list[str] = Field(default_factory=list)


class HarmonicConflictItem(LayerFirstModel):
    bar: int
    beat: float
    kind: Literal[
        "pitch_clash",
        "unintended_dissonance",
        "sustained_non_chord_tone",
        "register_overlap",
        "low_end_mud",
        "vocal_masking",
        "lead_competition",
        "rhythm_accent_clash",
        "over_density",
    ]
    severity: Literal["info", "warning", "error"]
    description: str
    affectedRoles: list[str] = Field(default_factory=list)


class HarmonicConflictReport(LayerFirstModel):
    status: HarmonicCompatibilityStatus = "PENDING"
    targetRole: str
    comparedAgainstRoles: list[str] = Field(default_factory=list)
    chordToneRatio: float = 1.0
    tensionToleranceNote: str = ""
    lowEndOverlapRatio: float = 0.0
    registerSeparationSemitones: float = 0.0
    rhythmLockScore: float = 1.0
    densityNotesPerBeat: float = 0.0
    conflicts: list[HarmonicConflictItem] = Field(default_factory=list)
    recommendation: Literal["APPLY", "APPLY_WITH_REVIEW", "DO_NOT_ADD_LAYER"] = "APPLY"
    listeningNote: str = (
        "Technical conflict detection assists arrangement decisions and NEVER replaces human listening."
    )


class QualityGateVerdict(LayerFirstModel):
    technicalStatus: TechnicalGateStatus = "PENDING"
    audioIntegrityStatus: AudioIntegrityStatus = "PENDING"
    harmonicCompatibilityStatus: HarmonicCompatibilityStatus = "PENDING"
    musicalQualityStatus: MusicalQualityStatus = "MUSICAL_QUALITY_UNVERIFIED"
    audioIntegrity: AudioIntegrityReport | None = None
    harmonicConflict: HarmonicConflictReport | None = None
    userFeedbackNote: str = ""
    updatedAt: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# Phase 02 — Audio-First Session Asset (Section 2.2)
# ---------------------------------------------------------------------------

class SessionAsset(LayerFirstModel):
    projectId: str
    sessionId: str = Field(default_factory=lambda: make_id("ses"))
    trackId: str
    instrumentRole: InstrumentRole
    audioAssetId: str  # Active audio asset bound on the DAW timeline (processed or dry)
    dryAudioAssetId: str  # Immutable dry performance WAV (never overwritten by FX tweaks!)
    processedAudioAssetId: str | None = None  # Rendered FX-processed WAV
    sourceType: SourceType = "real_sampled_session"
    startBar: int = Field(default=1, ge=1)
    endBar: int = Field(default=8, ge=1)
    tempoMap: list[dict[str, Any]] = Field(default_factory=list)
    key: str = "E minor"
    chordContext: list[dict[str, Any]] = Field(default_factory=list)
    performancePlanPath: str | None = None  # Externalized immutable plan JSON inside project dir
    performancePlanSummary: dict[str, Any] = Field(default_factory=dict)
    articulationMap: dict[str, int] = Field(default_factory=dict)
    phraseMap: list[dict[str, Any]] = Field(default_factory=list)
    sourceEngine: str = "real_sampled_session"
    generationParameters: dict[str, Any] = Field(default_factory=dict)
    parentSessionId: str | None = None
    takeVersion: int = 1
    takeLabel: str = "Take 1"
    fxChainSnapshot: list[dict[str, Any]] = Field(default_factory=list)
    approvalState: ApprovalState = "Generated"
    lockState: LockState = "unlocked"
    protectionFingerprint: str = ""
    qualityGate: QualityGateVerdict = Field(default_factory=QualityGateVerdict)
    previewPaths: dict[str, str] = Field(default_factory=dict)  # solo, inContext, beforeAfter
    createdAt: str = Field(default_factory=utc_now_iso)
    updatedAt: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# Phase 05 — Shared Musical Context V2 (Section 5.2)
# ---------------------------------------------------------------------------

class ContextFact(LayerFirstModel):
    value: Any
    provenance: Literal["user_approved", "analyzed", "estimated", "default"] = "analyzed"
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class SharedMusicalContextV2(LayerFirstModel):
    projectId: str
    baseRevision: int
    # Timing Context
    bpm: ContextFact
    tempoMap: list[dict[str, Any]] = Field(default_factory=list)
    timeSignature: ContextFact
    beatGridSec: list[float] = Field(default_factory=list)
    barBoundariesBeats: list[float] = Field(default_factory=list)
    groove: dict[str, Any] = Field(default_factory=dict)  # kickBeats, snareBeats, snareOffsetMs, swingRatio
    # Harmonic Context
    key: ContextFact
    scale: ContextFact
    chordTimeline: list[dict[str, Any]] = Field(default_factory=list)
    chordVoicings: dict[str, list[int]] = Field(default_factory=dict)
    bassMovement: list[dict[str, Any]] = Field(default_factory=list)
    harmonicTension: float = 0.0
    borrowedChords: list[str] = Field(default_factory=list)
    # Melodic Context
    mainMelodyNotes: list[dict[str, Any]] = Field(default_factory=list)
    signatureMotif: list[dict[str, Any]] = Field(default_factory=list)
    leadPhrases: list[dict[str, Any]] = Field(default_factory=list)
    occupiedRegistersByRole: dict[str, dict[str, Any]] = Field(default_factory=dict)
    availableSpaceWindows: list[dict[str, Any]] = Field(default_factory=list)
    # Arrangement Context
    totalBars: int = 8
    sections: list[dict[str, Any]] = Field(default_factory=list)
    instrumentActivityMatrix: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)
    energyCurveByBar: list[float] = Field(default_factory=list)
    densityByBar: list[float] = Field(default_factory=list)
    approvedSessionIds: list[str] = Field(default_factory=list)
    lockedTrackIds: list[str] = Field(default_factory=list)
    computedAt: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# Phase 07 — Explicit Editing Contract (Section 7.2) & Snapshots
# ---------------------------------------------------------------------------

class EditingContract(LayerFirstModel):
    contractId: str = Field(default_factory=lambda: make_id("ctr"))
    projectId: str
    baseRevision: int
    targetTrackId: str | None = None
    targetRole: InstrumentRole
    targetRangeBars: tuple[int, int] = (1, 8)
    requestedChanges: str
    protectedTrackIds: list[str] = Field(default_factory=list)
    protectedRegions: list[dict[str, Any]] = Field(default_factory=list)
    generationMethod: Literal[
        "new_independent_session",
        "alternative_take",
        "selective_bar_regeneration",
        "arrangement_variation",
        "section_extension",
        "fx_only_update",
        "rollback_restore",
        "blocked_unsupported",
    ]
    requiredCapabilities: list[str] = Field(default_factory=list)
    blocked: bool = False
    blockReason: str = ""
    createdAt: str = Field(default_factory=utc_now_iso)


class ProjectSnapshot(LayerFirstModel):
    snapshotId: str = Field(default_factory=lambda: make_id("snp"))
    label: str
    projectRevision: int
    createdAt: str = Field(default_factory=utc_now_iso)
    tracksSnapshot: list[dict[str, Any]] = Field(default_factory=list)
    sectionsSnapshot: list[dict[str, Any]] = Field(default_factory=list)
    chordTrackSnapshot: list[dict[str, Any]] = Field(default_factory=list)
    sessionsSnapshot: dict[str, dict[str, Any]] = Field(default_factory=dict)
    activeSessionByTrack: dict[str, str] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Phase 03 — Capability Registry Entry (Section 3.3)
# ---------------------------------------------------------------------------

class CapabilityEntry(LayerFirstModel):
    engineId: str
    name: str
    strategy: Literal["Strategy_A_Neural", "Strategy_B_RealSample", "Strategy_C_Hybrid"]
    supportedRoles: list[str] = Field(default_factory=list)
    overallStatus: CapabilityStatus
    isolatedAudioGeneration: CapabilityStatus
    zeroInstrumentBleed: CapabilityStatus
    chordProgressionControl: CapabilityStatus
    melodyControl: CapabilityStatus
    bpmMeterControl: CapabilityStatus
    existingMusicConditioning: CapabilityStatus
    selectiveRangeRegeneration: CapabilityStatus
    articulationControl: CapabilityStatus
    localExecutable: CapabilityStatus
    runtimeAndMemoryNote: str = ""
    license: str = ""
    articulationMatrix: dict[str, CapabilityStatus] = Field(default_factory=dict)
    empiricalEvidence: str = ""
    verifiedAt: str | None = None


# ---------------------------------------------------------------------------
# Phase 09 — Cross-Agent Persistent Project State (Section 9.3)
# ---------------------------------------------------------------------------

class LayerFirstProjectState(LayerFirstModel):
    schemaVersion: str = "2.0.0"
    projectId: str
    musicalIdentity: dict[str, Any] = Field(default_factory=dict)
    sessions: dict[str, SessionAsset] = Field(default_factory=dict)  # sessionId -> SessionAsset
    activeSessionByTrack: dict[str, str] = Field(default_factory=dict)  # trackId -> sessionId
    sessionHistoryByTrack: dict[str, list[str]] = Field(default_factory=dict)  # trackId -> [sessionId...]
    protectedRegions: list[dict[str, Any]] = Field(default_factory=list)  # [{trackId, startBar, endBar, reason}]
    editContracts: list[dict[str, Any]] = Field(default_factory=list)
    userFeedback: list[dict[str, Any]] = Field(default_factory=list)
    snapshots: list[ProjectSnapshot] = Field(default_factory=list)
    arrangementVariations: list[dict[str, Any]] = Field(default_factory=list)
    lastContextSummary: dict[str, Any] = Field(default_factory=dict)
    updatedAt: str = Field(default_factory=utc_now_iso)
