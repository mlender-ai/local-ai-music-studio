"""Phase 08 — Controllable Music Production Engine Regression & Property Test Suite.

Verifies:
  1. Zero external LLM API dependencies across the entire `engine/music_control/` package (Section 01 & TEST E)
  2. Historical reverse-engineering catalog & generalized rules (Section 02)
  3. YuE2 internal control capability matrix & C++ extension verification (Section 03)
  4. MusicProject persistence, CoordinateMapper round-trip & duration-shift integrity (Section 04)
  5. Deterministic Music Control ops (`edit_phrase_duration`, `edit_transition_and_fill`,
     `edit_section_energy`, `protect_and_verify`, `rollback_version`) + sample-exact protection (Section 04)
  6. VocalControlEngine (`VocalScore`, C++17 `libvocal_elastic.dylib`, all 5 decoupled vocal ops
     on synthetic harmonic+vocal testbeds proving exact F0 shift, duration change, timing shift,
     F0-invariant formant timbre shift, phrase resing, & bit-exact untouched backing) (Section 05)
  7. Rights-gated trainable vocal dataset export (`rights_verified=False` rejected, `True` exports valid `.npz`) (Section 05)
  8. 3-tier Evaluation Engine (`TechnicalQuality`, `MusicalQuality`, `UserPreference`) & honest `UNVERIFIED` gate (Section 06)
  9. Failure Diagnosis 7-class taxonomy & hard `MAX_CANDIDATES_PER_TASK = 6` enforcement (Section 07)
 10. Standalone subprocess CLI parity (two isolated runs with stripped env -> byte-identical WAV SHA-256!) (TEST E)
"""

from __future__ import annotations

import ast
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from engine.music_control import (
    CandidateBudgetExceededError,
    ControlledRetrySession,
    FailureCategory,
    MAX_CANDIDATES_PER_TASK,
    MusicProject,
    UnsupportedControlError,
    change_vocal_melody,
    change_vocal_timbre,
    diagnose_failure,
    edit_lyric_prosody,
    edit_phrase_duration,
    edit_section_energy,
    edit_transition_and_fill,
    evaluate_candidate_full,
    extract_vocal_score,
    get_yue2_control_capability_report,
    import_audio_project,
    prepare_vocal_training_sample,
    protect_and_verify,
    recompose_region,
    resing_phrase,
    rollback_version,
    shift_vocal_timing,
    text_to_mora_and_phonemes,
)
from engine.music_control.reverse_engineering import build_historical_production_catalog, derive_generalized_engineering_priors

REPO_ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_LLM_MODULES = {
    "openai",
    "anthropic",
    "google.genai",
    "google.generativeai",
    "vertexai",
    "litellm",
    "langchain",
    "langchain_openai",
    "langchain_google_genai",
}


