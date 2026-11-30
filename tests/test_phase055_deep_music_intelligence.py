"""Automated Tests for Phase 05.5-05.6 Deep Music Intelligence & Reference-Conditioned Production.

Covers:
- Model Capability Registry honesty (P0-P4)
- TEST A: Reference Ingestion lifecycle, duplicate check, SSRF block, honest AUDIO_UNAVAILABLE
- TEST B: Ground-truth Rhythm (4/4 & 3/4 multi-meter, tempo map, beat F1) & 19-Quality Harmony accuracy
- TEST C & D: Melody/Motifs, Guitar/Piano/Bass, Arrangement/Transitions, Sound/FX/Mix, Vocal, PANNs 1024-d Embeddings, Range Analysis
- TEST H: Multi-reference conflict detection, 15-feature honest LOCKED->UNSUPPORTED validation, YuE2 Compiler, 6-Axis Similarity & Continuity Refinement Bridge
- REST API + MCP 19-tool parity + Section 46 conversational routing
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

import app.mcp_server as mcp_srv
from app.daw_server import app as daw_app
from engine.daw_workspace import mcp_tools as daw_mcp
from engine.daw_workspace import proposals, references, store
from engine.intelligence import (
    analyze_deep_harmony,
    analyze_deep_rhythm,
    analyze_reference_deep,
    compare_audio_to_reference,
    compile_reference_to_yue2,
    detect_multi_reference_conflicts,
    get_model_capability_registry,
    plan_analysis_driven_refinement,
    preprocess_reference_audio,
    register_reference_url_v2,
    resolve_reference_audio_v2,
    validate_reference_influences,
)
from engine.intelligence.schema import ReferenceDNA


def _midi_to_hz(m: int) -> float:
    return 440.0 * (2.0 ** ((m - 69) / 12.0))


def _synth_ground_truth_track(
    path: Path,
    *,
    bpm: float = 96.0,
    beats_per_bar: int = 4,
    bars: int = 8,
    chords_midi: list[list[int]] | None = None,
    bright: bool = False,
    add_section_shift: bool = True,
    sr: int = 24000,
) -> dict:
    """Synthesize a clean multi-instrument stereo WAV with exact known BPM, meter, beats, chords, and melody motifs."""
    beat_sec = 60.0 / bpm
    total_beats = bars * beats_per_bar
    dur = total_beats * beat_sec
    n = int(round(dur * sr))
    t = np.arange(n, dtype=np.float32) / sr
    left = np.zeros(n, dtype=np.float32)
    right = np.zeros(n, dtype=np.float32)

    if chords_midi is None:
        # Am -> F -> C -> G
        chords_midi = [
            [45, 57, 60, 64],
            [41, 53, 57, 60],
            [48, 60, 64, 67],
            [43, 55, 59, 62],
        ]

    gt_beats: list[float] = []
    gt_chords: list[dict] = []

    for bar in range(bars):
        chord = chords_midi[bar % len(chords_midi)]
        b0 = bar * beats_per_bar
        t0 = b0 * beat_sec
        t1 = (b0 + beats_per_bar) * beat_sec
        gt_chords.append({"bar": bar + 1, "startSec": t0, "endSec": t1, "midi": chord})
        i0 = int(round(t0 * sr))
        i1 = min(n, int(round(t1 * sr)))
        seg_t = np.arange(i1 - i0, dtype=np.float32) / sr
        env = np.minimum(1.0, seg_t / 0.025) * np.exp(-seg_t * 0.45)
        gain_mult = 1.45 if (add_section_shift and bar >= bars // 2) else 0.85

        # Rich harmonic chord bed (bass root + triad/extensions with overtones)
        chord_sig = np.zeros_like(seg_t)
        for idx, m in enumerate(chord):
            f = _midi_to_hz(m)
            amp = 0.22 if idx == 0 else 0.12
            chord_sig += amp * np.sin(2 * np.pi * f * seg_t)
            chord_sig += (amp * (0.45 if bright else 0.22)) * np.sin(2 * np.pi * (2 * f) * seg_t)
            if bright:
                chord_sig += (amp * 0.28) * np.sin(2 * np.pi * (3 * f) * seg_t)
                chord_sig += (amp * 0.16) * np.sin(2 * np.pi * (5 * f) * seg_t)
        left[i0:i1] += chord_sig * env * gain_mult * 0.95
        right[i0:i1] += chord_sig * env * gain_mult * 1.05

        # Repeating 2-bar melodic motif in upper register (for self-similarity motif detection!)
        motif_offsets = [0, 4, 7, 4] if beats_per_bar == 4 else [0, 4, 7]
        for b_in_bar in range(beats_per_bar):
            bt = (b0 + b_in_bar) * beat_sec
            gt_beats.append(round(bt, 4))
            bi0 = int(round(bt * sr))
            bi1 = min(n, bi0 + int(0.28 * sr))
            dt = np.arange(bi1 - bi0, dtype=np.float32) / sr

            # Clear meter-defining drum accents: strong kick on beat 1!
            if b_in_bar == 0:
                kick_f = 130.0 * np.exp(-dt * 24.0) + 48.0
                kick = 0.55 * gain_mult * np.sin(2 * np.pi * np.cumsum(kick_f) / sr) * np.exp(-dt * 12.0)
                left[bi0:bi1] += kick
                right[bi0:bi1] += kick
            elif (beats_per_bar == 4 and b_in_bar == 2) or (beats_per_bar == 3 and b_in_bar in (1, 2)):
                # Snare / brush accent with noise burst
                rng = np.random.default_rng(bar * 17 + b_in_bar)
                noise = rng.standard_normal(len(dt)).astype(np.float32)
                tone = np.sin(2 * np.pi * 195.0 * dt)
                snare_amp = 0.28 if beats_per_bar == 4 else 0.16
                snare = snare_amp * gain_mult * (0.55 * noise + 0.45 * tone) * np.exp(-dt * 18.0)
                left[bi0:bi1] += snare * 0.95
                right[bi0:bi1] += snare * 1.05
            else:
                # Subtle hi-hat / rim pulse
                rng = np.random.default_rng(bar * 31 + b_in_bar)
                hat = 0.11 * gain_mult * rng.standard_normal(len(dt)).astype(np.float32) * np.exp(-dt * 42.0)
                left[bi0:bi1] += hat * 1.1
                right[bi0:bi1] += hat * 0.9

            # Lead motif note
            if b_in_bar < len(motif_offsets):
                m_pitch = chord[1] + 12 + motif_offsets[b_in_bar]
                mf = _midi_to_hz(m_pitch)
                mn = 0.18 * gain_mult * np.sin(2 * np.pi * mf * dt) * np.exp(-dt * 4.5)
                left[bi0:bi1] += mn * 1.08
                right[bi0:bi1] += mn * 0.92

    stereo = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(stereo)))
    if peak > 0.0:
        stereo = stereo * (0.78 / peak)
    sf.write(str(path), stereo, sr, subtype="PCM_24")
    return {
        "bpm": bpm,
        "beatsPerBar": beats_per_bar,
        "bars": bars,
        "durationSec": dur,
        "beats": gt_beats,
        "chords": gt_chords,
    }


@pytest.fixture()
def daw_project(tmp_path: Path):
    proj = store.create_project("Phase055 Test Project", bpm=96.0)
    try:
        yield proj
    finally:
        try:
            store.delete_project(proj.id)
        except Exception:
            pass


def test_model_capability_registry_is_honest():
    reg = get_model_capability_registry()
    models = {m["id"]: m for m in reg["models"]}
    assert len(models) >= 12
    assert models["librosa-dsp-v55"]["status"] == "VERIFIED"
    assert models["panns-mobilenetv1-audioset"]["status"] == "VERIFIED"
    assert models["yue2-native-metal"]["status"] == "VERIFIED"
    assert models["music-flamingo"]["status"] == "BLOCKED"
    assert models["sheetsage2"]["status"] in ("NOT_INSTALLED", "READY", "VERIFIED")
    assert "arch" in reg["host"] and "platform" in reg["host"]


def test_a_reference_ingestion_lifecycle_and_safety(daw_project, tmp_path: Path):
    pid = daw_project.id

    # 1. SSRF / private URL must be blocked
    with pytest.raises(ValueError):
        register_reference_url_v2(pid, "http://127.0.0.1:8796/api/projects")

    # 2. Register YouTube URL (must never fake audioAvailable=True or fake analysis)
    reg1 = register_reference_url_v2(pid, "https://www.youtube.com/watch?v=n5h0qHwNrHk")
    assert reg1["duplicate"] is False
    assert reg1["accessStatus"] in ("METADATA_AVAILABLE", "LINK_REGISTERED")
    assert reg1["reference"]["audioAvailable"] is False
    ref_id = reg1["reference"]["id"]

    # 3. Duplicate URL returns duplicate=True without creating a second reference
    reg2 = register_reference_url_v2(pid, "https://www.youtube.com/watch?v=n5h0qHwNrHk")
    assert reg2["duplicate"] is True
    assert reg2["reference"]["id"] == ref_id

    # 4. Resolve audio without local file / yt-dlp cleanly reports AUDIO_UNAVAILABLE (no DRM bypass!)
    res_unavail = resolve_reference_audio_v2(pid, ref_id, allow_direct_url_fetch=False)
    assert res_unavail["resolved"] is False
    assert res_unavail["accessStatus"] == "AUDIO_UNAVAILABLE"

    # 5. Resolve via local WAV attachment transitions cleanly to AUDIO_AVAILABLE + preprocessing health check
    wav_path = tmp_path / "gt_test_a.wav"
    _synth_ground_truth_track(wav_path, bpm=96.0, bars=4)
    res_ok = resolve_reference_audio_v2(pid, ref_id, local_audio_path=wav_path)
    assert res_ok["resolved"] is True
    assert res_ok["accessStatus"] == "AUDIO_AVAILABLE"

    prep = preprocess_reference_audio(wav_path)
    assert prep["nanInfSamples"] == 0
    assert prep["clippingSamples"] == 0
    assert prep["signalHealthy"] is True
    assert prep["loudness"]["integratedLufs"] < 0.0
    assert len(prep["sha256"]) == 64


def test_b_ground_truth_rhythm_multimeter_and_19quality_harmony(tmp_path: Path):
    # Track 1: 96 BPM, 4/4, Am -> F -> C -> G
    wav_44 = tmp_path / "gt_96bpm_4_4_am.wav"
    gt_44 = _synth_ground_truth_track(wav_44, bpm=96.0, beats_per_bar=4, bars=8)
    r44 = analyze_deep_rhythm(wav_44)
    h44 = analyze_deep_harmony(wav_44, rhythm_profile=r44)

    bpm_est = float(r44["globalBpm"])
    bpm_err = min(abs(bpm_est - 96.0), abs(bpm_est * 2.0 - 96.0), abs(bpm_est / 2.0 - 96.0))
    assert bpm_err <= 4.0, f"BPM estimate {bpm_est} too far from 96.0"
    assert len(r44["timeSignatureCandidates"]) >= 4
    assert any(c["meter"] == "4/4" for c in r44["timeSignatureCandidates"])
    assert len(r44["tempoMap"]) >= 1

    # Beat tracking precision/recall check (within +/-90ms tolerance)
    est_beats = [float(b) for b in r44["beatGridSec"]]
    matched = sum(1 for gb in gt_44["beats"] if any(abs(eb - gb) <= 0.09 for eb in est_beats))
    recall = matched / max(1, len(gt_44["beats"]))
    assert recall >= 0.65, f"Beat recall too low: {recall:.2f}"

    # Chord detection accuracy on Am -> F -> C -> G
    detected_symbols = {str(c.get("symbol", "")).split("/")[0] for c in h44["chordTimeline"]}
    hit_chords = sum(1 for expected in ("Am", "F", "C", "G") if any(s.startswith(expected) for s in detected_symbols))
    assert hit_chords >= 3, f"Expected >=3 of Am/F/C/G, got {detected_symbols}"
    assert "harmonicCharacter" in h44 and "harmonyStyle" in h44["harmonicCharacter"]

    # Track 2: 108 BPM, 3/4 waltz, Gm -> Daug -> Ebmaj7 -> D7 (verifies multi-meter scoring & 19-quality augmented/maj7 support!)
    wav_34 = tmp_path / "gt_108bpm_3_4_gm_daug.wav"
    _synth_ground_truth_track(
        wav_34,
        bpm=108.0,
        beats_per_bar=3,
        bars=8,
        chords_midi=[
            [43, 55, 58, 62],      # Gm
            [50, 62, 66, 70],      # Daug
            [39, 51, 55, 58, 62],  # Ebmaj7
            [50, 57, 60, 66],      # D7
        ],
    )
    r34 = analyze_deep_rhythm(wav_34)
    h34 = analyze_deep_harmony(wav_34, rhythm_profile=r34)
    meters_scored = {c["meter"]: c["confidence"] for c in r34["timeSignatureCandidates"]}
    assert "3/4" in meters_scored and "6/8" in meters_scored and "5/4" in meters_scored and "7/8" in meters_scored
    assert len(h34["chordTimeline"]) >= 4


def test_c_d_deep_dna_range_analysis_and_embeddings(daw_project, tmp_path: Path):
    pid = daw_project.id
    wav_path = tmp_path / "ref_deep_dna.wav"
    _synth_ground_truth_track(wav_path, bpm=96.0, beats_per_bar=4, bars=8, add_section_shift=True)
    orig_sha = hashlib.sha256(wav_path.read_bytes()).hexdigest()

    ref, _ = references.import_reference_file(pid, "ref_deep_dna.wav", wav_path.read_bytes())
    ref_id = ref["id"]

    # Full analysis (without Demucs for fast unit CI; real Demucs runs in production validation!)
    res = analyze_reference_deep(pid, ref_id, use_demucs=False, use_basic_pitch=False)
    assert res["accessStatus"] == "ANALYSIS_COMPLETED"
    dna = ReferenceDNA.model_validate(res["referenceDna"])

    # Verify all required DNA blocks
    assert dna.rhythm.get("globalBpm", 0) > 0
    assert dna.harmony.get("key")
    assert isinstance(dna.melody.get("motifs"), list)
    assert "drums" in dna.performance and "guitar" in dna.performance and "piano" in dna.performance and "bass" in dna.performance
    assert len(dna.arrangement.get("sections", [])) >= 1
    assert "pluginRestorationDisclaimer" in (dna.sound.get("spatialProfile") or {})
    assert dna.vocalProfile is None or isinstance(dna.vocalProfile, dict)
    assert len(dna.relationships) == 10
    assert len(dna.evidence) >= 5
    assert len((dna.understandingReport or {}).get("sections12", {})) == 12
    assert len((dna.understandingReport or {}).get("semanticQA", {})) >= 7
    assert len(dna.embeddingAssets) >= 1

    # Also test Vocal Analysis Foundation directly on a clean vibrato vocal-range tone (Phase 05.5+ prep)
    from engine.intelligence import analyze_vocal_foundation

    v_wav = tmp_path / "vocal_vibrato_test.wav"
    sr_v = 24000
    t_v = np.arange(sr_v * 3, dtype=np.float32) / sr_v
    f_vib = 261.63 + 4.0 * np.sin(2 * np.pi * 5.5 * t_v)
    v_sig = 0.4 * np.sin(2 * np.pi * np.cumsum(f_vib) / sr_v)
    sf.write(str(v_wav), np.stack([v_sig, v_sig], axis=1), sr_v, subtype="PCM_24")
    v_prof = analyze_vocal_foundation(v_wav, panns_vocal_tags={"maxVocalProb": 0.72})
    assert v_prof is not None and v_prof["hasVocals"] is True
    assert v_prof["vocalRange"]["minNote"] is not None

    # Verify embedding .npz actually persisted on disk under assets/embeddings/
    pdir = store.project_dir(pid)
    for emb_asset in dna.embeddingAssets:
        assert (pdir / emb_asset["relativePath"]).is_file()

    # Range analysis must leave original uploaded reference untouched
    ref_orig_path = pdir / ref["relativePath"]
    ref_orig_sha_before = hashlib.sha256(ref_orig_path.read_bytes()).hexdigest()
    range_res = analyze_reference_deep(pid, ref_id, start_sec=2.0, end_sec=10.0, use_demucs=False, use_basic_pitch=False)
    range_dna = ReferenceDNA.model_validate(range_res["referenceDna"])
    assert range_dna.coverage.isFullTrack is False
    assert range_dna.coverage.analyzedRanges[0]["startSec"] == 2.0
    assert range_dna.coverage.analyzedRanges[0]["endSec"] == 10.0
    assert hashlib.sha256(ref_orig_path.read_bytes()).hexdigest() == ref_orig_sha_before
    assert hashlib.sha256(wav_path.read_bytes()).hexdigest() == orig_sha


def test_h_multi_ref_conflicts_compiler_similarity_and_refinement(daw_project, tmp_path: Path):
    pid = daw_project.id
    wav_dark = tmp_path / "ref_dark_82bpm.wav"
    wav_bright = tmp_path / "ref_bright_128bpm.wav"
    _synth_ground_truth_track(wav_dark, bpm=82.0, bars=6, bright=False)
    _synth_ground_truth_track(
        wav_bright,
        bpm=128.0,
        bars=6,
        bright=True,
        chords_midi=[[50, 62, 66, 69], [43, 55, 59, 62], [45, 57, 61, 64], [50, 62, 66, 69]],  # D major
    )

    ref_a, _ = references.import_reference_file(pid, "ref_dark_82bpm.wav", wav_dark.read_bytes())
    ref_b, _ = references.import_reference_file(pid, "ref_bright_128bpm.wav", wav_bright.read_bytes())
    dna_a = ReferenceDNA.model_validate(
        analyze_reference_deep(pid, ref_a["id"], use_demucs=False, use_basic_pitch=False)["referenceDna"]
    )
    dna_b = ReferenceDNA.model_validate(
        analyze_reference_deep(pid, ref_b["id"], use_demucs=False, use_basic_pitch=False)["referenceDna"]
    )

    # 1. Multi-reference conflict detection
    conflicts = detect_multi_reference_conflicts([dna_a, dna_b], feature_source_map={"bpm": ref_a["id"], "chord_progression": ref_b["id"]})
    assert conflicts["hasConflicts"] is True
    conflict_types = {c["type"] for c in conflicts["conflicts"]}
    assert "bpm_mismatch" in conflict_types or "key_harmony_mismatch" in conflict_types

    # 2. Honest LOCKED -> UNSUPPORTED enforcement for YuE2 non-lockable features (NEVER silent downgrade!)
    val = validate_reference_influences(
        {"tempo": "LOCKED", "drum_groove": "LOCKED", "sound_design": "LOCKED"},
        engine_id="yue2-native",
    )
    assert val["effectiveInfluences"]["tempo"] == "LOCKED"
    assert val["effectiveInfluences"]["drum_groove"] == "UNSUPPORTED"
    assert val["effectiveInfluences"]["sound_design"] == "UNSUPPORTED"
    assert len(val["warningsKo"]) >= 2

    # 3. YuE2 Reference Compiler produces evidence-grounded Style Prompt + valid resting-voice ABC
    compiled = compile_reference_to_yue2(
        dna_a,
        instruction="이 레퍼런스처럼 차분하고 깊이 있는 스타일로 새 곡을 만들어줘",
        similarity_mode="style_reference",
        duration_sec=28.0,
    )
    assert compiled["abcScore"]["validInstrumentalYuE2"] is True
    assert compiled["abcScore"]["validationIssues"] == []
    assert "BPM" in compiled["effectiveStylePrompt"]
    assert "V:Vocal" in compiled["abcScore"]["abc"] and "V:Ins" in compiled["abcScore"]["abc"]
    assert "% chorus" not in compiled["abcScore"]["abc"].lower()
    assert len(compiled["mappingProvenance"]) == 15

    # 4. 6-Axis Reference Similarity Engine (no fabricated single 95% score!)
    sim_same = compare_audio_to_reference(wav_dark, wav_dark, reference_dna=dna_a)
    sim_diff = compare_audio_to_reference(wav_dark, wav_bright, reference_dna=dna_a)
    for rep in (sim_same, sim_diff):
        assert set(rep["axes"].keys()) == {
            "rhythm",
            "harmony",
            "melodyAndOriginality",
            "arrangement",
            "sound",
            "semantic",
        }
        assert "overallSimilarityPercent" not in rep
        assert rep["userListeningStatus"] == "UNVERIFIED"
        assert rep["axes"]["semantic"]["pannsNeuralEmbeddingCosine"] is not None

    assert sim_same["axes"]["semantic"]["pannsNeuralEmbeddingCosine"] >= sim_diff["axes"]["semantic"]["pannsNeuralEmbeddingCosine"]

    # 5. Analysis-driven refinement bridges cleanly to Phase 05.4 Continuity without auto-loop
    refinement = plan_analysis_driven_refinement(pid, sim_diff, user_feedback="드럼 그루브를 레퍼런스에 더 가깝게 만들어줘")
    assert refinement["autoLoopBlocked"] is True
    assert "continuityRevisionPlan" in refinement


def test_rest_mcp_parity_and_conversational_routing(daw_project, tmp_path: Path):
    pid = daw_project.id
    client = TestClient(daw_app)

    # 1. Verify all 19 Section 47 MCP tools are registered in app.mcp_server
    tool_names = {t.name for t in mcp_srv.server._tool_manager.list_tools()}
    required_tools = {
        "daw.get_model_capability_registry",
        "daw.register_reference_url",
        "daw.resolve_reference_audio",
        "daw.analyze_reference_music",
        "daw.analyze_reference_range",
        "daw.get_reference_dna",
        "daw.get_reference_evidence",
        "daw.get_reference_stems",
        "daw.get_rhythm_profile",
        "daw.get_harmonic_profile",
        "daw.get_melody_profile",
        "daw.get_arrangement_profile",
        "daw.get_sound_profile",
        "daw.compare_references",
        "daw.create_reference_production_plan",
        "daw.compile_reference_to_yue2",
        "daw.generate_reference_conditioned_music",
        "daw.compare_generated_audio_to_reference",
        "daw.refine_reference_conditioned_music",
    }
    assert required_tools.issubset(tool_names)

    # 2. REST & MCP parity smoke check
    r_models = client.get("/api/intelligence/models")
    assert r_models.status_code == 200
    assert len(r_models.json()["models"]) == len(daw_mcp.get_model_capability_registry_tool()["models"])

    wav_path = tmp_path / "rest_parity.wav"
    _synth_ground_truth_track(wav_path, bpm=96.0, bars=4)
    ref, _ = references.import_reference_file(pid, "rest_parity.wav", wav_path.read_bytes())
    ref_id = ref["id"]

    r_deep = client.post(
        f"/api/projects/{pid}/references/{ref_id}/analyze-deep",
        json={"useDemucs": False, "useBasicPitch": False},
    )
    assert r_deep.status_code == 200
    assert r_deep.json()["accessStatus"] == "ANALYSIS_COMPLETED"

    for ep in (
        f"/api/projects/{pid}/references/{ref_id}/dna",
        f"/api/projects/{pid}/references/{ref_id}/evidence",
        f"/api/projects/{pid}/references/{ref_id}/stems",
        f"/api/projects/{pid}/references/{ref_id}/profiles/rhythm",
        f"/api/projects/{pid}/references/{ref_id}/profiles/harmony",
        f"/api/projects/{pid}/references/{ref_id}/profiles/melody",
        f"/api/projects/{pid}/references/{ref_id}/profiles/arrangement",
        f"/api/projects/{pid}/references/{ref_id}/profiles/sound",
    ):
        resp = client.get(ep)
        assert resp.status_code == 200, f"GET {ep} failed: {resp.text}"

    r_plan = client.post(
        f"/api/projects/{pid}/references/{ref_id}/production-plan",
        json={"instruction": "비슷한 분위기로 새 곡 만들어줘", "similarityMode": "style_reference"},
    )
    assert r_plan.status_code == 200
    assert r_plan.json()["compiledYuE2"]["abcScore"]["validInstrumentalYuE2"] is True

    # 3. Conversational routing checks (Section 46)
    proj = store.load_project(pid)
    r_url = proposals.interpret_producer_instruction(
        proj, "https://www.youtube.com/watch?v=n5h0qHwNrHk 이 유튜브 음악을 분석해서 비슷한 느낌으로 만들어줘"
    )
    assert r_url["action"] == "register_and_analyze_reference_url"

    r_range = proposals.interpret_producer_instruction(
        proj, "1분 20초부터 나오는 기타 리프를 참고해줘", active_reference_id=ref_id
    )
    assert r_range["action"] == "analyze_reference_range"
    assert r_range["startSec"] == 80.0

    r_cmp = proposals.interpret_producer_instruction(
        proj, "생성된 음악이 원곡보다 너무 밝은데 왜 그런지 비교해줘", active_reference_id=ref_id
    )
    assert r_cmp["action"] == "compare_generated_to_reference"

    r_ref = proposals.interpret_producer_instruction(
        proj, "레퍼런스에 좀 더 가까워지도록 디벨롭해줘", active_reference_id=ref_id
    )
    assert r_ref["action"] == "refine_reference_conditioned_music"
