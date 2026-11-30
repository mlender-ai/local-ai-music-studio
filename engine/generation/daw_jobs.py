"""Background single-worker Generation Job Manager, Safe Take Apply & Revision/Concurrency Protection (Phase 03.1 + 04).

Fixes ALL 4 Phase 03 `apply_take()` flaws (Section 7) and enforces Sections 3.1, 10, 15, and 16:
1. Never silently substitutes local MIDI when user explicitly requests `yue2-native`, `ace-step-local`, or `neural_audio`.
2. True process-group cancellation (`SIGTERM` -> `SIGKILL`) via `process_guard`; cancelled jobs NEVER flip to `ready_for_preview`.
3. `apply_take()` cleanly distinguishes `add` (`new_tracks`), `replace_range` (`selected_range`), `alternative_take`,
   `extend`, `new_project`, and `keep_take`:
   - `replace_range` ACTUALLY splits/trims/replaces ONLY `[startBeats, endBeats]` on target track(s) with zero overlapping old clips!
   - NEVER clobbers an existing MIDI track's `instrumentRef`.
   - Stem separation records `sourceTrackId`/`parentSourceAssetId`/`separationModel`/`separationJobId` and mutes ONLY `sourceTrackId`.
   - NEVER wipes existing section markers unless explicitly requested or project is empty.
4. Concurrent-edit safe Revision protection (TEST E):
   - Records `baseRevision` and per-track fingerprints when generation starts.
   - If the user edited an UNRELATED track while AI was generating, merges safely onto latest revision preserving user's edit!
   - Prevents accidental duplicate apply of the same Take unless `force_reapply=True`.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from typing import Any

import soundfile as sf

from engine.composition.schemas import CompositionPlan, QualityReport, Take, TakeArtifact, TakeProvenance
from engine.daw_workspace import commands, loudness, proposals, store
from engine.daw_workspace.schema import Clip, MidiNote, Project, SectionMarker, Track, make_id, utc_now_iso
from engine.daw_workspace.session import event_bus
from engine.generation.process_guard import GenerationCancelledError

from .adapters import (
    execute_local_composition,
    probe_acestep,
    probe_demucs,
    probe_yue2,
    run_yue2_generation,
    separate_stems_demucs,
)


def track_fingerprint(track: Track) -> str:
    payload = json.dumps(track.model_dump(), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def snapshot_track_fingerprints(project: Project) -> dict[str, str]:
    return {t.id: track_fingerprint(t) for t in project.tracks}


def _carve_out_range_on_track(
    project: Project,
    track_id: str,
    start_beats: float,
    end_beats: float,
) -> Project:
    """Non-destructively split & remove ONLY `[start_beats, end_beats]` on `track_id`, preserving everything outside!"""
    updated = deepcopy(project)
    trk = next((t for t in updated.tracks if t.id == track_id), None)
    if not trk:
        return updated

    # Snapshot clips to inspect before mutating
    orig_clips = list(trk.clips)
    for clp in orig_clips:
        c0 = clp.timelineStartBeats
        c1 = clp.timelineStartBeats + clp.durationBeats
        # Completely outside replacement range -> preserve untouched!
        if c1 <= start_beats + 1e-4 or c0 >= end_beats - 1e-4:
            continue
        # Completely inside replacement range -> delete only this clip
        if c0 >= start_beats - 1e-4 and c1 <= end_beats + 1e-4:
            updated = commands.apply_command(updated, "clip.delete", {"clipId": clp.id})
            continue
        # Spans across BOTH start_beats and end_beats -> split at start_beats, split middle at end_beats, delete middle!
        if c0 < start_beats - 0.05 and c1 > end_beats + 0.05:
            mid_id = make_id("clp")
            tail_id = make_id("clp")
            updated = commands.apply_command(
                updated, "clip.split", {"clipId": clp.id, "splitBeat": start_beats, "rightClipId": mid_id}
            )
            updated = commands.apply_command(
                updated, "clip.split", {"clipId": mid_id, "splitBeat": end_beats, "rightClipId": tail_id}
            )
            updated = commands.apply_command(updated, "clip.delete", {"clipId": mid_id})
            continue
        # Overlaps the LEFT edge (c0 < start_beats < c1 <= end_beats) -> split at start_beats and delete right piece
        if c0 < start_beats - 0.05 < c1:
            right_id = make_id("clp")
            updated = commands.apply_command(
                updated, "clip.split", {"clipId": clp.id, "splitBeat": start_beats, "rightClipId": right_id}
            )
            updated = commands.apply_command(updated, "clip.delete", {"clipId": right_id})
            continue
        # Overlaps the RIGHT edge (start_beats <= c0 < end_beats < c1) -> split at end_beats and delete left piece
        if c0 < end_beats - 0.05 < c1:
            right_id = make_id("clp")
            updated = commands.apply_command(
                updated, "clip.split", {"clipId": clp.id, "splitBeat": end_beats, "rightClipId": right_id}
            )
            updated = commands.apply_command(updated, "clip.delete", {"clipId": clp.id})
            continue
    return updated


class GenerationJobManager:
    """Single-worker background job queue with true process cancellation, logs, retry & SSE updates."""

    def __init__(self) -> None:
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="daw-gen")
        self._lock = threading.Lock()
        self._jobs: dict[str, dict[str, Any]] = {}
        self._cancel_flags: dict[str, threading.Event] = {}
        self._retry_specs: dict[str, dict[str, Any]] = {}

    def _emit_job(self, job: dict[str, Any]) -> None:
        event_bus.publish("generation.job.updated", {"projectId": job["projectId"], "job": dict(job)})

    def _update(self, job_id: str, **fields: Any) -> dict[str, Any]:
        with self._lock:
            job = self._jobs[job_id]
            # Never allow a cancelled job to transition back to ready/applied!
            if job["status"] == "cancelled" and fields.get("status") in ("ready_for_preview", "applied", "generating", "decoding", "validating_quality"):
                return dict(job)
            job.update(fields)
            job["updatedAt"] = utc_now_iso()
            snap = dict(job)
        self._emit_job(snap)
        return snap

    def _append_log(self, job_id: str, stage: str, progress: int, message: str) -> None:
        with self._lock:
            job = self._jobs[job_id]
            if job["status"] == "cancelled" and stage != "cancelled":
                return
            job["stage"] = stage
            job["progress"] = progress
            job["logs"].append({"at": utc_now_iso(), "stage": stage, "message": message})
            job["logs"] = job["logs"][-40:]
            job["updatedAt"] = utc_now_iso()
            snap = dict(job)
        self._emit_job(snap)

    def list_jobs(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            items = [dict(j) for j in self._jobs.values()]
        if project_id:
            items = [j for j in items if j.get("projectId") == project_id]
        items.sort(key=lambda x: x.get("createdAt", ""), reverse=True)
        return items

    def get_job(self, job_id: str) -> dict[str, Any]:
        with self._lock:
            if job_id not in self._jobs:
                raise FileNotFoundError(f"Generation job not found: {job_id}")
            return dict(self._jobs[job_id])

    def cancel_job(self, job_id: str) -> dict[str, Any]:
        with self._lock:
            if job_id not in self._jobs:
                raise FileNotFoundError(f"Generation job not found: {job_id}")
            ev = self._cancel_flags.get(job_id)
            if ev:
                ev.set()
            job = self._jobs[job_id]
            if job["status"] not in ("ready_for_preview", "applied", "failed", "cancelled"):
                job["status"] = "cancelled"
                job["stage"] = "cancelled"
                job["logs"].append({"at": utc_now_iso(), "stage": "cancelled", "message": "Cancelled by user (process termination requested)"})
                job["updatedAt"] = utc_now_iso()
            snap = dict(job)
        self._emit_job(snap)
        return snap

    def retry_job(self, job_id: str, sync: bool = False) -> dict[str, Any]:
        with self._lock:
            spec = self._retry_specs.get(job_id)
        if not spec:
            raise FileNotFoundError(f"Retry metadata not available for job: {job_id}")
        if spec["kind"] == "composition":
            plan = CompositionPlan.model_validate(spec["plan"])
            return self.start_composition_job(
                project_id=spec["projectId"],
                plan=plan,
                engine_choice=spec["engineChoice"],
                seed=spec.get("seed"),
                sync=sync,
            )
        raise ValueError(f"Retry not supported for job kind: {spec['kind']}")

    def start_composition_job(
        self,
        project_id: str,
        plan: CompositionPlan,
        engine_choice: str = "auto",
        seed: int | None = None,
        sync: bool = False,
        production_mode: str | None = None,
    ) -> dict[str, Any]:
        """Queue (or run synchronously) a generation job enforcing Permanent Production Policy (YuE2 First, ZERO silent MIDI fallback)."""
        from engine.production import (
            build_generation_provenance,
            evaluate_five_gate_quality,
            resolve_production_route,
        )

        from engine.continuity import load_continuity_state
        from engine.continuity.continuation import ContinuationBlocked, resolve_continuation_source
        from engine.continuity.intent import classify_music_edit_intent

        def blocked(reason: str) -> dict[str, Any]:
            return {
                "supported": False, "blocked": True, "status": "BLOCKED_UNSUPPORTED",
                "silentFallbackBlocked": True, "projectId": project_id,
                "baseVersionId": cont_cfg.get("parentVersionId"),
                "reason": reason, "messageEn": reason,
                "messageKo": "이 수정은 현재 프로젝트 상태에서 안전하게 실행할 수 없습니다. " + reason,
            }

        plan = plan.model_copy(deep=True)
        cont_cfg = dict(plan.generationStrategy.get("continuity") or {})
        method = cont_cfg.get("editMethod")
        project = store.load_project(project_id)
        state = load_continuity_state(project)
        canonical = bool((project.musicContinuity or {}).get("versionTree", {}).get("versions"))
        explicit_legacy_midi = (
            not canonical
            and (
                plan.mode == "loop_midi"
                or (engine_choice == "local-multitrack-composer"
                    and (production_mode or plan.generationStrategy.get("productionMode")) == "editable_midi")
            )
            and method != "native_continuation"
            and cont_cfg.get("intent") != "EXTEND_MUSIC"
        )
        if explicit_legacy_midi:
            # Draft projects can still use their explicit MIDI tools. A bootstrap
            # preview of a version is not a registered production parent.
            cont_cfg = {}
            method = None
        if plan.projectId != project_id:
            return blocked("Composition plan belongs to another project")
        if cont_cfg.get("blocked") or cont_cfg.get("requiresUserChoice"):
            return blocked("An unresolved user choice blocks execution")
        if plan.mode == "full_music" and canonical and not method:
            inferred = classify_music_edit_intent(project, plan.instruction, continuity_state=state)
            if inferred["intent"] != "NEW_MUSIC":
                return blocked("Existing music requires a pinned production edit plan")
        if method and method not in (
            "fresh_generation", "native_continuation", "semantic_token_resynthesis",
            "score_conditioned_variation", "full_reinterpretation"
        ):
            return blocked("This edit requires a supported scoped editing workflow")
        is_native_continuation = method == "native_continuation"
        if cont_cfg.get("intent") == "EXTEND_MUSIC" and not is_native_continuation:
            return blocked("An extension requires native continuation")
        scope = cont_cfg.get("productionScope") or {}
        if method and method != "fresh_generation":
            if (scope.get("projectId") != project_id
                or scope.get("baseVersionId") != cont_cfg.get("parentVersionId")
                or scope.get("baseRevision") != project.revision
                or scope.get("executionMethod") != method
                or not any(v.versionId == scope.get("baseVersionId") for v in state.versionTree.versions)):
                return blocked("A current project revision and an explicit parent version are required")
            if method in ("score_conditioned_variation", "full_reinterpretation") and not cont_cfg.get("allowFullRerender"):
                return blocked("Whole-mix regeneration requires an explicit alternative take request")
        continuation_source = None
        if is_native_continuation:
            if engine_choice not in ("auto", "yue2-native") or plan.mode != "full_music":
                return blocked("Native continuation requires the YuE2 full-music engine")
            if not cont_cfg.get("inheritedFromMusicDna") or not cont_cfg.get("updatedDna") or not cont_cfg.get("promptVersion"):
                return blocked("Native continuation is missing its persistent revision plan")
            runtime = probe_yue2()
            if not runtime.get("available") or not runtime.get("modelVersion"):
                return blocked("No verified YuE2 runtime is available")
            try:
                continuation_source = resolve_continuation_source(
                    project, state, cont_cfg, store.project_dir(project_id), runtime["modelVersion"]
                )
                _, _, (_, start, end) = continuation_source
                if min(180, max(15, round(float(plan.musicalIdentity.get("durationSec") or 22)))) < end - start + .5:
                    raise ContinuationBlocked("Requested duration leaves no room for a new section")
            except (ContinuationBlocked, ValueError, OSError) as exc:
                return blocked(str(exc))

        resolved_prod_mode = production_mode or (str(plan.generationStrategy.get("productionMode") or "") or None)
        route = resolve_production_route(
            mode=plan.mode,
            engine_choice=engine_choice,
            production_mode=resolved_prod_mode,
            feature_locks=dict((plan.harmonyAndGroove or {}).get("featureLocks") or {}),
            reference_mode=str((plan.harmonyAndGroove or {}).get("referenceMode") or "reference_compose"),
            instruction=plan.instruction,
        )

        if route.get("engineUnavailable"):
            msg_ko = str(route.get("messageKo") or "요청하신 신경망 오디오 엔진이 준비되지 않았습니다.")
            msg_en = str(route.get("messageEn") or "Requested neural audio engine is unavailable.")
            return {
                "engineUnavailable": True,
                "silentFallbackBlocked": True,
                "requestedEngine": route.get("requestedEngine"),
                "state": route.get("state", "uninstalled"),
                "runtimeStatus": route.get("runtimeStatus", "NOT_INSTALLED"),
                "missingItems": route.get("missingItems", []),
                "suggestedAlternative": route.get("suggestedAlternative", "editable_midi"),
                "alternatives": route.get("alternatives", []),
                "messageKo": msg_ko,
                "messageEn": msg_en,
                "errorKo": msg_ko,
                "errorEn": msg_en,
            }

        routed_engine = str(route.get("routedEngine") or "yue2-native")
        effective_prod_mode = str(route.get("productionMode") or "neural_audio")
        policy_snap = dict(route.get("policyApplied") or {})
        requested_engine_label = engine_choice
        engine_choice = routed_engine

        # Capture baseRevision & track fingerprints BEFORE generation starts (Section 15 concurrent edit safety!)
        if is_native_continuation and routed_engine != "yue2-native":
            return blocked("Routing resolved to a different engine")
        try:
            _, base_rev = save_composition_plan(project_id, plan, expected_revision=project.revision)
        except store.RevisionConflictError:
            return blocked("Project changed while queuing the production plan")
        base_fps = snapshot_track_fingerprints(project)

        job_id = make_id("gjob")
        take_id = make_id("take")
        cont_cfg = dict((plan.generationStrategy or {}).get("continuity") or {})
        inherited_seed = cont_cfg.get("inheritedSeed")
        # Section 20 Seed Continuity: inherit parent seed on revisions unless explicit seed or variation override given
        if seed is not None:
            actual_seed = int(seed)
        elif inherited_seed is not None and cont_cfg.get("intent") not in ("NEW_MUSIC", "ALTERNATIVE_TAKE"):
            actual_seed = int(inherited_seed)
        else:
            actual_seed = int(time.time() * 1000) % 100000
        cancel_ev = threading.Event()

        job_record: dict[str, Any] = {
            "jobId": job_id,
            "projectId": project_id,
            "planId": plan.id,
            "takeId": take_id,
            "mode": plan.mode,
            "engineRequested": engine_choice,
            "seed": actual_seed,
            "baseRevision": base_rev,
            "baseVersionId": cont_cfg.get("parentVersionId"),
            "status": "planning",
            "stage": "planning",
            "progress": 5,
            "error": None,
            "logs": [{"at": utc_now_iso(), "stage": "planning", "message": f"Queued {plan.mode} job ({plan.musicalIdentity.get('title', '')})"}],
            "createdAt": utc_now_iso(),
            "updatedAt": utc_now_iso(),
        }

        with self._lock:
            self._jobs[job_id] = job_record
            self._cancel_flags[job_id] = cancel_ev
            self._retry_specs[job_id] = {
                "kind": "composition",
                "projectId": project_id,
                "plan": plan.model_dump(),
                "engineChoice": engine_choice,
                "seed": actual_seed,
            }
        self._emit_job(job_record)

        def runner() -> dict[str, Any]:
            try:
                proj = store.load_project(project_id)
                if cancel_ev.is_set():
                    raise GenerationCancelledError("Generation cancelled before execution")

                if plan.referenceBinding.referenceIds:
                    self._update(job_id, status="analyzing_reference", stage="analyzing_reference", progress=12)
                    self._append_log(
                        job_id,
                        "analyzing_reference",
                        15,
                        f"Applying Reference Blueprint ({', '.join(plan.referenceBinding.selectedInfluences)})",
                    )

                pdir = store.project_dir(project_id)
                take_dir = pdir / "takes" / take_id

                if engine_choice == "yue2-native":
                    self._update(job_id, status="generating", stage="generating", progress=35)
                    self._append_log(job_id, "generating", 40, "Running native YuE2 synthesis (official resting-voice ABC + yue-synth Metal)")
                    out_wav = take_dir / "preview.wav"
                    np_cfg = dict(plan.generationStrategy.get("nativePerformance") or {})
                    cont_meta = cont_cfg
                    persisted_continuation_tokens = None
                    if continuation_source:
                        if proj.revision != base_rev:
                            raise ContinuationBlocked("Project revision changed before generation")
                        current_source = resolve_continuation_source(
                            proj, load_continuity_state(proj), cont_meta, pdir, runtime["modelVersion"]
                        )
                        if current_source != continuation_source:
                            raise ContinuationBlocked("Pinned parent changed before generation")
                    inh_params = dict(cont_meta.get("inheritedParameters") or {})

                    # Reuse parent ABC score if available & not overridden (Section 19 ABC Continuity)
                    resolved_abc = np_cfg.get("abcScore")
                    source_tokens_arg = None
                    semantic_tokens_arg = None
                    continuation_join_sec: float | None = None
                    continuation_parent_wav: Path | None = None

                    if cont_meta.get("inheritedFromMusicDna"):
                        from engine.continuity import (
                            load_abc_score_text,
                            load_semantic_token_string,
                            verify_token_asset_compatibility,
                        )

                        c_state = load_continuity_state(proj)
                        if resolved_abc is None and cont_meta.get("parentAbcAssetId") and cont_meta.get("editMethod") != "native_continuation":
                            abc_obj = next((a for a in c_state.abcAssets if a.id == cont_meta["parentAbcAssetId"]), None)
                            if abc_obj:
                                try:
                                    resolved_abc = load_abc_score_text(project_id, abc_obj)
                                except Exception:
                                    pass

                        if continuation_source:
                            continuation_parent_wav, parent_sha, source_tokens_arg = continuation_source
                            _, source_start_sec, continuation_join_sec = source_tokens_arg

                        # Wire optional Semantic Token Resynthesis (Section 17) when explicitly requested
                        if cont_meta.get("editMethod") == "semantic_token_resynthesis" and cont_meta.get("parentTokenAssetId"):
                            tok_obj = next((t for t in c_state.tokenAssets if t.id == cont_meta["parentTokenAssetId"]), None)
                            if tok_obj and verify_token_asset_compatibility(tok_obj, project_id=project_id).get("compatible"):
                                semantic_tokens_arg = load_semantic_token_string(project_id, tok_obj)

                    if method == "semantic_token_resynthesis" and not semantic_tokens_arg:
                        raise ContinuationBlocked("Token replay requires a verified parent stream")
                    resolved_cot = str(np_cfg.get("cot") or inh_params.get("cot") or ("full" if source_tokens_arg else "melody"))
                    resolved_cfg = float(np_cfg["cfgScale"]) if np_cfg.get("cfgScale") is not None else float(inh_params.get("cfg_scale", 2.4))
                    resolved_temp = float(np_cfg["semanticTemperature"]) if np_cfg.get("semanticTemperature") is not None else float(inh_params.get("semantic_temperature", 0.80))

                    raw_synth_wav = (take_dir / "raw_continuation.wav") if continuation_parent_wav else out_wav
                    yue_res = run_yue2_generation(
                        plan,
                        raw_synth_wav,
                        seed=actual_seed,
                        cot=resolved_cot,
                        abc_score=resolved_abc,
                        cfg_scale=resolved_cfg,
                        semantic_temperature=resolved_temp,
                        source_tokens=source_tokens_arg,
                        semantic_tokens=semantic_tokens_arg,
                        cancel_event=cancel_ev,
                        use_demucs_vocal_qa=True,
                        require_continuation=is_native_continuation,
                    )
                    seam_report = None
                    if continuation_parent_wav and continuation_join_sec is not None:
                        from engine.continuity import splice_continuation_preserving_original

                        from engine.continuity.schema import normalize_token_csv_string

                        report_tokens = yue_res.get("semanticTokensPath")
                        if not report_tokens:
                            raise ContinuationBlocked("Native continuation did not return a token stream")
                        actual_request = yue_res.get("request") or {}
                        if (actual_request.get("source_tokens") != source_tokens_arg[0]
                            or actual_request.get("source_start") != source_start_sec
                            or actual_request.get("source_end") != continuation_join_sec
                            or actual_request.get("semantic_tokens")):
                            raise ContinuationBlocked("Actual native request did not match the pinned continuation")
                        full_tokens = source_tokens_arg[0].split(",")
                        start_frame = round(source_start_sec * 25)
                        end_frame = round(continuation_join_sec * 25)
                        rendered_csv, rendered_count = normalize_token_csv_string(Path(report_tokens).read_text())
                        rendered = rendered_csv.split(",")
                        sent_context = full_tokens[start_frame:end_frame]
                        if (rendered[:len(sent_context)] != sent_context or rendered_count <= len(sent_context)
                            or abs(sf.info(raw_synth_wav).duration - rendered_count / 25) > .04):
                            raise ContinuationBlocked("Native render does not prove a prefix-inclusive token timeline")
                        persisted_continuation_tokens = ",".join(full_tokens[:end_frame] + rendered[len(sent_context):])
                        seam_report = splice_continuation_preserving_original(
                            continuation_parent_wav,
                            raw_synth_wav,
                            out_wav,
                            join_sec=continuation_join_sec,
                            source_start_sec=source_start_sec,
                            expected_original_sha256=parent_sha,
                        )
                        yue_res["durationSec"] = seam_report["combinedDurationSec"]
                        yue_res["seamReport"] = seam_report
                    if is_native_continuation and (
                        not seam_report or not seam_report["protectedPcmExact"] or seam_report["seamClickDetected"]
                    ):
                        raise ContinuationBlocked("Protected PCM or splice integrity check failed")
                    self._update(job_id, status="validating_quality", stage="validating_quality", progress=84)
                    self._append_log(job_id, "validating_quality", 86, "Analyzing actual YuE2 WAV (BS.1770-4, BPM, Vocal QA, 5-Gate Quality Gate)")
                    audio, sr = sf.read(str(out_wav), dtype="float32", always_2d=True)
                    audio_integrity = None
                    if seam_report:
                        from engine.continuity.quality_gate import inspect_continuation_integrity

                        audio_integrity = inspect_continuation_integrity(audio, sr, seam_report["joinBoundarySec"])
                    loud = loudness.measure_loudness(audio, sr)
                    lvl_gain = round(max(-12.0, min(12.0, -16.0 - float(loud["integratedLufs"]))), 2)
                    vocal_sc = yue_res["vocalScreening"]
                    target_bpm = float(plan.musicalIdentity.get("tempoBpm") or proj.bpm)

                    # Run real acoustic analysis on the generated YuE2 audio
                    from engine.daw_workspace import analysis as daw_analysis

                    sha = hashlib.sha256(out_wav.read_bytes()).hexdigest()[:16]
                    gen_analysis = daw_analysis.analyze_audio_file(
                        out_wav,
                        source_asset_id=take_id,
                        sha256=sha,
                        cache_dir=take_dir / "cache",
                        project_bpm=target_bpm,
                    )
                    detected_sections = gen_analysis.get("arrangement", {}).get("sections", [])
                    est_bpm = gen_analysis.get("rhythm", {}).get("adoptedTempoBpm") or gen_analysis.get("rhythm", {}).get("estimatedBpm")
                    est_key = gen_analysis.get("harmony", {}).get("estimatedKey")

                    five_gate = evaluate_five_gate_quality(
                        requested_engine=requested_engine_label,
                        actual_engine="yue2-native",
                        production_mode=effective_prod_mode,
                        expected_duration_sec=float(plan.musicalIdentity.get("durationSec") or yue_res["durationSec"]),
                        expected_bpm=target_bpm,
                        estimated_bpm=float(est_bpm) if est_bpm else None,
                        audio_path=out_wav,
                        audio_pcm=audio,
                        sample_rate=sr,
                        vocal_screening=vocal_sc,
                        instrumental_only=bool(plan.musicalIdentity.get("instrumentalOnly", True)),
                        instruments_used=[],
                        native_audio_preserved=True,
                        playback_verified=None,
                        preview_status="Original Audio",
                        silent_fallback_occurred=False,
                    )
                    gen_prov = build_generation_provenance(
                        requested_engine=requested_engine_label,
                        routed_engine="yue2-native",
                        actual_engine="yue2-native",
                        production_mode=effective_prod_mode,
                        mode="full_music",
                        policy_snapshot=policy_snap,
                        model_version=str(yue_res.get("modelVersion") or "YuE2-3B-Q8_0 + YuE2-Vae-F32"),
                        seed=actual_seed,
                        plan_id=plan.id,
                        reference_ids=list(plan.referenceBinding.referenceIds),
                        abc_score_source=str(yue_res.get("scoreSource") or "official_v6_compile_score"),
                        cot_mode=str((yue_res.get("request") or {}).get("cot") or "melody"),
                        cfg_scale=(yue_res.get("request") or {}).get("cfg_scale"),
                        semantic_temperature=((yue_res.get("request") or {}).get("semantic_sampling") or {}).get("temperature"),
                        runtime_log_path=(yue_res.get("runMeta") or {}).get("logPath"),
                        semantic_tokens_path=yue_res.get("semanticTokensPath"),
                        silent_fallback_occurred=False,
                    )

                    gen_prov["productionExecution"] = {
                        "method": method or ("score_conditioned_variation" if resolved_abc else "fresh_generation"),
                        "baseVersionId": cont_cfg.get("parentVersionId"),
                        "scope": scope or None,
                        "requestRelativePath": f"takes/{take_id}/request.json",
                        "splice": seam_report,
                        "audioIntegrity": audio_integrity,
                    }
                    warn_list: list[str] = []
                    if vocal_sc.get("status") == "REJECT":
                        warn_list.append("Vocal leakage REJECTED — do not approve as instrumental.")
                    elif vocal_sc.get("status") == "UNCERTAIN":
                        warn_list.append("Vocal screening UNCERTAIN — manual listening required before instrumental approval.")
                    warn_list.extend(five_gate["gates"]["gateC"].get("warnings", []))
                    warn_list.extend(five_gate["gates"]["gateD"].get("warnings", []))
                    verdict = (
                        "fail"
                        if five_gate["overallStatus"] == "FAIL" or vocal_sc.get("status") == "REJECT"
                        else ("warn" if warn_list else "pass")
                    )
                    take = Take(
                        id=take_id,
                        projectId=project_id,
                        jobId=job_id,
                        planId=plan.id,
                        title=f"{plan.musicalIdentity.get('title', 'YuE2')} (YuE2 Native)",
                        mode="full_music",
                        status="ready",
                        baseRevision=base_rev,
                        baseTrackFingerprints=base_fps,
                        previewRelativePath=f"takes/{take_id}/preview.wav",
                        previewDurationSec=yue_res["durationSec"],
                        previewIntegratedLufs=loud["integratedLufs"],
                        levelMatchedGainDb=lvl_gain,
                        plannedSections=[s.model_dump() for s in plan.arrangement],
                        detectedSections=detected_sections,
                        artifacts=[
                            TakeArtifact(
                                role="full_mix",
                                productionSourceKind="native_full_mix",
                                name=f"{plan.musicalIdentity.get('title', 'YuE2 Mix')} (Native Audio)",
                                trackType="audio",
                                color="#6a997c",
                                audioRelativePath=f"takes/{take_id}/preview.wav",
                                startBeats=0.0,
                                durationBeats=round((yue_res["durationSec"] / (60.0 / target_bpm)), 2),
                            )
                        ],
                        qualityReport=QualityReport(
                            technical={
                                "sampleRate": sr,
                                "channels": 2,
                                "durationSec": yue_res["durationSec"],
                                "loudnessStandard": loud["standard"],
                                "integratedLufs": loud["integratedLufs"],
                                "truePeakDbtp": loud["truePeakDbtp"],
                                "samplePeakDbfs": loud["samplePeakDbfs"],
                                "loudnessRangeLu": loud["loudnessRangeLu"],
                                "crestFactorDb": loud["crestFactorDb"],
                                "peakRssGiB": (yue_res.get("runMeta") or {}).get("peakRssGiB"),
                                "elapsedSec": (yue_res.get("runMeta") or {}).get("elapsedSec"),
                                "previewStatus": "Original Audio",
                            },
                            musical={
                                "targetBpm": target_bpm,
                                "estimatedBpm": est_bpm,
                                "targetKey": plan.musicalIdentity.get("key"),
                                "estimatedKey": est_key,
                                "scoreSource": yue_res.get("scoreSource"),
                                "fiveGateQuality": five_gate,
                            },
                            vocalScreening=vocal_sc,
                            verdict=verdict,  # type: ignore[arg-type]
                            warnings=warn_list,
                            honestyNote="YuE2 Native Audio 실생성 음원입니다. 자동 지표는 기술·리스크 검사만 수행하며 음악적 완성도는 사용자 직접 청취 전까지 UNVERIFIED입니다.",
                        ),
                        provenance=TakeProvenance(
                            engine="yue2-native",
                            engineLabel="YuE2 Native Audio Generator (yue2.cpp Metal)",
                            mode="full_music",
                            providerId=str(plan.providerProvenance.get("providerId") or "local-music-director"),
                            model=str(yue_res.get("modelVersion") or "YuE2-3B-Q8_0 + YuE2-Vae-F32"),
                            seed=actual_seed,
                            planId=plan.id,
                            referenceIds=list(plan.referenceBinding.referenceIds),
                            generationProvenance=gen_prov,
                        ),
                    )
                else:
                    def cb(stage: str, pct: int, msg: str) -> None:
                        if cancel_ev.is_set():
                            raise GenerationCancelledError("Cancelled by user")
                        self._update(job_id, status=stage, stage=stage, progress=pct)
                        self._append_log(job_id, stage, pct, msg)

                    take = execute_local_composition(
                        project=proj,
                        plan=plan,
                        take_dir=take_dir,
                        job_id=job_id,
                        seed=actual_seed,
                        progress_cb=cb,
                        cancel_check=cancel_ev.is_set,
                    )
                    take.baseRevision = base_rev
                    take.baseTrackFingerprints = base_fps
                    # Attach 5-gate Quality Gate & Generation Provenance to explicit MIDI takes too!
                    midi_insts = [str(a.instrumentRef) for a in take.artifacts if a.instrumentRef]
                    midi_prev_path = take_dir / "preview.wav"
                    midi_five_gate = evaluate_five_gate_quality(
                        requested_engine=requested_engine_label,
                        actual_engine=take.provenance.engine,
                        production_mode=effective_prod_mode,
                        expected_duration_sec=take.previewDurationSec,
                        expected_bpm=float(plan.musicalIdentity.get("tempoBpm") or proj.bpm),
                        audio_path=midi_prev_path if midi_prev_path.is_file() else None,
                        vocal_screening=take.qualityReport.vocalScreening,
                        instrumental_only=bool(plan.musicalIdentity.get("instrumentalOnly", True)),
                        instruments_used=midi_insts,
                        native_audio_preserved=True,
                        playback_verified=None,
                        preview_status="Realtime Preview",
                        silent_fallback_occurred=False,
                    )
                    take.qualityReport.musical["fiveGateQuality"] = midi_five_gate
                    take.provenance.generationProvenance = build_generation_provenance(
                        requested_engine=requested_engine_label,
                        routed_engine=engine_choice,
                        actual_engine=take.provenance.engine,
                        production_mode=effective_prod_mode,
                        mode=plan.mode,
                        policy_snapshot=policy_snap,
                        model_version=take.provenance.model,
                        seed=actual_seed,
                        plan_id=plan.id,
                        reference_ids=list(plan.referenceBinding.referenceIds),
                        instrument_resolutions=[
                            {
                                "role": r.get("role"),
                                "instrumentRef": r.get("instrumentRef"),
                                "preset": r.get("preset"),
                                "qualityTier": r.get("qualityTier"),
                            }
                            for r in plan.instrumentRoles
                        ],
                        silent_fallback_occurred=False,
                    )

                if cancel_ev.is_set():
                    raise GenerationCancelledError("Cancelled before persisting take")

                if not is_native_continuation:
                    persist_take(project_id, take)

                # Phase 05.4 Continuity Persistence (Sections 7, 15, 16, 26):
                # Persist Semantic Token Asset, ABC Asset, GenerationLineage & MusicalVersion cleanly!
                if engine_choice == "yue2-native":
                    try:
                        from engine.continuity import (
                            MusicDNA,
                            PromptVersion,
                            record_derived_version,
                            register_root_version,
                        )
                        from engine.continuity.schema import IdentityBlock, MusicalStructureDNA, VocalProfileDNA

                        c_state = load_continuity_state(store.load_project(project_id))
                        cont_meta = dict(plan.generationStrategy.get("continuity") or {})
                        tok_path = persisted_continuation_tokens or yue_res.get("semanticTokensPath")
                        abc_path_str = yue_res.get("planAbcPath")
                        abc_txt = Path(abc_path_str).read_text(encoding="utf-8") if (abc_path_str and Path(abc_path_str).is_file()) else None
                        if cont_meta.get("inheritedFromMusicDna") and cont_meta.get("updatedDna") and cont_meta.get("promptVersion"):
                            upd_dna = MusicDNA.model_validate(cont_meta["updatedDna"])
                            pv_obj = PromptVersion.model_validate(cont_meta["promptVersion"])
                            record_derived_version(
                                project_id,
                                parent_version_id=cont_meta.get("parentVersionId"),
                                label=take.title,
                                user_instruction=plan.instruction,
                                edit_intent=str(cont_meta.get("intent") or "REFINE_EXISTING"),
                                edit_method=str(cont_meta.get("editMethod") or "score_conditioned_variation"),
                                updated_dna=upd_dna,
                                prompt_version=pv_obj,
                                take_id=take.id,
                                plan_id=plan.id,
                                audio_relative_path=take.previewRelativePath,
                                raw_tokens_path_or_csv=tok_path,
                                abc_text=abc_txt,
                                abc_source=str(yue_res.get("scoreSource") or "compiled"),
                                seed=actual_seed,
                                model_version=str(yue_res.get("modelVersion") or "YuE2-3B-Q8_0 + YuE2-Vae-F32"),
                                engine_parameters={
                                    "cot": (yue_res.get("request") or {}).get("cot"),
                                    "cfg_scale": (yue_res.get("request") or {}).get("cfg_scale"),
                                    "semantic_temperature": ((yue_res.get("request") or {}).get("semantic_sampling") or {}).get("temperature"),
                                },
                                protected_prefix_sec=(yue_res.get("seamReport") or {}).get("protectedPrefixSec"),
                                source_range={"startSec": source_start_sec, "endSec": continuation_join_sec} if is_native_continuation else None,
                                candidate_take=take.model_dump() if is_native_continuation else None,
                                audio_integrity=audio_integrity,
                                activate_immediately=False,  # Section 27: never silently overwrite approved version!
                                run_panns_gate=False,
                            )
                        elif c_state.musicDna is None:
                            ident = plan.musicalIdentity or {}
                            hg = plan.harmonyAndGroove or {}
                            new_dna = MusicDNA(
                                projectId=project_id,
                                rootTakeId=take.id,
                                identity=IdentityBlock(
                                    genre=ident.get("genre"),
                                    mood=[m.strip() for m in str(ident.get("mood") or "").split(",") if m.strip()],
                                    musicalIntent=plan.instruction,
                                ),
                                plannedIdentity=IdentityBlock(
                                    genre=ident.get("genre"),
                                    mood=[m.strip() for m in str(ident.get("mood") or "").split(",") if m.strip()],
                                    musicalIntent=plan.instruction,
                                ),
                                musicalStructure=MusicalStructureDNA(
                                    bpm=ident.get("tempoBpm"),
                                    timeSignature=ident.get("timeSignature", "4/4"),
                                    key=ident.get("key"),
                                    scale=ident.get("scale"),
                                    chordProgression=list(hg.get("chordProgression") or []),
                                    signatureMotif=dict(plan.signatureMotif or {}),
                                    grooveProfile={"feel": hg.get("grooveFeel"), "swingRatio": hg.get("swingRatio")},
                                    arrangement=[s.model_dump() for s in plan.arrangement],
                                ),
                                vocalProfile=VocalProfileDNA(
                                    hasVocals=not bool(ident.get("instrumentalOnly", True)),
                                    instrumentalPolicy="instrumental_strict" if bool(ident.get("instrumentalOnly", True)) else "vocal_enabled",
                                    lyrics=ident.get("lyrics"),
                                ),
                            )
                            register_root_version(
                                project_id,
                                dna=new_dna,
                                label=take.title,
                                user_instruction=plan.instruction,
                                effective_prompt=str((yue_res.get("request") or {}).get("style") or ""),
                                take_id=take.id,
                                plan_id=plan.id,
                                audio_relative_path=take.previewRelativePath,
                                raw_tokens_path_or_csv=tok_path,
                                abc_text=abc_txt,
                                abc_source=str(yue_res.get("scoreSource") or "compiled"),
                                seed=actual_seed,
                                model_version=str(yue_res.get("modelVersion") or "YuE2-3B-Q8_0 + YuE2-Vae-F32"),
                                engine_parameters={
                                    "cot": (yue_res.get("request") or {}).get("cot"),
                                    "cfg_scale": (yue_res.get("request") or {}).get("cfg_scale"),
                                    "semantic_temperature": ((yue_res.get("request") or {}).get("semantic_sampling") or {}).get("temperature"),
                                },
                                mark_user_approved=False,
                            )
                    except Exception:
                        if is_native_continuation:
                            raise

                self._update(job_id, status="ready_for_preview", stage="ready_for_preview", progress=100, takeId=take.id)
                self._append_log(job_id, "ready_for_preview", 100, f"Take ready for preview ({take.title})")
                event_bus.publish("take.created", {"projectId": project_id, "take": take.model_dump()})
                return take.model_dump()
            except Exception as exc:
                msg = str(exc)
                is_cancel = isinstance(exc, GenerationCancelledError) or cancel_ev.is_set() or "cancelled" in msg.lower()
                self._update(
                    job_id,
                    status="cancelled" if is_cancel else "failed",
                    stage="cancelled" if is_cancel else "failed",
                    error=None if is_cancel else msg,
                )
                self._append_log(job_id, "cancelled" if is_cancel else "failed", 0, msg)
                if sync:
                    raise
                return {"error": msg}

        if sync:
            take_dict = runner()
            return {"job": self.get_job(job_id), "take": take_dict}

        self._executor.submit(runner)
        return {"job": self.get_job(job_id)}

    def start_stem_separation_job(
        self,
        project_id: str,
        asset_id: str,
        source_track_id: str | None = None,
        model_name: str = "htdemucs",
        sync: bool = False,
    ) -> dict[str, Any]:
        """Run real Demucs stem separation recording exact `sourceTrackId` (Section 10 · TEST D)."""
        demucs_info = probe_demucs()
        if not demucs_info["available"]:
            return {
                "available": False,
                "state": demucs_info["state"],
                "error": demucs_info["statusNoteEn"],
                "messageKo": demucs_info["statusNoteKo"],
                "messageEn": demucs_info["statusNoteEn"],
            }

        proj = store.load_project(project_id)
        asset, abs_path = store.resolve_asset_file(project_id, asset_id)
        if asset.kind == "midi":
            raise ValueError("Stem separation requires an audio asset, not MIDI")

        # Resolve exact sourceTrackId so apply_take ONLY mutes this source track (never other tracks!)
        resolved_src_trk = source_track_id
        if not resolved_src_trk:
            for trk in proj.tracks:
                if any(c.assetId == asset_id for c in trk.clips):
                    resolved_src_trk = trk.id
                    break

        base_rev = proj.revision
        base_fps = snapshot_track_fingerprints(proj)
        job_id = make_id("gjob")
        take_id = make_id("take")
        cancel_ev = threading.Event()
        job_record: dict[str, Any] = {
            "jobId": job_id,
            "projectId": project_id,
            "planId": None,
            "takeId": take_id,
            "mode": "stem_separation",
            "engineRequested": "demucs-htdemucs",
            "baseRevision": base_rev,
            "status": "generating",
            "stage": "separating_stems",
            "progress": 10,
            "error": None,
            "logs": [{"at": utc_now_iso(), "stage": "separating_stems", "message": f"Separating stems for {asset.name}"}],
            "createdAt": utc_now_iso(),
            "updatedAt": utc_now_iso(),
        }
        with self._lock:
            self._jobs[job_id] = job_record
            self._cancel_flags[job_id] = cancel_ev
        self._emit_job(job_record)

        def runner() -> dict[str, Any]:
            try:
                cur_proj = store.load_project(project_id)
                pdir = store.project_dir(project_id)
                take_dir = pdir / "takes" / take_id
                stems = separate_stems_demucs(abs_path, take_dir, model_name=model_name, cancel_event=cancel_ev)
                if cancel_ev.is_set():
                    raise GenerationCancelledError("Stem separation cancelled")
                dur_beats = round((asset.durationSec or 16.0) / (60.0 / cur_proj.bpm), 2)
                artifacts: list[TakeArtifact] = []
                for st in stems:
                    rel = st["wavPath"].relative_to(pdir).as_posix()
                    artifacts.append(
                        TakeArtifact(
                            productionSourceKind="separated_stem",
                            role=st["role"],
                            name=st["name"],
                            trackType="stem",
                            color=st["color"],
                            audioRelativePath=rel,
                            startBeats=0.0,
                            durationBeats=dur_beats,
                        )
                    )
                take = Take(
                    id=take_id,
                    projectId=project_id,
                    jobId=job_id,
                    title=f"Stems: {asset.name}",
                    mode="stem_separation",
                    status="ready",
                    baseRevision=base_rev,
                    baseTrackFingerprints=base_fps,
                    sourceTrackId=resolved_src_trk,
                    parentSourceAssetId=asset_id,
                    separationModel=model_name,
                    separationJobId=job_id,
                    previewRelativePath=artifacts[0].audioRelativePath if artifacts else None,
                    previewDurationSec=asset.durationSec,
                    artifacts=artifacts,
                    provenance=TakeProvenance(
                        engine="demucs-htdemucs",
                        engineLabel="Demucs Stem Separator",
                        mode="stem_separation",
                        providerId="local-dsp",
                        model=model_name,
                        seed=0,
                    ),
                )
                persist_take(project_id, take)
                self._update(job_id, status="ready_for_preview", stage="ready_for_preview", progress=100)
                event_bus.publish("take.created", {"projectId": project_id, "take": take.model_dump()})
                return take.model_dump()
            except Exception as exc:
                is_cancel = isinstance(exc, GenerationCancelledError) or cancel_ev.is_set()
                self._update(job_id, status="cancelled" if is_cancel else "failed", stage="cancelled" if is_cancel else "failed", error=None if is_cancel else str(exc))
                if sync:
                    raise
                return {"error": str(exc)}

        if sync:
            t_dict = runner()
            return {"available": True, "job": self.get_job(job_id), "take": t_dict}
        self._executor.submit(runner)
        return {"available": True, "job": self.get_job(job_id)}


generation_jobs = GenerationJobManager()


def save_composition_plan(project_id: str, plan: CompositionPlan, *, expected_revision: int | None = None) -> tuple[dict[str, Any], int]:
    proj = store.load_project(project_id)
    plan_dict = plan.model_dump()
    scope = (plan_dict["generationStrategy"].get("continuity") or {}).get("productionScope")
    if scope and scope.get("baseRevision") == proj.revision:
        scope["baseRevision"] = proj.revision + 1
    existing = [p for p in proj.compositionPlans if p.get("id") != plan.id]
    existing.append(plan_dict)
    pinned = {
        v.get("planId") for v in
        ((proj.musicContinuity or {}).get("versionTree") or {}).get("versions", [])
    }
    recent = {p["id"] for p in existing[-20:]}
    proj.compositionPlans = [p for p in existing if p["id"] in pinned or p["id"] in recent]
    saved = store.save_project(proj, clear_autosave=False, expected_revision=proj.revision if expected_revision is None else expected_revision)
    return plan_dict, saved.revision


def get_composition_plan(project_id: str, plan_id: str | None = None) -> dict[str, Any] | None:
    proj = store.load_project(project_id)
    if not proj.compositionPlans:
        return None
    if plan_id:
        return next((p for p in proj.compositionPlans if p.get("id") == plan_id), None)
    return proj.compositionPlans[-1]


def persist_take(project_id: str, take: Take) -> tuple[dict[str, Any], int]:
    proj = store.load_project(project_id)
    take_dict = take.model_dump()
    existing = [t for t in proj.takes if t.get("id") != take.id]
    existing.append(take_dict)
    pinned = {
        v.get("takeId") for v in
        ((proj.musicContinuity or {}).get("versionTree") or {}).get("versions", [])
    }
    recent = {t["id"] for t in existing[-30:]}
    proj.takes = [t for t in existing if t["id"] in pinned or t["id"] in recent]
    saved = store.save_project(proj, clear_autosave=False, expected_revision=proj.revision)
    return take_dict, saved.revision


def list_takes(project_id: str) -> list[dict[str, Any]]:
    proj = store.load_project(project_id)
    return list(reversed(proj.takes))


def get_take(project_id: str, take_id: str) -> dict[str, Any]:
    proj = store.load_project(project_id)
    found = next((t for t in proj.takes if t.get("id") == take_id), None)
    if not found:
        raise FileNotFoundError(f"Take not found: {take_id}")
    return found


def resolve_take_preview_audio(project_id: str, take_id: str, variant: str = "solo") -> tuple[dict[str, Any], Path]:
    take = get_take(project_id, take_id)
    ctx_prev = (take.get("qualityReport") or {}).get("technical", {}).get("contextualPreview") or {}
    if variant == "in_context" and ctx_prev.get("inContextRelativePath"):
        rel = ctx_prev["inContextRelativePath"]
    elif variant == "original_context" and ctx_prev.get("originalContextRelativePath"):
        rel = ctx_prev["originalContextRelativePath"]
    else:
        rel = take.get("previewRelativePath")
    if not rel:
        raise FileNotFoundError(f"Take {take_id} has no preview audio (variant={variant})")
    pdir = store.project_dir(project_id).resolve()
    abs_path = (pdir / rel).resolve()
    if not abs_path.is_relative_to(pdir) or not abs_path.is_file():
        raise FileNotFoundError(f"Preview audio file missing on disk: {rel}")
    return take, abs_path


def reject_take(project_id: str, take_id: str) -> tuple[dict[str, Any], int]:
    proj = store.load_project(project_id)
    target = None
    for t in proj.takes:
        if t.get("id") == take_id:
            t["status"] = "rejected"
            target = t
            break
    if not target:
        raise FileNotFoundError(f"Take not found: {take_id}")
    if proj.musicContinuity:
        from engine.continuity import load_continuity_state

        state = load_continuity_state(proj)
        candidate = next((v for v in state.versionTree.versions if v.takeId == take_id), None)
        if candidate:
            if candidate.userApproved or candidate.versionId == state.versionTree.activeVersionId:
                raise ValueError("Select another version before rejecting the active take; approved versions are protected")
            candidate.subjectiveStatus = "REJECTED"
            state.projectMemory.rejectedDirections.append({"versionId": candidate.versionId, "takeId": take_id, "at": utc_now_iso()})
            proj.musicContinuity = state.model_dump()
    # Record rejection into Project Music Memory
    mem = dict(proj.musicMemory or {})
    rej = list(mem.get("rejectedTakes") or [])
    rej.append({"takeId": take_id, "title": target.get("title"), "at": utc_now_iso()})
    mem["rejectedTakes"] = rej[-15:]
    proj.musicMemory = mem
    saved = store.save_project(proj, clear_autosave=False, expected_revision=proj.revision)
    return target, saved.revision


def _normalize_apply_mode(raw: str) -> str:
    aliases = {
        "new_tracks": "add",
        "add": "add",
        "selected_range": "replace_range",
        "replace_range": "replace_range",
        "alternative_take": "alternative_take",
        "extend": "extend",
        "new_project": "new_project",
        "keep_take": "keep_take",
    }
    if raw not in aliases:
        raise ValueError(f"Unsupported applyMode '{raw}'. Allowed: {sorted(set(aliases.values()))}")
    return aliases[raw]


def apply_take(
    project_id: str,
    take_id: str,
    apply_mode: str = "add",
    target_track_id: str | None = None,
    start_beats: float | None = None,
    add_section_markers: bool = False,
    replace_sections: bool = False,
    expected_revision: int | None = None,
    force_reapply: bool = False,
) -> dict[str, Any]:
    """Transactionally apply a Take with fixed range replacement, stem isolation & concurrent-edit preservation."""
    mode = _normalize_apply_mode(apply_mode)
    proj = store.load_project(project_id)

    take = next((t for t in proj.takes if t.get("id") == take_id), None)
    if not take:
        raise FileNotFoundError(f"Take not found: {take_id}")

    if take.get("status") == "rejected":
        raise ValueError("Rejected takes cannot be applied")
    execution = ((take.get("provenance") or {}).get("generationProvenance") or {}).get("productionExecution") or {}
    if execution.get("method") == "native_continuation" and mode != "keep_take":
        from engine.continuity import load_continuity_state

        state = load_continuity_state(proj)
        candidate = next((v for v in state.versionTree.versions if v.takeId == take_id), None)
        if not candidate or not candidate.userApproved or candidate.subjectiveStatus != "APPROVED":
            raise ValueError("Approve the continuation version before applying it")
        if (expected_revision != proj.revision
            or snapshot_track_fingerprints(proj) != take.get("baseTrackFingerprints")
            or state.versionTree.activeVersionId not in (candidate.versionId, candidate.parentVersionId)):
            raise ValueError("The continuation's project revision or production scope changed")
        parent = next((v for v in state.versionTree.versions if v.versionId == candidate.parentVersionId), None)
        target = next((t for t in proj.tracks if t.id == target_track_id), None)
        if (mode != "alternative_take" or not target or not parent or not parent.audioAssetId
            or not any(c.assetId == parent.audioAssetId for c in target.clips)):
            raise ValueError("Apply a continuation as an inactive alternative take on its parent audio track")

    # Duplicate-apply protection (Section 15)
    if take.get("status") == "applied" and not force_reapply and mode not in ("new_project", "alternative_take"):
        raise ValueError(f"Take {take_id} has already been applied (pass forceReapply=true to apply again).")

    # Concurrent edit & revision check (Section 15 / TEST E):
    # Allow safe merge if ONLY UNRELATED tracks changed while AI was generating!
    resolved_target_trk = target_track_id or take.get("targetTrackId")
    base_fps: dict[str, str] = dict(take.get("baseTrackFingerprints") or {})
    concurrent_merge = False
    preserved_concurrent_tracks: list[str] = []

    if expected_revision is not None and proj.revision != expected_revision:
        target_modified = False
        for trk in proj.tracks:
            old_fp = base_fps.get(trk.id)
            cur_fp = track_fingerprint(trk)
            if old_fp and old_fp != cur_fp:
                if resolved_target_trk and trk.id == resolved_target_trk and mode == "replace_range":
                    target_modified = True
                else:
                    preserved_concurrent_tracks.append(trk.name)
        if target_modified:
            raise store.RevisionConflictError(expected_revision, proj.revision, proj)
        concurrent_merge = True

    if mode == "keep_take":
        take["status"] = "kept"
        saved = store.save_project(proj, clear_autosave=False, expected_revision=proj.revision)
        return {"applied": False, "status": "kept", "take": take, "project": saved.model_dump()}

    pdir = store.project_dir(project_id).resolve()

    if mode == "new_project":
        plan = next((p for p in proj.compositionPlans if p.get("id") == take.get("planId")), None)
        new_bpm = float(plan["musicalIdentity"]["tempoBpm"]) if plan and plan.get("musicalIdentity", {}).get("tempoBpm") else proj.bpm
        new_proj = store.create_project(
            name=str(take.get("title") or "AI Composition"),
            bpm=new_bpm,
            with_default_tracks=False,
        )
        new_pdir = store.project_dir(new_proj.id).resolve()
        src_take_dir = pdir / "takes" / take_id
        dst_take_dir = new_pdir / "takes" / take_id
        if src_take_dir.is_dir():
            shutil.copytree(src_take_dir, dst_take_dir, dirs_exist_ok=True)
        cloned_take = deepcopy(take)
        cloned_take["status"] = "ready"
        new_proj.takes = [cloned_take]
        if plan:
            new_proj.compositionPlans = [deepcopy(plan)]
        store.save_project(new_proj, clear_autosave=False, expected_revision=new_proj.revision)
        res = apply_take(new_proj.id, take_id, apply_mode="add", add_section_markers=True, replace_sections=True)
        res["createdNewProject"] = True
        return res

    # Record ONE atomic Undo snapshot BEFORE any project mutation (preserving latest concurrent edits!)
    pre_apply_snapshot = deepcopy(proj)
    proposals.record_undo_snapshot(pre_apply_snapshot)

    # Import artifact files as immutable assets (rollback on failure)
    imported_assets: dict[int, str] = {}
    newly_created_files: list[Path] = []
    try:
        for idx, art in enumerate(take.get("artifacts", [])):
            rel = art.get("midiRelativePath") if art.get("trackType") == "midi" else art.get("audioRelativePath")
            if rel:
                abs_f = (pdir / rel).resolve()
                if abs_f.is_relative_to(pdir) and abs_f.is_file():
                    before_ids = {a.id for a in store.load_project(project_id).assets}
                    asset, _ = store.import_asset_bytes(
                        project_id=project_id,
                        filename=abs_f.name,
                        raw_bytes=abs_f.read_bytes(),
                        kind_hint="midi" if art.get("trackType") == "midi" else "audio",
                        source=take.get("provenance", {}).get("engine", "ai-composition"),
                        provenance=f"Take {take_id} ({take.get('title', '')})",
                        production_source_kind=art.get("productionSourceKind"),
                    )
                    imported_assets[idx] = asset.id
                    if asset.id not in before_ids:
                        newly_created_files.append((pdir / asset.relativePath).resolve())

        proj = store.load_project(project_id)
        updated = proj
        bpb = updated.timeSignature.beats_per_bar
        created_track_ids: list[str] = []
        created_clip_ids: list[str] = []
        created_lane_ids: list[str] = []

        # FIX BUG #3 (Section 7 & Section 10 / TEST D):
        # Stem separation mutes ONLY the exact `sourceTrackId` — NEVER unrelated audio tracks!
        if take.get("mode") == "stem_separation":
            src_tid = take.get("sourceTrackId")
            if not src_tid and take.get("parentSourceAssetId"):
                for trk in updated.tracks:
                    if any(c.assetId == take["parentSourceAssetId"] for c in trk.clips):
                        src_tid = trk.id
                        break
            if src_tid:
                src_track = next((t for t in updated.tracks if t.id == src_tid), None)
                if src_track and not src_track.mute:
                    updated = commands.apply_command(updated, "track.setMute", {"trackId": src_tid, "mute": True})

        # Align BPM ONLY if full_music take is applied to a brand-new empty project
        plan = next((p for p in updated.compositionPlans if p.get("id") == take.get("planId")), None)
        is_empty_timeline = not any(t.clips for t in updated.tracks)
        if take.get("mode") == "full_music" and plan and is_empty_timeline:
            plan_bpm = plan.get("musicalIdentity", {}).get("tempoBpm")
            if plan_bpm:
                updated = commands.apply_command(updated, "project.setTempo", {"bpm": float(plan_bpm)})

        for idx, art in enumerate(take.get("artifacts", [])):
            art_dur = float(art.get("durationBeats", 16.0))
            art_type = str(art.get("trackType", "midi"))
            asset_id = imported_assets.get(idx)

            # Determine placement beat cleanly per apply mode
            if mode == "extend":
                target_trk_obj = next((t for t in updated.tracks if t.id == resolved_target_trk), None)
                if target_trk_obj and target_trk_obj.clips:
                    art_start = max(c.timelineStartBeats + c.durationBeats for c in target_trk_obj.clips)
                else:
                    art_start = max((c.timelineStartBeats + c.durationBeats for t in updated.tracks for c in t.clips), default=0.0)
            else:
                art_start = float(start_beats if start_beats is not None else art.get("startBeats", 0.0))

            notes_list = [
                {
                    "id": make_id("note"),
                    "pitch": int(n["pitch"]),
                    "velocity": int(n.get("velocity", 100)),
                    "startBeat": float(n["startBeat"]),
                    "durationBeats": float(n["durationBeats"]),
                }
                for n in art.get("notes", [])
            ]

            clip_payload: dict[str, Any] = {
                "id": make_id("clp"),
                "name": art.get("name", "AI Clip"),
                "type": "midi" if art_type == "midi" else "audio",
                "assetId": asset_id,
                "timelineStartBeats": round(art_start, 4),
                "durationBeats": round(art_dur, 4),
                "sourceOffsetSec": 0.0,
                "sourceDurationSec": round(art_dur * (60.0 / updated.bpm), 3),
                "loop": False,
                "loopLengthSec": None,
                "loopLengthBeats": art_dur if art_type == "midi" else None,
                "gainDb": 0.0,
                "fadeInBeats": 0.0,
                "fadeOutBeats": 0.0,
                "reversed": False,
                "notes": notes_list,
            }

            # MODE: ALTERNATIVE TAKE -> Store non-destructively in target Track's `takeLanes` (NEVER double-plays!)
            if mode == "alternative_take" and resolved_target_trk:
                existing_trk = next((t for t in updated.tracks if t.id == resolved_target_trk), None)
                if existing_trk and ((existing_trk.type == "midi") == (art_type == "midi")):
                    lane_id = make_id("lane")
                    lane_obj = {
                        "id": lane_id,
                        "takeId": take_id,
                        "name": str(take.get("title") or art.get("name") or f"Take {len(existing_trk.takeLanes) + 2}"),
                        "startBeats": round(art_start, 4),
                        "endBeats": round(art_start + art_dur, 4),
                        "clip": clip_payload,
                        "previewRelativePath": take.get("previewRelativePath"),
                        "levelMatchedGainDb": take.get("levelMatchedGainDb", 0.0),
                        "active": False,
                        "createdAt": utc_now_iso(),
                    }
                    updated = commands.apply_command(
                        updated,
                        "track.addTakeLane",
                        {"trackId": existing_trk.id, "lane": lane_obj},
                    )
                    created_lane_ids.append(lane_id)
                    continue

            # MODE: REPLACE_RANGE -> FIX BUG #1 & #2: carve out ONLY `[art_start, art_start + art_dur]`
            # and NEVER overwrite existing track's `instrumentRef`!
            dst_track_id: str | None = None
            if mode in ("replace_range", "extend") and resolved_target_trk:
                existing_trk = next((t for t in updated.tracks if t.id == resolved_target_trk), None)
                if existing_trk and ((existing_trk.type == "midi") == (art_type == "midi")):
                    dst_track_id = existing_trk.id
                    if mode == "replace_range":
                        # Save original range clips into an automatic "Original Backup" Take Lane before replacing!
                        orig_in_range = [
                            c.model_dump()
                            for c in existing_trk.clips
                            if (c.timelineStartBeats + c.durationBeats) > art_start + 1e-4
                            and c.timelineStartBeats < (art_start + art_dur) - 1e-4
                        ]
                        if orig_in_range and not any(ln.get("isOriginalBackup") and ln.get("startBeats") == round(art_start, 4) for ln in existing_trk.takeLanes):
                            updated = commands.apply_command(
                                updated,
                                "track.addTakeLane",
                                {
                                    "trackId": dst_track_id,
                                    "lane": {
                                        "id": make_id("lane"),
                                        "takeId": None,
                                        "name": f"Original ({int(art_start // bpb) + 1}–{int((art_start + art_dur - 0.01) // bpb) + 1}마디)",
                                        "startBeats": round(art_start, 4),
                                        "endBeats": round(art_start + art_dur, 4),
                                        "clips": orig_in_range,
                                        "isOriginalBackup": True,
                                        "active": False,
                                    },
                                },
                            )
                        updated = _carve_out_range_on_track(updated, dst_track_id, art_start, art_start + art_dur)
                    # Only assign instrumentRef if track currently has NONE (NEVER clobber user's voice!)
                    if art_type == "midi" and not existing_trk.instrumentRef and art.get("instrumentRef"):
                        updated = commands.apply_command(
                            updated,
                            "track.setInstrument",
                            {"trackId": dst_track_id, "instrumentRef": art["instrumentRef"]},
                        )

            if not dst_track_id:
                dst_track_id = make_id("trk")
                is_native_audio_take = (
                    art_type == "audio"
                    and (take.get("provenance") or {}).get("engine") == "yue2-native"
                )
                stem_meta = (
                    {
                        "parentSourceAssetId": take.get("parentSourceAssetId"),
                        "sourceTrackId": take.get("sourceTrackId"),
                        "separationModel": take.get("separationModel"),
                        "separationJobId": take.get("separationJobId"),
                        "stemRole": art.get("role"),
                    }
                    if art_type == "stem"
                    else (
                        {
                            "assetKind": "native_audio_original",
                            "protectedFromMidiOverwrite": True,
                            "sourceEngine": "yue2-native",
                            "takeId": take_id,
                            "seed": (take.get("provenance") or {}).get("seed"),
                        }
                        if is_native_audio_take
                        else None
                    )
                )
                updated = commands.apply_command(
                    updated,
                    "track.add",
                    {
                        "id": dst_track_id,
                        "name": art.get("name", f"AI {art.get('role', 'Track')}"),
                        "type": art_type if art_type in ("audio", "stem", "midi") else "midi",
                        "color": art.get("color", "#648ea8"),
                        "stemLabel": art.get("role") if art_type == "stem" else None,
                        "stemMeta": stem_meta,
                        "instrumentRef": art.get("instrumentRef") if art_type == "midi" else None,
                    },
                )
                if art_type == "midi" and art.get("instrumentRef") and art.get("preset"):
                    updated = commands.apply_command(
                        updated,
                        "track.setInstrument",
                        {
                            "trackId": dst_track_id,
                            "instrumentRef": art["instrumentRef"],
                            "preset": art["preset"],
                        },
                    )
                if art.get("gainDb") is not None:
                    updated = commands.apply_command(updated, "track.setGain", {"trackId": dst_track_id, "gainDb": float(art["gainDb"])})
                if art.get("pan") is not None:
                    updated = commands.apply_command(updated, "track.setPan", {"trackId": dst_track_id, "pan": float(art["pan"])})
                created_track_ids.append(dst_track_id)

            updated = commands.apply_command(updated, "clip.add", {"trackId": dst_track_id, "clip": clip_payload})
            created_clip_ids.append(clip_payload["id"])

            end_beats = art_start + art_dur
            if end_beats > updated.lengthBeats:
                updated = commands.apply_command(
                    updated, "project.setLength", {"lengthBeats": float(int((end_beats + 3) // 4) * 4)}
                )

        # FIX BUG #4 (Section 7): NEVER wipe existing sections unless `replace_sections=True` OR project was empty!
        should_write_sections = (
            add_section_markers
            and take.get("mode") == "full_music"
            and take.get("plannedSections")
            and (replace_sections or is_empty_timeline or not updated.sections)
        )
        if should_write_sections:
            sec_colors = ["#49505e", "#446256", "#554d6b", "#6d5645", "#4c626d", "#5e4959"]
            updated.sections = []
            for s_idx, sec in enumerate(take["plannedSections"]):
                sb = max(0.0, (int(sec["startBar"]) - 1) * bpb)
                eb = max(sb + bpb, int(sec["endBar"]) * bpb)
                updated.sections.append(
                    SectionMarker(
                        id=make_id("sec"),
                        name=str(sec["name"])[:64],
                        startBeats=sb,
                        endBeats=eb,
                        color=sec_colors[s_idx % len(sec_colors)],
                    )
                )

        for t in updated.takes:
            if t.get("id") == take_id:
                t["status"] = "applied" if mode != "alternative_take" else "kept"
                t["appliedAt"] = utc_now_iso()
                take = t
                break

        # Record accepted take in Project Music Memory
        mem = dict(updated.musicMemory or {})
        liked = list(mem.get("likedTakes") or [])
        liked.append({"takeId": take_id, "title": take.get("title"), "applyMode": mode, "at": utc_now_iso()})
        mem["likedTakes"] = liked[-20:]
        mem["lastAppliedTakeId"] = take_id
        updated.musicMemory = mem

        saved = store.save_project(updated, clear_autosave=False, expected_revision=proj.revision)
    except Exception:
        # Clean up any orphaned newly imported asset files on failure
        for fpath in newly_created_files:
            if fpath.is_file():
                fpath.unlink(missing_ok=True)
        raise

    event_bus.publish(
        "project.updated",
        {
            "projectId": project_id,
            "revision": saved.revision,
            "reason": f"Take 적용됨 ({mode}): {take.get('title', take_id)}",
            "project": saved.model_dump(),
        },
    )
    event_bus.publish("take.applied", {"projectId": project_id, "take": take})
    return {
        "applied": True,
        "applyMode": mode,
        "concurrentMergeApplied": concurrent_merge,
        "preservedConcurrentTracks": preserved_concurrent_tracks,
        "createdTrackIds": created_track_ids,
        "createdClipIds": created_clip_ids,
        "createdLaneIds": created_lane_ids,
        "take": take,
        "project": saved.model_dump(),
        "revision": saved.revision,
    }
