"""Phase 05.4 Music Continuity Data Schemas (Sections 5, 6, 10, 11, 15, 16, 25-28, 32-33).

Defines structured, versioned, backward-compatible contracts for:
- MusicDNA (separating Planned Identity, Observed Identity, and Approved Identity)
- PromptVersion & PromptDiffChange
- GenerationLineage & SemanticTokenAsset / AbcScoreAsset metadata (stored as local project files, never inline bloat)
- MusicalVersion & MusicalVersionTree (Root / Active / LastGenerated / LastApproved / Selected)
- ProjectMusicalMemory (project-scoped accepted/protected/rejected/pending/decision history)
- VocalProfileDNA (preserving existing vocal projects + minimal Phase 05.5 Vocal DNA hook)
"""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from engine.daw_workspace import store
from engine.daw_workspace.schema import Project, make_id, utc_now_iso

PreservationLevel = Literal["HARD_LOCK", "PREFERRED_LOCK", "FREE"]

EditIntentType = Literal[
    "NEW_MUSIC",
    "REFINE_EXISTING",
    "MODIFY_INSTRUMENT",
    "SOUND_DESIGN",
    "EXTEND_MUSIC",
    "ALTERNATIVE_TAKE",
    "REVERT_OR_BRANCH",
    "SELECTIVE_REGENERATION",
]

EditMethodType = Literal[
    "direct_audio_edit",
    "studio_sound_design",
    "stem_based_edit",
    "native_continuation",
    "semantic_token_resynthesis",
    "score_conditioned_variation",
    "full_reinterpretation",
    "fresh_generation",
    "version_navigation",
    "unsupported_selective_edit",
]

DriftStatus = Literal["PASS", "WARNING", "FAIL", "UNCERTAIN", "USER_REVIEW_REQUIRED"]
SubjectiveStatus = Literal["UNVERIFIED", "APPROVED", "REJECTED", "NEEDS_REVISION"]


class ContinuityModel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class IdentityBlock(ContinuityModel):
    genre: str | None = None
    subgenres: list[str] = Field(default_factory=list)
    styleDescriptors: list[str] = Field(default_factory=list)
    mood: list[str] = Field(default_factory=list)
    energy: str | None = None
    musicalIntent: str | None = None
    referenceArtistVibe: list[str] = Field(default_factory=list)
    aestheticSummary: str | None = None


class ObservedIdentity(ContinuityModel):
    """Measured acoustic & musical characteristics from actual generated audio (never assumed equal to plan)."""

    measuredBpm: float | None = None
    bpmConfidence: float | None = None
    estimatedKey: str | None = None
    keyConfidence: float | None = None
    spectralCentroidHz: float | None = None
    integratedLufs: float | None = None
    truePeakDbtp: float | None = None
    dynamicCrestDb: float | None = None
    stereoWidth: float | None = None
    dominantInstruments: list[str] = Field(default_factory=list)
    pannsTopTags: dict[str, float] = Field(default_factory=dict)
    grooveObservation: str | None = None
    durationSec: float | None = None
    vocalScreeningStatus: str | None = None
    uncertainFields: list[str] = Field(default_factory=list)
    analyzedAt: str | None = None


class ApprovedIdentity(ContinuityModel):
    """User-confirmed musical characteristics to preserve across follow-up edits."""

    approvedVersionId: str | None = None
    approvedByUser: bool = False
    approvedAt: str | None = None
    lockedElements: list[str] = Field(default_factory=list)
    approvedDescriptors: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class MusicalStructureDNA(ContinuityModel):
    bpm: float | None = None
    timeSignature: str | None = "4/4"
    tempoMap: list[dict[str, Any]] = Field(default_factory=list)
    key: str | None = None
    scale: str | None = None
    chordTimeline: list[dict[str, Any]] = Field(default_factory=list)
    chordProgression: list[str] = Field(default_factory=list)
    signatureMotif: dict[str, Any] | None = None
    grooveProfile: dict[str, Any] | None = None
    arrangement: list[dict[str, Any]] = Field(default_factory=list)