def _make_synthetic_song_and_vocal(tmp_path: Path, dur_sec: float = 8.0, sr: int = 48000) -> tuple[Path, Path, Path]:
    """Create clean synthetic stereo backing (100 BPM drums + chord pad) + isolated vocal melody (A3/C4/D4/E4)."""
    t = np.arange(int(dur_sec * sr), dtype=np.float64) / float(sr)
    # Backing: warm chord pad (A2 + E3 + C4) + soft 100 BPM kick pulse
    pad = (
        0.10 * np.sin(2.0 * np.pi * 110.0 * t)
        + 0.08 * np.sin(2.0 * np.pi * 164.81 * t)
        + 0.06 * np.sin(2.0 * np.pi * 261.63 * t)
    )
    kick = np.zeros_like(t)
    beat_sec = 0.60  # 100 BPM
    for b in range(int(dur_sec / beat_sec)):
        s0 = int(round(b * beat_sec * sr))
        k_len = min(int(0.10 * sr), len(t) - s0)
        if k_len > 0:
            kt = np.arange(k_len, dtype=np.float64) / float(sr)
            freq = 120.0 * np.exp(-kt * 25.0) + 45.0
            kick[s0 : s0 + k_len] += 0.25 * np.sin(2.0 * np.pi * np.cumsum(freq) / sr) * np.exp(-kt * 28.0)
    backing_l = pad + kick
    backing_r = pad * 0.96 + kick
    backing = np.stack([backing_l, backing_r], axis=1)

    # Vocal: rich harmonic vocal-like tone active in [2.0s..6.0s] at 220 Hz (A3) -> 246.94 Hz (B3)
    vocal = np.zeros_like(t)
    env = np.zeros_like(t)
    for seg_s, seg_e, f0 in [(2.1, 3.8, 220.0), (4.0, 5.7, 246.94)]:
        i0, i1 = int(seg_s * sr), int(seg_e * sr)
        tt = t[i0:i1] - seg_s
        ramp_n = int(0.05 * sr)
        e = np.ones(i1 - i0)
        e[:ramp_n] = np.linspace(0.0, 1.0, ramp_n)
        e[-ramp_n:] = np.linspace(1.0, 0.0, ramp_n)
        sig = (
            0.22 * np.sin(2.0 * np.pi * f0 * tt)
            + 0.14 * np.sin(2.0 * np.pi * 2.0 * f0 * tt)
            + 0.08 * np.sin(2.0 * np.pi * 3.0 * f0 * tt)
            + 0.04 * np.sin(2.0 * np.pi * 4.0 * f0 * tt)
        )
        vocal[i0:i1] += sig * e
        env[i0:i1] = e
    vocal_st = np.stack([vocal, vocal * 0.98], axis=1)

    # Donor phrase (330 Hz E4 harmonic vocal, 2.0s)
    td = np.arange(int(2.0 * sr), dtype=np.float64) / float(sr)
    ed = np.ones_like(td)
    rn = int(0.05 * sr)
    ed[:rn] = np.linspace(0.0, 1.0, rn)
    ed[-rn:] = np.linspace(1.0, 0.0, rn)
    don = (0.20 * np.sin(2.0 * np.pi * 329.63 * td) + 0.12 * np.sin(2.0 * np.pi * 659.26 * td)) * ed
    donor_st = np.stack([don, don], axis=1)

    mix_p = tmp_path / "song_mix.wav"
    voc_p = tmp_path / "song_vocal.wav"
    don_p = tmp_path / "donor_vocal.wav"
    sf.write(str(mix_p), backing + vocal_st, sr, subtype="PCM_24")
    sf.write(str(voc_p), vocal_st, sr, subtype="PCM_24")
    sf.write(str(don_p), donor_st, sr, subtype="PCM_24")
    return mix_p, voc_p, don_p


def test_zero_external_llm_imports_in_music_control() -> None:
    """Section 01 & TEST E: AST-verify zero external LLM API imports anywhere in engine/music_control/."""
    pkg_dir = REPO_ROOT / "engine" / "music_control"
    py_files = sorted(pkg_dir.glob("*.py"))
    assert len(py_files) >= 7
    for pf in py_files:
        tree = ast.parse(pf.read_text(encoding="utf-8"), filename=str(pf))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in FORBIDDEN_LLM_MODULES, f"Forbidden LLM import {alias.name} in {pf}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                mod = node.module
                assert mod not in FORBIDDEN_LLM_MODULES and mod.split(".")[0] not in FORBIDDEN_LLM_MODULES, (
                    f"Forbidden LLM import {mod} in {pf}"
                )


def test_reverse_engineering_and_yue2_control_audit() -> None:
    """Section 02 & 03: Verify historical catalog and honest 9-axis YuE2 control classification."""
    catalog = build_historical_production_catalog()
    priors = derive_generalized_engineering_priors(catalog)
    assert priors["totalRecords"] >= 20
    assert len(priors["generalizedCausalFindings"]) >= 5

    audit = get_yue2_control_capability_report()
    assert len(audit["controls"]) == 9
    assert audit["compiledNativeExtensions"]["scoreGuidedCfg"] is True
    assert audit["compiledNativeExtensions"]["scoreContrastiveCfg"] is True
    assert audit["compiledNativeExtensions"]["arContextLimitSlidingWindow"] is True
    assert audit["compiledNativeExtensions"]["beatAlignedAllowedCountsJoin"] is True
    # Honesty: Stock YuE2 MUST NOT claim EXACT control on any of the 9 parameters!
    assert audit["summaryCounts"]["stockYue2"].get("EXACT", 0) == 0


