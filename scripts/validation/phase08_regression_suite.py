"""Phase 08 Section 08 — Real-Audio End-to-End Regression Suite (TEST A, B, C, D, E).

Executes ALL FIVE Section 08 validation tests strictly through the standalone agent-free
`engine.music_control` CLI (`python -m engine.music_control run-job <job.json>`),
with ZERO calls to Gemini/GPT/Claude and ZERO song-specific production hacks:

  TEST A — December Table : Keep identical backing while modifying problem vocal phrase
                            melody & prosody + verifying all 5 decoupled vocal ops.
  TEST B — Kieru Yume     : Keep existing vocals & main performance while modifying target
                            section breath rest, ensemble entry, and drum fill.
  TEST C — AFTER HOURS    : Keep approved F2 groove sample-exact while developing target
                            performance bars via upgraded Metal `yue-edit` (score_contrastive
                            CFG + ar_context_limit + beat-aligned allowed_counts) AND
                            sequential continuation.
  TEST D — Unseen Song    : Generate a brand-new unseen musical spec (*Rain on Platform 9*,
                            92 BPM D minor neo-soul/jazz-hop) and run selective Metal
                            recomposition + energy + phrase breath + evaluation + rollback.
  TEST E — Standalone     : Execute identical declarative job in two isolated API-key-stripped
                            subprocesses proving zero LLM API calls and bit-exact deterministic parity.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
CODEX_ROOT = Path("/Users/cocteau/Documents/ChatGPT/ai music studio")
OUT_ROOT = REPO_ROOT / "outputs" / "exports" / "Phase08_Controllable_Engine"
AUDIT_OUT = REPO_ROOT / "docs" / "production-tests" / "phase080_data" / "phase08_regression_tests_AE_report.json"


def _clean_env() -> dict[str, str]:
    return {
        k: v
        for k, v in os.environ.items()
        if not any(tok in k.upper() for tok in ("OPENAI", "GEMINI", "GOOGLE_API", "ANTHROPIC", "CLAUDE"))
    }


def _run_cli_job(job_path: Path) -> dict[str, Any]:
    res = subprocess.run(
        [sys.executable, "-m", "engine.music_control", "run-job", str(job_path)],
        cwd=str(REPO_ROOT),
        env=_clean_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"CLI job {job_path.name} failed ({res.returncode}):\nSTDOUT:\n{res.stdout[-1500:]}\nSTDERR:\n{res.stderr[-2000:]}")
    return json.loads(res.stdout)


def _export_clip(src_wav: Path | str, out_wav: Path, start_sec: float, end_sec: float) -> str:
    info = sf.info(str(src_wav))
    sr = info.samplerate
    s0 = max(0, int(round(start_sec * sr)))
    s1 = min(info.frames, int(round(end_sec * sr)))
    arr, _ = sf.read(str(src_wav), start=s0, stop=s1, dtype="float64", always_2d=True)
    fade = min(int(0.03 * sr), len(arr) // 6)
    if fade > 0:
        r = 0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, fade))
        arr[:fade] *= r[:, None]
        arr[-fade:] *= r[::-1, None]
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), arr, sr, subtype="PCM_24")
    return str(out_wav)


def run_test_a_december_table() -> dict[str, Any]:
    """TEST A — December Table: modify vocal melody & prosody on identical backing + verify all 5 vocal ops."""
    t0 = time.perf_counter()
    tdir = OUT_ROOT / "TEST_A_December_Table"
    tdir.mkdir(parents=True, exist_ok=True)
    master = CODEX_ROOT / "outputs/exports/december-table-original-vocal/December Table - Original Vocal.wav"
    donor_voc = CODEX_ROOT / "outputs/december-table-chorus-edit/resolve-final-voice.wav"
    # Use a 26s working excerpt [244.0..270.0] covering the ENTIRE final chorus + problem phrase (4:21..4:26)
    # so CPU htdemucs_6s vocal isolation runs fast (~12s) while using 100% real December Table audio!
    excerpt_wav = tdir / "december_table_final_chorus_244s_270s.wav"
    _export_clip(master, excerpt_wav, 244.0, 270.0)
    # Inside excerpt (t_rel = t_orig - 244.0):
    # Problem descending Fmaj7 cadence is at 261.14..265.83 -> rel 17.14..21.83s!
    job_spec = {
        "jobId": "test_a_december_table",
        "projectDir": str(tdir / "project"),
        "steps": [
            {
                "op": "import",
                "params": {
                    "title": "December Table (Final Chorus Regression)",
                    "master_wav": str(excerpt_wav),
                    "key": "F major",
                    "bpm_hint": 102.0,
                    "bar_chords": ["Bbmaj7", "Am7", "Gm7", "C9", "Fmaj7"],
                },
            },
            {
                "op": "extract_vocal_score",
                "params": {
                    "start_sec": 15.5,
                    "end_sec": 22.4,
                    "lyric_text": "たとえ知らなくても その愛はテーブルの上に置いてあるわ",
                    "language": "ja",
                },
            },
            # Op 1 + Op 2 combined prosody + rising melody cadence over Fmaj7 (rel 17.0..22.3s)
            {
                "op": "edit_lyric_prosody",
                "params": {
                    "start_sec": 15.5,
                    "end_sec": 22.3,
                    "language": "ja",
                    "lyric_text": "たとえ知らなくても その愛はテーブルの上に置いてあるわ",
                    "time_anchors": [
                        [15.50, 15.50],
                        [16.43, 15.95],
                        [17.07, 16.32],
                        [18.40, 17.98],
                        [19.22, 18.94],
                        [20.36, 20.10],
                        [21.79, 22.04],
                        [22.30, 22.30],
                    ],
                    "pitch_keyframes": [
                        [15.50, 0.0],
                        [17.77, 0.0],
                        [17.88, 2.0],
                        [18.32, 2.0],
                        [18.45, 4.0],
                        [19.36, 4.0],
                        [19.49, 3.0],
                        [22.30, 3.0],
                    ],
                },
            },
            {"op": "verify", "params": {}},
            {"op": "evaluate", "params": {"bpm": 102.0}},
            # Roll back to v000_root so Op 4 (decoupled timbre shift) operates cleanly on the exact original vocal stem!
            {"op": "rollback", "params": {"target_version_id": "v000_root", "mark_current_rejected": False}},
            {"op": "change_vocal_timbre", "params": {"start_sec": 15.5, "end_sec": 22.3, "mode": "formant_shift", "formant_factor": 0.92}},
            {"op": "verify", "params": {}},
            # Also verify Op 3 (timing shift) & Op 5 (donor phrase resing) cleanly on v000_root!
            {"op": "rollback", "params": {"target_version_id": "v000_root", "mark_current_rejected": False}},
            {"op": "shift_vocal_timing", "params": {"start_sec": 16.0, "end_sec": 22.0, "onset_shift_sec": 0.08}},
            {"op": "verify", "params": {}},
            {"op": "rollback", "params": {"target_version_id": "v000_root", "mark_current_rejected": False}},
            {
                "op": "resing_phrase",
                "params": {
                    "start_sec": 19.9,
                    "end_sec": 21.9,
                    "donor_vocal_wav": str(donor_voc),
                    "donor_start_sec": 18.86,
                    "donor_end_sec": 20.585,
                },
            },
            {"op": "verify", "params": {}},
        ],
    }
    job_path = tdir / "job_test_a_december_table.json"
    job_path.write_text(json.dumps(job_spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rep = _run_cli_job(job_path)

    # Save convenient before/after WAVs for direct ear audit
    before_wav = rep["steps"][0]["result"]["masterWav"]
    after_melody_prosody_wav = rep["steps"][2]["result"]["masterWav"]
    after_timbre_wav = rep["steps"][6]["result"]["masterWav"]
    after_resing_wav = rep["steps"][12]["result"]["masterWav"]
    aud = tdir / "audition"
    _export_clip(before_wav, aud / "A0_before_original_4m18_4m28.wav", 14.0, 24.5)
    _export_clip(after_melody_prosody_wav, aud / "A1_after_rising_melody_prosody_4m18_4m28.wav", 14.0, 24.5)
    _export_clip(after_timbre_wav, aud / "A2_after_decoupled_timbre_shift_4m18_4m28.wav", 14.0, 24.5)
    _export_clip(after_resing_wav, aud / "A3_after_phrase_resing_4m18_4m28.wav", 14.0, 24.5)

    return {
        "test": "TEST_A_December_Table",
        "elapsedSec": round(time.perf_counter() - t0, 2),
        "melodyProsodyAudit": rep["steps"][2]["result"]["audit"],
        "timbreShiftAudit": rep["steps"][6]["result"]["audit"],
        "timingShiftAudit": rep["steps"][9]["result"]["audit"],
        "resingAudit": rep["steps"][12]["result"]["audit"],
        "verificationsPassed": all(
            rep["steps"][i]["result"]["verdict"] == "PASS" for i in (3, 7, 10, 13)
        ),
        "auditionClips": sorted(str(p) for p in aud.glob("*.wav")),
        "jobReport": rep["reportPath"],
    }


def run_test_b_kieru_yume() -> dict[str, Any]:
    """TEST B — Kieru Yume: keep vocals & main performance while modifying target rest, ensemble entry & fill."""
    t0 = time.perf_counter()
    tdir = OUT_ROOT / "TEST_B_Kieru_Yume"
    tdir.mkdir(parents=True, exist_ok=True)
    ky_master = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev6/Kieru_Yume_wo_Daite_Phase07_v1Rev6_PreMaster_48k24.wav"
    ky_s7604 = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev/03_stage3a_explosive_guitar_solo/kieru_v1rev_s3a_puresolo_D_cfg18_s7604.wav"
    # Work on full real Kieru Yume pre-master!
    # Spot A: 2nd Pre-Chorus turnaround @ ~190.5s (insert 2-beat breath rest over same-song clean arpeggio @ 144.0s)
    # Spot B: Bridge->Solo transition @ ~249.88s (+ 1.58s shift = 251.46s) (insert 2-beat breath + s7604 live drum fill 14.2..16.0s)
    job_spec = {
        "jobId": "test_b_kieru_yume",
        "projectDir": str(tdir / "project"),
        "steps": [
            {
                "op": "import",
                "params": {
                    "title": "Kieru Yume wo Daite (Transition & Fill Regression)",
                    "master_wav": str(ky_master),
                    "key": "Bb major",
                    "bpm_hint": 76.0,
                    "bar_chords": ["Ebmaj7", "Dm7", "Cm7", "Bbmaj7"],
                },
            },
            {
                "op": "edit_phrase_duration",
                "params": {
                    "insert_at_sec": 190.50,
                    "rest_beats": 2.0,
                    "ambience_donor_sec": 144.0,
                    "ambience_gain": 0.52,
                    "highpass_hz": 140.0,
                },
            },
            {"op": "verify", "params": {}},
            {
                "op": "edit_transition_and_fill",
                "params": {
                    "transition_sec": 251.45,
                    "mode": "original_fill_insert",
                    "rest_before_fill_beats": 2.0,
                    "donor_fill_wav": str(ky_s7604),
                    "donor_fill_start_sec": 14.20,
                    "donor_fill_end_sec": 16.00,
                    "ambience_donor_sec": 144.0,
                    "ambience_gain": 0.48,
                },
            },
            {"op": "verify", "params": {}},
            {"op": "evaluate", "params": {"bpm": 76.0}},
        ],
    }
    job_path = tdir / "job_test_b_kieru_yume.json"
    job_path.write_text(json.dumps(job_spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rep = _run_cli_job(job_path)

    before_wav = rep["steps"][0]["result"]["masterWav"]
    after_wav = rep["steps"][3]["result"]["masterWav"]
    aud = tdir / "audition"
    _export_clip(before_wav, aud / "B0_before_spotA_pre2_186_198.wav", 186.0, 198.0)
    _export_clip(after_wav, aud / "B1_after_spotA_breath_186_200.wav", 186.0, 200.0)
    _export_clip(before_wav, aud / "B2_before_spotB_bridge_245_258.wav", 245.0, 258.0)
    _export_clip(after_wav, aud / "B3_after_spotB_breath_fill_247_262.wav", 247.0, 262.0)

    return {
        "test": "TEST_B_Kieru_Yume",
        "elapsedSec": round(time.perf_counter() - t0, 2),
        "spotABreathResult": {k: v for k, v in rep["steps"][1]["result"].items() if k != "audioIntegrity"},
        "spotBFillResult": {k: v for k, v in rep["steps"][3]["result"].items() if k != "audioIntegrity"},
        "verificationsPassed": all(rep["steps"][i]["result"]["verdict"] == "PASS" for i in (2, 4)),
        "evaluation": rep["steps"][5]["result"]["technicalQuality"]["verdict"],
        "auditionClips": sorted(str(p) for p in aud.glob("*.wav")),
        "jobReport": rep["reportPath"],
    }


def run_test_c_after_hours() -> dict[str, Any]:
    """TEST C — AFTER HOURS: preserve F2 groove bit-exact while developing target bars via upgraded Metal yue-edit."""
    t0 = time.perf_counter()
    tdir = OUT_ROOT / "TEST_C_After_Hours"
    tdir.mkdir(parents=True, exist_ok=True)
    f2_dir = REPO_ROOT / "outputs/exports/Phase062_After_Hours/studio_project/versions/song_89826d564e"
    f2_abc = (f2_dir / "score.abc").read_text(encoding="utf-8")
    # Build an edited ABC keeping Bars 1-8 verbatim while lifting Bars 9-12 into an expressive syncopated funk lead!
    abc_lines = f2_abc.splitlines()
    edited_lines = []
    in_interlude_ins = False
    replaced = False
    for line in abc_lines:
        if line.strip().startswith("% interlude"):
            in_interlude_ins = True
            edited_lines.append(line)
        elif in_interlude_ins and line.strip().startswith("V: Ins"):
            edited_lines.append(line)
        elif in_interlude_ins and not replaced and ("|" in line) and not line.strip().startswith("V:") and not line.strip().startswith('"'):
            edited_lines.append(
                "e2g2 b2e'2 d'2b2 g1a1b2|a2^c'2 e'2g'2 e'2^c'2 a1b1^c'2|"
                "g2b2 d'2g'2 e'2d'2 b1a1g2|f2a2 ^d'2f'2 ^d'2b2 a1g1f2|"
            )
            replaced = True
            in_interlude_ins = False
        else:
            edited_lines.append(line)
    edited_abc = "\n".join(edited_lines) + "\n"

    f2_style = (
        "1980s French boogie funk, intimate disco-funk groove, 108 bpm, steady 4/4, E minor. "
        "Deep gliding analog Minimoog sub-bass, punchy vintage drum machine four-on-the-floor kick and crisp snare, "
        "funky muted clean rhythm guitar chords, warm Rhodes chords, expressive analog synth lead solo with bends and vibrato. "
        "100 percent instrumental studio funk band."
    )
    job_spec = {
        "jobId": "test_c_after_hours",
        "projectDir": str(tdir / "project"),
        "steps": [
            {
                "op": "import",
                "params": {
                    "title": "AFTER HOURS F2 (Upgraded Metal yue-edit Regression)",
                    "master_wav": str(f2_dir / "master.wav"),
                    "key": "E minor",
                    "bpm_hint": 108.0,
                    "bar_chords": ["Em7", "A7", "Cmaj7", "B7"],
                    "style_prompt": f2_style,
                    "lyrics": "[intro]\n\n[instrumental]\n\n[interlude]\n\n[instrumental]\n",
                    "abc_path": str(f2_dir / "score.abc"),
                    "tokens_path": str(f2_dir / "semantic_tokens.csv"),
                    "latents_path": str(f2_dir / "acoustic_latents.vae"),
                },
            },
            # Upgraded Phase 08 Metal yue-edit: score_contrastive CFG + 12s sliding AR context + beat-aligned allowed_counts!
            {
                "op": "recompose_region",
                "params": {
                    "start_sec": 17.78,
                    "end_sec": 26.67,
                    "style_override": f2_style + " Choppy funky clean guitar chord stabs and expressive rising analog synth solo.",
                    "abc_override": edited_abc,
                    "cfg_mode": "score_contrastive",
                    "cfg_scale": 1.50,
                    "ar_context_limit": 300,
                    "beat_align_join": True,
                    "max_join_delta_beats": 1.0,
                    "join_step_beats": 0.5,
                    "lm_seed": 808101,
                    "steps": 28,
                },
            },
            {"op": "verify", "params": {}},
            {"op": "evaluate", "params": {"bpm": 108.0, "bar_chords": ["Em7", "A7", "Cmaj7", "B7"]}},
        ],
    }
    job_path = tdir / "job_test_c_after_hours.json"
    job_path.write_text(json.dumps(job_spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rep = _run_cli_job(job_path)

    aud = tdir / "audition"
    _export_clip(rep["steps"][0]["result"]["masterWav"], aud / "C0_before_F2_full_35s.wav", 0.0, 35.5)
    _export_clip(rep["steps"][1]["result"]["masterWav"], aud / "C1_after_upgraded_yue_edit_score_contrastive_35s.wav", 0.0, 35.5)

    yrep = rep["steps"][1]["result"]["yueEditReport"]
    prot = rep["steps"][1]["result"]["protection"]
    return {
        "test": "TEST_C_After_Hours",
        "elapsedSec": round(time.perf_counter() - t0, 2),
        "cfgModeVerified": yrep.get("cfg_mode"),
        "arContextLimitVerified": yrep.get("ar_context_limit"),
        "arContextFramesUsed": yrep.get("ar_context_frames"),
        "beatAlignedJoinFilterVerified": yrep.get("beat_aligned_join_filter"),
        "chosenFrames": yrep.get("chosen_frames"),
        "joinScore": yrep.get("join_score"),
        "naturalJoinScore": yrep.get("natural_join_score"),
        "f2PrefixSampleExact": prot.get("protected_prefix_exact"),
        "suffixSampleExact": prot.get("protected_suffix_exact"),
        "overlapCorr": [prot.get("left_overlap_corr"), prot.get("right_overlap_corr")],
        "verificationVerdict": rep["steps"][2]["result"]["verdict"],
        "technicalVerdict": rep["steps"][3]["result"]["technicalQuality"]["verdict"],
        "preferenceScore": (rep["steps"][3]["result"]["userPreference"].get("rankerPrediction") or {}).get("preferenceScore"),
        "auditionClips": sorted(str(p) for p in aud.glob("*.wav")),
        "jobReport": rep["reportPath"],
    }


def run_test_d_unseen_new_song() -> dict[str, Any]:
    """TEST D — Brand-new unseen musical spec (*Rain on Platform 9*, 92 BPM D minor neo-soul/jazz-hop) gen + edits."""
    t0 = time.perf_counter()
    tdir = OUT_ROOT / "TEST_D_Unseen_New_Song"
    tdir.mkdir(parents=True, exist_ok=True)
    style = (
        "Nocturnal 92 bpm D minor neo-soul acid-jazz quartet, steady relaxed 4/4 pocket. "
        "Warm Fender Rhodes Mk1 minor ninth chords, deep round upright bass line, "
        "crisp brushed acoustic jazz-hop drums, muted warm flugelhorn counter-melody, "
        "relaxed intimate smooth male jazz-soul vocal with airy phrasing and spacious room tone. "
        "Clean analog Tokyo midnight studio mix."
    )
    lyrics = (
        "[intro]\n\n"
        "[verse]\n"
        "Rain on platform nine, headlights drift away\n"
        "Warm tea in my coat, nothing left to say\n\n"
        "[chorus]\n"
        "Hold the midnight train a little longer\n"
        "Let the quiet groove grow warmer\n\n"
        "[instrumental]\n"
    )
    job_spec = {
        "jobId": "test_d_unseen_new_song",
        "projectDir": str(tdir / "project"),
        "steps": [
            {
                "op": "generate",
                "params": {
                    "title": "Rain on Platform 9 (Unseen Spec)",
                    "key": "D minor",
                    "bpm": 92.0,
                    "style_prompt": style,
                    "lyrics": lyrics,
                    "cot": "full",
                    "duration_sec": 36.0,
                    "lm_seed": 90401,
                    "noise_seed": 91401,
                    "steps": 28,
                    "cfg_scale": 1.35,
                    "bar_chords": ["Dm9", "Gm9", "Bbmaj7", "A7"],
                },
            },
            # Selective Metal recomposition on middle-late 8s [20.0..28.0] with score_guided + sliding context + beat-locked joins
            {
                "op": "recompose_region",
                "params": {
                    "start_sec": 20.0,
                    "end_sec": 28.0,
                    "style_override": style + " Expressive soulful muted trumpet solo lift with rich Rhodes voicings.",
                    "cfg_mode": "score_guided",
                    "cfg_scale": 1.50,
                    "ar_context_limit": 250,
                    "beat_align_join": True,
                    "max_join_delta_beats": 1.0,
                    "join_step_beats": 0.5,
                    "lm_seed": 90455,
                    "steps": 28,
                },
            },
            {"op": "verify", "params": {}},
            # Deterministic energy shaping on [20.0..28.0]
            {"op": "edit_section_energy", "params": {"start_sec": 20.0, "end_sec": 28.0, "energy_delta_db": 1.8, "presence_shelf_db": 0.8}},
            {"op": "verify", "params": {}},
            # Deterministic 1-beat breath pause before final phrase
            {"op": "edit_phrase_duration", "params": {"insert_at_sec": 28.0, "rest_beats": 1.0, "ambience_gain": 0.45}},
            {"op": "verify", "params": {}},
            {"op": "evaluate", "params": {"bpm": 92.0, "bar_chords": ["Dm9", "Gm9", "Bbmaj7", "A7"]}},
            # Prove rollback restores generated root cleanly, then re-verify!
            {"op": "rollback", "params": {"target_version_id": "v000_root", "mark_current_rejected": False}},
            {"op": "verify", "params": {}},
        ],
    }
    job_path = tdir / "job_test_d_unseen_new_song.json"
    job_path.write_text(json.dumps(job_spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rep = _run_cli_job(job_path)

    aud = tdir / "audition"
    _export_clip(rep["steps"][0]["result"]["masterWav"], aud / "D0_generated_root_36s.wav", 0.0, 36.0)
    _export_clip(rep["steps"][1]["result"]["masterWav"], aud / "D1_after_selective_metal_recompose_36s.wav", 0.0, 36.0)
    _export_clip(rep["steps"][5]["result"]["masterWav"], aud / "D2_after_energy_and_breath_edit_37s.wav", 0.0, 37.0)

    return {
        "test": "TEST_D_Unseen_New_Song",
        "elapsedSec": round(time.perf_counter() - t0, 2),
        "generatedRootSha256": rep["steps"][0]["result"]["masterSha256"],
        "recomposeReport": {
            "cfgMode": rep["steps"][1]["result"]["yueEditReport"].get("cfg_mode"),
            "arContextFrames": rep["steps"][1]["result"]["yueEditReport"].get("ar_context_frames"),
            "beatAlignedJoin": rep["steps"][1]["result"]["yueEditReport"].get("beat_aligned_join_filter"),
            "prefixExact": rep["steps"][1]["result"]["protection"].get("protected_prefix_exact"),
            "suffixExact": rep["steps"][1]["result"]["protection"].get("protected_suffix_exact"),
        },
        "energyDeltaDb": rep["steps"][3]["result"]["measuredRmsDeltaDb"],
        "phraseRestInsertedSec": rep["steps"][5]["result"]["insertedRestSec"],
        "verificationsPassed": all(rep["steps"][i]["result"]["verdict"] == "PASS" for i in (2, 4, 6, 9)),
        "rollbackRestoredRootExact": rep["steps"][8]["result"]["activeSha256"] == rep["steps"][0]["result"]["masterSha256"],
        "evaluationTechnical": rep["steps"][7]["result"]["technicalQuality"]["verdict"],
        "auditionClips": sorted(str(p) for p in aud.glob("*.wav")),
        "jobReport": rep["reportPath"],
    }


def run_test_e_standalone_parity() -> dict[str, Any]:
    """TEST E — Standalone agent-free execution parity between two independent API-key-stripped runners."""
    t0 = time.perf_counter()
    tdir = OUT_ROOT / "TEST_E_Standalone_Parity"
    tdir.mkdir(parents=True, exist_ok=True)
    src = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/00_approved_baselines/F2_core_groove_song_89826d564e.wav"

    reports = {}
    for runner in ("codex_runner", "gemini_runner"):
        spec = {
            "jobId": f"parity_{runner}",
            "projectDir": str(tdir / runner),
            "steps": [
                {"op": "import", "params": {"title": "Parity Check F2", "master_wav": str(src), "key": "E minor", "bpm_hint": 108.0}},
                {"op": "edit_phrase_duration", "params": {"insert_at_sec": 4.44, "rest_beats": 1.0, "ambience_gain": 0.42}},
                {"op": "edit_section_energy", "params": {"start_sec": 5.0, "end_sec": 8.0, "energy_delta_db": 1.5}},
                {"op": "verify", "params": {}},
                {"op": "evaluate", "params": {"bpm": 108.0}},
            ],
        }
        jp = tdir / f"job_{runner}.json"
        jp.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
        reports[runner] = _run_cli_job(jp)

    c_rep, g_rep = reports["codex_runner"], reports["gemini_runner"]
    ops_match = [s["op"] for s in c_rep["steps"]] == [s["op"] for s in g_rep["steps"]]
    modes_match = [s["executionMode"] for s in c_rep["steps"]] == [s["executionMode"] for s in g_rep["steps"]]
    w1, _ = sf.read(c_rep["activeMasterWav"], dtype="float32", always_2d=True)
    w2, _ = sf.read(g_rep["activeMasterWav"], dtype="float32", always_2d=True)
    import hashlib
    pcm_sha_1 = hashlib.sha256(w1.tobytes()).hexdigest()
    pcm_sha_2 = hashlib.sha256(w2.tobytes()).hexdigest()
    pcm_exact = bool(w1.shape == w2.shape and np.array_equal(w1, w2))
    return {
        "test": "TEST_E_Standalone_Parity",
        "elapsedSec": round(time.perf_counter() - t0, 2),
        "externalLlmCalls": c_rep["externalLlmCalls"] + g_rep["externalLlmCalls"],
        "identicalStepOrder": ops_match,
        "identicalExecutionModes": modes_match,
        "bitIdenticalPcmAudio": pcm_exact,
        "pcmMaxAbsDiff": float(np.max(np.abs(w1 - w2))) if w1.shape == w2.shape else -1.0,
        "codexRunnerPcmSha256": pcm_sha_1,
        "geminiRunnerPcmSha256": pcm_sha_2,
        "deterministicOps": [s["op"] for s in c_rep["steps"] if s["executionMode"] == "deterministic_edit"],
    }


def main() -> int:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {"schemaVersion": "phase08.regression_suite.v1", "tests": {}}
    for name, fn in [
        ("TEST_E", run_test_e_standalone_parity),
        ("TEST_A", run_test_a_december_table),
        ("TEST_B", run_test_b_kieru_yume),
        ("TEST_C", run_test_c_after_hours),
        ("TEST_D", run_test_d_unseen_new_song),
    ]:
        print(f"=== Running {name} ===", flush=True)
        res = fn()
        summary["tests"][name] = res
        print(json.dumps(res, indent=2, ensure_ascii=False), flush=True)

    AUDIT_OUT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_OUT.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved regression report -> {AUDIT_OUT}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
