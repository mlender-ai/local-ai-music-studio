#!/usr/bin/env python3
"""Phase 07 v4 — Hop 1: Full Vocal Body Continuation from Ear-Approved Proof 1 B (0:00..53.48s).

Preserves the breathtaking 0:00..53.48s of `v4_proof1_B_yue2_cot_112_s9102` (trimmed cleanly
by -1.3 dB so raw peak <= -1.0 dBFS with zero clipping) SAMPLE-EXACT, then continues cleanly
through:
  - Short funky instrumental turnaround (4 bars)
  - Verse 2 ("Driving fast in the middle of the night...") with groovier syncopated bounce
  - Chorus 2 ("You and I..." — exact midpoint with soaring vocoder-choir hook!)
  - Dreamy stripped Rhodes + wide stacked vocal harmony Bridge ("Oh... ah...")
  - Explosive Final Chorus Climax ("You and I...") ending cleanly around ~2:20-2:24,
    setting up Hop 2's dedicated 2:24-style authentic French boogie-funk band session!

Tests 2 complementary continuation modes side-by-side so we audition BOTH by ear:
  - Hop1_A (`s9201`, `cot="full"`): Extends `v4_proof1_B`'s OWN self-composed idiomatic ABC
    (keeping exact 0..53.48s prefix lines 1..39 + `V: Ins = Z4|` during vocals!).
  - Hop1_B (`s9202`, `abc=""`): Pure semantic-token acoustic continuation from `0..53.48s`
    letting YuE2's acoustic backbone flow freely into Verse 2, Chorus 2, Bridge, Final Chorus!
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    audit_audio_dynamic_arc,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

PROOF1_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/08_v4_you_and_i_proof1"
HOP1_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/09_v4_you_and_i_hop1_vocal_body"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v4_hop1")
HOP1_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

ANCHOR_SEC = 53.48  # Exact millisecond right after Chorus 1 Cycle 1 ("didn't work out") ends cleanly!

STYLE_HOP1 = (
    "1980s french boogie funk, lush electro-soul R&B, dabeull and chromeo style, 110 bpm, E minor, "
    "catchy deeply melodic soulful male R&B lead vocal with effortless emotional phrasing and warm vibrato, "
    "soaring held octave hook notes on every chorus wrapped in dreamy wide stacked vocal harmonies and vintage vocoder shimmer, "
    "groovier rhythmic syncopated bounce in verse 2, stripped dreamy rhodes and floating stacked vocal harmony breakdown bridge "
    "building into an explosive soaring final chorus climax with soulful falsetto ad-libs, "
    "generous breathing space between vocal phrases, punchy dry 80s linn drums with tight clap backbeat, "
    "deep slapping analog minimoog synth bass pocket, glossy rhodes electric piano, clean tight muted funk rhythm guitar, "
    "warm polished Parisian analog studio mix"
)

LYRICS_HOP1 = """[intro]

[verse]
Every night I cannot help wondering
Where you at, who you with, should I have stayed?
There was a time we were like such a chain
Good to tell that infatuation fade

[chorus]
You and I
Yeah, we were such a mess
No love or tenderness
You and I
Yeah, we made it such a mess
That the reason it didn't work out

[interlude]

[verse]
Driving fast in the middle of the night
I take the thrill we used to share in the past
Would you care if something turned bad?
You know me, it was still like a trap

[chorus]
You and I
Yeah, we were such a mess
No love or tenderness
You and I
Yeah we made it such a mess
That the reason it didn't work out

[bridge]
Oh, yeah, oh
Ah, ah, ooh
No love or tenderness
Oh, yeah

