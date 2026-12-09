#!/usr/bin/env python3
"""Phase 07 v6 — F2-Preserved Full Song: Bold Vocoder Choruses + Syncopated V2 +
Tight Modulated Bridge + Front-and-Center Analog Minimoog & Talkbox Solo Session + Explosive Climax!

Continues SAMPLE-EXACT from ear-approved `v6_f2_vocoder_proof1_s9801` (`0:00..53.36s`,
exact clean breath right after Explosive Vocoder Chorus 1 — preserving F2's 108 BPM
Em9-A13-Cmaj9-B9 core groove + melodic Verse 1 + bold wide 1980s Vocoder Chorus 1!)
in ONE unbroken YuE2 native `cot="full"` continuation (`53.36s -> 178.0s`, zero dead gaps!):
  - 0:00..0:09  Sample-Exact F2 Intro (4 bars, tight!)
  - 0:09..0:35  Melodic Male R&B Verse 1 (exact user lyrics)
  - 0:35..0:53  EXPLOSIVE BOLD VOCODER CHORUS 1 ("You and I" octave-up vocoder choir!)
  - 0:53..1:11  TIGHT BOUNCY SYNCOPATED VERSE 2 (distinct rhythmic groove cadence, zero stutter!)
  - 1:11..1:29  MID-SONG BOLD VOCODER CHORUS 2 (exact midpoint, unmistakable vocoder lift!)
  - 1:29..1:47  TIGHT MODULATED STRIPPED BRIDGE (18s, Am7->D7->Gmaj7->Cmaj7->Am7->F#m7->B7!)
  - 1:47..2:13  UNMISTAKABLE FRONT-AND-CENTER 26s ANALOG MINIMOOG + TALKBOX SOLO SESSION
                (long expressive pitch-bent singing phrases with funky rests — ZERO classical arpeggio!)
  - 2:13..2:38  EXPLOSIVE FINAL CHORUS CLIMAX (peak vocoder choir + soaring ad-libs + full F2 band!)
  - 2:38..2:52  TIGHT OUTRO ("You know there's nothing I could do" + vocoder/Rhodes Em9 finish!)

Runs 2 seeds (`s9901`, `s9902`) so we audition BOTH completely by ear before finalizing!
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
    CompositionPlan,
    MotifDevelopmentStep,
    SectionArrangement,
    audit_audio_dynamic_arc,
    audit_composition_variation,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

PROOF1_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/14_v6_f2_vocoder_dynamic_proof1"
OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/15_v6_f2_vocoder_full_song"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v6_full")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

ANCHOR_SEC = 53.36  # Exact clean breath (voc=0.0056, frame 1334) right after Explosive Vocoder Chorus 1!
BPM = 108.0

# Strictly clean positive-only prompt (ZERO negative words, ZERO wah/squelchy triggers!)
STYLE_V6_FULL = (
    "1980s french boogie funk, modern electro-disco soul, dabeull, daft punk and chromeo style, 108 bpm, E minor, "
    "tight energetic continuous arrangement preserving the exact 108 bpm Em9-A13-Cmaj9-B9 bassline and crisp drum groove, "
    "unmistakable dramatic section contrast: smooth melodic male R&B tenor in verse 1, "
    "bold prominent 1980s robot vocoder and funky talkbox choir soaring in every chorus hook, "
    "tight bouncy syncopated rhythmic funk-rap groove in verse 2, "
    "stripped emotional rhodes and claps modulated bridge building tension into a "
    "front-and-center singing pitch-bent analog minimoog synth lead and funky talkbox solo session "
    "with expressive bluesy bends, vibrato, and spacious funk phrasing over slapping synth bass and clean muted funk guitar chords, "
    "launching into an explosive soaring final chorus climax with full vocoder choir and falsetto ad-libs, "
    "finishing with a tight intimate vocoder and warm rhodes outro, polished punchy Parisian analog studio mix"
)

# Exact 78-bar YuE2-idiomatic 2-voice ABC:
# - Exact prefix bars 1..20 matching s9801 (0:00..53.36s: F2 Intro + V1 + Bold Vocoder Ch1)
# - Tight syncopated V2 (8 bars) -> Mid-Song Vocoder Ch2 (8 bars) -> Modulated Bridge (8 bars)
# - UNMISTAKABLE 12-bar Front-and-Center Pitch-Bent Minimoog & Talkbox Solo (V: Ins = long singing bends + big rests, ZERO arpeggios!)
# - Explosive 12-bar Final Chorus Climax -> Tight 6-bar Outro!
ABC_V6_FULL_74 = """X:1
T:AFTER HOURS v6 F2-Preserved Vocoder Dynamic Full Song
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
"Em7"z2B2d2e2 g2e2 d2B2|"A7"A4z2G2 E2G2 A2B2|"Cmaj7"z2G2B2d2 e2d2 B2G2|"B7"F6A2 B4z4|
V: Ins
Z4|
V: Vocal
"Em7"z2B2d2e2 g3a g2e2|"A7"^c4z2B2 A2G2 E4|"Cmaj7"z2G2B2d2 e2g2 e2d2|"B7"B4^d4 f4z4|
V: Ins
Z4|
% chorus
V: Vocal
"Em7"B4b8g3e-|"A7"ez2zd2e2 g2e2^c2A2|"Cmaj7"g8e3d-|"B7"dz2zB2^d2 f2^d2B4|
V: Ins
Z4|
V: Vocal
"Em7"B4b8g3e-|"A7"ez2ze2g2 a2g2e2^c2|"Cmaj7"e2d2B2G2 B2d2e2g2|"B7"f6^d2 B4z4|
V: Ins
Z4|
% verse_2_rhythmic_bounce
V: Vocal
"Em7"z2e1e1 g1e1 d1B1 G1A1 B2 d1e1 d2|"A7"z2^c1^c1 e1^c1 A1B1 ^c2 A1G1 E2z2|"Cmaj7"z2g1g1 e1d1 B1G1 B1B1 d1e1 d2z2|"B7"z2f1f1 ^d1B1 F1A1 B2 ^d2 f2z2|
V: Ins
Z4|
V: Vocal
"Em7"e1e1 g1e1 b1a1 g1e1 d1B1 d1e1 g2z2|"A7"^c1^c1 e1^c1 a1g1 e1^c1 A1B1 ^c2 A2z2|"Cmaj7"g1g1 e1d1 B1G1 E1G1 B2 d1e1 g2z2|"B7"f1f1 ^d1B1 ^d1f1 b4 a2f2|
V: Ins
Z4|
% chorus_2_vocoder_midpoint
V: Vocal
"Em7"B4b8g3e-|"A7"ez2zd2e2 g2e2^c2A2|"Cmaj7"g8e3d-|"B7"dz2zB2^d2 f2^d2B4|
V: Ins
Z4|
V: Vocal
"Em7"B4b8g3e-|"A7"ez2ze2g2 a2g2e2^c2|"Cmaj7"e2d2B2G2 B2d2e2g2|"B7"f6^d2 B4z4|
V: Ins
Z4|
% bridge_modulated_stripped
V: Vocal
"Am7"e8g4a4|"D7"f8d4A4|"Gmaj7"d8B4G4|"Cmaj7"e8c4G4|
V: Ins
Z4|
V: Vocal
"Am7"e8g4a4|"F#m7"a8f4^c4|"B7"f8^d4b4|"B7"b8a4f4|
V: Ins
Z4|
% solo_analog_minimoog_talkbox_session
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
z4b6a2 g4|e2z6 e2g2a3g|e6d2 B4z4|z6B2 ^d2f2b4|
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
e'6d'2 b4z4|z4^c'4 a2g2e2z2|g4b6g2 e4|f4^d4 b6a2|
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
z2g2b4 e'4d'3b-|b2z6 g2e2g2a2|b4g4 e4b3a-|a2z4f2 ^d2f2b4|
% final_chorus_climax
V: Vocal
"Em7"B4e'8d'3b-|"A7"bz2za2g2 e2g2a2^c'2|"Cmaj7"b8g3e-|"B7"ez2z^d2f2 b2a2f4|
V: Ins
Z4|
V: Vocal
"Em7"B4e'8d'3b-|"A7"bz2za2g2 e2g2^c'4|"Cmaj7"g4e2d2 B2d2e2g2|"B7"f4^d2f2 b4z4|
V: Ins
Z4|
V: Vocal
"Em7"b8g4e4|"A7"a8g4^c4|"Cmaj7"g8e4d4|"B7"f6^d2 B4z4|
V: Ins
Z4|
% outro
V: Vocal
"Em7"z4B2d2 e4d2B2|"A7"A4z4 E2G2A4|"Cmaj7"z4G2B2 e4d4|"B7"B8z8|
V: Ins
Z4|
V: Vocal
"Em7"z16|"Em7"z16|
V: Ins
E4B4 e8|E16|
"""

LYRICS_V6_FULL = """[intro]