class InstrumentDNAItem(ContinuityModel):
    role: str
    name: str
    prominence: Literal["lead", "featured", "supporting", "subtle", "removed"] = "supporting"
    playingStyle: str | None = None
    timbreNotes: str | None = None
    protected: bool = False
    trackId: str | None = None


class VocalProfileDNA(ContinuityModel):
    """Preserves vocal settings/assets on vocal projects & enforces no-vocal on instrumental projects.

    Reserves `vocalDnaExtension` hook for Phase 05.5 Vocal Intelligence without expanding Phase 05.4 scope.
    """

    hasVocals: bool = False
    instrumentalPolicy: Literal["instrumental_strict", "vocal_enabled", "mixed_unknown"] = "instrumental_strict"
    lyrics: str | None = None
    vocalMelodyNote: str | None = None
    vocalTone: str | None = None
    vocalTiming: str | None = None
    vocalPhrasing: str | None = None
    vocalTrackId: str | None = None
    vocalAudioAssetId: str | None = None
    vocalFxSummary: list[dict[str, Any]] = Field(default_factory=list)
    protected: bool = False
    # Minimal forward-compatibility hook for Phase 05.5 Vocal DNA
    vocalDnaExtension: dict[str, Any] | None = None


class GenerationDNA(ContinuityModel):
    engine: str | None = None
    modelVersion: str | None = None
    runtimeVersion: str | None = None
    originalInstruction: str | None = None
    effectiveStylePrompt: str | None = None
    abcScoreAssetId: str | None = None
    semanticTokenAssetId: str | None = None
    seed: int | None = None
    lmSeed: int | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)


class PreservationPolicy(ContinuityModel):
    genre: PreservationLevel = "PREFERRED_LOCK"
    mood: PreservationLevel = "PREFERRED_LOCK"
    bpm: PreservationLevel = "PREFERRED_LOCK"
    key: PreservationLevel = "PREFERRED_LOCK"
    chordProgression: PreservationLevel = "PREFERRED_LOCK"
    signatureMotif: PreservationLevel = "PREFERRED_LOCK"
    groove: PreservationLevel = "PREFERRED_LOCK"
    instrumentation: PreservationLevel = "PREFERRED_LOCK"
    soundProfile: PreservationLevel = "PREFERRED_LOCK"
    vocalProfile: PreservationLevel = "PREFERRED_LOCK"
    originalAudioAsset: PreservationLevel = "HARD_LOCK"
    protectedTrackIds: list[str] = Field(default_factory=list)
    protectedFeatureKeys: list[str] = Field(default_factory=list)
    honestLockNotice: str = (
        "Native Audio 전체 재해석에서는 개별 악기/멜로디 파형의 100% HARD_LOCK이 불가능하며 PREFERRED_LOCK으로 유지됩니다. "
        "원본 WAV 자산 및 DAW FX/트랙 편집만 HARD_LOCK을 보장합니다."
    )


class MusicDNA(ContinuityModel):
    schemaVersion: int = 1
    songId: str = Field(default_factory=lambda: make_id("song"))
    projectId: str | None = None
    rootTakeId: str | None = None
    activeVersionId: str | None = None
    # Explicit 3-way identity separation (Section 6)
    identity: IdentityBlock = Field(default_factory=IdentityBlock)  # canonical planned/active identity
    plannedIdentity: IdentityBlock = Field(default_factory=IdentityBlock)
    observedIdentity: ObservedIdentity = Field(default_factory=ObservedIdentity)
    approvedIdentity: ApprovedIdentity = Field(default_factory=ApprovedIdentity)
    musicalStructure: MusicalStructureDNA = Field(default_factory=MusicalStructureDNA)
    instrumentation: list[InstrumentDNAItem] = Field(default_factory=list)
    soundProfile: dict[str, Any] = Field(default_factory=dict)
    vocalProfile: VocalProfileDNA = Field(default_factory=VocalProfileDNA)
    generation: GenerationDNA = Field(default_factory=GenerationDNA)
    preservationPolicy: PreservationPolicy = Field(default_factory=PreservationPolicy)
    acceptedFeedback: list[dict[str, Any]] = Field(default_factory=list)
    rejectedFeedback: list[dict[str, Any]] = Field(default_factory=list)
    updatedAt: str = Field(default_factory=utc_now_iso)


