"""Musical Version Control, Revision Planning, Branch/Revert & Project Musical Memory (Sections 26-29, 33, 38-40).

Manages the full Git-like version tree per project (`V1 -> V2 -> V3 / V3-B`) stored cleanly in
`project.musicContinuity`, keeping large semantic tokens & ABC scores in local project asset files.
"""

from __future__ import annotations

import hashlib
from copy import deepcopy
from pathlib import Path
from typing import Any

from engine.daw_workspace import commands, store
from engine.daw_workspace.schema import Project, make_id, utc_now_iso

from .capabilities import get_continuity_capabilities
from .intent import classify_music_edit_intent
from .prompt_evolution import compile_style_prompt_from_dna, compute_prompt_diff, validate_prompt_diff
from .quality_gate import evaluate_music_continuity_gate
from .schema import (
    AbcScoreAsset,
    ContinuityState,
    GenerationLineage,
    MusicDNA,
    MusicalVersion,
    MusicalVersionTree,
    PromptVersion,
    SemanticTokenAsset,
    bootstrap_music_dna_from_project,
    load_abc_score_text,
    load_semantic_token_string,
    save_abc_score_asset,
    save_semantic_token_asset,
    verify_token_asset_compatibility,
)


def _sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_continuity_state(project: Project) -> ContinuityState:
    """Load persisted ContinuityState from project, bootstrapping honest MusicDNA if missing."""
    if project.musicContinuity:
        try:
            state = ContinuityState.model_validate(project.musicContinuity)
            if state.musicDna is None:
                boot = bootstrap_music_dna_from_project(project)
                if boot is not None:
                    state.musicDna = boot
                    state.versionTree.songId = boot.songId
            return state
        except (ValueError, TypeError) as exc:
            raise ValueError("Persisted continuity state could not be read") from exc

    state = ContinuityState()
    boot = bootstrap_music_dna_from_project(project)
    if boot is not None:
        state.musicDna = boot
        state.versionTree.songId = boot.songId
        # If project already has a take/audio track, seed V1 honestly without fabricating missing fields
        first_audio_asset = next((a for a in project.assets if a.kind == "audio"), None)
        first_take = project.takes[-1] if project.takes else None
        v1_id = "V1"
        boot.activeVersionId = v1_id
        v1 = MusicalVersion(
            versionId=v1_id,
            label="Original (Bootstrapped)",
            songId=boot.songId,
            parentVersionId=None,
            rootVersionId=v1_id,
            branchName="main",
            editIntent="NEW_MUSIC",
            editMethod="fresh_generation",
            userInstruction=boot.generation.originalInstruction or "(existing project audio)",
            takeId=first_take.get("id") if first_take else None,
            audioAssetId=first_audio_asset.id if first_audio_asset else None,
            audioRelativePath=first_audio_asset.relativePath if first_audio_asset else None,
            audioSha256=first_audio_asset.sha256 if first_audio_asset else None,
            musicDnaSnapshot=boot.model_dump(),
            subjectiveStatus="UNVERIFIED",
            userApproved=False,
            isExperimental=False,
        )
        state.versionTree = MusicalVersionTree(
            songId=boot.songId,
            rootVersionId=v1_id,
            activeVersionId=v1_id,
            lastGeneratedVersionId=v1_id,
            lastApprovedVersionId=None,
            selectedVersionId=v1_id,
            versions=[v1],
        )
    return state


def save_continuity_state(
    project_id: str,
    state: ContinuityState,
    *,
    expected_revision: int | None = None,
) -> Project:
    proj = store.load_project(project_id)
    state.updatedAt = utc_now_iso()
    if state.musicDna:
        state.musicDna.updatedAt = state.updatedAt
        state.musicDna.projectId = project_id
    proj.musicContinuity = state.model_dump()
    return store.save_project(
        proj,
        clear_autosave=False,
        expected_revision=expected_revision if expected_revision is not None else proj.revision,
    )


def _next_version_id(tree: MusicalVersionTree, parent_version_id: str | None, *, is_branch: bool = False) -> tuple[str, str]:
    existing_ids = {v.versionId for v in tree.versions}
    if not tree.versions or not parent_version_id:
        idx = 1
        while f"V{idx}" in existing_ids:
            idx += 1
        return f"V{idx}", "main"

    # Check if parent already has children -> branching (e.g. V3-B, V3-C)
    sibling_children = [v for v in tree.versions if v.parentVersionId == parent_version_id]
    if is_branch or sibling_children:
        # Depth number based on parent depth
        parent_num = 1
        m_num = "".join(ch for ch in parent_version_id.split("-")[0] if ch.isdigit())
        if m_num:
            parent_num = int(m_num)
        next_num = parent_num + 1
        for suffix in "BCDEFGHIJKLMNOPQRSTUVWXYZ":
            cand = f"V{next_num}-{suffix}"
            if cand not in existing_ids:
                return cand, f"branch-{suffix.lower()}"

    # Linear next V number
    idx = len(tree.versions) + 1
    while f"V{idx}" in existing_ids:
        idx += 1
    return f"V{idx}", "main"


