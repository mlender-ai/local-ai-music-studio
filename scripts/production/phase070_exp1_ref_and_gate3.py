"""Phase 03.5 Reference-to-Generation Benchmark & Phase 10 Gate 3 (Groove & Reference Fidelity).

Compares across 2 independent seeds (7101, 7102) under identical 108 BPM / E minor (Em9-A13-Cmaj9-B9)
composition constraints (~27s = 12 bars):
  A. Generic text prompt (`cot="off"`, no Reference Intelligence V2 DNA, no ABC)
  B. Structured Music DNA + 2-voice ABC compiled from Reference Intelligence V2 (`cot="full"`)
  C. YuE2-native F2 semantic-token continuation (`source_tokens` from F2's first 8.89s pure groove +
     Reference V2 Music DNA + ABC, `cot="full"`) — explicitly labeled as YuE2-native semantic
     continuation (NOT external reference-WAV audio conditioning!).

Audits every generated clip individually via `audit_score_compliance()` + `evaluate_production_quality_gate_v2()`
and exports lightweight 22050 Hz / 64 kbps MP3s for direct ear listening.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    ReferenceFeatureMap,
    ReferenceSourceContribution,
    audit_score_compliance,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
)

F2_DIR = REPO_ROOT / "outputs/exports/Phase062_After_Hours/studio_project/versions/song_89826d564e"
OUT_BENCH = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/01_ref_benchmark_phase035"
OUT_GATE3 = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/02_gate3_groove_ref_candidates"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_exp1_ref_gate3")
OUT_BENCH.mkdir(parents=True, exist_ok=True)
OUT_GATE3.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

BPM = 108.0
BAR_SEC = 4.0 * 60.0 / BPM
CHORDS_12 = ["Em9", "A13", "Cmaj9", "B9"] * 3

# 12-bar 2-voice native ABC matching F2's exact Em7-A7-Cmaj7-B7 bass/funk motif + sticky guitar & keys space
REF_V2_ABC_12 = """X:1
T:AFTER HOURS Groove Reference Benchmark
M:4/4
L:1/16
Q:1/4=108
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Em
% intro
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% main_groove
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2g2 e2d2 B1G1E2|A2z1^c1 z2e2 g2e2 ^c1B1A2|c2z1e1 z2g2 b2g2 e1d1c2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% groove_variation
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
z2g2 e2z1d1 B2e2 g2a2|z2^c'2 a2z1g1 e2a2 ^c'2a2|z2b2 g2z1e1 c2g2 b2g2|z2a2 f2z1^d1 B2f2 a1g1f2|
"""

LYRICS_INST = "[intro]\n\n[instrumental]\n\n[interlude]\n"


def _to_mp3(wav: Path, mp3: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(wav), "-ar", "22050", "-b:a", "64k", str(mp3), "-loglevel", "error"],
        check=True,
    )


def main() -> None:
    f2_tokens = (F2_DIR / "semantic_tokens.csv").read_text().strip()
    f2_wav = F2_DIR / "master.wav"

    fmap = ReferenceFeatureMap(
        project_name="AFTER HOURS",
        target_bpm=BPM,
        target_key="E minor",
        chord_progression=["Em9", "A13", "Cmaj9", "B9"],
        sources=[
            ReferenceSourceContribution("core_f2", "F2 Core Groove", "core_identity", ["tight analog linn-style drum pocket", "deep punchy analog synth bass"], [], ["ALL"], priority=1),
            ReferenceSourceContribution("ref_dr_fonk", "DR. Fonk", "groove_solo_reference", ["deep sub-bass pocket", "syncopated funk clavinet and analog synth"], ["violin"], ["ALL"], priority=2),
            ReferenceSourceContribution("ref_fabulous_kisses", "Fabulous Kisses", "vocal_texture_reference", ["sticky wah-funk rhythm guitar", "light conga shaker percussion", "warm studio room space"], ["competing drum break"], ["ALL"], priority=2),
        ],
        conflict_resolution_rules=["Instrumental groove only; no lead vocal; sticky guitar & light percussion sit cleanly around drums+bass."],
    )
    compiled_style = fmap.compile_section_prompt(
        "Main Groove",
        base_genre_tags="1980s french boogie funk, modern disco soul, warm analog studio",
        vocal_mode="instrumental, no vocals",
        extra_focus="rhodes electric piano, tight pocket, zero strings, zero violin",
    )["styleTags"]

    generic_style = "1980s french boogie funk, 108 bpm, E minor, instrumental"

    seeds = [7101, 7102]
    results: list[dict[str, Any]] = []

    conditions = [
        ("A_generic_text", generic_style, "", "off", "", 0.0, -1.0, None),
        ("B_ref_v2_dna_abc", compiled_style, REF_V2_ABC_12, "full", "", 0.0, -1.0, None),
        ("C_f2_semantic_cont_ref_v2", compiled_style, REF_V2_ABC_12, "full", f2_tokens, 0.0, round(4 * BAR_SEC, 3), f2_wav),
    ]

    for cond_name, style, abc, cot, src_tok, s_start, s_end, p_wav in conditions:
        for sd in seeds:
            run_id = f"{cond_name}_s{sd}"
            print(f"\n>>> Running {run_id} (cot={cot}, cont={bool(src_tok)})...", flush=True)
            art = run_yue2_native_generation(
                run_id=run_id,
                out_dir=OUT_BENCH,
                style=style,
                lyrics=LYRICS_INST,
                abc=abc,
                cot=cot,
                duration_sec=27.0,
                lm_seed=sd,
                seed=sd + 1000,
                steps=32,
                source_tokens_csv=src_tok,
                source_start_sec=s_start,
                source_end_sec=s_end,
                parent_run_id="F2_song_89826d564e" if src_tok else None,
                parent_wav_for_exact_prefix=p_wav,
            )
            wav_p = Path(art.wav_path)
            _to_mp3(wav_p, AUD_DIR / f"{run_id}.mp3")

            arr, sr = sf.read(str(wav_p), dtype="float64", always_2d=True)
            comp = audit_score_compliance(
                arr, sr,
                planned_bpm=BPM,
                planned_bar_chords=CHORDS_12,
                planned_duration_sec=round(12 * BAR_SEC, 2),
                requested_instruments=["drums", "bass", "guitar", "rhodes", "percussion"],
                vocal_expected=False,
                start_offset_sec=0.10,
                run_panns=True,
            )
            qg = evaluate_production_quality_gate_v2(
                wav_p,
                expected_bpm=BPM,
                bar_chords=CHORDS_12,
                start_offset_sec=0.10,
                is_full_mix=True,
                instrumental_only=True,
                user_approved=None,
            )
            row = {
                "runId": run_id,
                "condition": cond_name,
                "seed": sd,
                "conditioningHonesty": (
                    "yue2_native_semantic_token_continuation_from_F2_NOT_external_ref_audio"
                    if src_tok else ("structured_ref_v2_dna_plus_abc" if abc else "generic_text_only")
                ),
                "artifact": art.to_dict(),
                "scoreCompliance": comp,
                "qualityGateV2": {
                    "overallStatus": qg["overallStatus"],
                    "technicalGatesPassed": qg["technicalGatesPassed"],
                    "audioIntegrity": qg["pillars"]["audioIntegrity"]["status"],
                    "harmonicIntegrity": qg["pillars"]["harmonicIntegrity"]["status"],
                },
            }
            results.append(row)
            print(
                f"  DONE {run_id}: dur={art.duration_sec}s elapsed={art.elapsed_sec}s rss={art.peak_rss_mb}MB "
                f"bpm={comp['measuredBpm']} (err={comp['bpmError']}) "
                f"harmAvoid={comp['harmonicContext']['meanAvoidClashPct']}% "
                f"mirChordRoot={comp['mirEvalChordScores'].get('root')} "
                f"vocProb={comp['observedVocalProb']} "
                f"prefixExact={art.prefix_pcm_exact} techPass={qg['technicalGatesPassed']}",
                flush=True,
            )

    # Copy top <=3 Gate 3 candidates (B & C candidates that passed technical gates) into OUT_GATE3
    gate3_selected = []
    for r in results:
        if r["condition"] in ("B_ref_v2_dna_abc", "C_f2_semantic_cont_ref_v2") and r["qualityGateV2"]["technicalGatesPassed"]:
            if len(gate3_selected) < 3:
                src_w = Path(r["artifact"]["wav_path"])
                dst_w = OUT_GATE3 / f"gate3_{r['runId']}.wav"
                dst_w.write_bytes(src_w.read_bytes())
                gate3_selected.append(r["runId"])

    report = {
        "experiment": "Phase 03.5 Reference-to-Generation Multi-Seed Benchmark & Gate 3",
        "compiledRefV2Style": compiled_style,
        "genericStyle": generic_style,
        "gate3SelectedCandidates": gate3_selected,
        "runs": results,
    }
    (OUT_BENCH / "phase035_benchmark_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print("\n=== BENCHMARK COMPLETE ===", flush=True)
    print("Gate 3 shortlisted candidates:", gate3_selected, flush=True)


if __name__ == "__main__":
    main()