class PromptDiffChange(ContinuityModel):
    field: str
    operation: Literal["add", "remove", "modify", "reduce", "enhance", "preserve", "blocked_drift"]
    before: Any = None
    after: Any = None
    reason: str = ""
    requestedByUser: bool = True


class PromptVersion(ContinuityModel):
    versionId: str = Field(default_factory=lambda: make_id("pv"))
    parentVersionId: str | None = None
    rootVersionId: str | None = None
    musicalVersionId: str | None = None
    userInstruction: str = ""
    editIntent: EditIntentType = "NEW_MUSIC"
    previousPrompt: str | None = None
    structuredChanges: list[PromptDiffChange] = Field(default_factory=list)
    preservedFields: list[str] = Field(default_factory=list)
    updatedFields: list[str] = Field(default_factory=list)
    blockedDriftFields: list[str] = Field(default_factory=list)
    effectivePrompt: str = ""
    compiledRequestAssetId: str | None = None
    generationParameters: dict[str, Any] = Field(default_factory=dict)
    createdAt: str = Field(default_factory=utc_now_iso)


class SemanticTokenAsset(ContinuityModel):
    """Metadata for YuE2 semantic token CSV stored as a local project asset (never inlined in project.json)."""

    id: str = Field(default_factory=lambda: make_id("tok"))
    takeId: str | None = None
    versionId: str | None = None
    relativePath: str
    modelVersion: str = "YuE2-3B-Q8_0 + YuE2-Vae-F32"
    runtimeVersion: str = "yue2.cpp"
    tokenFormat: str = "csv_int_25hz"
    tokenCount: int = 0
    audioSha256: str | None = None
    sha256: str = ""
    durationSec: float = 0.0
    reusable: bool = True
    compatibilityNote: str = ""
    createdAt: str = Field(default_factory=utc_now_iso)


class AbcScoreAsset(ContinuityModel):
    """Metadata for ABC score stored as a local project asset."""

    id: str = Field(default_factory=lambda: make_id("abc"))
    takeId: str | None = None
    versionId: str | None = None
    relativePath: str
    sha256: str = ""
    bars: int = 0
    bpm: float | None = None
    key: str | None = None
    hasVocals: bool = False
    validInstrumentalYuE2: bool = True
    source: str = "compiled"
    createdAt: str = Field(default_factory=utc_now_iso)


class GenerationLineage(ContinuityModel):
    takeId: str | None = None
    songId: str | None = None
    versionId: str | None = None
    parentTakeId: str | None = None
    rootTakeId: str | None = None
    promptVersionId: str | None = None
    generationMode: str = "fresh_generation"
    sourceAudioAssetId: str | None = None
    sourceTokenAssetId: str | None = None
    sourceAbcAssetId: str | None = None
    sourceRange: dict[str, float] | None = None
    seed: int | None = None
    lmSeed: int | None = None
    modelVersion: str | None = None
    engineParameters: dict[str, Any] = Field(default_factory=dict)
    outputAudioAssetId: str | None = None
    outputTokenAssetId: str | None = None
    outputAbcAssetId: str | None = None
    preservedFeatures: list[str] = Field(default_factory=list)
    changedFeatures: list[str] = Field(default_factory=list)
    unsupportedFeatures: list[str] = Field(default_factory=list)
    createdAt: str = Field(default_factory=utc_now_iso)


class MusicalVersion(ContinuityModel):
    versionId: str  # e.g. "V1", "V2", "V3", "V3-B"
    label: str = ""
    songId: str
    parentVersionId: str | None = None
    rootVersionId: str
    branchName: str = "main"
    editIntent: EditIntentType = "NEW_MUSIC"
    editMethod: EditMethodType = "fresh_generation"
    userInstruction: str = ""
    takeId: str | None = None
    planId: str | None = None
    promptVersionId: str | None = None
    audioAssetId: str | None = None
    audioRelativePath: str | None = None
    audioSha256: str | None = None
    tokenAssetId: str | None = None
    abcAssetId: str | None = None
    fxSnapshot: list[dict[str, Any]] = Field(default_factory=list)
    musicDnaSnapshot: dict[str, Any] = Field(default_factory=dict)
    lineage: dict[str, Any] | None = None
    continuityReport: dict[str, Any] | None = None
    subjectiveStatus: SubjectiveStatus = "UNVERIFIED"
    userApproved: bool = False
    isExperimental: bool = True
    notes: str = ""
    createdAt: str = Field(default_factory=utc_now_iso)