def register_root_version(
    project_id: str,
    *,
    dna: MusicDNA,
    label: str = "Original V1",
    user_instruction: str = "",
    effective_prompt: str | None = None,
    take_id: str | None = None,
    plan_id: str | None = None,
    audio_asset_id: str | None = None,
    audio_relative_path: str | None = None,
    raw_tokens_path_or_csv: str | Path | None = None,
    abc_text: str | None = None,
    abc_source: str = "existing",
    seed: int | None = None,
    model_version: str = "YuE2-3B-Q8_0 + YuE2-Vae-F32",
    engine_parameters: dict[str, Any] | None = None,
    mark_user_approved: bool = False,
) -> dict[str, Any]:
    """Initialize or register a root musical version (V1) with real Token & ABC project assets."""
    proj = store.load_project(project_id)
    state = load_continuity_state(project) if (project := proj) else ContinuityState()
    pdir = store.project_dir(project_id)

    if (proj.musicContinuity or {}).get("versionTree", {}).get("versions"):
        raise ValueError("Project already has a canonical root version")
    v_id = "V1"
    dna.projectId = project_id
    dna.activeVersionId = v_id
    if take_id:
        dna.rootTakeId = take_id
    if user_instruction:
        dna.generation.originalInstruction = user_instruction
    if seed is not None:
        dna.generation.seed = seed
        dna.generation.lmSeed = seed
    if engine_parameters:
        dna.generation.parameters = dict(engine_parameters)
    if model_version:
        dna.generation.modelVersion = model_version
    eff_prompt = effective_prompt or dna.generation.effectiveStylePrompt or compile_style_prompt_from_dna(dna, intent="NEW_MUSIC")
    dna.generation.effectiveStylePrompt = eff_prompt

    tok_asset: SemanticTokenAsset | None = None
    if raw_tokens_path_or_csv:
        tok_asset = save_semantic_token_asset(
            project_id,
            raw_tokens_path_or_csv,
            take_id=take_id,
            version_id=v_id,
            model_version=model_version,
            duration_sec=dna.observedIdentity.durationSec,
        )
        dna.generation.semanticTokenAssetId = tok_asset.id
        state.tokenAssets.append(tok_asset)

    abc_asset: AbcScoreAsset | None = None
    if abc_text and abc_text.strip():
        abc_asset = save_abc_score_asset(
            project_id,
            abc_text,
            take_id=take_id,
            version_id=v_id,
            bpm=dna.musicalStructure.bpm,
            key=dna.musicalStructure.key,
            has_vocals=dna.vocalProfile.hasVocals,
            valid_instrumental=not dna.vocalProfile.hasVocals,
            source=abc_source,
        )
        dna.generation.abcScoreAssetId = abc_asset.id
        state.abcAssets.append(abc_asset)

    pv = PromptVersion(
        versionId=make_id("pv"),
        parentVersionId=None,
        rootVersionId=None,
        musicalVersionId=v_id,
        userInstruction=user_instruction or dna.generation.originalInstruction or label,
        editIntent="NEW_MUSIC",
        previousPrompt=None,
        structuredChanges=[],
        preservedFields=[],
        updatedFields=["initial_creation"],
        effectivePrompt=eff_prompt,
        generationParameters=dict(dna.generation.parameters),
    )
    pv.rootVersionId = pv.versionId

    audio_sha = None
    if audio_relative_path:
        audio_sha = _sha256_file(pdir / audio_relative_path)
    elif audio_asset_id:
        ast = next((a for a in proj.assets if a.id == audio_asset_id), None)
        if ast:
            audio_relative_path = ast.relativePath
            audio_sha = ast.sha256
    if tok_asset:
        tok_asset.audioSha256 = audio_sha

    lineage = GenerationLineage(
        takeId=take_id,
        songId=dna.songId,
        versionId=v_id,
        parentTakeId=None,
        rootTakeId=take_id,
        promptVersionId=pv.versionId,
        generationMode="fresh_generation",
        sourceAudioAssetId=audio_asset_id,
        sourceTokenAssetId=None,
        sourceAbcAssetId=abc_asset.id if abc_asset else None,
        seed=seed,
        lmSeed=seed,
        modelVersion=model_version,
        engineParameters=dict(dna.generation.parameters),
        outputAudioAssetId=audio_asset_id,
        outputTokenAssetId=tok_asset.id if tok_asset else None,
        outputAbcAssetId=abc_asset.id if abc_asset else None,
        preservedFeatures=[],
        changedFeatures=["initial_creation"],
        unsupportedFeatures=[],
    )

    fx_snap = [
        {"trackId": t.id, "trackName": t.name, "effects": deepcopy(t.effects), "gainDb": t.gainDb, "pan": t.pan}
        for t in proj.tracks
    ]

    ver = MusicalVersion(
        versionId=v_id,
        label=label,
        songId=dna.songId,
        parentVersionId=None,
        rootVersionId=v_id,
        branchName="main",
        editIntent="NEW_MUSIC",
        editMethod="fresh_generation",
        userInstruction=pv.userInstruction,
        takeId=take_id,
        planId=plan_id,
        promptVersionId=pv.versionId,
        audioAssetId=audio_asset_id,
        audioRelativePath=audio_relative_path,
        audioSha256=audio_sha,
        tokenAssetId=tok_asset.id if tok_asset else None,
        abcAssetId=abc_asset.id if abc_asset else None,
        fxSnapshot=fx_snap,
        musicDnaSnapshot=dna.model_dump(),
        lineage=lineage.model_dump(),
        subjectiveStatus="APPROVED" if mark_user_approved else "UNVERIFIED",
        userApproved=mark_user_approved,
        isExperimental=not mark_user_approved,
    )

    state.musicDna = dna
    state.promptHistory = [pv]
    state.lineages = [lineage]
    state.versionTree = MusicalVersionTree(
        songId=dna.songId,
        rootVersionId=v_id,
        activeVersionId=v_id,
        lastGeneratedVersionId=v_id,
        lastApprovedVersionId=v_id if mark_user_approved else None,
        selectedVersionId=v_id,
        versions=[ver],
    )
    saved = save_continuity_state(project_id, state, expected_revision=proj.revision)
    return {
        "projectId": saved.id,
        "revision": saved.revision,
        "version": ver.model_dump(),
        "musicDna": dna.model_dump(),
        "promptVersion": pv.model_dump(),
        "tokenAsset": tok_asset.model_dump() if tok_asset else None,
        "abcAsset": abc_asset.model_dump() if abc_asset else None,
    }


