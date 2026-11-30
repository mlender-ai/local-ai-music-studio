"""Phase 05.7 regressions: one project, pinned jobs and intact source samples."""

import hashlib

import numpy as np
import pytest
import soundfile as sf

from engine.composition.schemas import CompositionPlan
from engine.continuity import load_continuity_state, splice_continuation_preserving_original
from engine.daw_workspace import commands, mcp_tools, store
from engine.generation import daw_jobs
from engine.session_lab.context import set_layer_state, snapshot_protected_layers
from test_phase054_music_continuity import _seed_radiohead_project, isolated_daw_storage


@pytest.mark.parametrize("fault", ["missing", "malformed", "wrong_model", "stale", "choice", "changed_wav", "time_range"])
def test_blocked_continuation_never_calls_model(isolated_daw_storage, monkeypatch, fault):
    pid, wav = _seed_radiohead_project(isolated_daw_storage)
    project = store.load_project(pid)
    state = load_continuity_state(project)
    token = state.tokenAssets[0]
    token_file = store.project_dir(pid) / token.relativePath
    if fault == "missing":
        token_file.unlink()
    elif fault == "malformed":
        token_file.write_text(",".join(["65536"] + ["100"] * 99))
        token.sha256 = hashlib.sha256(token_file.read_bytes()).hexdigest()
    elif fault == "wrong_model":
        token.modelVersion = "YuE2-7B-Q8_0"
    elif fault == "changed_wav":
        wav.write_bytes(wav.read_bytes() + b"changed")
    project.musicContinuity = state.model_dump()
    project = store.save_project(project, expected_revision=project.revision)
    revision = project.revision
    meta = {
        "editMethod": "native_continuation", "intent": "EXTEND_MUSIC",
        "inheritedFromMusicDna": True, "parentVersionId": "V1",
        "parentTokenAssetId": token.id, "updatedDna": state.musicDna.model_dump(),
        "promptVersion": state.promptHistory[0].model_dump(),
        "requiresUserChoice": fault == "choice",
        "sourceRange": {"startSec": 1.0, "endSec": 3.0 if fault == "time_range" else 4.0},
        "productionScope": {"projectId": pid, "baseVersionId": "V1", "executionMethod": "native_continuation",
                            "baseRevision": revision - int(fault == "stale")},
    }
    model = "YuE2-3B-Q8_0 + YuE2-Vae-F32"
    monkeypatch.setattr(daw_jobs, "probe_yue2", lambda: {"available": True, "modelVersion": model})
    monkeypatch.setattr(daw_jobs, "run_yue2_generation", lambda *a, **kw: pytest.fail("Model was called"))
    plan = CompositionPlan(projectId=pid, instruction="Extend by 4 bars",
                           generationStrategy={"continuity": meta})
    result = daw_jobs.generation_jobs.start_composition_job(pid, plan, sync=True)
    assert result["blocked"] and result["status"] == "BLOCKED_UNSUPPORTED"
    assert store.load_project(pid).revision == revision


def test_loud_pcm32_parent_and_nonzero_source_start(tmp_path):
    sr = 8000
    original, generated, combined = [tmp_path / f"{name}.wav" for name in ("original", "raw", "combined")]
    samples = np.arange(3 * sr, dtype=np.int32) + 2120000001
    sf.write(original, samples, sr, subtype="PCM_32")
    raw = np.full(3 * sr, .99)
    sf.write(generated, raw, sr, subtype="FLOAT")
    digest = hashlib.sha256(original.read_bytes()).hexdigest()
    report = splice_continuation_preserving_original(
        original, generated, combined, join_sec=3, source_start_sec=1,
        expected_original_sha256=digest, level_match_tail_to_original=False,
    )
    output, _ = sf.read(combined, dtype="int32")
    assert report["generatedJoinSec"] == 2 and report["newSectionDurationSec"] == 1
    assert report["protectedPcmExact"]
    assert not report["seamClickDetected"]
    assert sf.info(combined).subtype == "PCM_32"
    assert np.array_equal(output[:report["protectedPrefixFrames"]], samples[:report["protectedPrefixFrames"]])
    assert hashlib.sha256(original.read_bytes()).hexdigest() == digest
    with pytest.raises(FileExistsError):
        splice_continuation_preserving_original(original, generated, combined, join_sec=3, source_start_sec=1)