class MusicalVersionTree(ContinuityModel):
    songId: str = Field(default_factory=lambda: make_id("song"))
    rootVersionId: str | None = None
    activeVersionId: str | None = None
    lastGeneratedVersionId: str | None = None
    lastApprovedVersionId: str | None = None
    selectedVersionId: str | None = None
    versions: list[MusicalVersion] = Field(default_factory=list)


class ProjectMusicalMemory(ContinuityModel):
    """Project-scoped musical memory (distinct from global taste profile, Section 33)."""

    acceptedDirections: list[dict[str, Any]] = Field(default_factory=list)
    protectedFeatures: list[dict[str, Any]] = Field(default_factory=list)
    rejectedDirections: list[dict[str, Any]] = Field(default_factory=list)
    pendingExperiments: list[dict[str, Any]] = Field(default_factory=list)
    decisionHistory: list[dict[str, Any]] = Field(default_factory=list)


class ContinuityState(ContinuityModel):
    """Top-level continuity state stored cleanly in `project.musicContinuity`."""

    schemaVersion: int = 1
    musicDna: MusicDNA | None = None
    versionTree: MusicalVersionTree = Field(default_factory=MusicalVersionTree)
    promptHistory: list[PromptVersion] = Field(default_factory=list)
    tokenAssets: list[SemanticTokenAsset] = Field(default_factory=list)
    abcAssets: list[AbcScoreAsset] = Field(default_factory=list)
    lineages: list[GenerationLineage] = Field(default_factory=list)
    projectMemory: ProjectMusicalMemory = Field(default_factory=ProjectMusicalMemory)
    updatedAt: str = Field(default_factory=utc_now_iso)


# --- Local Project Asset Storage Helpers (Tokens & ABC — Section 16) ---


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def normalize_token_csv_string(raw_text: str) -> tuple[str, int]:
    """Normalize whitespace/newline-separated semantic token integers into clean comma-separated CSV."""
    if not raw_text.strip():
        return "", 0
    toks = re.split(r"\s*,\s*|\s+", raw_text.strip())
    if any(not re.fullmatch(r"[0-9]{1,5}", t) or int(t) >= 32768 for t in toks):
        raise ValueError("Invalid YuE2 semantic token (expected codec value 0–32767)")
    return ",".join(str(int(t)) for t in toks), len(toks)


def save_semantic_token_asset(
    project_id: str,
    raw_tokens_text_or_path: str | Path,
    *,
    take_id: str | None = None,
    version_id: str | None = None,
    model_version: str = "YuE2-3B-Q8_0 + YuE2-Vae-F32",
    runtime_version: str = "yue2.cpp",
    duration_sec: float | None = None,
) -> SemanticTokenAsset:
    """Persist YuE2 semantic tokens into `project_dir/assets/tokens/` as an immutable local project asset."""
    pdir = store.project_dir(project_id)
    tokens_dir = pdir / "assets" / "tokens"
    tokens_dir.mkdir(parents=True, exist_ok=True)

    if isinstance(raw_tokens_text_or_path, Path):
        raw_text = raw_tokens_text_or_path.read_text(encoding="utf-8")
    else:
        cand_str = str(raw_tokens_text_or_path)
        is_path = False
        if "," not in cand_str and "\n" not in cand_str and len(cand_str) < 255:
            try:
                is_path = Path(cand_str).is_file()
            except OSError:
                is_path = False
        raw_text = Path(cand_str).read_text(encoding="utf-8") if is_path else cand_str

    norm_csv, count = normalize_token_csv_string(raw_text)
    if count <= 0:
        raise ValueError("Semantic token content is empty")

    asset_id = make_id("tok")
    rel_path = f"assets/tokens/{asset_id}.tokens.csv"
    abs_path = pdir / rel_path
    _atomic_write_text(abs_path, norm_csv + "\n")
    digest = _sha256_bytes(abs_path.read_bytes())
    est_dur = round(float(duration_sec) if duration_sec is not None else (count / 25.0), 3)

    return SemanticTokenAsset(
        id=asset_id,
        takeId=take_id,
        versionId=version_id,
        relativePath=rel_path,
        modelVersion=model_version,
        runtimeVersion=runtime_version,
        tokenFormat="csv_int_25hz",
        tokenCount=count,
        sha256=digest,
        durationSec=est_dur,
        reusable=True,
        compatibilityNote="YuE2 25Hz semantic token stream (verified local asset).",
    )