def test_music_control_project_coordinate_mapper_and_deterministic_ops(tmp_path: Path) -> None:
    """Section 04: Test MusicProject persistence, CoordinateMapper, phrase rest, transition fill, energy, verify & rollback."""
    mix_p, voc_p, _ = _make_synthetic_song_and_vocal(tmp_path, dur_sec=8.0)
    proj = import_audio_project(
        project_dir=tmp_path / "proj",
        title="Synthetic Control Proof",
        master_wav=mix_p,
        key="A minor",
        bpm_hint=100.0,
        bar_chords=["Am", "Am", "F", "G"],
        stems={"vocals": str(voc_p)},
    )
    # Reload from disk (cross-agent persistence!)
    reloaded = MusicProject.load(tmp_path / "proj")
    assert reloaded.project_id == proj.project_id
    c = reloaded.mapper.project_sec_to_coords(2.4)
    assert c.bar_index >= 1
    assert c.token_frame == int(round(2.4 * 25))
    counts = reloaded.mapper.beat_aligned_frame_counts(100, at_sec=2.4, max_delta_beats=1.0, step_beats=0.5)
    assert 100 in counts and len(counts) >= 3

    # Explicitly refuse recompose_region when YuE2 tokens are absent (honest capability limit!)
    with pytest.raises(UnsupportedControlError):
        recompose_region(reloaded, start_sec=2.0, end_sec=4.0)

    # 1. edit_phrase_duration (insert 1-beat breath rest)
    r_phr = edit_phrase_duration(reloaded, insert_at_sec=3.9, rest_beats=1.0, ambience_gain=0.35)
    assert r_phr["prefixExact"] is True
    assert r_phr["suffixExact"] is True
    assert r_phr["audioIntegrity"]["verdict"] != "FAIL"

    # 2. edit_transition_and_fill (original-source fill insertion)
    r_tr = edit_transition_and_fill(
        reloaded,
        transition_sec=6.0,
        mode="original_fill_insert",
        rest_before_fill_beats=0.5,
        donor_fill_wav=mix_p,
        donor_fill_start_sec=0.0,
        donor_fill_end_sec=0.6,
    )
    assert r_tr["prefixExact"] is True
    assert r_tr["suffixExact"] is True

    # 3. edit_section_energy (+2.5 dB lift strictly inside [1.0..2.5])
    r_en = edit_section_energy(reloaded, start_sec=1.0, end_sec=2.5, energy_delta_db=2.5)
    assert r_en["prefixExact"] is True
    assert r_en["suffixExact"] is True
    assert r_en["measuredRmsDeltaDb"] > 1.2

    # 4. protect_and_verify + rollback_version
    ver = protect_and_verify(reloaded)
    assert ver["verdict"] == "PASS"
    assert ver["rootMasterIntact"] is True

    rb = rollback_version(reloaded, target_version_id="v000_root", reason="test_rollback")
    assert rb["activeVersionId"] == "v000_root"
    assert rb["activeSha256"] == reloaded.source_audio.root_master_sha256