def _assert_approvable(version: MusicalVersion) -> None:
    if version.subjectiveStatus == "REJECTED":
        raise ValueError("A rejected version cannot be approved")
    if version.editMethod == "native_continuation":
        gates = (version.continuityReport or {}).get("gates") or {}
        if (version.continuityReport or {}).get("technicalOverallStatus") == "FAIL" or gates.get(
            "gateE_protectedAssetIntegrity", {}
        ).get("status") != "PASS" or any(
            gate.get("status") == "FAIL" for gate in gates.values()
        ):
            raise ValueError("Continuation has not passed required integrity checks")


def record_musical_feedback(
    project_id: str,
    *,
    note: str,
    category: str = "accepted_direction",  # accepted_direction | protected_feature | rejected_direction | pending_experiment
    version_id: str | None = None,
    feature_key: str | None = None,
    approve_version: bool = False,
) -> dict[str, Any]:
    """Record project-scoped musical feedback without polluting Global Taste Profile (Section 33)."""
    proj = store.load_project(project_id)
    state = load_continuity_state(proj)
    v_id = version_id or state.versionTree.activeVersionId
    entry = {
        "id": make_id("fb"),
        "versionId": v_id,
        "featureKey": feature_key,
        "note": note.strip(),
        "recordedAt": utc_now_iso(),
    }
    if category == "accepted_direction":
        state.projectMemory.acceptedDirections.append(entry)
        if state.musicDna:
            state.musicDna.acceptedFeedback.append(entry)
    elif category == "protected_feature":
        state.projectMemory.protectedFeatures.append(entry)
        if state.musicDna and feature_key and feature_key not in state.musicDna.preservationPolicy.protectedFeatureKeys:
            state.musicDna.preservationPolicy.protectedFeatureKeys.append(feature_key)
    elif category == "rejected_direction":
        state.projectMemory.rejectedDirections.append(entry)
        if state.musicDna:
            state.musicDna.rejectedFeedback.append(entry)
    else:
        state.projectMemory.pendingExperiments.append(entry)

    state.projectMemory.decisionHistory.append(
        {"at": entry["recordedAt"], "category": category, "versionId": v_id, "summary": note.strip()}
    )

    if approve_version and v_id:
        version = next((v for v in state.versionTree.versions if v.versionId == v_id), None)
        if version is None:
            raise ValueError("Music version does not exist")
        _assert_approvable(version)
        version.userApproved = True
        version.subjectiveStatus = "APPROVED"
        version.isExperimental = False
        state.versionTree.lastApprovedVersionId = v_id
        state.versionTree.activeVersionId = v_id
        state.versionTree.selectedVersionId = v_id
        if version.musicDnaSnapshot:
            state.musicDna = MusicDNA.model_validate(version.musicDnaSnapshot)
        if state.musicDna:
            state.musicDna.activeVersionId = v_id
            state.musicDna.approvedIdentity.approvedVersionId = v_id
            state.musicDna.approvedIdentity.approvedByUser = True
            state.musicDna.approvedIdentity.approvedAt = entry["recordedAt"]
            state.musicDna.approvedIdentity.notes.append(note.strip())

    saved = save_continuity_state(project_id, state, expected_revision=proj.revision)
    return {
        "projectId": saved.id,
        "revision": saved.revision,
        "entry": entry,
        "activeVersionId": state.versionTree.activeVersionId,
        "lastApprovedVersionId": state.versionTree.lastApprovedVersionId,
    }


