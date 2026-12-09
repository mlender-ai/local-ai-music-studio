#!/usr/bin/env python3
"""Phase 07 v7b Hop 2 — Sample-Exact Continuation from Ear-Approved `v7b_hop1_s9971` (0:00..108.84s = 49 bars):
  - 0:00..0:09  Sample-Exact F2 Intro (108 BPM, Em9-A13-Cmaj9-B9)
  - 0:09..0:53  Clean Restrained Verse 1 + Clean Melodic Chorus 1 (ZERO excess ad-libs!)
  - 0:53..1:12  Cool Calm Deadpan Spoken Rap Verse 2 (100% verbatim all 4 lines!)
  - 1:12..1:30  Crisp Chorus-Only Vocoder Chorus 2
  - 1:30..1:49  Clean Modulated Stripped Bridge + 1-bar F2 Groove Launchpad (ZERO vocal bleed!)
  --- HOP 2 STARTS SAMPLE-EXACT AT 108.84s (EXACT BAR 49.00, 2.3s BEFORE HOP 1 EOS!) ---
  - 1:49..2:16  12-BAR POLYPHONIC FULL-BAND FUNK SOLO SESSION:
                Bright funky clean electric rhythm guitar chords & choppy 16th strums +
                Lush polyphonic Fender Rhodes & Juno/Oberheim analog synth brass chord stabs +
                Expressive rising pitch-bent analog Minimoog synth lead (CLEAN single-line V: Ins ABC, ZERO brackets!)
  - 2:16..2:43  12-BAR EARNED EXPLOSIVE FULL-BAND FINAL CHORUS CLIMAX:
                Full funky guitar chords + soaring warm analog brass chords + crisp Chorus-only Vocoder hook
                + driving drums & fills — ZERO "yeah-yeah" ad-lib spam!
  - 2:43..3:01  8-BAR 100% UNCLIPPED NATURAL STUDIO OUTRO (`duration_sec=215.0` generous ceiling):
                4 calm bars for "You know there's nothing I could do" + 4 pure instrumental resolving Em9 bars!

Runs 2 complementary seeds (`s9981`, `s9982`), runs CPU `htdemucs_6s` polyphony check on the Solo window,
and slices MP3s for mandatory direct ear audition!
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
    audit_instrumental_session_pocket,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

HOP1_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/18_v7b_hop1_rapv2_ch2_bridge"
OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/19_v7b_hop2_polyphonic_solo_climax"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v7b_hop2")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

ANCHOR_SEC = 108.84  # Exact bar 49.00 of v7b_hop1_s9971 (2.3s before EOS -> zero EOS decay bias, full punchy groove!)
BPM = 108.0

# Two laser-focused positive-only prompts — 100% dedicated to Polyphonic Guitar/Chord Solo + Climax + Natural Outro!
STYLE_HOP2_A = (
    "1980s french boogie funk, chic Nile Rodgers, dabeull, parcels and chromeo style, 108 bpm, E minor, "
    "lush rich polyphonic full-band funk solo session exploding immediately with prominent bright funky clean electric rhythm guitar chords "
    "and choppy muted sixteenth-note funk guitar strums loud in the stereo field, "
    "thick polyphonic warm Fender Rhodes and lush Juno-106 analog synth brass chord stabs comping full Em9 A13 Cmaj9 B9 chords underneath, "
    "trading call-and-response with an expressive rising pitch-bent analog minimoog synth lead solo over slapping synth bass and punchy live funk drums, "
    "ramping seamlessly into a huge soaring explosive full-band final chorus climax with driving funky clean guitar chords, "
    "lush warm brass synth chords, crisp vintage vocoder harmony strictly on the chorus hook, and energetic live funk drum fills, "
    "then dropping calmly to a clean dry unclipped final male vocal line followed by warm resolving Fender Rhodes and clean electric guitar Em9 outro chords fading out naturally, "
    "wide punchy Parisian analog studio mix"
)

STYLE_HOP2_B = (
    "1980s french boogie funk, parcels, dabeull, chic and daft punk random access memories style, 108 bpm, E minor, "
    "explosive full polyphonic funk band instrumental jam session with loud bright funky stratocaster rhythm guitar chords and double-stops, "
    "thick warm Fender Rhodes electric piano and polyphonic Oberheim analog brass chord stabs playing rhythmic syncopated funk chords "
    "alongside a soaring pitch-bent analog minimoog synth lead solo with bluesy bends and spacious funk phrasing over slapping bass and crisp drums, "
    "building huge driving momentum into an anthemic full-band final chorus climax with rich guitar and brass chords, crisp vintage vocoder chorus harmony, "
    "energetic crash cymbals and tight drum fills, resolving peacefully with an intimate poised dry male vocal outro line "
    "followed by warm sustained Fender Rhodes and clean electric guitar Em9 final resolving chords, polished Parisian analog studio mix"
)

# EXACT 81-BAR ABC (180.0s @ 108 BPM):
# - Bars  1..49 (49 bars = 108.89s): EXACT match to v7b_hop1_s9971 @ ANCHOR_SEC=108.84s!
# - Bars 50..61 (12 bars = 26.67s, 1:49..2:16): RISING POLYPHONIC BAND SOLO SESSION
#   (CLEAN single-line V: Ins melody — ZERO `[E2G2B2]` brackets! Spacious funky syncopation in bars 50-53
#    leaving room for funky guitar & Rhodes/brass chords -> soaring pitch-bent synth climb in bars 54-61!)
# - Bars 62..73 (12 bars = 26.67s, 2:16..2:43): EXPLOSIVE FULL-BAND FINAL CHORUS CLIMAX
# - Bars 74..81 ( 8 bars = 17.78s, 2:43..3:01): 4 calm vocal bars ("You know there's nothing I could do")
#   + 4 pure instrumental resolving Em9 bars (ZERO vocal cutoff!)
ABC_V7B_HOP2_81 = """X:1
T:AFTER HOURS v7b Final Full Song (F2 + Clean V1 + Calm Rap V2 + Vocoder Ch2 + Polyphonic Band Solo + Climax + Natural Outro)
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
% bridge_groove_launch
V: Vocal
"Em7"z16|
V: Ins
E2z2 G2B2 d2e2 z4|
% solo_polyphonic_funk_guitar_chords_and_synth
V: Vocal
"Em9"z16|"A13"z16|"Cmaj9"z16|"B9"z16|
V: Ins
z2e2 g2z2 b6 a2|g2e2 z4 e2g2 a3g|e6 d2 B4 z4|z4 B2^d2 f2a2 b4|
V: Vocal
"Em9"z16|"A13"z16|"Cmaj9"z16|"B9"z16|
V: Ins
e'6 d'2 b4 z4|z2a2 ^c'4 a2g2 e2z2|g2b2 d'4 b2g2 e4|z2f2 ^d2f2 b6 a2|
V: Vocal
"Em9"z16|"A13"z16|"Cmaj9"z16|"B9"z16|
V: Ins
z2g2 b4 e'4 d'3b-|b2z4 g2 e2g2 a2^c'2|b4 g4 e2g2 b3a-|a2z2 f2^d2 f2a2 b4|
% final_chorus_climax
V: Vocal
"Em9"B4e'8d'3b-|"A13"bz2za2g2 e2g2a2^c'2|"Cmaj9"b8g3e-|"B9"ez2z^d2f2 b2a2f4|
V: Ins
Z4|
V: Vocal
"Em9"B4e'8d'3b-|"A13"bz2za2g2 e2g2^c'4|"Cmaj9"g4e2d2 B2d2e2g2|"B9"f4^d2f2 b4z4|
V: Ins
Z4|
V: Vocal
"Em9"b8g4e4|"A13"a8g4^c4|"Cmaj9"g8e4d4|"B9"f6^d2 B4z4|
V: Ins
Z4|
% outro_clean_resolve
V: Vocal
"Em9"z4B2d2 e4d2B2|"A13"A4z4 E2G2A4|"Cmaj9"z4G2B2 e4d4|"B9"B8z8|
V: Ins
Z4|
V: Vocal
"Em9"z16|"A13"z16|"Cmaj9"z16|"Em9"z16|
V: Ins
e4 d2B2 G4 E4|A4 G2E2 ^c4 z4|g4 e2d2 B4 G4|E16|
"""

# Exact user lyrics verbatim — ZERO "yeah-yeah" / "oh yeah" ad-libs!
LYRICS_HOP2 = """[intro]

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