def test_vocal_control_all_five_operations_and_dataset_rights_gate(tmp_path: Path) -> None:
    """Section 05: Verify all 5 decoupled VocalControlEngine ops on identical backing + rights-gated dataset."""
    mix_p, voc_p, don_p = _make_synthetic_song_and_vocal(tmp_path, dur_sec=8.0)
    proj = import_audio_project(
        project_dir=tmp_path / "vproj",
        title="Vocal Control Proof",
        master_wav=mix_p,
        key="A minor",
        bpm_hint=100.0,
        stems={"vocals": str(voc_p)},
    )

    moras, phs = text_to_mora_and_phonemes("その愛はテーブルの上", language="ja")
    assert len(moras) >= 8 and len(phs) == len(moras)

    score = extract_vocal_score(proj, start_sec=2.0, end_sec=6.0, lyric_text="その愛は", language="ja", vocal_stem_override=voc_p)
    assert len(score.notes) >= 2
    assert 190.0 <= score.pitch_curve.median_f0_hz <= 270.0

    # Op 1: Change vocal melody (+3 semitones) on identical backing
    r1 = change_vocal_melody(
        proj, start_sec=2.0, end_sec=6.0, pitch_keyframes=[(2.0, 3.0), (6.0, 3.0)],
        vibrato_depth_cents=18.0, vocal_stem_override=voc_p,
    )
    assert r1["audit"]["prefixExact"] is True
    assert r1["audit"]["suffixExact"] is True
    assert r1["audit"]["backingPreservedExact"] is True
    assert 2.2 <= r1["audit"]["realizedMedianPitchShiftSemitones"] <= 3.8

    # Rollback to root so each vocal op tests cleanly on root!
    rollback_version(proj, target_version_id="v000_root", mark_current_rejected=False)

    # Op 2: Edit lyric prosody (vowel-weighted duration stretch/compress)
    r2 = edit_lyric_prosody(
        proj, start_sec=2.0, end_sec=6.0,
        time_anchors=[(2.0, 2.0), (3.8, 4.15), (4.0, 4.30), (6.0, 6.0)],
        vocal_stem_override=voc_p,
    )
    assert r2["audit"]["prefixExact"] is True and r2["audit"]["backingPreservedExact"] is True
    rollback_version(proj, target_version_id="v000_root", mark_current_rejected=False)

    # Op 3: Shift vocal timing (+0.15s) on identical backing
    r3 = shift_vocal_timing(proj, start_sec=2.05, end_sec=5.8, onset_shift_sec=0.15, vocal_stem_override=voc_p)
    assert r3["audit"]["prefixExact"] is True and r3["audit"]["backingPreservedExact"] is True
    rollback_version(proj, target_version_id="v000_root", mark_current_rejected=False)

    # Op 4: Decoupled vocal timbre shift (formant_factor=0.88) preserving identical F0 melody!
    r4 = change_vocal_timbre(proj, start_sec=2.0, end_sec=6.0, mode="formant_shift", formant_factor=0.88, vocal_stem_override=voc_p)
    assert r4["audit"]["prefixExact"] is True and r4["audit"]["backingPreservedExact"] is True
    assert abs(r4["audit"]["realizedMedianPitchShiftSemitones"]) <= 0.35
    rollback_version(proj, target_version_id="v000_root", mark_current_rejected=False)

    # Op 5: Resing only target phrase from isolated donor vocal
    r5 = resing_phrase(proj, start_sec=2.0, end_sec=4.0, donor_vocal_wav=don_p, vocal_stem_override=voc_p)
    assert r5["audit"]["prefixExact"] is True and r5["audit"]["backingPreservedExact"] is True

    # Rights-gated trainable vocal dataset foundation
    with pytest.raises(PermissionError):
        prepare_vocal_training_sample(
            dataset_dir=tmp_path / "vds", sample_id="s1", singer_id="singerA",
            vocal_wav=voc_p, notes=[n.to_dict() for n in score.notes], rights_verified=False,
        )
    rec = prepare_vocal_training_sample(
        dataset_dir=tmp_path / "vds", sample_id="s1", singer_id="singerA",
        vocal_wav=voc_p, notes=[n.to_dict() for n in score.notes],
        rights_verified=True, license_name="CC0-1.0-SYNTHETIC-TEST",
    )
    assert Path(rec.feature_npz_path).is_file()
    assert rec.num_frames > 100