[chorus]
You and I
Yeah we were such a mess
No love or tenderness
You and I
Yeah we made it such a mess
That the reason it didn't work out
"""

# Exact lines 1..39 of v4_proof1_B_yue2_cot_112_s9102_score.abc (0:00..53.48s)
# extended in YuE2's EXACT idiomatic native grammar (V: Ins = Z4| during vocals!).
ABC_HOP1_EXTENDED = """X:1
T:
M:4/4
L:1/16
Q:1/4=110
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Em
% intro
V: Vocal
z12"Am7"z4|"Am7"z16|"Am7"z16|"Em7"z16|
V: Ins
z12G2A2|B4G4E4B3A-|A2z8E2GA2F-|F3zD4B,4F3E-|
V: Vocal
"Em7"z16|"Am7"z16|"Am7"z16|"Em7"z16|
V: Ins
E3z3DEG2E2GA2B-|B3zG4E4B3A-|A3z6zE2GA2F-|F3zD4B,4F3E|
V: Vocal
"Em7"z16|
V: Ins
z6DEG2E2GA2B|
% verse
V: Vocal
"Am7"z4B2c2B2A2A2G2|"Am7"G4z4E2G2A4|"Em7"z4B2c2B2z2A2G2|"Em7"G4z2D2E3G3A2|
V: Ins
Z4|
V: Vocal
"Am7"z2B2B2c2d4A2G2|"Am7"G4z4E3G3A2-|"Em7"A2z2B2c2B2z2A2G2|"Em7"G4G4A3B3B2|
V: Ins
Z4|
% chorus
V: Vocal
"Am7"A4b8g3g-|"Am7"gz4zB2d2e2g2af-|"Em7"fz8z3f3f-|"Em7"fz4zd2e3B3A2|
V: Ins
Z4|
V: Vocal
"Am7"G4b8g3g-|"Am7"gz4zBBd2e2g2af-|"Em7"fz8z3d2e2|"Em7"g2f2e2d2d3e3B2|
V: Ins
Z4|
% interlude
V: Vocal
"Am7"z16|"Am7"z16|"Em7"z16|"Em7"z16|
V: Ins
B4G4E4B3A-|A2z8E2GA2F-|F3zD4B,4F3E-|E3z3DEG2E2GA2B|
% verse
V: Vocal
"Am7"z2B2c2B2A2G2E2G2|"Am7"A4z2G2E2G2A2B2|"Em7"z2B2c2B2A2G2E2D2|"Em7"E6z2D2E2G2A2|
V: Ins
Z4|
V: Vocal
"Am7"z2B2d2c2B2A2G2A2|"Am7"G4z4E2G2B2A2|"Em7"z2B2c2B2A2G2E2G2|"Em7"B6A2G4z4|
V: Ins
Z4|
% chorus
V: Vocal
"Am7"A4b8g3g-|"Am7"gz4zB2d2e2g2af-|"Em7"fz8z3f3f-|"Em7"fz4zd2e3B3A2|
V: Ins
Z4|
V: Vocal
"Am7"G4b8g3g-|"Am7"gz4zBBd2e2g2af-|"Em7"fz8z3d2e2|"Em7"g2f2e2d2d3e3B2|
V: Ins
Z4|
% bridge
V: Vocal
"Cmaj7"e8d4B4|"Bm7"d8B4A4|"Am7"c8B4A4|"B7"B12z4|
V: Ins
Z4|
V: Vocal
"Cmaj7"g8e4d4|"Bm7"f8d4B4|"Am7"e8g4a4|"B7"b12z4|
V: Ins
Z4|
% chorus
V: Vocal
"Am7"A4b8g3g-|"Am7"gz4zB2d2e2g2af-|"Em7"fz8z3f3f-|"Em7"fz4zd2e3B3A2|
V: Ins
Z4|
V: Vocal
"Am7"G4b8g3g-|"Am7"gz4zBBd2e2g2af-|"Em7"fz8z3d2e2|"Em7"g2f2e2d2d3e3B2|
V: Ins
Z4|
"""


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    # Slice from 48s (right across splice!) in 36s chunks so we hear every transition + entire new body!
    windows = [
        ("48_86s", 48.0, min(38.0, max(1.0, dur - 48.0))),
        ("82_122s", 82.0, min(40.0, max(1.0, dur - 82.0))),
        ("118_end", 118.0, max(1.0, dur - 118.0)),
    ]
    for tag, ss, ln in windows:
        if ss >= dur - 0.5:
            continue
        mp3 = AUD_DIR / f"{prefix}_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
    return out


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_HOP1)
    assert ph["safeForYue2"], f"Prompt failed hygiene: {ph}"
    print("[Pre-Flight] Hop 1 prompt passed hygiene!", flush=True)

    # 1. Prepare clean headroom-safe anchor from Proof 1 B (-1.3 dB gain trim -> peak <= -1.0 dBFS, zero distortion!)
    src_wav = PROOF1_DIR / "v4_proof1_B_yue2_cot_112_s9102.wav"
    src_tok = (PROOF1_DIR / "v4_proof1_B_yue2_cot_112_s9102_tokens.csv").read_text().strip()
    clean_anchor_wav = HOP1_DIR / "v4_proof1_B_headroom_clean_anchor.wav"
    arr, sr = sf.read(str(src_wav), dtype="float64", always_2d=True)
    pk = float(np.max(np.abs(arr)))
    gain = min(1.0, 0.885 / max(pk, 1e-9))
    sf.write(str(clean_anchor_wav), (arr * gain).astype(np.float32), sr, format="WAV", subtype="FLOAT")
    print(f"[Anchor] Trimmed Proof 1 B peak {pk:.4f} -> {pk*gain:.4f} ({20*np.log10(gain):.2f} dB) at {clean_anchor_wav}", flush=True)

    runs = [
        {"run_id": "v4_hop1_A_extended_abc_s9201", "abc": ABC_HOP1_EXTENDED, "cot": "full", "lm_seed": 9201, "seed": 10201},
        {"run_id": "v4_hop1_B_pure_tokens_s9202", "abc": "", "cot": "off", "lm_seed": 9202, "seed": 10202},
    ]

    chords_eval = ["Am7", "Am7", "Em7", "Em7"] * 18
    report = []
    for cfg in runs:
        rid = cfg["run_id"]
        print(f"\n>>> Running {rid} (anchor={ANCHOR_SEC}s -> 150.0s, cot={cfg['cot']})...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=HOP1_DIR,
            style=STYLE_HOP1,
            lyrics=LYRICS_HOP1,
            abc=cfg["abc"],
            cot=cfg["cot"],
            duration_sec=150.0,
            lm_seed=cfg["lm_seed"],
            seed=cfg["seed"],
            steps=32,
            source_tokens_csv=src_tok,
            source_start_sec=0.0,
            source_end_sec=ANCHOR_SEC,
            parent_run_id="v4_proof1_B_yue2_cot_112_s9102",
            parent_wav_for_exact_prefix=clean_anchor_wav,
            timeout_sec=1200,
        )
        wav_p = Path(art.wav_path)
        mp3s = make_slices(wav_p, rid)
        a_out, sr_out = sf.read(str(wav_p), dtype="float64", always_2d=True)
        dur = len(a_out) / float(sr_out)
        qg = evaluate_production_quality_gate_v2(
            wav_p, expected_bpm=110.0, bar_chords=chords_eval, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            a_out, sr_out,
            {
                "intro": (0.1, 18.5),
                "verse1": (18.5, 36.0),
                "chorus1": (36.0, 53.5),
                "verse2": (60.0, min(84.0, dur - 1.0)),
                "chorus2": (min(84.0, dur - 2.0), min(106.0, dur - 1.0)),
                "bridge": (min(106.0, dur - 2.0), min(124.0, dur - 1.0)),
                "final_ch": (min(124.0, dur - 2.0), dur - 0.5),
            },
        )
        rec = {
            "runId": rid,
            "artifact": art.to_dict(),
            "auditionMp3s": mp3s,
            "qualityGateV2": qg,
            "dynamicArc": dyn,
        }
        report.append(rec)
        print(
            f"  DONE {rid}: dur={art.duration_sec}s elapsed={art.elapsed_sec}s prefixExact={art.prefix_pcm_exact} "
            f"stop={art.stop_reason} audioInt={qg['pillars']['audioIntegrity']['status']} "
            f"harmAvoid={qg['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}% "
            f"dynRange={dyn['sectionRmsRangeDb']}dB",
            flush=True,
        )

    out_json = HOP1_DIR / "v4_hop1_report.json"
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\n=== V4 HOP 1 COMPLETE: {out_json} ===", flush=True)


if __name__ == "__main__":
    main()