[solo]

[chorus]
You and I
Yeah we were such a mess
No love or tenderness
You and I
Yeah we made it such a mess
That the reason it didn't work out

[outro]
You know there's nothing I could do

[instrumental]
"""


def db_rms(x: np.ndarray) -> float:
    r = float(np.sqrt(np.mean(x ** 2) + 1e-12))
    return round(20.0 * np.log10(r + 1e-12), 2)


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    # Slice from 104s (end of Bridge) all the way through Solo, Final Climax, and Final Outro!
    t = 104.0
    idx = 1
    while t < dur - 0.5:
        ln = min(44.0, dur - t)
        mp3 = AUD_DIR / f"{prefix}_s{idx}_{int(t):03d}_{int(t+ln):03d}s.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
        t += 40.0
        idx += 1
    return out


def audit_solo_band_polyphony(wav_path: Path, rid: str, solo_start: float = 109.0, solo_end: float = 138.0) -> dict:
    """CPU htdemucs_6s on the 29s Solo Session window to verify guitar/piano chords + synth lead polyphony!"""
    a, sr = sf.read(str(wav_path), always_2d=True)
    dur = len(a) / float(sr)
    s0 = max(0, int(min(solo_start, dur - 5.0) * sr))
    s1 = int(min(solo_end, dur) * sr)
    clip_path = OUT_DIR / f"{rid}_solo_clip.wav"
    sf.write(str(clip_path), a[s0:s1], sr, subtype="PCM_24")

    sep_dir = OUT_DIR / f"stems6_{rid}_solo"
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
         "-o", str(sep_dir), str(clip_path)],
        check=True,
    )
    stem_root = sep_dir / "htdemucs_6s" / clip_path.stem
    stems_db = {}
    other_arr = None
    for name in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        arr, _ = sf.read(str(stem_root / f"{name}.wav"), always_2d=True)
        stems_db[name] = db_rms(arr)
        if name == "other":
            other_arr = arr
    pocket = audit_instrumental_session_pocket(other_arr, sr)
    chord_support_db = max(stems_db["guitar"], stems_db["piano"])
    return {
        "windowSec": [round(s0 / sr, 2), round(s1 / sr, 2)],
        "stemsRmsDb": stems_db,
        "maxChordSupportDb": chord_support_db,
        "hasAudibleGuitarOrPianoChords": chord_support_db > -36.0,
        "soloOtherPocket": pocket,
    }


def main() -> None:
    for nm, st in [("A", STYLE_HOP2_A), ("B", STYLE_HOP2_B)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {nm} blocked: {ph}"
    print("[Pre-Flight] Both v7b Hop 2 prompts passed hygiene!", flush=True)

    parent_wav = HOP1_DIR / "v7b_hop1_s9971.wav"
    parent_tok = (HOP1_DIR / "v7b_hop1_s9971_tokens.csv").read_text().strip()

    ch = ["Em9", "A13", "Cmaj9", "B9"]
    br = ["Am9", "D13", "Gmaj9", "Cmaj9", "Am9", "F#m7", "B7", "B7"]
    chords_81 = ch * 10 + br + ["Em9"] + ch * 7 + ["Em9", "A13", "Cmaj9", "Em9"]

    results = []
    for rid, st, sd in [
        ("v7b_hop2_A_s9981", STYLE_HOP2_A, 9981),
        ("v7b_hop2_B_s9982", STYLE_HOP2_B, 9982),
    ]:
        print(f"\n>>> Running {rid} (SAMPLE-EXACT v7b_hop1_s9971 anchor={ANCHOR_SEC}s [49 bars] -> 215.0s, cot=full)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=st,
            lyrics=LYRICS_HOP2,
            abc=ABC_V7B_HOP2_81,
            cot="full",
            duration_sec=215.0,  # Generous 3:35 ceiling so Outro vocal NEVER clips!
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            source_tokens_csv=parent_tok,
            source_start_sec=0.0,
            source_end_sec=ANCHOR_SEC,
            parent_run_id="v7b_hop1_s9971",
            parent_wav_for_exact_prefix=parent_wav,
            timeout_sec=1200,
        )
        wav_p = Path(art.wav_path)
        mp3s = make_slices(wav_p, rid)
        poly = audit_solo_band_polyphony(wav_p, rid, solo_start=109.0, solo_end=138.0)

        a_out, sr = sf.read(str(wav_p), dtype="float64", always_2d=True)
        dur = len(a_out) / float(sr)
        qg = evaluate_production_quality_gate_v2(
            wav_p, expected_bpm=BPM, bar_chords=chords_81, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            a_out, sr,
            {
                "f2_intro": (0.1, 8.9),
                "verse1": (8.9, 35.5),
                "chorus1": (35.5, 53.2),
                "verse2_rap": (53.2, 71.1),
                "chorus2_vocoder": (71.1, 88.9),
                "bridge": (88.9, 108.8),
                "polyphonic_solo": (108.9, min(135.6, dur - 2.0)),
                "final_climax": (min(135.6, dur - 5.0), min(162.2, dur - 1.0)),
                "outro": (min(162.2, dur - 6.0), dur - 0.3),
            },
        )
        results.append({
            "runId": rid,
            "artifact": art.to_dict(),
            "auditionMp3s": mp3s,
            "soloPolyphony6Stem": poly,
            "qualityGateV2": qg,
            "dynamicArc": dyn,
        })
        st_db = poly["stemsRmsDb"]
        print(
            f"  DONE {rid}: dur={art.duration_sec}s elapsed={art.elapsed_sec}s prefixExact={art.prefix_pcm_exact} "
            f"stop={art.stop_reason} audioInt={qg['pillars']['audioIntegrity']['status']} "
            f"harmAvoid={qg['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}% "
            f"SOLO_6STEM[gtr={st_db['guitar']}dB pno={st_db['piano']}dB oth={st_db['other']}dB "
            f"pocket={poly['soloOtherPocket']['verdict']}] dynRange={dyn['sectionRmsRangeDb']}dB",
            flush=True,
        )

    (OUT_DIR / "v7b_hop2_report.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print("\n=== V7B HOP 2 POLYPHONIC SOLO + CLIMAX + OUTRO COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
