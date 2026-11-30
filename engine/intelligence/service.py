"""Unified Service Orchestrator for Phase 05.5-05.6 Deep Music Intelligence & Reference-Conditioned Production.

Provides single-source-of-truth business logic shared identically by:
- FastAPI REST routes (`app/daw_server.py`)
- MCP tool handlers (`engine/daw_workspace/mcp_tools.py` -> `app/mcp_server.py`)
- Conversational AI Producer routing (`engine/daw_workspace/proposals.py`)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from engine.composition.director import create_composition_plan
from engine.continuity import load_continuity_state, save_continuity_state
from engine.daw_workspace import references, renderer, store
from engine.daw_workspace.schema import utc_now_iso
from engine.generation.daw_jobs import generation_jobs

from .compiler_similarity import (
    build_music_dna_from_reference_dna,
    compare_audio_to_reference,
    compile_reference_to_yue2,
    plan_analysis_driven_refinement,
)
from .ingestion import register_reference_url_v2, resolve_reference_audio_v2
from .registry import get_model_capability_registry
from .schema import ReferenceDNA, SimilarityMode
from .semantic_dna import (
    analyze_reference_deep,
    detect_multi_reference_conflicts,
    validate_reference_influences,
)


def _find_ref(project_id: str, ref_id: str) -> tuple[Any, dict[str, Any]]:
    proj = store.load_project(project_id)
    ref = next((r for r in proj.references if r.get("id") == ref_id), None)
    if ref is None:
        raise FileNotFoundError(f"Reference not found: {ref_id}")
    return proj, ref


def _load_ref_dna(project_id: str, ref_id: str) -> tuple[dict[str, Any], ReferenceDNA]:
    _, ref = _find_ref(project_id, ref_id)
    dna_raw = ref.get("referenceDna")
    if not isinstance(dna_raw, dict):
        raise ValueError(
            f"Reference '{ref.get('name', ref_id)}' has not completed deep analysis yet. "
            "Run analyze_reference_music first."
        )
    return ref, ReferenceDNA.model_validate(dna_raw)


def _resolve_target_audio_path(
    project_id: str,
    target_kind: str = "take",
    target_id: str | None = None,
) -> tuple[Path, str]:
    """Resolve a generated take, version, project asset, or project mix WAV path safely."""
    proj = store.load_project(project_id)
    pdir = store.project_dir(project_id).resolve()

    if target_kind == "version":
        c_state = load_continuity_state(proj)
        vid = target_id or c_state.versionTree.activeVersionId or c_state.versionTree.lastGeneratedVersionId
        ver = next((v for v in c_state.versionTree.versions if v.versionId == vid), None) if vid else None
        if ver is None or not ver.audioRelativePath:
            raise FileNotFoundError(f"Musical version audio not found: {vid}")
        cand = (pdir / ver.audioRelativePath).resolve()
        if not cand.is_relative_to(pdir) or not cand.is_file():
            raise FileNotFoundError(f"Version WAV missing on disk: {ver.audioRelativePath}")
        return cand, f"Version {ver.versionLabel} ({ver.versionId})"

    if target_kind == "take":
        if target_id:
            cand = (pdir / "takes" / target_id / "preview.wav").resolve()
            if cand.is_relative_to(pdir) and cand.is_file():
                return cand, f"Take {target_id}"
            # Also check take metadata file
            meta_p = pdir / "takes" / target_id / "take.json"
            if meta_p.is_file():
                import json

                meta = json.loads(meta_p.read_text(encoding="utf-8"))
                rel = meta.get("previewRelativePath") or meta.get("audioRelativePath")
                if rel:
                    cand2 = (pdir / str(rel)).resolve()
                    if cand2.is_relative_to(pdir) and cand2.is_file():
                        return cand2, f"Take {target_id}"
        # Fallback to latest take or active continuity version
        c_state = load_continuity_state(proj)
        if c_state.versionTree.lastGeneratedVersionId:
            ver = next(
                (v for v in c_state.versionTree.versions if v.versionId == c_state.versionTree.lastGeneratedVersionId),
                None,
            )
            if ver and ver.audioRelativePath:
                cand = (pdir / ver.audioRelativePath).resolve()
                if cand.is_relative_to(pdir) and cand.is_file():
                    return cand, f"Version {ver.versionLabel} ({ver.takeId or ver.versionId})"
        takes_dir = pdir / "takes"
        if takes_dir.is_dir():
            previews = sorted(takes_dir.glob("*/preview.wav"), key=lambda p: p.stat().st_mtime, reverse=True)
            if previews:
                return previews[0], f"Take {previews[0].parent.name}"
        raise FileNotFoundError("No generated take found in project.")

    if target_kind == "asset":
        if not target_id:
            raise ValueError("target_id is required when target_kind='asset'")
        asset = next((a for a in proj.assets if a.id == target_id), None)
        if asset is None:
            raise FileNotFoundError(f"Asset not found: {target_id}")
        cand = (pdir / asset.relativePath).resolve()
        if not cand.is_relative_to(pdir) or not cand.is_file():
            raise FileNotFoundError(f"Asset audio file missing on disk: {asset.relativePath}")
        return cand, asset.name

    if target_kind == "project_mix":
        out_mix = pdir / "cache" / "analysis" / f"mix_compare_rev{proj.revision}.wav"
        out_mix.parent.mkdir(parents=True, exist_ok=True)
        if not out_mix.is_file():
            renderer.render_project_to_wav(project_id, out_mix)
        return out_mix, f"Project Mix ({proj.name})"

    raise ValueError(f"Unsupported target_kind: {target_kind}. Use 'take', 'version', 'asset', or 'project_mix'.")


def get_model_capability_registry_service() -> dict[str, Any]:
    return get_model_capability_registry()


def register_reference_url_service(project_id: str, url: str) -> dict[str, Any]:
    return register_reference_url_v2(project_id, url)


def resolve_reference_audio_service(
    project_id: str,
    ref_id: str,
    *,
    local_audio_path: str | None = None,
    project_audio_asset_id: str | None = None,
    take_id: str | None = None,
    authorization_note: str | None = None,
    allow_direct_url_fetch: bool = True,
) -> dict[str, Any]:
    return resolve_reference_audio_v2(
        project_id,
        ref_id,
        local_audio_path=local_audio_path,
        project_audio_asset_id=project_audio_asset_id,
        take_id=take_id,
        authorization_note=authorization_note,
        allow_direct_url_fetch=allow_direct_url_fetch,
    )


def analyze_reference_music_service(
    project_id: str,
    ref_id: str,
    *,
    use_demucs: bool = True,
    demucs_model: str = "htdemucs",
    use_basic_pitch: bool = True,
    force_recompute: bool = False,
) -> dict[str, Any]:
    return analyze_reference_deep(
        project_id,
        ref_id,
        start_sec=None,
        end_sec=None,
        use_demucs=use_demucs,
        demucs_model=demucs_model,
        use_basic_pitch=use_basic_pitch,
        force_recompute=force_recompute,
    )


def analyze_reference_range_service(
    project_id: str,
    ref_id: str,
    start_sec: float,
    end_sec: float,
    *,
    use_demucs: bool = True,
    demucs_model: str = "htdemucs",
    use_basic_pitch: bool = True,
    force_recompute: bool = False,
) -> dict[str, Any]:
    if end_sec <= start_sec:
        raise ValueError("end_sec must be greater than start_sec.")
    return analyze_reference_deep(
        project_id,
        ref_id,
        start_sec=float(start_sec),
        end_sec=float(end_sec),
        use_demucs=use_demucs,
        demucs_model=demucs_model,
        use_basic_pitch=use_basic_pitch,
        force_recompute=force_recompute,
    )


def get_reference_dna_service(project_id: str, ref_id: str) -> dict[str, Any]:
    ref, dna = _load_ref_dna(project_id, ref_id)
    return {
        "projectId": project_id,
        "referenceId": ref_id,
        "name": ref.get("name"),
        "accessStatus": ref.get("accessStatus") or dna.source.accessStatus,
        "referenceDna": dna.model_dump(),
    }


def get_reference_evidence_service(project_id: str, ref_id: str) -> dict[str, Any]:
    _, dna = _load_ref_dna(project_id, ref_id)
    by_status: dict[str, int] = {}
    for ev in dna.evidence:
        by_status[ev.status] = by_status.get(ev.status, 0) + 1
    return {
        "projectId": project_id,
        "referenceId": ref_id,
        "evidenceCount": len(dna.evidence),
        "statusBreakdown": by_status,
        "evidence": [ev.model_dump() for ev in dna.evidence],
        "analysisProvenance": dna.analysisProvenance,
    }


def get_reference_stems_service(project_id: str, ref_id: str) -> dict[str, Any]:
    _, dna = _load_ref_dna(project_id, ref_id)
    return {
        "projectId": project_id,
        "referenceId": ref_id,
        "stems": dna.stems,
    }


def get_reference_profile_service(project_id: str, ref_id: str, profile_kind: str) -> dict[str, Any]:
    _, dna = _load_ref_dna(project_id, ref_id)
    k = profile_kind.strip().lower()
    mapping: dict[str, Any] = {
        "rhythm": {
            "rhythm": dna.rhythm,
            "drumsPerformance": (dna.performance or {}).get("drums"),
        },
        "harmony": {
            "harmony": dna.harmony,
        },
        "melody": {
            "melody": dna.melody,
            "guitarPerformance": (dna.performance or {}).get("guitar"),
            "pianoPerformance": (dna.performance or {}).get("piano"),
            "bassPerformance": (dna.performance or {}).get("bass"),
        },
        "arrangement": {
            "arrangement": dna.arrangement,
        },
        "sound": {
            "sound": dna.sound,
            "vocalProfile": dna.vocalProfile,
        },
        "performance": {
            "performance": dna.performance,
        },
        "vocal": {
            "vocalProfile": dna.vocalProfile,
        },
        "relationships": {
            "relationships": dna.relationships,
        },
        "understanding": {
            "understandingReport": dna.understandingReport,
        },
    }
    if k not in mapping:
        raise ValueError(f"Unsupported profile_kind '{profile_kind}'. Supported: {sorted(mapping.keys())}")
    return {
        "projectId": project_id,
        "referenceId": ref_id,
        "profileKind": k,
        "coverage": dna.coverage.model_dump(),
        **mapping[k],
    }


def compare_references_service(
    project_id: str,
    reference_ids: list[str] | None = None,
    feature_source_map: dict[str, str] | None = None,
) -> dict[str, Any]:
    proj = store.load_project(project_id)
    ids = list(reference_ids or [str(r.get("id")) for r in proj.references if r.get("referenceDna")])
    dnas: list[ReferenceDNA] = []
    missing: list[str] = []
    for rid in ids:
        ref = next((r for r in proj.references if r.get("id") == rid), None)
        if ref and isinstance(ref.get("referenceDna"), dict):
            dnas.append(ReferenceDNA.model_validate(ref["referenceDna"]))
        else:
            missing.append(rid)

    conflicts = detect_multi_reference_conflicts(dnas, feature_source_map=feature_source_map)
    summaries = [
        {
            "referenceId": d.referenceId,
            "bpm": (d.rhythm or {}).get("globalBpm"),
            "timeSignature": (d.rhythm or {}).get("timeSignature"),
            "key": (d.harmony or {}).get("key"),
            "harmonyStyle": ((d.harmony or {}).get("harmonicCharacter") or {}).get("harmonyStyle"),
            "tonalCharacter": ((d.sound or {}).get("mixProfile") or {}).get("tonalCharacter"),
            "topGenres": [g["genre"] for g in (d.identity.genreCandidates or [])[:2]],
        }
        for d in dnas
    ]
    return {
        "projectId": project_id,
        "comparedReferenceIds": [d.referenceId for d in dnas],
        "missingDeepAnalysisIds": missing,
        "summaries": summaries,
        **conflicts,
    }


def create_reference_production_plan_service(
    project_id: str,
    ref_id: str,
    instruction: str = "이 레퍼런스의 음악적 특징을 반영해 새로운 음악을 만들어줘.",
    *,
    similarity_mode: SimilarityMode = "style_reference",
    feature_influences: dict[str, str] | None = None,
    duration_sec: float = 30.0,
    seed: int = 2026,
    instrumental_only: bool = True,
    secondary_reference_ids: list[str] | None = None,
    feature_source_map: dict[str, str] | None = None,
) -> dict[str, Any]:
    ref, primary_dna = _load_ref_dna(project_id, ref_id)
    all_dnas = [primary_dna]
    if secondary_reference_ids:
        proj = store.load_project(project_id)
        for s_id in secondary_reference_ids:
            if s_id == ref_id:
                continue
            s_ref = next((r for r in proj.references if r.get("id") == s_id), None)
            if s_ref and isinstance(s_ref.get("referenceDna"), dict):
                all_dnas.append(ReferenceDNA.model_validate(s_ref["referenceDna"]))

    multi_conflicts = (
        detect_multi_reference_conflicts(all_dnas, feature_source_map=feature_source_map)
        if len(all_dnas) >= 2
        else {"hasConflicts": False, "conflicts": [], "resolutionSuggestionsKo": [], "featureSourceMap": dict(feature_source_map or {})}
    )

    compiled = compile_reference_to_yue2(
        primary_dna,
        instruction=instruction,
        similarity_mode=similarity_mode,
        feature_influences=feature_influences,
        duration_sec=duration_sec,
        seed=seed,
        instrumental_only=instrumental_only,
    )
    music_dna_seed = build_music_dna_from_reference_dna(
        project_id,
        primary_dna,
        compiled,
        user_instruction=instruction,
    )
    brief = compiled["musicBrief"]
    abc_obj = compiled["abcScore"]
    plan_payload = {
        "projectId": project_id,
        "referenceId": ref_id,
        "referenceName": ref.get("name"),
        "instruction": instruction,
        "similarityMode": similarity_mode,
        "durationSec": duration_sec,
        "seed": seed,
        "instrumentalOnly": instrumental_only,
        "multiReferenceConflicts": multi_conflicts,
        "influenceValidation": {
            "effectiveInfluences": compiled["effectiveInfluences"],
            "warningsKo": compiled["influenceWarningsKo"],
        },
        "compiledYuE2": compiled,
        "musicDnaSeed": music_dna_seed.model_dump(),
        "createdAt": utc_now_iso(),
    }

    # Persist latest compiled production plan onto reference record for UI & restart resilience
    proj = store.load_project(project_id)
    target = next((r for r in proj.references if r.get("id") == ref_id), None)
    if target is not None:
        target["latestProductionPlan"] = {
            "instruction": instruction,
            "similarityMode": similarity_mode,
            "stylePrompt": compiled["effectiveStylePrompt"],
            "validInstrumentalYuE2": abc_obj["validInstrumentalYuE2"],
            "bpm": brief["bpm"],
            "meter": brief["meter"],
            "key": brief["key"],
            "chords": brief["chords"],
            "mappingProvenance": compiled["mappingProvenance"],
            "createdAt": plan_payload["createdAt"],
        }
        target["updatedAt"] = utc_now_iso()
        store.save_project(proj, clear_autosave=False)

    return plan_payload


def compile_reference_to_yue2_service(
    project_id: str,
    ref_id: str,
    instruction: str = "이 레퍼런스의 음악적 특징을 반영해 새로운 음악을 만들어줘.",
    *,
    similarity_mode: SimilarityMode = "style_reference",
    feature_influences: dict[str, str] | None = None,
    duration_sec: float = 30.0,
    seed: int = 2026,
    instrumental_only: bool = True,
) -> dict[str, Any]:
    _, dna = _load_ref_dna(project_id, ref_id)
    compiled = compile_reference_to_yue2(
        dna,
        instruction=instruction,
        similarity_mode=similarity_mode,
        feature_influences=feature_influences,
        duration_sec=duration_sec,
        seed=seed,
        instrumental_only=instrumental_only,
    )
    return {
        "projectId": project_id,
        "referenceId": ref_id,
        **compiled,
    }


def generate_reference_conditioned_music_service(
    project_id: str,
    ref_id: str,
    instruction: str = "이 레퍼런스의 음악적 특징을 반영해 새로운 음악을 만들어줘.",
    *,
    similarity_mode: SimilarityMode = "style_reference",
    feature_influences: dict[str, str] | None = None,
    duration_sec: float = 30.0,
    seed: int = 2026,
    instrumental_only: bool = True,
    sync: bool = False,
) -> dict[str, Any]:
    """Compile ReferenceDNA -> YuE2 Native Audio Job, seeding Phase 05.4 Continuity MusicDNA."""
    plan_pkg = create_reference_production_plan_service(
        project_id,
        ref_id,
        instruction=instruction,
        similarity_mode=similarity_mode,
        feature_influences=feature_influences,
        duration_sec=duration_sec,
        seed=seed,
        instrumental_only=instrumental_only,
    )
    compiled = plan_pkg["compiledYuE2"]
    brief = compiled["musicBrief"]
    abc_obj = compiled["abcScore"]
    yue_req = compiled["yue2Request"]

    # Seed Phase 05.4 MusicDNA from ReferenceDNA if project doesn't have an active MusicDNA yet
    proj = store.load_project(project_id)
    c_state = load_continuity_state(proj)
    if c_state.musicDna is None:
        from engine.continuity.schema import MusicDNA

        c_state.musicDna = MusicDNA.model_validate(plan_pkg["musicDnaSeed"])
        save_continuity_state(project_id, c_state)
        proj = store.load_project(project_id)

    comp_plan = create_composition_plan(
        project=proj,
        instruction=instruction,
        mode="full_music",
        reference_ids=[ref_id],
        production_mode="neural_audio",
    )
    comp_plan.musicalIdentity["tempoBpm"] = brief["bpm"]
    comp_plan.musicalIdentity["key"] = brief["key"]
    comp_plan.musicalIdentity["durationSec"] = round(float(duration_sec), 1)
    comp_plan.musicalIdentity["referenceId"] = ref_id
    comp_plan.musicalIdentity["similarityMode"] = similarity_mode
    comp_plan.generationStrategy["productionMode"] = "neural_audio"
    comp_plan.generationStrategy["nativePerformance"] = {
        **(comp_plan.generationStrategy.get("nativePerformance") or {}),
        "stylePrompt": compiled["effectiveStylePrompt"],
        "abcScore": abc_obj["abc"],
        "cot": yue_req.get("cot", "full"),
        "referenceDnaCompiled": True,
        "referenceId": ref_id,
        "similarityMode": similarity_mode,
        "mappingProvenance": compiled["mappingProvenance"],
    }
    comp_plan.generationStrategy["continuity"] = {
        **(comp_plan.generationStrategy.get("continuity") or {}),
        "inheritedFromMusicDna": bool(c_state.versionTree.rootVersionId),
        "parentVersionId": c_state.versionTree.activeVersionId or c_state.versionTree.lastGeneratedVersionId,
        "effectiveStylePrompt": compiled["effectiveStylePrompt"],
        "referenceId": ref_id,
        "referenceDnaId": plan_pkg["musicDnaSeed"].get("referenceDnaId"),
        "updatedDna": plan_pkg["musicDnaSeed"],
    }

    job_res = generation_jobs.start_composition_job(
        project_id=project_id,
        plan=comp_plan,
        engine_choice="yue2-native",
        seed=seed,
        sync=sync,
        production_mode="neural_audio",
    )
    take_id = (
        (job_res.get("take") or {}).get("id")
        if isinstance(job_res.get("take"), dict)
        else None
    ) or (
        (job_res.get("job") or {}).get("takeId")
        if isinstance(job_res.get("job"), dict)
        else job_res.get("takeId")
    )
    return {
        "projectId": project_id,
        "referenceId": ref_id,
        "takeId": take_id,
        "similarityMode": similarity_mode,
        "compiledStylePrompt": compiled["effectiveStylePrompt"],
        "validInstrumentalYuE2": abc_obj["validInstrumentalYuE2"],
        "mappingProvenance": compiled["mappingProvenance"],
        "job": job_res,
    }


def compare_generated_audio_to_reference_service(
    project_id: str,
    ref_id: str,
    *,
    target_kind: str = "take",
    target_id: str | None = None,
    similarity_mode: SimilarityMode = "style_reference",
    feature_influences: dict[str, str] | None = None,
) -> dict[str, Any]:
    ref, ref_wav = references.resolve_reference_audio_path(project_id, ref_id)
    ref_dna = ReferenceDNA.model_validate(ref["referenceDna"]) if isinstance(ref.get("referenceDna"), dict) else None
    gen_wav, target_label = _resolve_target_audio_path(project_id, target_kind=target_kind, target_id=target_id)

    report = compare_audio_to_reference(
        ref_wav,
        gen_wav,
        reference_dna=ref_dna,
        feature_influences=feature_influences,
        similarity_mode=similarity_mode,
    )
    report["projectId"] = project_id
    report["referenceId"] = ref_id
    report["referenceName"] = ref.get("name")
    report["targetKind"] = target_kind
    report["targetId"] = target_id
    report["targetLabel"] = target_label

    # Persist latest 6-axis similarity summary on reference for UI display
    proj = store.load_project(project_id)
    target = next((r for r in proj.references if r.get("id") == ref_id), None)
    if target is not None:
        target["latestSimilarityReport"] = report
        target["updatedAt"] = utc_now_iso()
        store.save_project(proj, clear_autosave=False)

    return report


def refine_reference_conditioned_music_service(
    project_id: str,
    ref_id: str,
    user_feedback: str = "",
    *,
    target_kind: str = "take",
    target_id: str | None = None,
    similarity_mode: SimilarityMode = "style_reference",
    execute: bool = False,
    seed: int | None = None,
    sync: bool = False,
) -> dict[str, Any]:
    _, ref = _find_ref(project_id, ref_id)
    sim_report = ref.get("latestSimilarityReport")
    if not isinstance(sim_report, dict) or target_id is not None:
        try:
            sim_report = compare_generated_audio_to_reference_service(
                project_id,
                ref_id,
                target_kind=target_kind,
                target_id=target_id,
                similarity_mode=similarity_mode,
            )
        except FileNotFoundError:
            sim_report = {"detectedGaps": [], "styleDrift": {"driftDetected": False}}

    plan = plan_analysis_driven_refinement(
        project_id,
        sim_report,
        user_feedback=user_feedback,
    )
    out: dict[str, Any] = {
        "referenceId": ref_id,
        "similaritySummary": {
            "detectedGaps": sim_report.get("detectedGaps") or [],
            "styleDrift": sim_report.get("styleDrift") or {},
        },
        **plan,
    }
    if execute and not plan.get("recommendedSoundDesignOnlyNoRegen") and not (plan.get("continuityRevisionPlan") or {}).get("blocked"):
        from engine.daw_workspace import mcp_tools as daw_mcp

        out["executionResult"] = daw_mcp.generate_music_revision_tool(
            instruction=plan["derivedInstruction"],
            seed=seed,
            sync=sync,
            project_id=project_id,
        )
    return out
