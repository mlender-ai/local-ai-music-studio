"""Phase 08 Section 08 & 09 — Standalone Agent-Free Music Production CLI & Declarative Job Runner.

Runs identically with ZERO external LLM API calls (no Gemini, OpenAI, or Anthropic SDK/network).
Both Codex, Gemini, shell scripts, and humans execute the exact same program & job specs:
    .venv/bin/python -m engine.music_control <subcommand> [options]
    .venv/bin/python -m engine.music_control run-job <job_spec.json>
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from engine.music_control.evaluation import (
    DEFAULT_RANKER_PATH,
    build_and_train_preference_ranker,
    compare_candidates,
    evaluate_candidate_full,
)
from engine.music_control.failure_diagnosis import ControlledRetrySession, MAX_CANDIDATES_PER_TASK, diagnose_failure
from engine.music_control.operations import (
    continue_naturally,
    edit_phrase_duration,
    edit_section_energy,
    edit_transition_and_fill,
    generate_new_project,
    import_audio_project,
    protect_and_verify,
    rearrange_preserving_melody,
    recompose_region,
    rollback_version,
)
from engine.music_control.project import MusicProject
from engine.music_control.reverse_engineering import export_reverse_engineering_dataset
from engine.music_control.vocal_engine import (
    change_vocal_melody,
    change_vocal_timbre,
    edit_lyric_prosody,
    extract_vocal_score,
    resing_phrase,
    shift_vocal_timing,
)
from engine.music_control.yue2_control_audit import get_yue2_control_capability_report


def execute_job_spec(spec: dict[str, Any], *, base_dir: Path | None = None) -> dict[str, Any]:
    """Execute a declarative multi-step JSON production/edit job with zero LLM calls."""
    t0 = time.perf_counter()
    job_id = str(spec.get("jobId", "job_unnamed"))
    project_dir = Path(spec["projectDir"])
    if not project_dir.is_absolute() and base_dir is not None:
        project_dir = (base_dir / project_dir).resolve()

    steps = list(spec.get("steps") or [])
    if not steps:
        raise ValueError("Job spec must contain a non-empty 'steps' list.")

    retry_session = ControlledRetrySession(job_id, max_candidates=min(MAX_CANDIDATES_PER_TASK, int(spec.get("maxCandidates", MAX_CANDIDATES_PER_TASK))))
    trace: list[dict[str, Any]] = []
    project: MusicProject | None = None
    if (project_dir / "music_project.json").is_file() and steps[0].get("op") not in ("import", "generate"):
        project = MusicProject.load(project_dir)

    for idx, step in enumerate(steps, 1):
        op = str(step["op"])
        params = dict(step.get("params") or {})
        step_t0 = time.perf_counter()
        result: dict[str, Any]

        if op == "import":
            project = import_audio_project(project_dir=project_dir, **params)
            result = {
                "projectId": project.project_id,
                "activeVersionId": project.active_version_id,
                "masterWav": project.source_audio.active_master_path,
                "masterSha256": project.source_audio.active_master_sha256,
                "executionMode": "deterministic_edit",
            }
        elif op == "generate":
            att = retry_session.begin_attempt("yue2_generate", params)
            project = generate_new_project(project_dir=project_dir, **params)
            ev = evaluate_candidate_full(project.source_audio.active_master_path, bpm=project.tempo_map.nominal_bpm)
            retry_session.record_result(att, passed=(ev["technicalQuality"]["verdict"] == "PASS"), evaluation=ev, operation=op)
            result = {
                "projectId": project.project_id,
                "activeVersionId": project.active_version_id,
                "masterWav": project.source_audio.active_master_path,
                "masterSha256": project.source_audio.active_master_sha256,
                "executionMode": "stochastic_generation",
                "evaluation": ev,
            }
        else:
            if project is None:
                project = MusicProject.load(project_dir)
            if op == "recompose_region":
                att = retry_session.begin_attempt(f"yue_edit_{params.get('cfg_mode', 'score_contrastive')}", params)
                result = recompose_region(project, **params)
                ev = evaluate_candidate_full(result["masterWav"], bpm=project.tempo_map.nominal_bpm)
                retry_session.record_result(att, passed=(ev["technicalQuality"]["verdict"] == "PASS"), evaluation=ev, operation=op)
                result["evaluation"] = ev
            elif op == "rearrange_preserving_melody":
                att = retry_session.begin_attempt("rearrange_stem_diff", params)
                result = rearrange_preserving_melody(project, **params)
                ev = evaluate_candidate_full(result["masterWav"], bpm=project.tempo_map.nominal_bpm)
                retry_session.record_result(att, passed=(ev["technicalQuality"]["verdict"] == "PASS"), evaluation=ev, operation=op)
                result["evaluation"] = ev
            elif op == "edit_phrase_duration":
                result = edit_phrase_duration(project, **params)
            elif op == "edit_transition_and_fill":
                result = edit_transition_and_fill(project, **params)
            elif op == "edit_section_energy":
                result = edit_section_energy(project, **params)
            elif op == "continue_naturally":
                att = retry_session.begin_attempt("yue2_continue", params)
                result = continue_naturally(project, **params)
                ev = evaluate_candidate_full(result["masterWav"], bpm=project.tempo_map.nominal_bpm)
                retry_session.record_result(att, passed=(ev["technicalQuality"]["verdict"] == "PASS"), evaluation=ev, operation=op)
                result["evaluation"] = ev
            elif op == "extract_vocal_score":
                sc = extract_vocal_score(project, **params)
                result = {"vocalScore": sc.to_dict(), "executionMode": "deterministic_edit"}
            elif op == "change_vocal_melody":
                if "pitch_keyframes" in params:
                    params["pitch_keyframes"] = [(float(a), float(b)) for a, b in params["pitch_keyframes"]]
                result = change_vocal_melody(project, **params)
            elif op == "edit_lyric_prosody":
                if "time_anchors" in params:
                    params["time_anchors"] = [(float(a), float(b)) for a, b in params["time_anchors"]]
                if "pitch_keyframes" in params and params["pitch_keyframes"] is not None:
                    params["pitch_keyframes"] = [(float(a), float(b)) for a, b in params["pitch_keyframes"]]
                result = edit_lyric_prosody(project, **params)
            elif op == "shift_vocal_timing":
                result = shift_vocal_timing(project, **params)
            elif op == "change_vocal_timbre":
                result = change_vocal_timbre(project, **params)
            elif op == "resing_phrase":
                result = resing_phrase(project, **params)
            elif op == "evaluate":
                wav = params.get("wav_path") or project.source_audio.active_master_path
                result = evaluate_candidate_full(
                    wav,
                    bpm=float(params.get("bpm", project.tempo_map.nominal_bpm)),
                    bar_chords=params.get("bar_chords"),
                    parent_wav=params.get("parent_wav") or project.source_audio.root_master_path,
                )
                result["executionMode"] = "deterministic_edit"
            elif op == "verify":
                result = protect_and_verify(project, version_id=params.get("version_id"))
                result["executionMode"] = "deterministic_edit"
            elif op == "rollback":
                result = rollback_version(project, **params)
            else:
                raise ValueError(f"Unsupported job operation: {op}")

        trace.append(
            {
                "stepIndex": idx,
                "op": op,
                "executionMode": result.get("executionMode", "deterministic_edit"),
                "elapsedSec": round(time.perf_counter() - step_t0, 4),
                "result": result,
            }
        )

    assert project is not None
    report = {
        "schemaVersion": "phase08.job_execution_report.v1",
        "jobId": job_id,
        "externalLlmCalls": 0,
        "projectDir": str(project_dir),
        "projectId": project.project_id,
        "activeVersionId": project.active_version_id,
        "activeMasterWav": project.source_audio.active_master_path,
        "activeMasterSha256": project.source_audio.active_master_sha256,
        "totalElapsedSec": round(time.perf_counter() - t0, 4),
        "retryBudget": retry_session.summary(),
        "steps": trace,
    }
    report_path = project_dir / f"job_report_{job_id}.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report["reportPath"] = str(report_path)
    return report


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m engine.music_control",
        description="Phase 08 Standalone Controllable Music Production Engine CLI (zero external LLM APIs).",
    )
    sub = p.add_subparsers(dest="command", required=True)

    sp_job = sub.add_parser("run-job", help="Run a declarative JSON production/edit job.")
    sp_job.add_argument("job_json", type=Path)

    sp_rev = sub.add_parser("audit-history", help="Export Section 02 historical reverse-engineering dataset.")
    sp_rev.add_argument("--out", type=Path, default=Path("docs/production-tests/phase080_data/historical_production_dataset.json"))

    sp_y2 = sub.add_parser("audit-yue2", help="Print Section 03 YuE2 internal control capability matrix.")
    sp_y2.add_argument("--out", type=Path, default=None)

    sp_tr = sub.add_parser("train-ranker", help="Build UserPreference dataset and train empirical CandidateRanker.")
    sp_tr.add_argument("--dataset-out", type=Path, default=Path("docs/production-tests/phase080_data/user_preference_dataset.json"))
    sp_tr.add_argument("--ranker-out", type=Path, default=DEFAULT_RANKER_PATH)

    sp_ev = sub.add_parser("evaluate", help="Run 3-tier evaluation (Technical / Musical / UserPreference) on a WAV.")
    sp_ev.add_argument("wav", type=Path)
    sp_ev.add_argument("--bpm", type=float, default=100.0)
    sp_ev.add_argument("--parent", type=Path, default=None)

    sp_cmp = sub.add_parser("compare", help="Rank multiple candidate WAVs.")
    sp_cmp.add_argument("wavs", type=Path, nargs="+")
    sp_cmp.add_argument("--bpm", type=float, default=100.0)
    sp_cmp.add_argument("--parent", type=Path, default=None)

    sp_ver = sub.add_parser("verify", help="Verify root SHA-256 and sample-exact protected spans of a MusicProject.")
    sp_ver.add_argument("project_dir", type=Path)
    sp_ver.add_argument("--version-id", type=str, default=None)

    sp_rb = sub.add_parser("rollback", help="Atomically roll back a MusicProject to an approved version.")
    sp_rb.add_argument("project_dir", type=Path)
    sp_rb.add_argument("--target", type=str, default=None)
    sp_rb.add_argument("--reason", type=str, default="")

    sp_diag = sub.add_parser("diagnose", help="Diagnose a failure into Section 07 7-class taxonomy.")
    sp_diag.add_argument("--operation", type=str, default="")
    sp_diag.add_argument("--feedback", type=str, default="")
    sp_diag.add_argument("--eval-json", type=Path, default=None)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "run-job":
        spec = json.loads(args.job_json.read_text(encoding="utf-8"))
        out = execute_job_spec(spec, base_dir=args.job_json.resolve().parent)
    elif args.command == "audit-history":
        out = export_reverse_engineering_dataset(args.out)["priors"]
    elif args.command == "audit-yue2":
        out = get_yue2_control_capability_report()
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    elif args.command == "train-ranker":
        _, ds = build_and_train_preference_ranker(dataset_out_path=args.dataset_out, ranker_out_path=args.ranker_out)
        out = ds["summary"]
    elif args.command == "evaluate":
        out = evaluate_candidate_full(args.wav, bpm=args.bpm, parent_wav=args.parent)
    elif args.command == "compare":
        out = compare_candidates(args.wavs, bpm=args.bpm, parent_wav=args.parent)
    elif args.command == "verify":
        proj = MusicProject.load(args.project_dir)
        out = protect_and_verify(proj, version_id=args.version_id)
    elif args.command == "rollback":
        proj = MusicProject.load(args.project_dir)
        out = rollback_version(proj, target_version_id=args.target, reason=args.reason)
    elif args.command == "diagnose":
        ev = json.loads(args.eval_json.read_text(encoding="utf-8")) if args.eval_json else None
        out = diagnose_failure(evaluation=ev, operation=args.operation, user_feedback=args.feedback).to_dict()
    else:
        parser.error(f"Unknown command: {args.command}")
        return 2

    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