def create_music_revision_plan(
    project_id: str,
    instruction: str,
    *,
    parent_version_id: str | None = None,
    selection: dict[str, Any] | None = None,
    active_reference_id: str | None = None,
    allow_explicit_reinterpretation: bool = False,
    proposed_genre_override: str | None = None,
    persist_feedback: bool = True,
) -> dict[str, Any]:
    """Create a complete Continuity Revision Plan + Change Preview (Section 38) WITHOUT running YuE2 yet."""
    proj = store.load_project(project_id)
    state = load_continuity_state(proj)

    # Resolve parent version (explicit > active > lastApproved > root)
    resolved_parent_id = (
        parent_version_id
        or state.versionTree.activeVersionId
        or state.versionTree.lastApprovedVersionId
        or state.versionTree.rootVersionId
    )
    parent_ver = (
        next((v for v in state.versionTree.versions if v.versionId == resolved_parent_id), None)
        if resolved_parent_id
        else None
    )

    intent_info = classify_music_edit_intent(
        proj,
        instruction,
        selection=selection,
        active_reference_id=active_reference_id,
        continuity_state=state,
    )

    # If intent is REVERT_OR_BRANCH, switch parent to the requested target version!
    if intent_info["intent"] == "REVERT_OR_BRANCH" and intent_info.get("targetVersionId"):
        target_v = next(
            (v for v in state.versionTree.versions if v.versionId.upper() == str(intent_info["targetVersionId"]).upper()),
            None,
        )
        if target_v:
            parent_ver = target_v
            resolved_parent_id = target_v.versionId

    # Recover parent DNA & parent PromptVersion accurately
    parent_dna: MusicDNA | None = None
    if parent_ver and parent_ver.musicDnaSnapshot:
        try:
            parent_dna = MusicDNA.model_validate(parent_ver.musicDnaSnapshot)
        except Exception:
            parent_dna = state.musicDna
    else:
        parent_dna = state.musicDna

    parent_pv = None
    if parent_ver and parent_ver.promptVersionId:
        parent_pv = next((p for p in state.promptHistory if p.versionId == parent_ver.promptVersionId), None)
    if parent_pv is None and state.promptHistory:
        parent_pv = state.promptHistory[-1]

    # Honor explicit user choice to override an unsupported selective edit with full reinterpretation
    blocked = bool(intent_info.get("blocked", False))
    edit_method = str(intent_info.get("editMethod", "score_conditioned_variation"))
    if blocked and allow_explicit_reinterpretation:
        blocked = False
        edit_method = "full_reinterpretation"

    # Persist approval/protection signals found in natural language if requested
    fb_sig = intent_info.get("feedbackSignals") or {}
    if persist_feedback and (fb_sig.get("hasPositiveApproval") or fb_sig.get("protectedMentions")):
        if fb_sig.get("hasPositiveApproval"):
            state.projectMemory.acceptedDirections.append(
                {"id": make_id("fb"), "versionId": resolved_parent_id, "note": instruction.strip(), "recordedAt": utc_now_iso()}
            )
            if state.musicDna:
                state.musicDna.acceptedFeedback.append({"versionId": resolved_parent_id, "note": instruction.strip(), "recordedAt": utc_now_iso()})
        for feat in fb_sig.get("protectedMentions", []):
            state.projectMemory.protectedFeatures.append(
                {"id": make_id("fb"), "versionId": resolved_parent_id, "featureKey": feat, "note": instruction.strip(), "recordedAt": utc_now_iso()}
            )
            if state.musicDna and feat not in state.musicDna.preservationPolicy.protectedFeatureKeys:
                state.musicDna.preservationPolicy.protectedFeatureKeys.append(feat)
        proj = save_continuity_state(project_id, state, expected_revision=proj.revision)

    # Blocked unsupported selective edit -> return honest plan with zero silent regeneration / zero MIDI fallback!
    if blocked:
        return {
            "supported": False,
            "blocked": True,
            "silentFallbackBlocked": True,
            "silentRegenerationBlocked": True,
            "projectId": project_id,
            "parentVersionId": resolved_parent_id,
            "intent": intent_info["intent"],
            "editMethod": "unsupported_selective_edit",
            "requiresUserChoice": True,
            "alternatives": intent_info.get("alternatives", []),
            "messageKo": intent_info["reasonKo"],
            "messageEn": intent_info["reasonEn"],
            "changePreview": {
                "baseVersionId": resolved_parent_id,
                "requestedChanges": [instruction.strip()],
                "preserved": ["Original WAV (HARD_LOCK)", "All existing tracks & takes", "Active Music DNA"],
                "actualExecutionMethod": "BLOCKED — Unsupported Selective Edit",
                "honestLimitationKo": intent_info["reasonKo"],
            },
        }

    # Compute structured Prompt Diff when inheriting existing Music DNA
    diff_result = None
    prompt_gate = None
    updated_dna = parent_dna
    prompt_ver: PromptVersion | None = None
    if intent_info.get("inheritMusicDna") and parent_dna is not None:
        diff_result = compute_prompt_diff(
            parent_dna,
            instruction,
            intent=intent_info["intent"],
            parent_prompt_version=parent_pv,
            target_instruments=intent_info.get("targetInstruments"),
            proposed_genre_override=proposed_genre_override,
        )
        updated_dna = diff_result["updatedDna"]
        prompt_ver = diff_result["promptVersion"]
        prompt_gate = validate_prompt_diff(
            parent_dna,
            updated_dna,
            prompt_ver,
            allow_genre_change=(intent_info["intent"] == "NEW_MUSIC" or "genre" in prompt_ver.updatedFields),
        )

    # Check token compatibility for continuation
    token_compat = None
    parent_tok_id = (parent_ver.tokenAssetId if parent_ver else None) or (
        parent_dna.generation.semanticTokenAssetId if parent_dna else None
    )
    if parent_ver:
        parent_tok_id = parent_ver.tokenAssetId
    if parent_tok_id:
        tok_obj = next((t for t in state.tokenAssets if t.id == parent_tok_id), None)
        if tok_obj:
            token_compat = verify_token_asset_compatibility(tok_obj, project_id=project_id)

    scope = {
        "projectId": project_id,
        "baseVersionId": resolved_parent_id,
        "baseRevision": proj.revision,
        "targetTrackId": intent_info.get("targetTrackId") or (selection or {}).get("selectedTrackId"),
        "targetInstruments": list(intent_info.get("targetInstruments") or []),
        "selection": dict(selection or {}),
        "executionMethod": edit_method,
        "preserveExistingAssets": True,
    }

    # Compact Change Preview (Section 38)
    method_labels_ko = {
        "direct_audio_edit": "직접 오디오/트랙 편집 (원본 파형 100% 보존, 재생성 없음)",
        "studio_sound_design": "DAW Studio FX 사운드 디자인 (원본 연주·파형 100% 보존, YuE2 재생성 없음)",
        "stem_based_edit": "Demucs 스템 기반 편집 (원본 오디오 보호, 스템 블리드 가능)",
        "native_continuation": "YuE2 source_tokens Native Continuation (원본 구간 100% 보존 + 신규 브릿지/확장 구간 접합)",
        "semantic_token_resynthesis": "YuE2 Semantic Token 재합성 (멜로디/리듬 보존, 음향 렌더링 변화)",
        "score_conditioned_variation": "Music DNA + ABC 기반 변주 재해석 (개별 악기 파형의 정확한 동일 보존은 불가)",
        "full_reinterpretation": "Music DNA 기반 전체 Native Audio 재해석 (개별 악기 파형의 정확한 동일 보존은 불가)",
        "fresh_generation": "신규 YuE2 Native Audio 생성",
        "version_navigation": f"{resolved_parent_id} 버전 복원 / 분기 (다른 버전 보호)",
    }

    preserved_summary = list(prompt_ver.preservedFields) if prompt_ver else []
    changed_summary = (
        [f"{c.field}: {c.operation} ({c.reason})" for c in prompt_ver.structuredChanges if c.operation != "blocked_drift"]
        if prompt_ver and prompt_ver.structuredChanges
        else [instruction.strip()]
    )

    return {
        "supported": True,
        "blocked": False,
        "projectId": project_id,
        "parentVersionId": resolved_parent_id,
        "parentTakeId": parent_ver.takeId if parent_ver else (parent_dna.rootTakeId if parent_dna else None),
        "parentTokenAssetId": parent_tok_id,
        "parentAbcAssetId": parent_ver.abcAssetId if parent_ver else (parent_dna.generation.abcScoreAssetId if parent_dna else None),
        "tokenCompatibility": token_compat,
        "productionScope": scope,
        "extendBars": intent_info.get("extendBars"),
        "allowFullRerender": bool(allow_explicit_reinterpretation or intent_info["intent"] == "ALTERNATIVE_TAKE"),
        "intent": intent_info["intent"],
        "editMethod": edit_method,
        "requiresYue2Regeneration": bool(intent_info.get("requiresYue2Regeneration", False)),
        "requiresUserChoice": bool(intent_info.get("requiresUserChoice", False)),
        "alternatives": intent_info.get("alternatives", []),
        "updatedDna": updated_dna.model_dump() if updated_dna else None,
        "promptVersion": prompt_ver.model_dump() if prompt_ver else None,
        "promptContinuityGate": prompt_gate,
        "blockedDriftFields": diff_result["blockedDriftFields"] if diff_result else [],
        "changePreview": {
            "baseVersionId": resolved_parent_id,
            "requestedChanges": changed_summary,
            "preserved": preserved_summary,
            "actualExecutionMethod": method_labels_ko.get(edit_method, edit_method),
            "exactInstrumentPreservationGuaranteed": edit_method in ("direct_audio_edit", "studio_sound_design", "native_continuation"),
            "honestLimitationKo": (
                "원본 오디오가 100% 보존됩니다."
                if edit_method in ("direct_audio_edit", "studio_sound_design")
                else (
                    "기존 원본 구간은 그대로 보존되며 새로운 확장 구간만 이어집니다."
                    if edit_method == "native_continuation"
                    else "Native Audio 재해석에서는 장르·화성·BPM·분위기(Music DNA)를 보존하지만 개별 악기 파형의 100% 동일 보존은 보장되지 않습니다."
                )
            ),
        },
        "messageKo": intent_info["reasonKo"],
        "messageEn": intent_info["reasonEn"],
    }


