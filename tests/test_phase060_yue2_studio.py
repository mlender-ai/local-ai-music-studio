"""Unit & Integration tests for Phase 06.0 — YuE2 Native Studio & Selective Music Editing."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from engine.yue2_studio import (
    ApprovalState,
    BarAlignmentEngine,
    BarAlignmentMap,
    SongAsset,
    YuE2StudioStore,
    parse_edit_contract,
    probe_studio_runtime,
    sha256_file,
    splice_window_preserving_original,
    verify_protected_regions,
)
from engine.yue2_studio.bar_alignment import parse_abc_timeline


def _make_sine_wav(path: Path, *, duration_sec: float = 10.0, sr: int = 48000, freq: float = 220.0, subtype: str = "FLOAT") -> Path:
    n = int(round(duration_sec * sr))
    t = np.arange(n, dtype=np.float64) / float(sr)
    sig = 0.25 * np.sin(2.0 * math.pi * freq * t)
    stereo = np.stack([sig, sig * 0.9], axis=1)
    sf.write(path, stereo, sr, format="WAV", subtype=subtype)
    return path


def test_probe_studio_runtime_reports_honest_capabilities():
    info = probe_studio_runtime()
    assert "supportedActions" in info
    assert "unsupportedActions" in info
    assert "retake_section" in info["supportedActions"]
    assert "true_isolated_single_instrument_neural_generation" in info["unsupportedActions"]
    assert info["yueEditAvailable"] is True
    assert info["neuralCodecAvailable"] is True


def test_sample_exact_splice_preserves_prefix_and_suffix_for_float_and_pcm16(tmp_path: Path):
    # 10.0s original = 250 frames (250 * 1920 - 64 = 479,936 samples)
    sr = 48000
    t_frames = 250
    n_orig = t_frames * 1920 - 64
    rng = np.random.default_rng(1234)
    orig = (0.2 * rng.standard_normal((n_orig, 2))).astype(np.float64)

    for subtype in ("FLOAT", "PCM_24", "PCM_16"):
        orig_wav = tmp_path / f"orig_{subtype}.wav"
        sf.write(orig_wav, orig, sr, format="WAV", subtype=subtype)
        orig_re, _ = sf.read(orig_wav, dtype="float64", always_2d=True)
        orig_sha = sha256_file(orig_wav)

        # Simulate editing frames [100, 150) -> replaced by 54 frames (+4 frames = +7680 samples)
        # changed=[88, 166), halo=16, fade_frames=3 -> decode window [50, 200)
        dec_low, dec_high = 50, 200
        # Build decoded window that matches orig identically in held left/right zones and has new signal in middle
        win_frames = dec_high - dec_low
        win_samples = win_frames * 1920 - 64
        win_audio = np.zeros((win_samples, 2), dtype=np.float64)
        # Left held region: frames 50..88 -> exact match to orig[50*1920 : 88*1920]
        left_len = (88 - dec_low) * 1920
        win_audio[:left_len] = orig_re[dec_low * 1920 : 88 * 1920]
        # Middle changed region: new musical tone
        mid_end = (166 - dec_low) * 1920
        t_mid = np.arange(mid_end - left_len, dtype=np.float64) / sr
        win_audio[left_len:mid_end, 0] = 0.3 * np.sin(2 * math.pi * 440.0 * t_mid)
        win_audio[left_len:mid_end, 1] = 0.3 * np.sin(2 * math.pi * 442.0 * t_mid)
        # Right held region: frames 166..200 map to old frames 162..196 (shift = -4 frames)
        right_len = win_samples - mid_end
        old_r_start = (166 - 4) * 1920
        win_audio[mid_end:] = orig_re[old_r_start : old_r_start + right_len]

        win_wav = tmp_path / f"win_{subtype}.wav"
        sf.write(win_wav, win_audio, sr, format="WAV", subtype="FLOAT")

        out_wav = tmp_path / f"spliced_{subtype}.wav"
        rep = splice_window_preserving_original(
            orig_wav,
            win_wav,
            out_wav,
            decode_low_frame=dec_low,
            total_new_frames=t_frames + 4,
            changed_start_frame=88,
            changed_stop_frame=166,
            region_start_frame=100,
            region_stop_frame=150,
            chosen_frames=54,
            vae_halo_frames=16,
            fade_samples=4800,
            expected_original_sha256=orig_sha,
        )
        assert rep.protected_pcm_exact is True
        assert rep.protected_prefix_exact is True
        assert rep.protected_suffix_exact is True
        assert rep.original_hash_unchanged is True
        assert rep.left_overlap_corr is not None and rep.left_overlap_corr > 0.9999
        assert rep.right_overlap_corr is not None and rep.right_overlap_corr > 0.9999

        # Independent round-trip audit
        audit = verify_protected_regions(
            orig_wav,
            out_wav,
            protected_prefix_samples=rep.protected_prefix_samples,
            protected_suffix_start_sample=rep.protected_suffix_start_sample,
            sample_shift=rep.sample_shift,
        )
        assert audit["protectedPcmExact"] is True
        assert audit["protectedPrefixMaxAbsDiff"] == 0.0
        assert audit["protectedSuffixMaxAbsDiff"] == 0.0


def test_cross_agent_store_persistence_and_rollback(tmp_path: Path):
    proj_dir = tmp_path / "studio_proj"
    wav1 = _make_sine_wav(tmp_path / "v1.wav", freq=220.0)
    wav2 = _make_sine_wav(tmp_path / "v2.wav", freq=330.0)
    tok = tmp_path / "tok.csv"
    tok.write_text("1,2,3,4\n", encoding="utf-8")
    lat = tmp_path / "lat.vae"
    np.zeros((4, 64), dtype=np.float32).tofile(lat)

    store1 = YuE2StudioStore(proj_dir, project_id="test_cross_agent")
    s1 = SongAsset(
        song_id="song_v1",
        root_song_id="song_v1",
        parent_version_id=None,
        version_number=1,
        title="Original",
        created_at=1000.0,
        original_master_path=str(wav1),
        original_master_sha256=sha256_file(wav1),
        master_wav_path=str(wav1),
        master_wav_sha256=sha256_file(wav1),
        abc_score_path="",
        semantic_tokens_path=str(tok),
        acoustic_latents_path=str(lat),
        noise_runs=[[42, 0, 4]],
        frame_count=4,
        sample_rate=48000,
        channels=2,
        duration_sec=10.0,
        lyrics="[Verse]\nHello",
        style_prompt="alt rock",
        cot="full",
        lm_seed=42,
        noise_seed=42,
        steps=32,
        cfg_scale=1.0,
        model_version="YuE2-3B-Q8_0",
        sampling_config={"temperature": 1.0},
        generation_lineage=["song_v1"],
    )
    store1.register_song(s1, set_active=True)

    s2 = SongAsset(
        **{
            **s1.to_dict(),
            "song_id": "song_v2",
            "parent_version_id": "song_v1",
            "version_number": 2,
            "title": "Edit 1",
            "master_wav_path": str(wav2),
            "master_wav_sha256": sha256_file(wav2),
            "generation_lineage": ["song_v1", "song_v2"],
            "edit_history": ["edit_1"],
        }
    )
    store1.register_song(s2, set_active=True)

    # Fresh agent opens project directory with ZERO prior chat/memory state (Gate 08)
    agent2_store = YuE2StudioStore.open(proj_dir)
    assert agent2_store.project_id == "test_cross_agent"
    assert agent2_store.active_song_id == "song_v2"
    assert agent2_store.root_song_id == "song_v1"
    assert agent2_store.verify_integrity()["allValid"] is True

    # Rollback to V1 and verify immutable original hash
    restored = agent2_store.set_active_song("song_v1")
    assert restored.song_id == "song_v1"
    assert restored.approval_state == ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value


def test_abc_timeline_and_bar_alignment_after_retake():
    abc = (
        "X:1\nT:\nM:4/4\nL:1/16\nQ:1/4=120\nV: Vocal\nV: Ins\nK:Dm\n"
        "% intro\nV: Vocal\n\"Dm\"z16|\"Dm\"z16|\nV: Ins\nD2A2F2D2E2D2C2A,2|D2A2F2D2E2D2C2A,2|\n"
        "% verse\nV: Vocal\n\"Bb\"z4c2d4d2c2A2|\"Gm\"d4c4A2G2z4|\nV: Ins\nZ2|\n"
    )
    tl = parse_abc_timeline(abc)
    assert tl["bpm"] == 120.0
    assert tl["n_bars"] == 4
    assert len(tl["sections"]) == 2
    assert tl["sections"][0]["name"] == "intro"
    assert tl["sections"][1]["name"] == "verse"
    assert len(tl["vocal_notes"]) > 0

    bmap = BarAlignmentMap(
        score_bpm=120.0,
        measured_bpm=120.0,
        raw_beat_tracker_bpm=60.0,
        half_double_time_status="half_time_detected_corrected",
        offset_sec=0.0,
        rate_scale=1.0,
        by_voice_anchor=True,
        duration_sec=8.0,
        total_frames=200,
        bar_boundaries_sec=[0.0, 2.0, 4.0, 6.0, 8.0],
        beat_times_sec=[i * 0.5 for i in range(17)],
        sections=[
            {"name": "intro", "bar": 0, "bars": 2, "start_sec": 0.0, "end_sec": 4.0},
            {"name": "verse", "bar": 2, "bars": 2, "start_sec": 4.0, "end_sec": 8.0},
        ],
        alignment_confidence=0.82,
        confidence_breakdown={"vocalCorr": 0.85},
        safe_for_auto_edit=True,
        warnings=[],
    )
    resolved = bmap.resolve_edit_region(2, 3)
    assert resolved.start_frame == 50
    assert resolved.stop_frame == 150
    assert resolved.safe_for_auto_edit is True

    # Retake of frames [50, 150) producing 110 frames (+0.40s) shifts bar 4 downstream by +0.40s
    shifted = bmap.after_retake(50, 150, 110)
    assert shifted.total_frames == 210
    assert shifted.bar_boundaries_sec[0] == 0.0
    assert shifted.bar_boundaries_sec[1] == 2.0
    assert abs(shifted.bar_boundaries_sec[4] - 8.4) < 1e-3


def test_ai_producer_edit_contract_parsing():
    c1 = parse_edit_contract("5~8마디만 다시 연주해줘.", project_id="p1", parent_song_id="s1")
    assert c1.supported is True
    assert c1.op == "retake_section"
    assert c1.target_bars == [5, 8]
    assert c1.edit_scope_label == "full_mix_section_retake"

    c2 = parse_edit_contract("기타 5~8마디만 더 공격적으로 교체해줘.", project_id="p1", parent_song_id="s1")
    assert c2.supported is True
    assert c2.op == "replace_instrument_stem"
    assert c2.target_track == "guitar"
    assert c2.target_bars == [5, 8]
    assert c2.edit_scope_label == "full_mix_native_retake_plus_htdemucs_6s_stem_extraction"

    c3 = parse_edit_contract("브릿지를 8마디 추가해줘.", project_id="p1", parent_song_id="s1")
    assert c3.supported is True
    assert c3.op == "extend_section"

    c4 = parse_edit_contract("기타만 이전 버전으로 돌려줘.", project_id="p1", parent_song_id="s1")
    assert c4.supported is True
    assert c4.op == "restore_version"

    c5 = parse_edit_contract("악보 9~12마디 코드와 멜로디 바꿔줘.", project_id="p1", parent_song_id="s1")
    assert c5.supported is True
    assert c5.op == "score_edit"
    assert c5.target_bars == [9, 12]

    c6 = parse_edit_contract("hello world random text", project_id="p1", parent_song_id="s1")
    assert c6.supported is False
    assert c6.op == "unsupported"


def test_daw_rest_api_and_mcp_yue2_studio_integration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Gate 07 & Gate 08: Verify FastAPI REST endpoints and MCP tools for YuE2 Native Studio."""
    from fastapi.testclient import TestClient

    import app.daw_server as daw_server
    import app.mcp_server as mcp_server

    # Point the DAW server's project store to a temp projects root so we never mutate user workspace state
    proj_id = "phase060_test_proj"
    proj_dir = tmp_path / proj_id
    studio_dir = proj_dir / "yue2_studio"
    proj_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(daw_server.store, "project_dir", lambda pid: tmp_path / pid)

    client = TestClient(daw_server.app)

    # 1. Capabilities endpoint
    cap_resp = client.get("/api/yue2-studio/capabilities")
    assert cap_resp.status_code == 200
    cap_data = cap_resp.json()
    assert cap_data["yueEditAvailable"] is True
    assert "retake_section" in cap_data["supportedActions"]
    assert "true_isolated_single_instrument_neural_generation" in cap_data["unsupportedActions"]

    # 2. Uninitialized project state
    st0 = client.get(f"/api/yue2-studio/projects/{proj_id}/state")
    assert st0.status_code == 200
    assert st0.json()["initialized"] is False

    # 3. Seed two versions into studio_dir
    wav1 = _make_sine_wav(tmp_path / "root.wav", duration_sec=4.0, freq=220.0)
    wav2 = _make_sine_wav(tmp_path / "take1.wav", duration_sec=4.0, freq=330.0)
    tok = tmp_path / "tok.csv"
    tok.write_text("1,2,3,4\n", encoding="utf-8")
    lat = tmp_path / "lat.vae"
    np.zeros((4, 64), dtype=np.float32).tofile(lat)

    st = YuE2StudioStore(studio_dir, project_id=proj_id)
    s1 = SongAsset(
        song_id="song_root",
        root_song_id="song_root",
        parent_version_id=None,
        version_number=1,
        title="Original Master",
        created_at=1000.0,
        original_master_path=str(wav1),
        original_master_sha256=sha256_file(wav1),
        master_wav_path=str(wav1),
        master_wav_sha256=sha256_file(wav1),
        abc_score_path="",
        semantic_tokens_path=str(tok),
        acoustic_latents_path=str(lat),
        noise_runs=[[42, 0, 4]],
        frame_count=4,
        sample_rate=48000,
        channels=2,
        duration_sec=4.0,
        lyrics="[Verse]\nTest",
        style_prompt="alt rock",
        cot="full",
        lm_seed=42,
        noise_seed=42,
        steps=32,
        cfg_scale=1.0,
        model_version="YuE2-3B-Q8_0",
        sampling_config={"temperature": 1.0},
        generation_lineage=["song_root"],
    )
    st.register_song(s1, set_active=True)
    s2 = SongAsset(
        **{
            **s1.to_dict(),
            "song_id": "song_take1",
            "parent_version_id": "song_root",
            "version_number": 2,
            "title": "Take 1",
            "master_wav_path": str(wav2),
            "master_wav_sha256": sha256_file(wav2),
            "generation_lineage": ["song_root", "song_take1"],
        }
    )
    st.register_song(s2, set_active=True)

    # 4. Initialized REST state + parse-contract + restore rollback
    st1 = client.get(f"/api/yue2-studio/projects/{proj_id}/state")
    assert st1.status_code == 200
    d1 = st1.json()
    assert d1["initialized"] is True
    assert d1["activeSongId"] == "song_take1"
    assert d1["integrity"]["allValid"] is True
    assert len(d1["songs"]) == 2

    pc = client.post(
        f"/api/yue2-studio/projects/{proj_id}/parse-contract",
        json={"prompt": "기타 5~8마디만 더 공격적으로 교체해줘."},
    )
    assert pc.status_code == 200
    pcd = pc.json()
    assert pcd["supported"] is True
    assert pcd["op"] == "replace_instrument_stem"
    assert pcd["target_bars"] == [5, 8]
    assert pcd["parent_song_id"] == "song_take1"

    rb = client.post(f"/api/yue2-studio/projects/{proj_id}/restore/song_root")
    assert rb.status_code == 200
    rbd = rb.json()
    assert rbd["activeSong"]["song_id"] == "song_root"
    assert rbd["integrity"]["allValid"] is True

    # 5. MCP tools direct verification (same tools registered in FastMCP server)
    mcp_cap = mcp_server.daw_yue2_studio_capabilities()
    assert mcp_cap["ready"] is True
    mcp_state = mcp_server.daw_yue2_studio_state(str(studio_dir))
    assert mcp_state["activeSongId"] == "song_root"
    assert mcp_state["integrity"]["allValid"] is True
    mcp_contract = mcp_server.daw_yue2_studio_parse_contract("9~12마디만 다시 연주해줘.", proj_id, "song_root")
    assert mcp_contract["op"] == "retake_section"
    assert mcp_contract["target_bars"] == [9, 12]
    mcp_restore = mcp_server.daw_yue2_studio_restore_version(str(studio_dir), "song_take1")
    assert mcp_restore["activeSong"]["song_id"] == "song_take1"
    assert mcp_restore["integrity"]["allValid"] is True