[verse]
Every night I cannot help wondering
Where you at, who you with, should I have stayed?
There was a time we were like such a chain
Good to tell that infatuation fade

[chorus]
You and I (you and I)
Yeah, we were such a mess
No love or tenderness
You and I (you and I)
Yeah, we made it such a mess
That the reason it didn't work out

[rap]
Driving fast in the middle of the night
I take the thrill we used to share in the past
Would you care if something turned bad?
You know me, it was still like a trap

[chorus]
You and I (you and I)
Yeah, we were such a mess
No love or tenderness
You and I (you and I)
Yeah we made it such a mess
That the reason it didn't work out

[bridge]
Oh, yeah, oh
No love or tenderness
Ah, ooh, yeah
Hold on, feel the change

[solo]

[chorus]
You and I! (you and I!)
Yeah we were such a mess!
No love or tenderness!
You and I! (you and I!)
Yeah we made it such a mess!
That the reason it didn't work out!
You and I! (you and I!)

[outro]
You know there's nothing I could do
"""


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    # Slice from 48s across every section right to the end!
    windows = [
        ("48_90s", 48.0, min(42.0, max(1.0, dur - 48.0))),
        ("86_130s", 86.0, min(44.0, max(1.0, dur - 86.0))),
        ("126_end", 126.0, max(1.0, dur - 126.0)),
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
    ph = validate_yue2_style_prompt(STYLE_V6_FULL)
    assert ph["safeForYue2"], f"Prompt blocked: {ph}"

    ch = ["Em9", "A13", "Cmaj9", "B9"]
    br = ["Am9", "D13", "Gmaj9", "Cmaj9", "Am9", "F#m7", "B7", "B7"]
    plan = CompositionPlan(
        title="AFTER HOURS v6 F2 Vocoder Dynamic",
        bpm=BPM, key="E minor", meter="4/4",
        signature_hook="You and I (Bold 1980s Vocoder Choir Octave Lift)",
        main_motif_notes=["E", "G", "B", "D"],
        bassline_identity="F2 108 BPM Em9-A13-Cmaj9-B9 sub-pocket",
        core_chord_cycle=ch, rhythmic_identity="108 BPM French boogie funk",
        tension_release_arc="Tight F2 Intro -> Melodic V1 -> Bold Vocoder Ch1 -> Syncopated V2 -> Mid-Song Vocoder Ch2 -> Tight Modulated Bridge -> 26s Minimoog+Talkbox Solo -> Explosive Vocoder Final Chorus -> Tight Outro",
        motif_developments=[
            MotifDevelopmentStep("Chorus 1", "register_shift", "Bold octave-up 1980s vocoder/talkbox choir hook"),
            MotifDevelopmentStep("Verse 2", "rhythmic_variation", "Tight syncopated bouncy funk-rap rhythm cadence"),
            MotifDevelopmentStep("Bridge", "harmonic_reharmonization", "Tight 8-bar modulation Am9->D13->Gmaj9->Cmaj9->F#m7->B7"),
            MotifDevelopmentStep("Solo", "call_and_response", "26s front-and-center pitch-bent Minimoog & talkbox solo with big funk rests"),
        ],
        sections=[
            SectionArrangement("Intro", "Intro", 1, 4, ch, "F2_drums+bass", ["rhodes"], [], 0.48, False),
            SectionArrangement("Verse 1", "Verse", 5, 12, ch, "melodic_male_vocal", ["F2_groove", "clean_guitar"], [], 0.62, True, melody_abc_bars=['"Em7"z2B2d2e2 g2e2 d2B2']),
            SectionArrangement("Chorus 1", "Chorus", 13, 20, ch, "vocoder_choir+male_lead", ["full_F2_band"], [], 0.84, True),
            SectionArrangement("Verse 2", "Verse", 21, 28, ch, "syncopated_rap_bounce", ["F2_groove", "clean_guitar"], [], 0.74, True, melody_abc_bars=['"Em7"z2e1e1 g1e1 d1B1 G1A1 B2 d1e1 d2']),
            SectionArrangement("Chorus 2", "Chorus", 29, 36, ch, "vocoder_choir+male_lead", ["full_F2_band"], [], 0.88, True),
            SectionArrangement("Bridge", "Bridge", 37, 44, br, "emotional_vocal+vocoder", ["rhodes", "claps"], ["full_drums"], 0.45, True),
            SectionArrangement("Solo Session", "Instrumental Solo", 45, 56, ch, "minimoog+talkbox_lead", ["slap_bass", "clean_guitar", "F2_drums"], ["lead_vocal"], 0.90, False),
            SectionArrangement("Final Chorus", "Final Chorus", 57, 68, ch, "explosive_vocoder_choir+adlibs", ["full_F2_band"], [], 0.98, True),
            SectionArrangement("Outro", "Outro", 69, 74, ch, "vocoder+rhodes", ["F2_bass"], [], 0.38, True),
        ],
    )
    vg = audit_composition_variation(plan)
    print("[Pre-Flight Composition Variation]:", vg, flush=True)
    assert vg["verdict"] == "PASS", f"Plan failed: {vg}"

    parent_wav = PROOF1_DIR / "v6_f2_vocoder_proof1_s9801.wav"
    parent_tok = (PROOF1_DIR / "v6_f2_vocoder_proof1_s9801_tokens.csv").read_text().strip()
    chords_74 = ch * 9 + br + ch * 7 + ["Em9", "Em9"]

    results = []
    for sd in (9901, 9902):
        rid = f"v6_f2_full_vocoder_solo_s{sd}"
        print(f"\n>>> Running {rid} (SAMPLE-EXACT F2 Proof 1 s9801 anchor={ANCHOR_SEC}s -> 178.0s, cot=full)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=STYLE_V6_FULL,
            lyrics=LYRICS_V6_FULL,
            abc=ABC_V6_FULL_74,
            cot="full",
            duration_sec=178.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            source_tokens_csv=parent_tok,
            source_start_sec=0.0,
            source_end_sec=ANCHOR_SEC,
            parent_run_id="v6_f2_vocoder_proof1_s9801",
            parent_wav_for_exact_prefix=parent_wav,
            timeout_sec=1300,
        )
        wav_p = Path(art.wav_path)
        mp3s = make_slices(wav_p, rid)
        a_out, sr = sf.read(str(wav_p), dtype="float64", always_2d=True)
        dur = len(a_out) / float(sr)
        qg = evaluate_production_quality_gate_v2(
            wav_p, expected_bpm=BPM, bar_chords=chords_74, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            a_out, sr,
            {
                "f2_intro": (0.1, 8.9),
                "verse1": (8.9, 35.0),
                "chorus1_vocoder": (35.0, 53.3),
                "verse2_bounce": (53.4, min(72.0, dur - 2.0)),
                "chorus2_vocoder": (min(72.0, dur - 5.0), min(90.0, dur - 2.0)),
                "bridge_mod": (min(90.0, dur - 5.0), min(108.0, dur - 2.0)),
                "solo_session": (min(108.0, dur - 5.0), min(134.0, dur - 2.0)),
                "final_climax": (min(134.0, dur - 5.0), min(160.0, dur - 1.0)),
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

    (OUT_DIR / "v6_full_report.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print("\n=== V6 F2 FULL SONG GENERATION COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
