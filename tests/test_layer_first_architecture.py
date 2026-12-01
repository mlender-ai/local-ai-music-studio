"""Regression Suite for AI-Native DAW Layer-First Architecture (Phases 02–11 · Gates 01–10)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.daw_server import app
from engine import layer_first as lf
from engine.daw_workspace import store
from engine.fx.chain import default_fx_slot
from engine.layer_first.schema import ContextFact, SharedMusicalContextV2


@pytest.fixture
def temp_lf_project():
    info = lf.init_layer_first_project("Pytest Layer-First Unit", bpm=128.0, key="E minor", bars=8)
    pid = info["projectId"]
    yield pid
    try:
        store.delete_project(pid)
    except Exception:
        pass


def test_01_capability_registry_honest_limits():
    reg = lf.get_layer_first_capability_registry()
    engines = {e["engineId"]: e for e in reg["engines"]}
    assert engines["real_sampled_session"]["overallStatus"] == "VERIFIED"
    assert engines["yue2_native_isolated"]["overallStatus"] == "UNSUPPORTED"
    assert engines["acestep_v15_turbo"]["isolatedAudioGeneration"] == "UNSUPPORTED"
    assert engines["splice_sample_api"]["overallStatus"] == "UNAVAILABLE"
    # Honest guitar articulation: pinch_harmonics MUST be UNSUPPORTED (never faked via pitch shift!)
    assert reg["guitarArticulations"]["pinch_harmonics"] == "UNSUPPORTED"
    assert reg["guitarArticulations"]["palm_muting"] == "VERIFIED"
    assert reg["guitarArticulations"]["string_bending"] == "VERIFIED"


def test_02_gates_01_to_10_end_to_end_protection_and_rollback(temp_lf_project: str, tmp_path: Path):
    pid = temp_lf_project

    # GATE 01: Independent Drums + Lock enforcement + Honest Vocal Block
    d1 = lf.create_independent_session(pid, "drums", style="driving_alt_rock", preview_dir=tmp_path / "g1")
    assert d1["session"]["qualityGate"]["audioIntegrityStatus"] == "AUDIO_INTEGRITY_PASS"
    assert d1["session"]["qualityGate"]["musicalQualityStatus"] == "MUSICAL_QUALITY_UNVERIFIED"
    lf.set_session_approval_and_lock(pid, d1["sessionId"], approval_state="Locked", lock_state="track_locked")

    with pytest.raises(lf.SessionProtectionViolationError):
        lf.create_independent_session(pid, "drums", track_id=d1["trackId"], apply_to_timeline=True)

    with pytest.raises(lf.UnsupportedCapabilityError):
        lf.create_independent_session(pid, "vocal")

    # GATE 02: Kick-Locked Bass (Drums 9-axis intact!)
    b1 = lf.create_independent_session(pid, "bass", style="picked_rock", preview_dir=tmp_path / "g2")
    assert b1["protectionAudit"]["allProtectedIntact"] is True
    assert b1["session"]["qualityGate"]["harmonicConflict"]["rhythmLockScore"] >= 0.5
    lf.set_session_approval_and_lock(pid, b1["sessionId"], approval_state="Locked", lock_state="track_locked")

    # GATE 03 & 04: Guitar + Alternative Takes + Strict Pinch Harmonic Block
    g_b = lf.create_independent_session(pid, "rhythm_guitar", style="aggressive_riff", preview_dir=tmp_path / "g3")
    assert g_b["protectionAudit"]["allProtectedIntact"] is True
    g_a = lf.create_independent_session(
        pid, "rhythm_guitar", style="rhythmic_palm_mute", track_id=g_b["trackId"],
        take_label="Take A", apply_to_timeline=False, preview_dir=tmp_path / "g4",
    )
    g_c = lf.create_independent_session(
        pid, "rhythm_guitar", style="expressive_space_lead", track_id=g_b["trackId"],
        take_label="Take C", requested_articulations=["string_bending", "pinch_harmonics"],
        apply_to_timeline=False, preview_dir=tmp_path / "g4",
    )
    assert any(u["articulation"] == "pinch_harmonics" for u in g_c["articulationAudit"]["unsupported"])
    with pytest.raises(lf.UnsupportedCapabilityError):
        lf.create_independent_session(
            pid, "rhythm_guitar", track_id=g_b["trackId"],
            requested_articulations=["pinch_harmonics"], strict_articulations=True, apply_to_timeline=False,
        )

    # GATE 05: Additional Space-Aware Keys + Saturated Restraint Check
    k1 = lf.create_independent_session(pid, "keys", style="space_comping_wurlitzer", preview_dir=tmp_path / "g5")
    assert k1["applied"] is True
    assert k1["protectionAudit"]["allProtectedIntact"] is True

    sat_ctx = SharedMusicalContextV2(
        projectId=pid, baseRevision=1, bpm=ContextFact(value=128.0), timeSignature=ContextFact(value="4/4"),
        key=ContextFact(value="E minor"), scale=ContextFact(value="natural_minor"),
        chordTimeline=lf.DEFAULT_ALT_ROCK_CHORDS_8BAR, densityByBar=[5.0] * 8, availableSpaceWindows=[],
    )
    _, restraint = lf.plan_harmonic_layer_performance(sat_ctx, role="synth", respect_restraint=True)
    assert restraint["shouldAddLayer"] is False

    # Snapshot before Selective Regen & Extension (for GATE 10)
    proj = store.load_project(pid)
    st = lf.load_layer_first_state(proj)
    snap = lf.create_project_snapshot(proj, st, label="Core 8-Bar")
    proj = lf.session_store.attach_layer_first_state(proj, st)
    store.save_project(proj, clear_autosave=False, expected_revision=proj.revision)

    # GATE 06: Selective Bar Regeneration (Guitar Bars 5-6 ONLY!)
    reg_res = lf.regenerate_session_bars(pid, g_b["trackId"], regen_start_bar=5, regen_end_bar=6, preview_dir=tmp_path / "g6")
    assert reg_res["untouchedRegionAudit"]["untouchedRegionsBitExact"] is True
    assert reg_res["untouchedRegionAudit"]["targetBarsActuallyModified"] is True
    assert reg_res["protectionAudit"]["allProtectedIntact"] is True

    # GATE 07: Arrangement Variations (0 Full-Song Regen)
    arr_res = lf.build_arrangement_variations(pid, export_dir=tmp_path / "g7")
    assert len(arr_res["variations"]) == 4
    assert arr_res["fullSongRegenerated"] is False
    assert arr_res["protectionAudit"]["allProtectedIntact"] is True

    # GATE 08: Section Extension 8 -> 16 Bars (Bars 1-8 Bit-Exact Protected)
    ext_res = lf.extend_session_section(pid, from_end_bar=8, to_end_bar=16, export_dir=tmp_path / "g8")
    assert ext_res["bars1to8BitExactProtected"] is True
    assert ext_res["barsAfter"] == 16

    # GATE 09: Cross-Agent Handoff & FX-Only Update (0 Performance Regen)
    rec = lf.recover_cross_agent_project(pid)
    assert rec["crossAgentReady"] is True
    assert len(rec["lockedSessions"]) >= 2
    fx_res = lf.update_session_fx_only(
        pid, reg_res["sessionId"],
        [default_fx_slot("guitar_amp", "fx_t", params_override={"ampModel": "overdrive", "drive": 0.8})],
    )
    assert fx_res["performanceRegenerated"] is False
    assert fx_res["protectionAudit"]["allProtectedIntact"] is True

    # GATE 10: Track Take Restore + Full Project Snapshot Rollback
    sw = lf.switch_or_restore_session_take(pid, g_a["sessionId"])
    assert sw["activeSessionId"] == g_a["sessionId"]
    rb = lf.rollback_project_to_snapshot(pid, snap.snapshotId)
    assert rb["restoredSnapshotId"] == snap.snapshotId


def test_03_layer_first_rest_api_endpoints(temp_lf_project: str):
    client = TestClient(app)
    r_cap = client.get("/api/layer-first/capabilities")
    assert r_cap.status_code == 200
    assert r_cap.json()["localRealSampleBankReady"] is True

    r_drm = client.post(f"/api/projects/{temp_lf_project}/layer-first/sessions", json={"role": "drums", "style": "driving_alt_rock"})
    assert r_drm.status_code == 200
    sid = r_drm.json()["sessionId"]

    r_lock = client.post(
        f"/api/projects/{temp_lf_project}/layer-first/sessions/{sid}/approval",
        json={"approvalState": "Locked", "lockState": "track_locked"},
    )
    assert r_lock.status_code == 200

    # Locked overwrite returns HTTP 409 Conflict!
    r_conflict = client.post(
        f"/api/projects/{temp_lf_project}/layer-first/sessions",
        json={"role": "drums", "trackId": r_drm.json()["trackId"], "applyToTimeline": True},
    )
    assert r_conflict.status_code == 409

    # Unsupported vocal returns HTTP 422 Unprocessable Entity!
    r_voc = client.post(f"/api/projects/{temp_lf_project}/layer-first/sessions", json={"role": "vocal"})
    assert r_voc.status_code == 422

    r_state = client.get(f"/api/projects/{temp_lf_project}/layer-first/state")
    assert r_state.status_code == 200
    assert r_state.json()["crossAgentReady"] is True