def record_derived_version(
    project_id: str,
    *,
    parent_version_id: str | None,
    label: str,
    user_instruction: str,
    edit_intent: str,
    edit_method: str,
    updated_dna: MusicDNA,
    prompt_version: PromptVersion,
    take_id: str | None = None,
    plan_id: str | None = None,
    audio_asset_id: str | None = None,
    audio_relative_path: str | None = None,
    raw_tokens_path_or_csv: str | Path | None = None,
    abc_text: str | None = None,
    abc_source: str = "compiled",
    seed: int | None = None,
    model_version: str | None = None,
    engine_parameters: dict[str, Any] | None = None,
    source_range: dict[str, float] | None = None,
    protected_prefix_sec: float | None = None,
    is_branch: bool = False,
    activate_immediately: bool = False,
    run_panns_gate: bool = True,
    candidate_take: dict[str, Any] | None = None,
    audio_integrity: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Persist a new child version in the Musical Version Tree with full Lineage & Continuity Quality Gate.

    Section 26/27 invariant: Does NOT silently overwrite `lastApprovedVersionId` or delete/mutate parent versions!
    """
    proj = store.load_project(project_id)
    state = load_continuity_state(proj)
    pdir = store.project_dir(project_id)

    parent_ver = next((v for v in state.versionTree.versions if v.versionId == parent_version_id), None)
    parent_dna = (
        MusicDNA.model_validate(parent_ver.musicDnaSnapshot)
        if (parent_ver and parent_ver.musicDnaSnapshot)
        else (state.musicDna or updated_dna)
    )

    if not parent_ver:
        raise ValueError("A persisted parent version is required")

    new_vid, branch_name = _next_version_id(state.versionTree, parent_version_id, is_branch=is_branch)
    root_vid = (parent_ver.rootVersionId if parent_ver else None) or state.versionTree.rootVersionId or new_vid

    updated_dna.projectId = project_id
    updated_dna.activeVersionId = new_vid if activate_immediately else (state.versionTree.activeVersionId or root_vid)
    if seed is not None:
        updated_dna.generation.seed = seed
        updated_dna.generation.lmSeed = seed
    if engine_parameters:
        updated_dna.generation.parameters.update(engine_parameters)
    if model_version:
        updated_dna.generation.modelVersion = model_version

    tok_asset: SemanticTokenAsset | None = None
    if raw_tokens_path_or_csv:
        tok_asset = save_semantic_token_asset(
            project_id,
            raw_tokens_path_or_csv,
            take_id=take_id,
            version_id=new_vid,
            model_version=model_version or updated_dna.generation.modelVersion or "YuE2-3B-Q8_0 + YuE2-Vae-F32",
        )
        updated_dna.generation.semanticTokenAssetId = tok_asset.id
        state.tokenAssets.append(tok_asset)
    elif parent_ver and parent_ver.tokenAssetId and edit_method in ("studio_sound_design", "direct_audio_edit"):
        # Pure FX / direct edit inherits parent semantic token asset cleanly!
        updated_dna.generation.semanticTokenAssetId = parent_ver.tokenAssetId

    abc_asset: AbcScoreAsset | None = None
    if abc_text and abc_text.strip():
        abc_asset = save_abc_score_asset(
            project_id,
            abc_text,
            take_id=take_id,
            version_id=new_vid,
            bpm=updated_dna.musicalStructure.bpm,
            key=updated_dna.musicalStructure.key,
            has_vocals=updated_dna.vocalProfile.hasVocals,
            valid_instrumental=not updated_dna.vocalProfile.hasVocals,
            source=abc_source,
        )
        updated_dna.generation.abcScoreAssetId = abc_asset.id
        state.abcAssets.append(abc_asset)
    elif parent_ver and parent_ver.abcAssetId:
        updated_dna.generation.abcScoreAssetId = parent_ver.abcAssetId

    prompt_version.musicalVersionId = new_vid
    if not prompt_version.rootVersionId:
        prompt_version.rootVersionId = state.promptHistory[0].versionId if state.promptHistory else prompt_version.versionId
    state.promptHistory.append(prompt_version)

    # Resolve parent & candidate WAV paths for real Gate D & Gate E measurement
    parent_wav = (pdir / parent_ver.audioRelativePath) if (parent_ver and parent_ver.audioRelativePath) else None
    cand_wav = (pdir / audio_relative_path) if audio_relative_path else None
    if cand_wav is None and audio_asset_id:
        ast = next((a for a in proj.assets if a.id == audio_asset_id), None)
        if ast:
            audio_relative_path = ast.relativePath
            cand_wav = pdir / ast.relativePath

    if tok_asset:
        tok_asset.audioSha256 = _sha256_file(cand_wav) if cand_wav else None

    continuity_report = evaluate_music_continuity_gate(
        parent_version_id=parent_version_id,
        new_version_id=new_vid,
        parent_dna=parent_dna,
        candidate_dna=updated_dna,
        prompt_version=prompt_version,
        intent=edit_intent,
        edit_method=edit_method,
        requested_change_summary=[user_instruction],
        parent_wav=parent_wav,
        candidate_wav=cand_wav,
        expected_parent_audio_sha256=parent_ver.audioSha256 if parent_ver else None,
        protected_prefix_sec=protected_prefix_sec,
        run_panns=run_panns_gate,
    )

    if audio_integrity is not None:
        continuity_report["audioIntegrity"] = audio_integrity
        if audio_integrity["status"] == "FAIL":
            continuity_report["technicalOverallStatus"] = "FAIL"

    lineage = GenerationLineage(
        takeId=take_id,
        songId=updated_dna.songId,
        versionId=new_vid,
        parentTakeId=parent_ver.takeId if parent_ver else None,
        rootTakeId=updated_dna.rootTakeId,
        promptVersionId=prompt_version.versionId,
        generationMode=edit_method,
        sourceAudioAssetId=parent_ver.audioAssetId if parent_ver else None,
        sourceTokenAssetId=parent_ver.tokenAssetId if parent_ver else None,
        sourceAbcAssetId=parent_ver.abcAssetId if parent_ver else None,
        sourceRange=source_range,
        seed=seed if seed is not None else updated_dna.generation.seed,
        lmSeed=seed if seed is not None else updated_dna.generation.lmSeed,
        modelVersion=model_version or updated_dna.generation.modelVersion,
        engineParameters=dict(updated_dna.generation.parameters),
        outputAudioAssetId=audio_asset_id,
        outputTokenAssetId=tok_asset.id if tok_asset else (parent_ver.tokenAssetId if (parent_ver and edit_method in ("studio_sound_design", "direct_audio_edit")) else None),
        outputAbcAssetId=abc_asset.id if abc_asset else (parent_ver.abcAssetId if parent_ver else None),
        preservedFeatures=list(prompt_version.preservedFields),
        changedFeatures=list(prompt_version.updatedFields),
        unsupportedFeatures=[],
    )
    state.lineages.append(lineage)

    fx_snap = [
        {"trackId": t.id, "trackName": t.name, "effects": deepcopy(t.effects), "gainDb": t.gainDb, "pan": t.pan}
        for t in proj.tracks
    ]

    new_ver = MusicalVersion(
        versionId=new_vid,
        label=label,
        songId=updated_dna.songId,
        parentVersionId=parent_version_id,
        rootVersionId=root_vid,
        branchName=branch_name,
        editIntent=edit_intent,  # type: ignore[arg-type]
        editMethod=edit_method,  # type: ignore[arg-type]
        userInstruction=user_instruction,
        takeId=take_id,
        planId=plan_id,
        promptVersionId=prompt_version.versionId,
        audioAssetId=audio_asset_id,
        audioRelativePath=audio_relative_path,
        audioSha256=_sha256_file(cand_wav) if cand_wav else None,
        tokenAssetId=tok_asset.id if tok_asset else (parent_ver.tokenAssetId if (parent_ver and edit_method in ("studio_sound_design", "direct_audio_edit")) else None),
        abcAssetId=abc_asset.id if abc_asset else (parent_ver.abcAssetId if parent_ver else None),
        fxSnapshot=fx_snap,
        musicDnaSnapshot=updated_dna.model_dump(),
        lineage=lineage.model_dump(),
        continuityReport=continuity_report,
        subjectiveStatus="UNVERIFIED",
        userApproved=False,
        isExperimental=True,
    )

    state.versionTree.versions.append(new_ver)
    state.versionTree.lastGeneratedVersionId = new_vid
    if activate_immediately:
        state.versionTree.activeVersionId = new_vid
        state.versionTree.selectedVersionId = new_vid
        state.musicDna = updated_dna

    if candidate_take is not None:
        proj.takes = [t for t in proj.takes if t.get("id") != candidate_take["id"]] + [candidate_take]
        state.updatedAt = utc_now_iso()
        proj.musicContinuity = state.model_dump()
        saved = store.save_project(proj, clear_autosave=False, expected_revision=proj.revision)
    else:
        saved = save_continuity_state(project_id, state, expected_revision=proj.revision)
    return {
        "projectId": saved.id,
        "revision": saved.revision,
        "version": new_ver.model_dump(),
        "promptVersion": prompt_version.model_dump(),
        "lineage": lineage.model_dump(),
        "continuityReport": continuity_report,
        "activeVersionId": state.versionTree.activeVersionId,
        "lastGeneratedVersionId": state.versionTree.lastGeneratedVersionId,
        "lastApprovedVersionId": state.versionTree.lastApprovedVersionId,
    }


def select_or_restore_version(
    project_id: str,
    version_id: str,
    *,
    approve: bool = False,
    restore_fx: bool = False,
    expected_revision: int | None = None,
) -> dict[str, Any]:
    """Select / restore a target version as Active Version (Section 27 & 28, TEST 05).

    Restores target version's Music DNA, Prompt Version, Take/Token/ABC references, and optionally FX snapshot,
    while strictly preserving ALL other versions (e.g. V3 and V4 remain untouched when restoring V2!).
    """
    proj = store.load_project(project_id)
    if expected_revision is not None and proj.revision != expected_revision:
        raise store.RevisionConflictError(expected_revision, proj.revision, proj)

    state = load_continuity_state(proj)
    target = next((v for v in state.versionTree.versions if v.versionId.upper() == version_id.upper()), None)
    if target is None:
        raise FileNotFoundError(f"Musical version not found: {version_id}")

    prev_active = state.versionTree.activeVersionId
    state.versionTree.activeVersionId = target.versionId
    state.versionTree.selectedVersionId = target.versionId
    if target.musicDnaSnapshot:
        restored_dna = MusicDNA.model_validate(target.musicDnaSnapshot)
        restored_dna.activeVersionId = target.versionId
        state.musicDna = restored_dna
    if approve:
        _assert_approvable(target)
        target.userApproved = True
        target.subjectiveStatus = "APPROVED"
        target.isExperimental = False
        state.versionTree.lastApprovedVersionId = target.versionId

    if restore_fx and target.fxSnapshot:
        fx_by_id = {str(item.get("trackId")): item for item in target.fxSnapshot}
        for trk in proj.tracks:
            snap = fx_by_id.get(trk.id)
            if snap:
                trk.effects = deepcopy(snap.get("effects") or [])
                if snap.get("gainDb") is not None:
                    trk.gainDb = float(snap["gainDb"])
                if snap.get("pan") is not None:
                    trk.pan = float(snap["pan"])

    state.projectMemory.decisionHistory.append(
        {
            "at": utc_now_iso(),
            "category": "restore_version" if restore_fx else "select_version",
            "versionId": target.versionId,
            "summary": f"Switched active version {prev_active} -> {target.versionId} (all other versions preserved).",
        }
    )

    proj.musicContinuity = state.model_dump()
    saved = store.save_project(proj, clear_autosave=False, expected_revision=proj.revision)

    pv = next((p for p in state.promptHistory if p.versionId == target.promptVersionId), None)
    tok = next((t for t in state.tokenAssets if t.id == target.tokenAssetId), None)
    abc = next((a for a in state.abcAssets if a.id == target.abcAssetId), None)
    return {
        "projectId": saved.id,
        "revision": saved.revision,
        "previousActiveVersionId": prev_active,
        "activeVersionId": target.versionId,
        "version": target.model_dump(),
        "musicDna": state.musicDna.model_dump() if state.musicDna else None,
        "promptVersion": pv.model_dump() if pv else None,
        "tokenAsset": tok.model_dump() if tok else None,
        "abcAsset": abc.model_dump() if abc else None,
        "preservedVersionIds": [v.versionId for v in state.versionTree.versions],
    }


def branch_music_version(
    project_id: str,
    base_version_id: str,
    *,
    instruction: str = "",
    branch_label: str | None = None,
) -> dict[str, Any]:
    """Activate `base_version_id` as the branching parent and prepare a clean revision plan on a new branch."""
    restored = select_or_restore_version(project_id, base_version_id, approve=False, restore_fx=False)
    proj = store.load_project(project_id)
    state = load_continuity_state(proj)
    next_vid, branch_name = _next_version_id(state.versionTree, restored["activeVersionId"], is_branch=True)
    plan = (
        create_music_revision_plan(project_id, instruction, parent_version_id=restored["activeVersionId"])
        if instruction.strip()
        else None
    )
    return {
        "projectId": project_id,
        "revision": proj.revision,
        "baseVersionId": restored["activeVersionId"],
        "nextBranchVersionId": next_vid,
        "branchName": branch_name,
        "branchLabel": branch_label or f"Branch from {restored['activeVersionId']}",
        "preservedVersionIds": restored["preservedVersionIds"],
        "revisionPlan": plan,
    }


def compare_music_versions(
    project_id: str,
    version_a_id: str,
    version_b_id: str,
    *,
    run_panns: bool = False,
) -> dict[str, Any]:
    """Compare any two musical versions (DNA diff, Prompt diff, Audio continuity metrics, A/B playback URLs)."""
    proj = store.load_project(project_id)
    state = load_continuity_state(proj)
    pdir = store.project_dir(project_id)

    va = next((v for v in state.versionTree.versions if v.versionId.upper() == version_a_id.upper()), None)
    vb = next((v for v in state.versionTree.versions if v.versionId.upper() == version_b_id.upper()), None)
    if va is None or vb is None:
        raise FileNotFoundError(f"Version not found: {version_a_id if va is None else version_b_id}")

    wav_a = (pdir / va.audioRelativePath) if va.audioRelativePath else None
    wav_b = (pdir / vb.audioRelativePath) if vb.audioRelativePath else None
    dna_a = MusicDNA.model_validate(va.musicDnaSnapshot) if va.musicDnaSnapshot else (state.musicDna or MusicDNA())
    dna_b = MusicDNA.model_validate(vb.musicDnaSnapshot) if vb.musicDnaSnapshot else (state.musicDna or MusicDNA())

    pv_b = next((p for p in state.promptHistory if p.versionId == vb.promptVersionId), None) or PromptVersion(
        userInstruction=vb.userInstruction,
        editIntent=vb.editIntent,
        effectivePrompt=dna_b.generation.effectiveStylePrompt or "",
    )
    gate = evaluate_music_continuity_gate(
        parent_version_id=va.versionId,
        new_version_id=vb.versionId,
        parent_dna=dna_a,
        candidate_dna=dna_b,
        prompt_version=pv_b,
        intent=vb.editIntent,
        edit_method=vb.editMethod,
        requested_change_summary=[vb.userInstruction],
        parent_wav=wav_a,
        candidate_wav=wav_b,
        expected_parent_audio_sha256=va.audioSha256,
        run_panns=run_panns,
    )

    return {
        "projectId": project_id,
        "versionA": {
            "versionId": va.versionId,
            "label": va.label,
            "editMethod": va.editMethod,
            "audioAssetId": va.audioAssetId,
            "audioUrl": f"/api/projects/{project_id}/assets/{va.audioAssetId}/file" if va.audioAssetId else None,
            "takeId": va.takeId,
            "subjectiveStatus": va.subjectiveStatus,
            "genre": dna_a.identity.genre,
            "bpm": dna_a.musicalStructure.bpm,
            "key": dna_a.musicalStructure.key,
        },
        "versionB": {
            "versionId": vb.versionId,
            "label": vb.label,
            "editMethod": vb.editMethod,
            "audioAssetId": vb.audioAssetId,
            "audioUrl": f"/api/projects/{project_id}/assets/{vb.audioAssetId}/file" if vb.audioAssetId else None,
            "takeId": vb.takeId,
            "subjectiveStatus": vb.subjectiveStatus,
            "genre": dna_b.identity.genre,
            "bpm": dna_b.musicalStructure.bpm,
            "key": dna_b.musicalStructure.key,
        },
        "continuityComparison": gate,
    }


def get_compact_continuity_context(project: Project) -> dict[str, Any]:
    """Build compact Music DNA & Version context for `build_producer_context()` (Section 34, zero raw chat dump!)."""
    state = load_continuity_state(project)
    if state.musicDna is None and not state.versionTree.versions:
        return {"hasActiveMusicDna": False}

    dna = state.musicDna
    active_vid = state.versionTree.activeVersionId
    active_v = next((v for v in state.versionTree.versions if v.versionId == active_vid), None)
    recent_pv = state.promptHistory[-1] if state.promptHistory else None
    return {
        "hasActiveMusicDna": dna is not None,
        "songId": dna.songId if dna else state.versionTree.songId,
        "rootVersionId": state.versionTree.rootVersionId,
        "activeVersionId": active_vid,
        "lastGeneratedVersionId": state.versionTree.lastGeneratedVersionId,
        "lastApprovedVersionId": state.versionTree.lastApprovedVersionId,
        "parentTakeId": active_v.takeId if active_v else (dna.rootTakeId if dna else None),
        "versionCount": len(state.versionTree.versions),
        "dnaSummary": (
            {
                "genre": dna.identity.genre,
                "subgenres": dna.identity.subgenres[:3],
                "mood": dna.identity.mood[:4],
                "bpm": dna.musicalStructure.bpm,
                "key": dna.musicalStructure.key,
                "chords": dna.musicalStructure.chordProgression[:6],
                "instruments": [
                    {"role": i.role, "prominence": i.prominence}
                    for i in dna.instrumentation
                    if i.prominence != "removed"
                ][:6],
                "hasVocals": dna.vocalProfile.hasVocals,
                "instrumentalPolicy": dna.vocalProfile.instrumentalPolicy,
                "hasSemanticTokens": bool(dna.generation.semanticTokenAssetId),
                "hasAbcScore": bool(dna.generation.abcScoreAssetId),
                "seed": dna.generation.seed,
            }
            if dna
            else None
        ),
        "protectedFeatures": [f.get("featureKey") or f.get("note") for f in state.projectMemory.protectedFeatures[-5:]],
        "acceptedDirections": [f.get("note") for f in state.projectMemory.acceptedDirections[-3:]],
        "recentPromptDiff": (
            {
                "versionId": recent_pv.versionId,
                "editIntent": recent_pv.editIntent,
                "updatedFields": recent_pv.updatedFields,
                "preservedFields": recent_pv.preservedFields,
            }
            if recent_pv
            else None
        ),
        "capabilities": get_continuity_capabilities()["runtime"],
    }