def test_missing_tokens_blocked_on_revision_mcp(isolated_daw_storage, monkeypatch):
    pid, _ = _seed_radiohead_project(isolated_daw_storage)
    state = load_continuity_state(store.load_project(pid))
    (store.project_dir(pid) / state.tokenAssets[0].relativePath).unlink()
    monkeypatch.setattr(daw_jobs, "run_yue2_generation", lambda *a, **kw: pytest.fail("Model was called"))
    result = mcp_tools.generate_music_revision_tool(
        "이어서 짧은 브릿지를 추가해줘.", parent_version_id="V1", project_id=pid, sync=True)
    assert not result.get("take")
    assert result.get("blocked") or result.get("requiresUserChoice")


def test_locked_track_scope_survives_save_reload_and_rejects_unrelated_edits(isolated_daw_storage):
    pid, _ = _seed_radiohead_project(isolated_daw_storage)
    project = store.load_project(pid)
    protected_id = project.tracks[0].id
    set_layer_state(pid, protected_id, "Locked")
    project = store.load_project(pid)
    initial = snapshot_protected_layers(project)
    with pytest.raises(ValueError, match="Locked track"):
        edit = commands.apply_command(project, "track.setPan", {"trackId": protected_id, "pan": .3})
        store.save_project(edit, expected_revision=project.revision)
    new_track = commands.apply_command(project, "track.add", {"name": "Separate take lane target", "type": "audio"})
    saved = store.save_project(new_track, expected_revision=project.revision)
    assert snapshot_protected_layers(store.load_project(pid)) == initial
    assert len(saved.tracks) == 2
    assert load_continuity_state(saved).versionTree.lastApprovedVersionId == "V1"
    with pytest.raises(store.RevisionConflictError):
        store.save_project(project, expected_revision=project.revision)
    with pytest.raises(store.RevisionConflictError):
        store.create_project("Duplicate ID", project_id=pid)


def test_scoped_audio_arrangement_preserves_locked_source_and_outside_region(isolated_daw_storage):
    from engine.arrangement.midi_variation import execute_arrangement_edit_plan
    from engine.arrangement.scope import ArrangementEditPlan, EditScope

    pid, source = _seed_radiohead_project(isolated_daw_storage)
    project = store.load_project(pid)
    protected = project.tracks[0]
    project = commands.apply_command(project, "track.add", {"name": "Editable audio", "type": "audio"})
    editable = project.tracks[-1]
    project = commands.apply_command(project, "project.setLength", {"lengthBeats": 32})
    project = commands.apply_command(project, "clip.add", {"trackId": editable.id, "clip": {
        "name": "Editable phrase", "type": "audio", "assetId": project.assets[0].id,
        "timelineStartBeats": 0, "durationBeats": 32,
    }})
    project = store.save_project(project, expected_revision=project.revision)
    set_layer_state(pid, protected.id, "Locked")
    project = store.load_project(pid)
    before_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    plan = ArrangementEditPlan(instruction="Keep approved track in bars 3–6", operation="strip_to_tracks",
        keepTrackIds=[protected.id], scope=EditScope(
            projectId=pid, baseRevision=project.revision, baseVersionId="V1",
            targetTrackIds=[editable.id], preservedTrackIds=[protected.id],
            startBeats=8, endBeats=24, startBar=3, endBarInclusive=6,
        ))
    assert execute_arrangement_edit_plan(pid, plan)["applied"]
    reopened = store.load_project(pid)
    assert reopened.tracks[0] == protected
    assert [(c.timelineStartBeats, c.durationBeats) for c in reopened.tracks[1].clips] == [(0, 8), (24, 8)]
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before_hash
    with pytest.raises(store.RevisionConflictError):
        execute_arrangement_edit_plan(pid, plan)


def test_timeline_undo_retains_later_production_decisions(isolated_daw_storage):
    from engine.continuity import record_musical_feedback
    from engine.daw_workspace import proposals

    pid, _ = _seed_radiohead_project(isolated_daw_storage)
    original = store.load_project(pid)
    proposals.record_undo_snapshot(original)
    renamed = commands.apply_command(original, "project.rename", {"name": "Working arrangement"})
    store.save_project(renamed, expected_revision=original.revision)
    record_musical_feedback(pid, note="Keep the original", version_id="V1")
    reverted = proposals.undo_project(pid)
    assert reverted.name == original.name
    state = load_continuity_state(reverted)
    assert state.versionTree.lastApprovedVersionId == "V1"
    assert state.projectMemory.acceptedDirections[-1]["note"] == "Keep the original"
