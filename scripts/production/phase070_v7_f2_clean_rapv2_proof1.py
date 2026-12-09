#!/usr/bin/env python3
"""Phase 07 v7 — F2-Preserved Proof 1: Restrained Clean Vocal (No Excess Ad-Libs)
+ Chorus-Only Tasteful Vocoder + Calm Deadpan/Chill Rap Verse 2!

Directly addresses user feedback on v6:
  1. Preserves approved F2 (`song_89826d564e`, 108 BPM, Em9-A13-Cmaj9-B9) SAMPLE-EXACT (0:00..8.89s).
  2. Strips out excessive "yeah-yeah" / gospel ad-libs & melisma runs — poised, clean, understated R&B delivery.
  3. Restricts vintage vocoder strictly to the Chorus hook ("You and I") — clean natural male voice in Verse 1!
  4. Verse 2 ("Driving fast in the middle of the night...") delivered as a COOL, CALM, DRY,
     CONVERSATIONAL RHYTHMIC RAP (담담한 랩) using the user's exact lyrics verbatim — zero vocoder, zero stammer!
  5. Keeps rich funky clean rhythm guitar chords + warm Rhodes pocket layered cleanly over F2!

Runs 2 seeds (`s9951`, `s9952`, 68s each) for mandatory direct ear verification BEFORE full song!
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
    audit_vocal_melodic_contour,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

F2_DIR = REPO_ROOT / "outputs/exports/Phase062_After_Hours/studio_project/versions/song_89826d564e"
OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/16_v7_f2_clean_rapv2_proof1"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v7_proof1")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

BPM = 108.0
BAR_SEC = 4.0 * 60.0 / BPM  # 2.2222s -> 4 bars = 8.889s

# Strictly positive-only clean prompt emphasizing:
# - restrained poised dry male R&B singing in verse 1 (zero excessive ad-libs/runs!)
# - clean vintage vocoder harmony ONLY on the chorus hook
# - cool, calm, dry conversational hip-hop/funk rap delivery in verse 2
# - rich funky clean muted electric rhythm guitar chords & warm Rhodes layered over F2!
STYLE_V7_PROOF1 = (
    "1980s french boogie funk, sleek modern disco soul, dabeull and parcels style, 108 bpm, E minor, "
    "preserving the exact intro synth bassline, crisp drum groove, and Em9-A13-Cmaj9-B9 chords, "
    "clean understated poised smooth male R&B vocal in verse 1 with disciplined restrained melodic phrasing, "
    "crisp vintage vocoder harmony accenting the chorus hook only while the lead sings cleanly and melodically, "
    "cool calm deadpan laid-back spoken conversational rap delivery in verse 2 with tight rhythmic hip-hop cadence, "
    "prominent funky clean muted electric rhythm guitar chords and double-stops, warm rhodes electric piano chord stabs, "
    "deep punchy analog minimoog synth bass, tight dry 80s linn drum pocket, polished analog studio mix"
)

# Exact 30-bar (66.7s) YuE2-idiomatic 2-voice ABC:
# - Bars 1-4  (0:00-0:09): Exact F2 Intro (4 bars)
# - Bars 5-12 (0:09-0:27): Clean poised melodic Verse 1 (V: Ins = Z4|)
# - Bars 13-20(0:27-0:44): Clean melodic Chorus 1 with octave vocoder hook on "You and I" ONLY
# - Bars 21-28(0:44-1:02): Calm, flat-pitched conversational rhythmic RAP Verse 2 (tight 16th-note spoken cadence on E/G/B!)
# - Bars 29-30(1:02-1:07): Funky clean guitar chord turnaround!
ABC_V7_PROOF1_30 = """X:1
T:AFTER HOURS v7 F2-Preserved Clean Vocal + Chorus Vocoder + Calm Rap V2 (Proof 1)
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
% rap
V: Vocal
"Em7"z2B1B1 B1B1 d1B1 G1G1 B1B1 d1B1 z2|"A7"z2A1A1 A1A1 B1A1 G1E1 A1A1 G1E1 z2|"Cmaj7"z2G1G1 G1G1 B1G1 E1G1 B1B1 A1G1 z2|"B7"z2F1F1 F1F1 A1F1 ^D1F1 B1B1 A1F1 z2|
V: Ins
Z4|
V: Vocal
"Em7"B1B1 d1B1 B1B1 d1B1 G1A1 B1B1 d2z2|"A7"A1A1 ^c1A1 A1A1 ^c1A1 E1G1 A1A1 G2z2|"Cmaj7"G1G1 B1G1 G1G1 B1G1 E1G1 B1B1 A2z2|"B7"F1F1 A1F1 B1A1 F1^D1 F2B2 z4|
V: Ins
Z4|
% turnaround
V: Vocal
"Em7"z16|"B7"z16|
V: Ins
[E2G2B2]z2 [E2G2B2]z2 [G2B2d2]z2 [E2G2B2]z2|[B,2^D2F2]z2 [B,2^D2F2]z2 [F2A2B2]z2 [^D2F2B2]z2|
"""

# Exact user lyrics verbatim — ZERO "yeah-yeah" / "oh yeah" ad-libs!
LYRICS_V7_PROOF1 = """[intro]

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
"""


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    for tag, ss, ln in [("00_36s", 0.0, min(36.0, dur)), ("34_end", 34.0, max(1.0, dur - 34.0))]:
        mp3 = AUD_DIR / f"{prefix}_{tag}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
    return out


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_V7_PROOF1)
    assert ph["safeForYue2"], f"Prompt blocked: {ph}"
    print("[Pre-Flight] v7 Proof 1 prompt passed hygiene!", flush=True)

    f2_wav = F2_DIR / "master.wav"
    f2_tok = (F2_DIR / "semantic_tokens.csv").read_text().strip()
    chords_30 = ["Em9", "A13", "Cmaj9", "B9"] * 7 + ["Em9", "B9"]
    anc = round(4 * BAR_SEC, 3)

    runs = []
    for sd in (9951, 9952):
        rid = f"v7_f2_clean_rapv2_proof1_s{sd}"
        print(f"\n>>> Running {rid} (SAMPLE-EXACT F2 anchor={anc}s -> 68.0s, cot=full)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=STYLE_V7_PROOF1,
            lyrics=LYRICS_V7_PROOF1,
            abc=ABC_V7_PROOF1_30,
            cot="full",
            duration_sec=68.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            source_tokens_csv=f2_tok,
            source_start_sec=0.0,
            source_end_sec=anc,
            parent_run_id="F2_song_89826d564e",
            parent_wav_for_exact_prefix=f2_wav,
            timeout_sec=720,
        )
        wav_p = Path(art.wav_path)
        mp3s = make_slices(wav_p, rid)

        sep_dir = OUT_DIR / f"stems_{rid}"
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs", "--two-stems", "vocals", "-d", "cpu",
             "-o", str(sep_dir), str(wav_p)],
            check=True,
        )
        voc_arr, sr = sf.read(str(sep_dir / "htdemucs" / wav_p.stem / "vocals.wav"), always_2d=True)
        mix_arr, _ = sf.read(str(wav_p), always_2d=True)
        dur = len(mix_arr) / float(sr)

        mel_ch1 = audit_vocal_melodic_contour(voc_arr[int(26 * sr) : int(min(45, dur - 1) * sr)], sr)
        qg = evaluate_production_quality_gate_v2(
            wav_p, expected_bpm=BPM, bar_chords=chords_30, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            mix_arr, sr,
            {
                "f2_intro": (0.1, 8.9),
                "verse1_clean": (8.9, 26.7),
                "chorus1_vocoder": (26.7, 44.5),
                "verse2_calm_rap": (44.5, min(62.2, dur - 0.5)),
            },
        )
        runs.append({
            "runId": rid,
            "artifact": art.to_dict(),
            "auditionMp3s": mp3s,
            "chorus1MelodicContour": mel_ch1,
            "qualityGateV2": qg,
            "dynamicArc": dyn,
        })
        print(
            f"  DONE {rid}: dur={art.duration_sec}s elapsed={art.elapsed_sec}s prefixExact={art.prefix_pcm_exact} "
            f"audioInt={qg['pillars']['audioIntegrity']['status']} harmAvoid={qg['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}% "
            f"ch1Width={mel_ch1.get('stereoWidth')} span={mel_ch1.get('pitchSpanP90P10Semitones')}st "
            f"v1Ons={dyn['sections'].get('verse1_clean',{}).get('midOnsetsPerSec')} v2Ons={dyn['sections'].get('verse2_calm_rap',{}).get('midOnsetsPerSec')}",
            flush=True,
        )

    (OUT_DIR / "v7_proof1_report.json").write_text(json.dumps(runs, indent=2, ensure_ascii=False))
    print("\n=== V7 F2 CLEAN + CALM RAP V2 PROOF 1 COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