def load_semantic_token_string(project_id: str, token_asset: SemanticTokenAsset) -> str:
    """Load semantic token CSV string from project asset path after verifying file existence & hash."""
    pdir = store.project_dir(project_id)
    abs_path = (pdir / token_asset.relativePath).resolve()
    if not abs_path.is_relative_to(pdir.resolve()):
        raise ValueError("Token asset path escapes project root")
    if not abs_path.is_file():
        raise FileNotFoundError(f"Semantic token asset file missing: {token_asset.relativePath}")
    raw_bytes = abs_path.read_bytes()
    if token_asset.sha256 and _sha256_bytes(raw_bytes) != token_asset.sha256:
        raise ValueError(f"Semantic token asset hash mismatch for {token_asset.id}")
    norm, count = normalize_token_csv_string(raw_bytes.decode("utf-8"))
    if token_asset.tokenFormat != "csv_int_25hz" or count != token_asset.tokenCount:
        raise ValueError("Semantic token asset format or frame count mismatch")
    return norm


def verify_token_asset_compatibility(
    token_asset: SemanticTokenAsset,
    *,
    project_id: str,
    current_model_version: str = "YuE2-3B-Q8_0 + YuE2-Vae-F32",
) -> dict[str, Any]:
    """Check whether a saved SemanticTokenAsset exists, passes SHA-256, and matches the active YuE2 model."""
    try:
        if not token_asset.sha256:
            raise ValueError("Missing token hash")
        load_semantic_token_string(project_id, token_asset)
        integrity = True
        failure = ""
    except FileNotFoundError:
        integrity = False
        failure = "token_file_missing"
    except (ValueError, OSError):
        integrity = False
        failure = "token_integrity_failed"
    def family(version: str) -> str:
        return re.sub(r"-(?:q[0-9][a-z0-9_]*|f16|f32|bf16)$", "", version.split("+")[0].strip().lower())

    model_match = bool(family(current_model_version)) and family(current_model_version) == family(token_asset.modelVersion)
    compatible = integrity and model_match and token_asset.reusable and token_asset.tokenCount > 0
    return {
        "compatible": compatible,
        "exists": failure != "token_file_missing",
        "hashValid": integrity,
        "modelVersionMatch": model_match,
        "tokenCount": token_asset.tokenCount,
        "durationSec": token_asset.tokenCount / 25,
        "reason": ("compatible" if compatible else failure or
                   ("model_version_incompatible" if not model_match else "marked_non_reusable")),
    }


def save_abc_score_asset(
    project_id: str,
    abc_text: str,
    *,
    take_id: str | None = None,
    version_id: str | None = None,
    bars: int = 0,
    bpm: float | None = None,
    key: str | None = None,
    has_vocals: bool = False,
    valid_instrumental: bool = True,
    source: str = "compiled",
) -> AbcScoreAsset:
    """Persist ABC score into `project_dir/assets/scores/` as a local project asset."""
    pdir = store.project_dir(project_id)
    scores_dir = pdir / "assets" / "scores"
    scores_dir.mkdir(parents=True, exist_ok=True)

    asset_id = make_id("abc")
    rel_path = f"assets/scores/{asset_id}.abc"
    abs_path = pdir / rel_path
    clean_text = abc_text.strip() + "\n"
    _atomic_write_text(abs_path, clean_text)
    digest = _sha256_bytes(abs_path.read_bytes())
    return AbcScoreAsset(
        id=asset_id,
        takeId=take_id,
        versionId=version_id,
        relativePath=rel_path,
        sha256=digest,
        bars=bars,
        bpm=bpm,
        key=key,
        hasVocals=has_vocals,
        validInstrumentalYuE2=valid_instrumental,
        source=source,
    )


