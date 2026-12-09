#!/usr/bin/env python3
"""Phase 07 v7b Hop 1 — Exact 24-bar F2+V1+Ch1 Alignment ->
Calm Deadpan Rap Verse 2 (8 bars, 100% verbatim) ->
Crisp Chorus-Only Vocoder Chorus 2 -> Clean Modulated Bridge!

Fixes the two root causes identified in v7_s9961:
  1. Exact 24-bar ABC prefix (4 intro + 12 verse1 + 8 chorus1 = 53.33s) aligned to
     s9951 anchor=53.20s (previously 20 bars, which caused YuE2 to truncate V2 lines 3-4!).
  2. Clean single-line ABC everywhere (ZERO `[E2G2B2]` chord brackets that suppressed YuE2).
  3. 8 FULL bars of relaxed, low-pitched, deadpan conversational 8th-note ABC for Verse 2
     so ALL 4 lines ("Driving fast... still like a trap") land cleanly & calmly ("담담하게 랩"),
     with ZERO vocoder on verses/bridge and ZERO "yeah-yeah" ad-libs!
  4. Tasteful crisp vintage vocoder harmony layered STRICTLY on Chorus 2 hook ("You and I").
  5. Tight 8-bar modulated Bridge (Am7->D7->Gmaj7->Cmaj7->Am7->F#m7->B7) + 2-bar clean
     instrumental transition fill for a spotless zero-vocal Hop 2 seam into the 2:00+ Band Solo!

Runs 2 seeds (`s9971`, `s9972`) and slices MP3s for direct ear audition before Hop 2.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    audit_audio_dynamic_arc,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

PROOF1_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/16_v7_f2_clean_rapv2_proof1"
OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/18_v7b_hop1_rapv2_ch2_bridge"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v7b_hop1")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

ANCHOR_SEC = 53.20  # Exact zero-vocal beat-1 downbeat of bar 25 right after s9951 Chorus 1!
BPM = 108.0

# Positive-only clean prompt laser-focused on Hop 1 sections ONLY (Rap V2 + Chorus-Only Vocoder Ch2 + Clean Bridge):
STYLE_V7B_HOP1 = (
    "1980s french boogie funk, sleek modern disco soul, dabeull and parcels style, 108 bpm, E minor, "
    "tight continuous groove preserving the exact 108 bpm Em9-A13-Cmaj9-B9 synth bassline and crisp dry drum pocket, "
    "cool calm understated deadpan spoken-word hip-hop rap delivery in verse 2 with relaxed dry low-pitched conversational flow and clean diction, "
    "crisp vintage 1980s vocoder harmony layered strictly on the chorus 2 hook only while the lead sings cleanly and melodically, "
    "bright funky clean muted electric rhythm guitar chords and warm rhodes electric piano chord comping entering in chorus 2, "
    "stripped atmospheric modulated rhodes and claps bridge with restrained poised clean male vocal building cleanly into a punchy native drum fill, "
    "polished Parisian analog studio mix"
)

# EXACT 50-BAR ABC (111.1s @ 108 BPM):
# - Bars  1..4  (4 bars): Exact F2 Intro
# - Bars  5..16 (12 bars): Exact s9951 Verse 1 span (2-bar breath + 10-bar Verse 1)
# - Bars 17..24 (8 bars): Exact s9951 Chorus 1 span
#   --> PREFIX TOTAL = 24 BARS = 53.33s == ANCHOR_SEC (53.20s)!
# - Bars 25..32 (8 bars): Calm deadpan conversational Rap V2 (2 bars per line -> ALL 4 lines!)
# - Bars 33..40 (8 bars): Crisp Chorus-Only Vocoder Chorus 2 (octave hook contrast!)
# - Bars 41..48 (8 bars): Tight Modulated Stripped Bridge (Am7->D7->Gmaj7->Cmaj7->Am7->F#m7->B7)
# - Bars 49..50 (2 bars): Clean zero-vocal Bridge->Solo transition fill (single-line, NO brackets!)
ABC_V7B_HOP1_50 = """X:1
T:AFTER HOURS v7b Hop 1 (24-bar F2+V1+Ch1 -> Calm Rap V2 -> Vocoder Ch2 -> Bridge)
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
% verse
V: Vocal
"Em7"z8 B4z4|"A7"z16|"Cmaj7"z2B2d2e2 d2B2 G2B2|"B7"A4z4 E2G2 A2B2|
V: Ins
Z4|
V: Vocal
"Em7"z2G2B2d2 e2d2 B2G2|"A7"F6A2 B4z4|"Cmaj7"z2B2d2e2 g2e2 d2B2|"B7"^c4z2B2 A2G2 E4|
V: Ins
Z4|
V: Vocal
"Em7"z2G2B2d2 e2d2 B2G2|"A7"A4z4 E2G2 A2B2|"Cmaj7"z2G2B2d2 e2d2 B2G2|"B7"F4B4 z8|
V: Ins
Z4|
% chorus
V: Vocal
"Em7"B4g6e2 d2B2|"A7"A4z2G2 A2B2 ^c2A2|"Cmaj7"g6e2 d2B2 G4|"B7"F4B4 ^d4z4|
V: Ins
Z4|
V: Vocal
"Em7"B4g6e2 d2B2|"A7"A4z2A2 B2^c2 e2^c2|"Cmaj7"e2d2B2G2 B2d2 e2d2|"B7"B6A2 F4z4|
V: Ins
Z4|
% verse_2_calm_rap
V: Vocal
"Em7"z2E2 G2G2 B2G2 E2z2|"A7"z2E2 G2A2 G2E2 z4|"Cmaj7"z2E2 G2G2 B2G2 E2G2|"B7"F2F2 G2F2 E2z6|
V: Ins
Z4|
V: Vocal
"Em7"z2E2 G2B2 B2G2 E2z2|"A7"z2A2 G2E2 G2E2 z4|"Cmaj7"z2G2 G2B2 G2E2 G2z2|"B7"z2F2 F2A2 F2E2 z4|
V: Ins
Z4|
% chorus_2_vocoder
V: Vocal
"Em7"B4b6g2 e2d2|"A7"e4z2d2 e2g2 a2e2|"Cmaj7"g6e2 d2B2 G4|"B7"F4B4 ^d4z4|
V: Ins
Z4|
V: Vocal
"Em7"B4b6g2 e2d2|"A7"e4z2e2 g2a2 g2e2|"Cmaj7"e2d2B2G2 B2d2 e2g2|"B7"f6^d2 B4z4|
V: Ins
Z4|
% bridge_clean_modulated
V: Vocal
"Am7"z2c2e2g2 e4d2c2|"D7"d4z2A2 c2d2 f2d2|"Gmaj7"z2B2d2g2 d4B2G2|"Cmaj7"e4z4 G2B2 d2e2|
V: Ins
Z4|
V: Vocal
"Am7"z2c2e2g2 a4g2e2|"F#m7"f4z2^c2 e2f2 a4|"B7"b6a2 f4^d4|"B7"f4^d4 B4z4|
V: Ins
Z4|
% bridge_fill_to_solo
V: Vocal
"B7"z16|"B7"z16|
V: Ins
z4 B2^d2 f2a2 b4|b2a2 f2^d2 B4 z4|
"""

# Exact user lyrics verbatim — ZERO "yeah-yeah" / "oh yeah" ad-libs!
LYRICS_HOP1_A = """[intro]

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

