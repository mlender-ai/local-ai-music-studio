#!/usr/bin/env python3
"""Phase 07 v7 — F2-Preserved Full Song:
  1. Preserves approved F2 (`108 BPM`, `Em9-A13-Cmaj9-B9`) + Clean Restrained Verse 1 & Chorus 1
     from `v7_f2_clean_rapv2_proof1_s9951` (`0:00..53.20s`, SAMPLE-EXACT — zero excess ad-libs!).
  2. Calm, dry, deadpan conversational 4-bar Rap Verse 2 ("담담하게 랩", exact 4 lines = 4 bars,
     zero vocoder, zero stammering, zero "yeah-yeah"!).
  3. Tasteful Vintage Vocoder restricted STRICTLY to Chorus 2 & Final Chorus hook ("You and I") —
     clean poised delivery everywhere else!
  4. Tight 8-bar Stripped Modulated Bridge (Am7->D7->Gmaj7->Cmaj7->Am7->F#m7->B7, zero "oh yeah" wailing!)
     building cleanly into:
  5. RICH POLYPHONIC FULL-BAND FUNK SOLO SESSION (12 bars ~26s around 1:45-2:12):
     Funky clean electric rhythm guitar chords & double-stops + warm Rhodes & analog synth brass
     chord stabs (`[EGB]`, `[A^ce]`, `[ceg]`, `[B^df]`) trading call-and-response with an expressive
     pitch-bent Minimoog lead — NEVER a bare single-note mono synth!
  6. EARNED EXPLOSIVE FINAL CHORUS CLIMAX (full band + guitar chords + brass pads + crisp chorus-only
     vocoder hook at peak energy!).
  7. 100% UNCLIPPED NATURAL STUDIO OUTRO (`duration_sec=215.0` generous budget + 4 instrumental
     resolving Em9 bars AFTER "You know there's nothing I could do" -> `natural_eos_stop_token`!).

Runs 2 seeds (`s9961`, `s9962`) so we audition BOTH completely by ear before finalizing!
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

PROOF1_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/16_v7_f2_clean_rapv2_proof1"
OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/17_v7_f2_full_song_band_solo"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v7_full")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

ANCHOR_SEC = 53.20  # Exact zero-vocal breath (voc=0.0007, frame 1330) right after clean Chorus 1!
BPM = 108.0

# Strictly positive-only clean prompt addressing ALL 5 user notes!
STYLE_V7_FULL = (
    "1980s french boogie funk, sleek modern disco soul, dabeull and parcels style, 108 bpm, E minor, "
    "tight energetic continuous groove preserving the exact 108 bpm Em9-A13-Cmaj9-B9 bassline and crisp drum pocket, "
    "restrained poised clean male R&B lead vocal with disciplined phrasing and dry intimate verses, "
    "cool calm deadpan laid-back spoken conversational rap in verse 2 with crisp tight hip-hop rhythm, "
    "tasteful crisp vintage vocoder harmony layered strictly on the chorus hook only, "
    "tight stripped modulated rhodes and claps bridge building tension with a crisp native drum fill into a "
    "rich polyphonic full-band funk solo session featuring bright funky clean muted electric rhythm guitar chords and double-stops, "
    "punchy warm rhodes and analog synth brass chord stabs, and expressive pitch-bent minimoog synth lead trading call-and-response "
    "over deep slapping synth bass and crisp drums, launching directly into a huge driving final chorus climax "
    "with full funky rhythm guitar chords, soaring warm analog synth brass chords, and crisp vocoder chorus lift, "
    "finishing with a calm clean final vocal line followed by warm resolving rhodes and clean electric guitar Em9 outro chords fading out naturally, "
    "polished punchy Parisian analog studio mix"
)

# Exact 72-bar YuE2-idiomatic 2-voice ABC:
# - Exact prefix bars 1..20 matching s9951 (0:00..53.20s: F2 Intro + Clean V1 + Clean Ch1)
# - EXACT 4-bar calm conversational Rap V2 (4 lines = 4 bars, natural 8th/16th rhythm, ZERO stutter!)
#   + 2-bar funky guitar chord lift into Chorus 2
# - Mid-Song Chorus 2 (8 bars, tasteful chorus-only vocoder hook!)
# - Tight 8-bar Modulated Stripped Bridge (Am7->D7->Gmaj7->Cmaj7->Am7->F#m7->B7, clean restrained vocal!)
# - 12-bar RICH POLYPHONIC BAND SOLO SESSION (funky clean guitar chord stabs [EGB]/[A^ce]/[ceg]/[B^df]
#   + Rhodes/brass chords trading with pitch-bent Minimoog lead — NEVER single-note only!)
# - 12-bar EARNED EXPLOSIVE FINAL CHORUS CLIMAX (full band + guitar chords + brass pads + chorus vocoder!)
# - 6-bar UNCLIPPED NATURAL OUTRO (2 vocal bars for "You know there's nothing I could do" + 4 pure Em9 resolving bars!)
ABC_V7_FULL_72 = """X:1
T:AFTER HOURS v7 F2 Clean Vocoder + Calm Rap V2 + Polyphonic Band Solo + Natural Outro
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
"Em7"z2B2d2e2 d2B2 G2B2|"A7"A4z4 E2G2 A2B2|"Cmaj7"z2G2B2d2 e2d2 B2G2|"B7"F6A2 B4z4|
V: Ins
Z4|
V: Vocal
"Em7"z2B2d2e2 g2e2 d2B2|"A7"^c4z2B2 A2G2 E4|"Cmaj7"z2G2B2d2 e2d2 B2G2|"B7"F4B4 z8|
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
"Em7"z2B2 B1B1 d2 B1G1 B2 B1G1|"A7"z2A2 A1A1 B2 A1G1 E2 A1G1|"Cmaj7"z2G2 G1G1 B2 G1E1 G2 B1A1|"B7"z2F2 F1F1 A2 F1^D1 F2 B2|
V: Ins
Z4|
% pre_chorus_guitar_lift
V: Vocal
"Em7"z16|"B7"z16|
V: Ins
[E2G2B2]z2 [G2B2d2]z2 [E2G2B2]z2 [G2B2e2]z2|[B,2^D2F2]z2 [F2A2B2]z2 [^D2F2B2]z2 [F2B2^d2]z2|
% chorus_2_vocoder_hook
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
% solo_polyphonic_funk_guitar_and_chords
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
[E2G2B2]z2 [G2B2d2]z2 b4 a2g2|[A2^c2e2]z2 [^c2e2g2]z2 a4 g2e2|[c2e2g2]z2 [e2g2b2]z2 g4 e2d2|[B2^d2f2]z2 [^d2f2b2]z2 b4 a2f2|
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
z2[g2b2e'2]z2 [e2g2b2]z2 e'4 d'2b2|z2[a2^c'2e'2]z2 [g2a2^c'2]z2 ^c'4 a2g2|z2[g2b2d'2]z2 [e2g2b2]z2 b4 g2e2|z2[f2a2^d'2]z2 [B2^d2f2]z2 b6 a2|
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
[E2G2B2][G2B2e2] z2[G2B2d2] b4 g2e2|[A2^c2e2][^c2e2a2] z2[A2^c2e2] a4 g2e2|[c2e2g2][e2g2b2] z2[c2e2g2] g4 e2d2|[B2^d2f2][^d2f2b2] [f2a2^d'2]z2 b4 z4|
% final_chorus_climax
V: Vocal
"Em7"B4e'6d'2 b2g2|"A7"a4z2g2 e2g2 a2^c'2|"Cmaj7"b6g2 e2d2 B4|"B7"f4^d4 b4z4|
V: Ins
Z4|
V: Vocal
"Em7"B4e'6d'2 b2g2|"A7"a4z2g2 e2g2 ^c'4|"Cmaj7"g4e2d2 B2d2 e2g2|"B7"f4^d2f2 b4z4|
V: Ins
Z4|
V: Vocal
"Em7"b6g2 e4d4|"A7"a6g2 e4^c4|"Cmaj7"g6e2 d4B4|"B7"f6^d2 B4z4|
V: Ins
Z4|
% outro_clean_resolve
V: Vocal
"Em7"z2B2d2e2 d2B2 G2E2|"A7"A4z4 z8|"Em7"z16|"A7"z16|
V: Ins
Z2|[E4G4B4] [G4B4d4] [E8G8B8]|[A4^c4e4] [G4B4d4] [A8^c8e8]|
V: Vocal
"Cmaj7"z16|"Em7"z16|
V: Ins
[c4e4g4] [B4d4g4] [c8e8g8]|[E16G16B16]|
"""

# Exact user lyrics verbatim — ZERO "Oh yeah / yeah-yeah" ad-libs anywhere!
LYRICS_V7_A = """[intro]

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
"""

# Variant B: uses [verse] instead of [rap] on V2 + [instrumental] tag on ending so we compare both!
LYRICS_V7_B = LYRICS_V7_A.replace("[outro]\nYou know there's nothing I could do", "[outro]\nYou know there's nothing I could do\n\n[instrumental]")


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    t = 48.0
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


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_V7_FULL)
    assert ph["safeForYue2"], f"Prompt blocked: {ph}"

    ch = ["Em9", "A13", "Cmaj9", "B9"]
    br = ["Am9", "D13", "Gmaj9", "Cmaj9", "Am9", "F#m7", "B7", "B7"]
    plan = CompositionPlan(
        title="AFTER HOURS v7 F2 Clean Vocoder + Calm Rap + Band Solo",
        bpm=BPM, key="E minor", meter="4/4",
        signature_hook="You and I (Clean Tasteful Chorus-Only Vocoder)",
        main_motif_notes=["E", "G", "B", "D"],
        bassline_identity="F2 108 BPM Em9-A13-Cmaj9-B9 sub-pocket",
        core_chord_cycle=ch, rhythmic_identity="108 BPM French boogie funk",
        tension_release_arc="F2 Intro -> Clean V1 -> Clean Ch1 -> Calm Rap V2 -> Vocoder Ch2 -> Clean Modulated Bridge -> Polyphonic Guitar+Chord+Synth Solo -> Full-Band Climax -> Natural Unclipped Outro",
        motif_developments=[
            MotifDevelopmentStep("Verse 2", "rhythmic_variation", "Calm dry conversational 4-bar rap"),
            MotifDevelopmentStep("Chorus 2", "register_shift", "Chorus-only vintage vocoder hook"),
            MotifDevelopmentStep("Bridge", "harmonic_reharmonization", "Clean 8-bar modulation without excess ad-libs"),
            MotifDevelopmentStep("Solo", "call_and_response", "Polyphonic funky clean guitar chords + Rhodes/brass stabs + pitch-bent Minimoog lead"),
        ],
        sections=[
            SectionArrangement("Intro", "Intro", 1, 4, ch, "F2_groove", ["rhodes"], [], 0.48, False),
            SectionArrangement("Verse 1", "Verse", 5, 12, ch, "clean_male_vocal", ["F2_groove", "guitar"], [], 0.60, True, melody_abc_bars=['"Em7"z2B2d2e2 d2B2 G2B2']),
            SectionArrangement("Chorus 1", "Chorus", 13, 20, ch, "clean_vocal+harmony", ["F2_band"], [], 0.78, True),
            SectionArrangement("Verse 2 Rap", "Verse", 21, 26, ch, "calm_spoken_rap", ["F2_groove", "guitar"], [], 0.70, True, melody_abc_bars=['"Em7"z2B2 B1B1 d2 B1G1 B2 B1G1']),
            SectionArrangement("Chorus 2", "Chorus", 27, 34, ch, "vocal+chorus_vocoder", ["full_F2_band"], [], 0.85, True),
            SectionArrangement("Bridge", "Bridge", 35, 42, br, "clean_restrained_vocal", ["rhodes", "claps"], ["full_drums"], 0.44, True),
            SectionArrangement("Polyphonic Band Solo", "Instrumental Solo", 43, 54, ch, "guitar_chords+minimoog+brass", ["F2_slap_bass", "F2_drums"], ["lead_vocal"], 0.90, False),
            SectionArrangement("Final Chorus Climax", "Final Chorus", 55, 66, ch, "full_band+chorus_vocoder", ["guitar_chords", "brass", "F2_band"], [], 0.98, True),
            SectionArrangement("Outro", "Outro", 67, 72, ch, "clean_vocal->Em9_band_resolve", ["rhodes", "guitar"], [], 0.36, True),
        ],
    )
    vg = audit_composition_variation(plan)
    print("[Pre-Flight Composition Variation]:", vg, flush=True)
    assert vg["verdict"] == "PASS", f"Plan failed: {vg}"

    parent_wav = PROOF1_DIR / "v7_f2_clean_rapv2_proof1_s9951.wav"
    parent_tok = (PROOF1_DIR / "v7_f2_clean_rapv2_proof1_s9951_tokens.csv").read_text().strip()
    chords_72 = ch * 8 + ["Em9", "B9"] + br + ch * 7 + ["Em9", "A13", "Em9", "A13", "Cmaj9", "Em9"]

    results = []
    for rid, lyr, sd in [
        ("v7_f2_full_bandsolo_A_s9961", LYRICS_V7_A, 9961),
        ("v7_f2_full_bandsolo_B_s9962", LYRICS_V7_B, 9962),
    ]:
        print(f"\n>>> Running {rid} (SAMPLE-EXACT F2 Proof 1 s9951 anchor={ANCHOR_SEC}s -> 215.0s generous budget, cot=full)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=STYLE_V7_FULL,
            lyrics=lyr,
            abc=ABC_V7_FULL_72,
            cot="full",
            duration_sec=215.0,  # Generous 3:35 ceiling so vocal NEVER gets clipped at the end!
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            source_tokens_csv=parent_tok,
            source_start_sec=0.0,
            source_end_sec=ANCHOR_SEC,
            parent_run_id="v7_f2_clean_rapv2_proof1_s9951",
            parent_wav_for_exact_prefix=parent_wav,
            timeout_sec=1400,
        )
        wav_p = Path(art.wav_path)
        mp3s = make_slices(wav_p, rid)
        a_out, sr = sf.read(str(wav_p), dtype="float64", always_2d=True)
        dur = len(a_out) / float(sr)
        qg = evaluate_production_quality_gate_v2(
            wav_p, expected_bpm=BPM, bar_chords=chords_72, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            a_out, sr,
            {
                "f2_intro": (0.1, 8.9),
                "verse1": (8.9, 35.0),
                "chorus1": (35.0, 53.2),
                "verse2_rap": (53.2, min(68.0, dur - 2.0)),
                "chorus2": (min(68.0, dur - 5.0), min(86.0, dur - 2.0)),
                "bridge": (min(86.0, dur - 5.0), min(104.0, dur - 2.0)),
                "band_solo": (min(104.0, dur - 5.0), min(132.0, dur - 2.0)),
                "final_climax": (min(132.0, dur - 5.0), min(160.0, dur - 1.0)),
                "outro": (min(160.0, dur - 6.0), dur - 0.3),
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

    (OUT_DIR / "v7_full_report.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print("\n=== V7 F2 FULL BAND-SOLO GENERATION COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