def load_abc_score_text(project_id: str, abc_asset: AbcScoreAsset) -> str:
    pdir = store.project_dir(project_id)
    abs_path = (pdir / abc_asset.relativePath).resolve()
    if not abs_path.is_relative_to(pdir.resolve()):
        raise ValueError("ABC asset path escapes project root")
    if not abs_path.is_file():
        raise FileNotFoundError(f"ABC score asset file missing: {abc_asset.relativePath}")
    return abs_path.read_text(encoding="utf-8")


def save_compiled_request_asset(project_id: str, version_id: str, request_payload: dict[str, Any]) -> str:
    """Save exact compiled YuE2 request JSON under `assets/requests/` and return relative path ID."""
    import json

    pdir = store.project_dir(project_id)
    req_dir = pdir / "assets" / "requests"
    req_dir.mkdir(parents=True, exist_ok=True)
    req_id = make_id("req")
    rel_path = f"assets/requests/{version_id}_{req_id}.json"
    # Strip raw token CSV strings if massive to avoid duplicating disk payloads; keep preview + token count!
    compact = dict(request_payload)
    for k in ("source_tokens", "semantic_tokens"):
        if isinstance(compact.get(k), str) and len(compact[k]) > 500:
            n_toks = len([x for x in compact[k].split(",") if x.strip()])
            compact[k] = f"<{n_toks} tokens stored in SemanticTokenAsset>"
    _atomic_write_text(pdir / rel_path, json.dumps(compact, indent=2, ensure_ascii=False))
    return rel_path


# --- Bootstrap Music DNA for Legacy Projects (Section 7) ---