[rap]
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
There was a time we were like such a chain
No love or tenderness
Good to tell that infatuation fade

[instrumental]
"""


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    windows = [
        ("48_86s", 48.0, min(38.0, max(1.0, dur - 48.0))),
        ("82_end", 82.0, max(1.0, dur - 82.0)),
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
    ph = validate_yue2_style_prompt(STYLE_V7B_HOP1)
    assert ph["safeForYue2"], f"Prompt blocked: {ph}"
    print("[Pre-Flight] v7b Hop 1 prompt passed hygiene!", flush=True)

    parent_wav = PROOF1_DIR / "v7_f2_clean_rapv2_proof1_s9951.wav"
    parent_tok = (PROOF1_DIR / "v7_f2_clean_rapv2_proof1_s9951_tokens.csv").read_text().strip()
    ch = ["Em9", "A13", "Cmaj9", "B9"]
    br = ["Am9", "D13", "Gmaj9", "Cmaj9", "Am9", "F#m7", "B7", "B7"]
    chords_50 = ch * 10 + br + ["B7", "B7"]

    results = []
    for rid, sd in [
        ("v7b_hop1_s9971", 9971),
        ("v7b_hop1_s9972", 9972),
    ]:
        print(f"\n>>> Running {rid} (SAMPLE-EXACT s9951 anchor={ANCHOR_SEC}s [24 bars] -> 122.0s, cot=full)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=STYLE_V7B_HOP1,
            lyrics=LYRICS_HOP1_A,
            abc=ABC_V7B_HOP1_50,
            cot="full",
            duration_sec=122.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            source_tokens_csv=parent_tok,
            source_start_sec=0.0,
            source_end_sec=ANCHOR_SEC,
            parent_run_id="v7_f2_clean_rapv2_proof1_s9951",
            parent_wav_for_exact_prefix=parent_wav,
            timeout_sec=900,
        )
        wav_p = Path(art.wav_path)
        mp3s = make_slices(wav_p, rid)
        a_out, sr = sf.read(str(wav_p), dtype="float64", always_2d=True)
        dur = len(a_out) / float(sr)
        qg = evaluate_production_quality_gate_v2(
            wav_p, expected_bpm=BPM, bar_chords=chords_50, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            a_out, sr,
            {
                "f2_intro": (0.1, 8.9),
                "verse1": (8.9, 35.5),
                "chorus1": (35.5, 53.2),
                "verse2_calm_rap": (53.2, min(71.1, dur - 1.0)),
                "chorus2_vocoder": (min(71.1, dur - 2.0), min(88.9, dur - 0.5)),
                "bridge": (min(88.9, dur - 2.0), min(106.7, dur - 0.5)),
            },
        )
        results.append({
            "runId": rid,
            "artifact": art.to_dict(),
            "auditionMp3s": mp3s,
            "qualityGateV2": qg,
            "dynamicArc": dyn,
        })
        print(
            f"  DONE {rid}: dur={art.duration_sec}s elapsed={art.elapsed_sec}s prefixExact={art.prefix_pcm_exact} "
            f"stop={art.stop_reason} audioInt={qg['pillars']['audioIntegrity']['status']} "
            f"harmAvoid={qg['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}% "
            f"dynRange={dyn['sectionRmsRangeDb']}dB",
            flush=True,
        )

    (OUT_DIR / "v7b_hop1_report.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print("\n=== V7B HOP 1 COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