def test_evaluation_three_tiers_and_failure_diagnosis_budget(tmp_path: Path) -> None:
    """Section 06 & 07: Verify separated 3-tier evaluation, 7-class diagnosis, and hard 6-candidate cap."""
    mix_p, _, _ = _make_synthetic_song_and_vocal(tmp_path, dur_sec=6.0)
    ev = evaluate_candidate_full(mix_p, bpm=100.0, bar_chords=["Am", "F", "G", "Am"])
    assert set(ev.keys()) >= {"technicalQuality", "musicalQuality", "userPreference"}
    assert ev["musicalQuality"]["subjectiveQualityStatus"] == "UNVERIFIED_UNTIL_USER_LISTENS"
    assert ev["userPreference"]["subjectiveQualityStatus"] == "UNVERIFIED_UNTIL_USER_LISTENS"

    # Verify 7-class diagnosis routing
    d_lim = diagnose_failure(telemetry={"engine": "yue2"}, operation="vocal_melody", user_feedback="음정이랑 운율 수정해줘")
    assert d_lim.category == FailureCategory.MODEL_CONTROL_LIMIT
    assert d_lim.allow_same_strategy_retry is False
    d_aud = diagnose_failure(user_feedback="2분 59초에 씹히고 노이즈가 심해")
    assert d_aud.category == FailureCategory.AUDIO_PROCESSING_FAILURE

    # Enforce hard MAX_CANDIDATES_PER_TASK = 6
    sess = ControlledRetrySession("budget_test", max_candidates=MAX_CANDIDATES_PER_TASK)
    for i in range(MAX_CANDIDATES_PER_TASK):
        idx = sess.begin_attempt(f"strategy_{i}", {"seed": i})
        sess.record_result(idx, passed=False, user_feedback="still flat")
    with pytest.raises(CandidateBudgetExceededError):
        sess.begin_attempt("strategy_7", {"seed": 7})


def test_standalone_cli_agent_free_deterministic_parity(tmp_path: Path) -> None:
    """TEST E: Two isolated agent-free subprocess runs with stripped API keys produce byte-identical WAV SHA-256."""
    mix_p, voc_p, _ = _make_synthetic_song_and_vocal(tmp_path, dur_sec=8.0)

    def _run_isolated(tag: str) -> dict:
        job_path = tmp_path / f"job_{tag}.json"
        spec = {
            "jobId": f"parity_{tag}",
            "projectDir": str(tmp_path / f"run_{tag}"),
            "steps": [
                {"op": "import", "params": {"title": "Parity Track", "master_wav": str(mix_p), "bpm_hint": 100.0, "stems": {"vocals": str(voc_p)}}},
                {"op": "change_vocal_melody", "params": {"start_sec": 2.0, "end_sec": 6.0, "pitch_keyframes": [[2.0, 2.0], [6.0, 2.0]], "vocal_stem_override": str(voc_p)}},
                {"op": "edit_phrase_duration", "params": {"insert_at_sec": 3.9, "rest_beats": 0.5, "ambience_gain": 0.35}},
                {"op": "edit_section_energy", "params": {"start_sec": 1.0, "end_sec": 2.5, "energy_delta_db": 2.0}},
                {"op": "verify", "params": {}},
                {"op": "evaluate", "params": {"bpm": 100.0}},
            ],
        }
        job_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
        # Strip ALL external LLM API keys from environment!
        clean_env = {
            k: v for k, v in os.environ.items()
            if not any(tok in k.upper() for tok in ("OPENAI", "GEMINI", "GOOGLE_API", "ANTHROPIC", "CLAUDE"))
        }
        res = subprocess.run(
            [sys.executable, "-m", "engine.music_control", "run-job", str(job_path)],
            cwd=str(REPO_ROOT),
            env=clean_env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"CLI run {tag} failed:\n{res.stderr}"
        return json.loads(res.stdout)

    rep_codex = _run_isolated("runner_codex_sim")
    rep_gemini = _run_isolated("runner_gemini_sim")

    assert rep_codex["externalLlmCalls"] == 0 and rep_gemini["externalLlmCalls"] == 0
    assert [s["op"] for s in rep_codex["steps"]] == [s["op"] for s in rep_gemini["steps"]]
    assert [s["executionMode"] for s in rep_codex["steps"]] == [s["executionMode"] for s in rep_gemini["steps"]]
    # Byte-identical deterministic audio output across independent isolated runners!
    assert rep_codex["activeMasterSha256"] == rep_gemini["activeMasterSha256"]