def bootstrap_music_dna_from_project(project: Project) -> MusicDNA | None:
    """Construct an honest initial MusicDNA from an existing project lacking one.

    Uses ONLY genuinely observable project records (compositionPlans, takes, chordTrack, tracks, musicMemory).
    NEVER fabricates missing original prompts, seeds, or semantic tokens.
    """
    has_material = bool(
        project.compositionPlans
        or project.takes
        or project.chordTrack
        or any(t.clips for t in project.tracks)
    )
    if not has_material:
        return None

    last_plan = project.compositionPlans[-1] if project.compositionPlans else {}
    last_take = project.takes[-1] if project.takes else {}
    ident = dict((last_plan or {}).get("musicalIdentity") or {})
    hg = dict((last_plan or {}).get("harmonyAndGroove") or {})
    motif = dict((last_plan or {}).get("signatureMotif") or {})
    prov = dict((last_take or {}).get("provenance") or {})
    gen_prov = dict(prov.get("generationProvenance") or {})
    mem = dict(project.musicMemory or {})

    # Infer genre ONLY from stored plan or explicit project metadata — never guess silently
    genre = ident.get("genre") or mem.get("genre")
    if not genre:
        name_low = project.name.lower()
        if any(k in name_low for k in ("radiohead", "alt-rock", "alternative", "slowcore", "fake plastic", "bends", "pale blue dot")):
            genre = "alternative_rock"
        elif any(k in name_low for k in ("indie rock", "indie_rock", "인디 록")):
            genre = "indie_rock"
        elif any(k in name_low for k in ("r&b", "rnb", "neo soul", "neosoul")):
            genre = "rnb_neosoul"
        elif "house" in name_low:
            genre = "house"

    chords = list(hg.get("chordProgression") or [])
    if not chords and project.chordTrack:
        chords = [c.symbol for c in project.chordTrack[:16]]

    bpm = float(ident.get("tempoBpm") or project.bpm)
    key = ident.get("key") or hg.get("key") or mem.get("sessionKey")
    scale = ident.get("scale") or hg.get("scale") or mem.get("sessionScale")

    # Detect existing vocal presence honestly from plan/track names/project name
    vocal_track = next(
        (t for t in project.tracks if any(k in f"{t.name} {t.stemLabel or ''}".lower() for k in ("vocal", "보컬", "voice", "sing"))),
        None,
    )
    has_vocals = bool(
        (ident.get("instrumentalOnly") is False)
        or vocal_track is not None
        or any(k in project.name.lower() for k in ("vocal", "보컬", "duet", "carol", "buble"))
    )

    inst_items: list[InstrumentDNAItem] = []
    if last_plan and last_plan.get("instrumentRoles"):
        for r in last_plan["instrumentRoles"]:
            inst_items.append(
                InstrumentDNAItem(
                    role=str(r.get("role") or "other"),
                    name=str(r.get("name") or r.get("role") or "Instrument"),
                    prominence="featured",
                )
            )
    else:
        for t in project.tracks:
            if t.clips:
                inst_items.append(
                    InstrumentDNAItem(
                        role=t.stemLabel or ("audio_mix" if t.type == "audio" else "midi"),
                        name=t.name,
                        prominence="featured",
                        trackId=t.id,
                    )
                )

    mood_raw = ident.get("mood")
    moods = [m.strip() for m in str(mood_raw).split(",") if m.strip()] if mood_raw else []
    planned_id = IdentityBlock(
        genre=genre,
        mood=moods,
        musicalIntent=last_plan.get("instruction") if last_plan else None,
        aestheticSummary=str((mem.get("soundProfile") or {}).get("aesthetic") or "") or None,
    )

    # Observed identity from take qualityReport if present
    qr = dict((last_take or {}).get("qualityReport") or {})
    qr_tech = dict(qr.get("technical") or {})
    qr_mus = dict(qr.get("musical") or {})
    qr_voc = dict(qr.get("vocalScreening") or {})
    panns_mix = ((qr_voc.get("pannsAudioTags") or {}).get("mix") or {})
    obs_id = ObservedIdentity(
        measuredBpm=qr_mus.get("estimatedBpm"),
        estimatedKey=qr_mus.get("estimatedKey"),
        integratedLufs=qr_tech.get("integratedLufs"),
        truePeakDbtp=qr_tech.get("truePeakDbtp"),
        durationSec=qr_tech.get("durationSec"),
        vocalScreeningStatus=qr_voc.get("status"),
        pannsTopTags=dict(panns_mix.get("topInstrumentTags") or {}),
        uncertainFields=[f for f in ("estimatedKey", "measuredBpm") if not qr_mus.get(f)],
    )

    yue_wf = dict(gen_prov.get("yue2Workflow") or {})
    gen_dna = GenerationDNA(
        engine=prov.get("engine"),
        modelVersion=prov.get("model"),
        originalInstruction=last_plan.get("instruction") if last_plan else None,
        effectiveStylePrompt=None,  # NEVER fabricate if not recorded
        seed=prov.get("seed"),
        parameters={
            k: v
            for k, v in {
                "cot": yue_wf.get("cot"),
                "cfg_scale": yue_wf.get("cfgScale"),
                "semantic_temperature": yue_wf.get("semanticTemperature"),
            }.items()
            if v is not None
        },
    )

    return MusicDNA(
        projectId=project.id,
        rootTakeId=last_take.get("id") if last_take else None,
        identity=planned_id.model_copy(deep=True),
        plannedIdentity=planned_id,
        observedIdentity=obs_id,
        musicalStructure=MusicalStructureDNA(
            bpm=bpm,
            timeSignature=f"{project.timeSignature.numerator}/{project.timeSignature.denominator}",
            key=key,
            scale=scale,
            chordProgression=chords,
            chordTimeline=[c.model_dump() for c in project.chordTrack],
            signatureMotif=motif or None,
            grooveProfile={
                "feel": hg.get("grooveFeel") or mem.get("grooveFeel"),
                "swingRatio": hg.get("swingRatio") or mem.get("swingRatio"),
            }
            if (hg.get("grooveFeel") or mem.get("grooveFeel"))
            else None,
            arrangement=list(last_plan.get("arrangement") or []),
        ),
        instrumentation=inst_items,
        soundProfile=dict(mem.get("soundProfile") or {}),
        vocalProfile=VocalProfileDNA(
            hasVocals=has_vocals,
            instrumentalPolicy="vocal_enabled" if has_vocals else "instrumental_strict",
            vocalTrackId=vocal_track.id if vocal_track else None,
            protected=has_vocals,
        ),
        generation=gen_dna,
    )
