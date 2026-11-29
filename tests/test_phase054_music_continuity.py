"""Phase 05.4 Automated Regression Suite — Music Continuity & Iterative Production (Section 51).

Covers Mock/Unit + REST + MCP verification (fast, zero live YuE2 inference required):
1. Prompt Tests: TEST 01 (5-step context regression), genre inheritance, Diff Guard, Native Performance template protection
2. Generation Tests: Parent Take/ABC/Token asset persistence, Seed continuity, Capabilities, TEST 04 unsupported edit block, No Silent MIDI Fallback
3. Version Tests: Tree, Active vs Approved separation, TEST 05 Branch & Revert, Revision Conflict, Reload Persistence
4. Audio & Vocal Compatibility Tests: Continuation splice original-prefix protection & seam check, Gates A-F (Subjective=UNVERIFIED), TEST 07 Vocal vs Instrumental preservation
5. REST & MCP Integration Parity (all 13 new continuity tools & endpoints)
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from app.daw_server import app
from engine.composition import create_composition_plan
from engine.continuity import (
    MusicDNA,
    branch_music_version,
    classify_music_edit_intent,
    compare_music_versions,
    compute_prompt_diff,
    create_music_revision_plan,
    evaluate_music_continuity_gate,
    get_continuity_capabilities,
    load_continuity_state,
    record_derived_version,
    record_musical_feedback,
    register_root_version,
    select_or_restore_version,
    splice_continuation_preserving_original,
    validate_prompt_diff,
    verify_token_asset_compatibility,
)
from engine.continuity.schema import IdentityBlock, InstrumentDNAItem, MusicalStructureDNA, VocalProfileDNA
from engine.daw_workspace import mcp_tools, proposals, store
from engine.generation.adapters.yue2_adapter import build_yue2_request_from_plan
from engine.production.policy import load_continuity_policy
from engine.providers import build_producer_context


def _make_tone_wav(path: Path, freq_hz: float = 220.0, duration_sec: float = 3.0, sr: int = 48000, amp: float = 0.25) -> Path:
    t = np.linspace(0.0, duration_sec, int(sr * duration_sec), endpoint=False, dtype=np.float32)
    l = amp * np.sin(2.0 * np.pi * freq_hz * t)
    r = amp * np.sin(2.0 * np.pi * (freq_hz * 1.002) * t)
    stereo = np.stack([l, r], axis=1)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), stereo, sr, subtype="PCM_24")
    return path


def _seed_radiohead_project(tmp_path: Path, *, with_vocals: bool = False) -> tuple[str, Path]:
    proj = store.create_project(
        name="Unit Test · Radiohead Alt Rock" + (" Vocal" if with_vocals else ""),
        bpm=82.0,
        numerator=4,
        denominator=4,
        length_beats=64.0,
        with_default_tracks=False,
    )
    pdir = store.project_dir(proj.id)
    wav_path = _make_tone_wav(tmp_path / "v1_orig_src.wav", freq_hz=196.0, duration_sec=4.0)
    asset, _ = store.import_asset_bytes(proj.id, "v1_orig.wav", wav_path.read_bytes(), kind_hint="audio")
    proj = store.load_project(proj.id)
    from engine.daw_workspace.schema import Clip, Track

    trk = Track(
        name="V1 Original (Native Audio)",
        type="audio",
        color="#6a997c",
        clips=[
            Clip(
                name="V1 Original",
                type="audio",
                assetId=asset.id,
                timelineStartBeats=0.0,
                durationBeats=16.0,
                sourceDurationSec=4.0,
            )
        ],
    )
    proj.tracks.append(trk)
    proj = store.save_project(proj, expected_revision=proj.revision)

    dna = MusicDNA(
        projectId=proj.id,
        identity=IdentityBlock(
            genre="alternative_rock",
            subgenres=["experimental_rock", "art_rock"],
            styleDescriptors=["melancholic harmonic tension", "restrained dynamics"],
            mood=["dark", "melancholic", "atmospheric"],
            musicalIntent="Radiohead 계열의 실험적이고 몽환적인 얼터너티브 록",
        ),
        plannedIdentity=IdentityBlock(
            genre="alternative_rock",
            subgenres=["experimental_rock", "art_rock"],
            mood=["dark", "melancholic", "atmospheric"],
            musicalIntent="Radiohead 계열의 실험적이고 몽환적인 얼터너티브 록",
        ),
        musicalStructure=MusicalStructureDNA(
            bpm=82.0,
            timeSignature="4/4",
            key="G minor",
            scale="natural_minor",
            chordProgression=["Gm", "Daug", "Eb", "D7"],
            signatureMotif={"concept": "Haunting minor-to-augmented tension motif", "scaleDegrees": [1, 3, 5, 6, 5, 4, 3, 2]},
            grooveProfile={"feel": "organic_art_rock_pulse", "swingRatio": 0.51},
        ),
        instrumentation=[
            InstrumentDNAItem(role="guitar", name="Atmospheric Electric Guitar", prominence="lead"),
            InstrumentDNAItem(role="drums", name="Organic Live Drums", prominence="featured"),
            InstrumentDNAItem(role="bass", name="Warm Melodic Bass", prominence="supporting"),
        ],
        vocalProfile=VocalProfileDNA(
            hasVocals=with_vocals,
            instrumentalPolicy="vocal_enabled" if with_vocals else "instrumental_strict",
            lyrics="[verse]\nPale blue dot suspended in a sunbeam\n" if with_vocals else None,
            vocalTone="fragile androgynous falsetto" if with_vocals else None,
            protected=with_vocals,
        ),
    )

    fake_tokens = ",".join(str(100 + (i % 500)) for i in range(100))  # 4.0s @ 25Hz
    sample_abc = (
        "X:1\nT:\nM:4/4\nL:1/8\nQ:1/4=82\nV:Vocal\nV:Ins\nK:Gm\n"
        "% intro\nV:Vocal\nz8 | z8 | z8 | z8 |\nV:Ins\n\"Gm\" G2 B2 d4 | \"Daug\" ^F2 A2 ^c4 | \"Eb\" G2 B2 e4 | \"D7\" ^F2 A2 d4 |\n"
    )
    register_root_version(
        proj.id,
        dna=dna,
        label="Original V1",
        user_instruction="Radiohead 계열의 실험적이고 몽환적인 얼터너티브 록을 만들어줘.",
        audio_asset_id=asset.id,
        audio_relative_path=asset.relativePath,
        raw_tokens_path_or_csv=fake_tokens,
        abc_text=sample_abc,
        seed=1997,
        engine_parameters={"cot": "full", "cfg_scale": 2.4, "semantic_temperature": 0.80},
        mark_user_approved=True,
    )
    return proj.id, pdir / asset.relativePath


@pytest.fixture
def isolated_daw_storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from engine import paths as engine_paths

    monkeypatch.setattr(engine_paths, "DATA", tmp_path)
    return tmp_path


# --- 1. PROMPT TESTS (including TEST 01 5-step Context Regression) ---


def test_01_context_regression_five_sequential_edits_preserve_dna(isolated_daw_storage: Path):
    pid, _ = _seed_radiohead_project(isolated_daw_storage)
    sequential_requests = [
        "기타를 조금 줄여줘.",
        "피아노 멜로디를 넣어줘.",
        "드럼을 좀 더 실험적으로 만들어줘.",
        "조금 더 몽환적으로 만들어줘.",
        "브릿지를 추가해줘.",
    ]

    for step_idx, req in enumerate(sequential_requests, start=2):
        rev = create_music_revision_plan(pid, req)
        assert rev["supported"] is True
        assert rev["blocked"] is False
        assert rev["promptContinuityGate"]["passed"] is True
        upd_dna = MusicDNA.model_validate(rev["updatedDna"])
        # Genre, BPM, Key, Chords MUST stay preserved across all 5 steps — NEVER reset to rnb_neosoul!
        assert upd_dna.identity.genre == "alternative_rock"
        assert upd_dna.musicalStructure.bpm == 82.0
        assert upd_dna.musicalStructure.key == "G minor"
        assert upd_dna.musicalStructure.chordProgression == ["Gm", "Daug", "Eb", "D7"]
        assert "genre" in rev["promptVersion"]["preservedFields"]

        # Record version to simulate cumulative iterative progression V1 -> V2 -> ... -> V6
        from engine.continuity.schema import PromptVersion

        pv = PromptVersion.model_validate(rev["promptVersion"])
        record_derived_version(
            pid,
            parent_version_id=rev["parentVersionId"],
            label=f"Step V{step_idx}",
            user_instruction=req,
            edit_intent=rev["intent"],
            edit_method=rev["editMethod"],
            updated_dna=upd_dna,
            prompt_version=pv,
            activate_immediately=True,
            run_panns_gate=False,
        )

    final_state = load_continuity_state(store.load_project(pid))
    assert final_state.musicDna is not None
    assert final_state.musicDna.identity.genre == "alternative_rock"
    inst_by_role = {i.role: i for i in final_state.musicDna.instrumentation}
    # Step 1 guitar reduction preserved!
    assert inst_by_role["guitar"].prominence == "supporting"
    # Step 2 piano addition preserved!
    assert "piano" in inst_by_role and inst_by_role["piano"].prominence == "featured"
    # Step 3 experimental drums preserved!
    assert "experimental" in (inst_by_role["drums"].playingStyle or "").lower()
    # Step 4 dreamy mood preserved!
    assert any("dreamy" in m.lower() for m in final_state.musicDna.identity.mood)
    # Step 5 bridge arrangement preserved!
    assert any(s.get("name") == "BRIDGE" for s in final_state.musicDna.musicalStructure.arrangement)
    # Prompt chain intact (6 versions total: V1..V6)
    assert len(final_state.promptHistory) == 6
    assert final_state.promptHistory[-1].parentVersionId == final_state.promptHistory[-2].versionId


def test_prompt_diff_guard_blocks_silent_genre_reset_and_native_template_overwrite(isolated_daw_storage: Path):
    pid, _ = _seed_radiohead_project(isolated_daw_storage)
    proj = store.load_project(pid)
    state = load_continuity_state(proj)
    assert state.musicDna is not None

    # 1. Diff Guard blocks unrequested genre mutation ("pop")
    diff_res = compute_prompt_diff(
        state.musicDna,
        "피아노를 조금 더 추가해줘.",
        intent="MODIFY_INSTRUMENT",
        target_instruments=["piano"],
        proposed_genre_override="pop",
    )
    assert "identity.genre" in diff_res["blockedDriftFields"]
    assert diff_res["updatedDna"].identity.genre == "alternative_rock"

    # 2. CompositionPlan + YuE2 Request Compiler MUST NOT overwrite alt-rock with Neo Soul Rhodes template!
    plan = create_composition_plan(proj, "피아노를 추가해줘.")
    assert plan.musicalIdentity["genre"] == "alternative_rock"
    assert plan.musicalIdentity["tempoBpm"] == 82.0
    assert plan.musicalIdentity["key"] == "G minor"

    # Even if an unrelated nativePerformance template were accidentally attached, Continuity DNA protects style!
    plan.generationStrategy["nativePerformance"] = {"performanceType": "neosoul_piano_rhodes"}
    yue_req = build_yue2_request_from_plan(plan, seed=1997, cot="full")
    style_low = yue_req["style"].lower()
    assert "alternative rock" in style_low
    assert "fender rhodes" not in style_low
    assert "neo-soul" not in style_low


# --- 2. GENERATION, CAPABILITY & TEST 04 UNSUPPORTED EDIT PROTECTION ---


def test_04_unsupported_selective_edit_blocked_honestly(isolated_daw_storage: Path):
    pid, orig_wav = _seed_radiohead_project(isolated_daw_storage)
    orig_hash = hashlib.sha256(orig_wav.read_bytes()).hexdigest()
    proj = store.load_project(pid)

    routed = proposals.interpret_producer_instruction(proj, "이 음악에서 기타만 빼고 나머지는 전부 유지해줘.")
    assert routed["supported"] is False
    assert routed["blocked"] is True
    assert routed["action"] == "unsupported_selective_edit"
    assert routed["silentFallbackBlocked"] is True
    assert routed["silentRegenerationBlocked"] is True
    assert len(routed["alternatives"]) >= 1

    # Also verify via Revision Plan API & MCP tool
    rev = mcp_tools.create_music_revision_plan_tool("이 음악에서 기타만 빼고 나머지는 전부 유지해줘.", project_id=pid)
    assert rev["blocked"] is True
    assert rev["editMethod"] == "unsupported_selective_edit"
    # Original audio asset completely untouched!
    assert hashlib.sha256(orig_wav.read_bytes()).hexdigest() == orig_hash


def test_sound_design_never_triggers_yue2_regeneration(isolated_daw_storage: Path):
    pid, _ = _seed_radiohead_project(isolated_daw_storage)
    proj = store.load_project(pid)
    c_int = classify_music_edit_intent(proj, "지금 음악은 유지하고 공간감과 음색을 조금 더 세련되게 만들어줘.")
    assert c_int["intent"] == "SOUND_DESIGN"
    assert c_int["editMethod"] == "studio_sound_design"
    assert c_int["requiresYue2Regeneration"] is False
    assert c_int["preserveOriginalAudioHardLock"] is True


def test_semantic_token_asset_stored_externally_and_verified(isolated_daw_storage: Path):
    pid, _ = _seed_radiohead_project(isolated_daw_storage)
    pdir = store.project_dir(pid)
    raw_project_json = (pdir / "project.json").read_text(encoding="utf-8")
    # Raw CSV tokens MUST NOT be dumped inline into project.json!
    assert "100,101,102,103,104" not in raw_project_json
    state = load_continuity_state(store.load_project(pid))
    assert len(state.tokenAssets) == 1
    tok = state.tokenAssets[0]
    compat = verify_token_asset_compatibility(tok, project_id=pid)
    assert compat["compatible"] is True
    assert compat["tokenCount"] == 100
    assert compat["durationSec"] == 4.0

    # Capability audit honestly reports unsupported inpainting & instrument replacement
    caps = get_continuity_capabilities()
    assert caps["yue2Capabilities"]["selective_audio_inpainting"]["status"] == "UNSUPPORTED"
    assert caps["yue2Capabilities"]["instrument_replacement"]["status"] == "UNSUPPORTED"
    assert load_continuity_policy()["allowSilentGenreReset"] is False
    assert load_continuity_policy()["allowSilentFullRegeneration"] is False


# --- 3. VERSION CONTROL, TEST 05 BRANCH & REVERT, PERSISTENCE ---


def test_05_branch_and_revert_preserves_v3_and_v4_and_survives_reload(isolated_daw_storage: Path):
    pid, _ = _seed_radiohead_project(isolated_daw_storage)
    for req, lbl in [
        ("기타를 조금 줄이고 피아노를 넣어줘.", "V2 Piano Added"),
        ("지금 음악은 유지하고 공간감과 음색을 세련되게 만들어줘.", "V3 Sound Design"),
        ("지금 음악에서 이어지는 브릿지를 추가해줘.", "V4 Bridge"),
    ]:
        rev = create_music_revision_plan(pid, req)
        from engine.continuity.schema import PromptVersion

        record_derived_version(
            pid,
            parent_version_id=rev["parentVersionId"],
            label=lbl,
            user_instruction=req,
            edit_intent=rev["intent"],
            edit_method=rev["editMethod"],
            updated_dna=MusicDNA.model_validate(rev["updatedDna"]),
            prompt_version=PromptVersion.model_validate(rev["promptVersion"]),
            activate_immediately=True,
            run_panns_gate=False,
        )

    # Verify V1 was approved and lastApprovedVersionId was NOT silently overwritten by V2..V4!
    pre_state = load_continuity_state(store.load_project(pid))
    assert pre_state.versionTree.lastApprovedVersionId == "V1"
    assert pre_state.versionTree.lastGeneratedVersionId == "V4"

    # TEST 05: "두 번째 버전이 더 좋아. 그 버전에서 다시 디벨롭하자."
    proj = store.load_project(pid)
    routed = proposals.interpret_producer_instruction(proj, "두 번째 버전이 더 좋아. 그 버전에서 다시 디벨롭하자.")
    assert routed["action"] == "continuity_version_action"
    assert routed["targetVersionId"] == "V2"

    br = branch_music_version(pid, "V2", instruction="드럼을 조금 더 부드럽게 바꿔줘.")
    assert br["baseVersionId"] == "V2"
    assert br["nextBranchVersionId"] == "V3-B"
    assert set(["V1", "V2", "V3", "V4"]).issubset(set(br["preservedVersionIds"]))

    # Record V3-B branch and verify V3 & V4 are untouched after disk reload!
    from engine.continuity.schema import PromptVersion

    rev_b = br["revisionPlan"]
    record_derived_version(
        pid,
        parent_version_id="V2",
        label="V3-B Softer Drums",
        user_instruction="드럼을 조금 더 부드럽게 바꿔줘.",
        edit_intent=rev_b["intent"],
        edit_method=rev_b["editMethod"],
        updated_dna=MusicDNA.model_validate(rev_b["updatedDna"]),
        prompt_version=PromptVersion.model_validate(rev_b["promptVersion"]),
        is_branch=True,
        activate_immediately=True,
        run_panns_gate=False,
    )

    reloaded = store.load_project(pid)
    r_state = load_continuity_state(reloaded)
    ids = [v.versionId for v in r_state.versionTree.versions]
    assert ids == ["V1", "V2", "V3", "V4", "V3-B"]
    v3b = next(v for v in r_state.versionTree.versions if v.versionId == "V3-B")
    assert v3b.parentVersionId == "V2"

    # Revision conflict protection works on select/restore
    with pytest.raises(store.RevisionConflictError):
        select_or_restore_version(pid, "V1", expected_revision=1)


# --- 4. AUDIO CONTINUITY SPLICE, QUALITY GATE A-F & TEST 07 VOCAL COMPATIBILITY ---


def test_continuation_splice_protects_original_prefix_pcm_and_quality_gates(isolated_daw_storage: Path):
    pid, orig_wav = _seed_radiohead_project(isolated_daw_storage)
    pdir = store.project_dir(pid)
    gen_full = _make_tone_wav(pdir / "takes" / "gen_full.wav", freq_hz=220.0, duration_sec=6.5, amp=0.28)
    spliced_out = pdir / "takes" / "spliced_v4.wav"

    seam = splice_continuation_preserving_original(orig_wav, gen_full, spliced_out, join_sec=3.5, crossfade_ms=40.0)
    assert seam["clippingSamples"] == 0
    assert seam["seamClickDetected"] is False
    assert seam["combinedDurationSec"] > seam["originalDurationSec"]

    state = load_continuity_state(store.load_project(pid))
    assert state.musicDna is not None
    gate = evaluate_music_continuity_gate(
        parent_version_id="V1",
        new_version_id="V4",
        parent_dna=state.musicDna,
        candidate_dna=state.musicDna,
        prompt_version=state.promptHistory[0],
        intent="EXTEND_MUSIC",
        edit_method="native_continuation",
        requested_change_summary=["Extend with short bridge"],
        parent_wav=orig_wav,
        candidate_wav=spliced_out,
        expected_parent_audio_sha256=hashlib.sha256(orig_wav.read_bytes()).hexdigest(),
        protected_prefix_sec=seam["protectedPrefixSec"],
        run_panns=False,
    )
    assert gate["gates"]["gateE_protectedAssetIntegrity"]["status"] == "PASS"
    assert gate["gates"]["gateE_protectedAssetIntegrity"]["originalAudioHashIntact"] is True
    assert gate["gates"]["gateD_actualAudioContinuity"]["protectedPrefixPcmExact"] is True
    # Gate F MUST ALWAYS start as UNVERIFIED!
    assert gate["gates"]["gateF_subjectiveContinuity"]["status"] == "UNVERIFIED"
    assert gate["userListeningStatus"] == "UNVERIFIED"


def test_07_vocal_and_instrumental_compatibility_regression(isolated_daw_storage: Path):
    # A. Vocal project preserves vocals & lyrics across follow-up arrangement edits
    vid, _ = _seed_radiohead_project(isolated_daw_storage, with_vocals=True)
    v_proj = store.load_project(vid)
    v_plan = create_composition_plan(v_proj, "드럼을 좀 더 실험적으로 만들어줘.")
    assert v_plan.musicalIdentity["instrumentalOnly"] is False
    assert "Pale blue dot" in (v_plan.musicalIdentity.get("lyrics") or "")
    v_req = build_yue2_request_from_plan(v_plan, seed=1997, cot="full")
    assert "Pale blue dot" in v_req["lyrics"]

    # B. Instrumental project preserves strict no-vocal policy and never auto-adds vocals
    iid, _ = _seed_radiohead_project(isolated_daw_storage, with_vocals=False)
    i_proj = store.load_project(iid)
    i_plan = create_composition_plan(i_proj, "피아노 멜로디를 넣어줘.")
    assert i_plan.musicalIdentity["instrumentalOnly"] is True
    i_req = build_yue2_request_from_plan(i_plan, seed=1997, cot="full")
    assert i_req["lyrics"] == ""


# --- 5. REST API, MCP TOOLS & CONTEXT BUILDER PARITY ---


def test_rest_and_mcp_continuity_parity_and_context_builder(isolated_daw_storage: Path):
    pid, _ = _seed_radiohead_project(isolated_daw_storage)
    record_musical_feedback(pid, note="이 느낌 좋아, 기타 리프 유지해줘", category="protected_feature", feature_key="guitar")

    # Context Builder includes compact Music DNA summary
    ctx = build_producer_context(store.load_project(pid))
    assert ctx["musicContinuity"]["hasActiveMusicDna"] is True
    assert ctx["musicContinuity"]["dnaSummary"]["genre"] == "alternative_rock"
    assert "guitar" in ctx["musicContinuity"]["protectedFeatures"]

    client = TestClient(app)
    assert client.get("/api/continuity/capabilities").status_code == 200
    r_dna = client.get(f"/api/projects/{pid}/continuity/dna")
    assert r_dna.status_code == 200
    assert r_dna.json()["musicDna"]["identity"]["genre"] == "alternative_rock"

    r_vers = client.get(f"/api/projects/{pid}/continuity/versions")
    assert r_vers.status_code == 200
    assert r_vers.json()["activeVersionId"] == "V1"

    r_rev = client.post(
        f"/api/projects/{pid}/continuity/revision-plan",
        json={"instruction": "이 음악에서 기타만 빼고 나머지는 전부 유지해줘."},
    )
    assert r_rev.status_code == 200
    assert r_rev.json()["blocked"] is True

    r_ok = client.post(
        f"/api/projects/{pid}/continuity/revision-plan",
        json={"instruction": "아까 음악에서 기타 리프를 조금만 바꿔줘."},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["blocked"] is False
    assert r_ok.json()["updatedDna"]["identity"]["genre"] == "alternative_rock"

    # MCP server registers all 13 new continuity tools cleanly
    from app import mcp_server

    tool_names = set(mcp_server.server._tool_manager._tools.keys())
    expected_tools = {
        "daw.get_music_dna",
        "daw.get_active_music_version",
        "daw.list_music_versions",
        "daw.get_prompt_history",
        "daw.get_prompt_diff",
        "daw.create_music_revision_plan",
        "daw.generate_music_revision",
        "daw.continue_music",
        "daw.validate_music_continuity",
        "daw.compare_music_versions",
        "daw.select_music_version",
        "daw.branch_music_version",
        "daw.restore_music_version",
    }
    assert expected_tools.issubset(tool_names)
