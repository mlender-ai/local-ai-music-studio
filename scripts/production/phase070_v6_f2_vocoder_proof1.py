#!/usr/bin/env python3
"""Phase 07 v6 — F2-Preserved Proof 1: Tight Pacing + Genuine Singing Melody ('음율')
+ Prominent 1980s Vocoder/Talkbox Chorus + Distinct Bouncy Syncopated Verse 2!

Directly addresses user feedback on v5:
  1. Preserves approved F2 (`song_89826d564e`, 108 BPM, Em9-A13-Cmaj9-B9) SAMPLE-EXACT (0:00..8.89s — tight 4-bar intro, NO 18s dead waiting!).
  2. Eliminates sparse/empty dead gaps — tight continuous musical momentum from 0:00 through 1:06!
  3. Uses YuE2's OWN proven idiomatic 2-voice ABC grammar (`V: Ins = Z4|` during ALL vocal bars!)
     so vocals sing with genuine emotional '음율' instead of stiff hand-typed blocks!
  4. BOLD, UNMISTAKABLE 1980s Robot Vocoder & Funky Talkbox harmonies lifting Chorus 1
     an octave up ("You~~~ and I~~~") so Chorus vs Verse contrast is unmistakable!
  5. Verse 2 ("Driving fast in the middle of the night...") switches to a tight, bouncy,
     syncopated rhythmic funk-groove cadence (completely distinct from Verse 1's smooth flow!).

Runs 2 seeds (`s9801`, `s9802`, 68s each) for immediate direct ear audition BEFORE continuing
into Mid-Song Chorus 2 -> Tight Modulated Bridge -> Front-and-Center Analog Minimoog + Talkbox
Solo Session -> Explosive Final Chorus Climax -> Clean Outro!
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
    audit_vocal_melodic_contour,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

F2_DIR = REPO_ROOT / "outputs/exports/Phase062_After_Hours/studio_project/versions/song_89826d564e"
OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/14_v6_f2_vocoder_dynamic_proof1"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v6_proof1")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

BPM = 108.0
BAR_SEC = 4.0 * 60.0 / BPM  # 2.2222s -> 4 bars = 8.889s

# Strictly clean positive-only prompt putting BOLD VOCODER, TIGHT PACING, SINGING MELODY,
# and DISTINCT VERSE 2 RHYTHM right at the front of YuE2's attention!
STYLE_V6_PROOF1 = (
    "1980s french boogie funk, modern electro-disco soul, dabeull, daft punk and chromeo style, 108 bpm, E minor, "
    "tight energetic continuous groove preserving the exact intro synth bassline, crisp drum beat, and Em9-A13-Cmaj9-B9 chords, "
    "dramatic vocal contrast between smooth expressive melodic male R&B tenor singing in verse 1, "
    "bold prominent 1980s robot vocoder and funky talkbox harmonies soaring in the chorus hook with lush stacked choir lift, "
    "and tight bouncy syncopated rhythmic funk-rap groove cadence in verse 2, "
    "catchy emotional singing melody, clean crisp muted electric funk rhythm guitar strums, "
    "warm rhodes electric piano, deep punchy analog minimoog synth bass, tight linn drum machine groove with crisp claps, "
    "polished punchy Parisian analog studio mix"
)

# Exact 30-bar (66.7s) YuE2-idiomatic 2-voice ABC:
# - Bars 1-4  (0:00-0:09): Exact F2 Intro (4 bars, tight!)
# - Bars 5-12 (0:09-0:27): Flowing legato melodic Verse 1 (V: Ins = Z4| — zero band fight!)
# - Bars 13-20(0:27-0:44): BOLD OCTAVE-LEAP SOARING VOCODER CHORUS 1 ("B4 b8 g3e-" hook!)
# - Bars 21-28(0:44-1:02): TIGHT BOUNCY SYNCOPATED VERSE 2 (completely different rhythmic bounce!)
# - Bars 29-30(1:02-1:07): Crisp 2-bar funk turnaround launching straight into Mid-Song Chorus 2!
ABC_V6_PROOF1_30 = """X:1
T:AFTER HOURS v6 F2-Preserved Vocoder Dynamic Proof 1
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
% turnaround
V: Vocal
"Em7"z16|"B7"z16|
V: Ins
E2z2g2b2 e'3d' b2g2|B2z2^d2f2 b3a f2^d2|
"""

LYRICS_V6_PROOF1 = """[intro]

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
    ph = validate_yue2_style_prompt(STYLE_V6_PROOF1)
    assert ph["safeForYue2"], f"Prompt blocked: {ph}"
    print("[Pre-Flight] v6 Proof 1 prompt passed hygiene!", flush=True)

    f2_wav = F2_DIR / "master.wav"
    f2_tok = (F2_DIR / "semantic_tokens.csv").read_text().strip()
    chords_30 = ["Em9", "A13", "Cmaj9", "B9"] * 7 + ["Em9", "B9"]
    anc = round(4 * BAR_SEC, 3)

    runs = []
    for sd in (9801, 9802):
        rid = f"v6_f2_vocoder_proof1_s{sd}"
        print(f"\n>>> Running {rid} (SAMPLE-EXACT F2 anchor={anc}s -> 68.0s, cot=full idiomatic ABC)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=STYLE_V6_PROOF1,
            lyrics=LYRICS_V6_PROOF1,
            abc=ABC_V6_PROOF1_30,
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
                "verse1": (8.9, 26.7),
                "chorus1_vocoder": (26.7, 44.5),
                "verse2_bounce": (44.5, min(62.2, dur - 0.5)),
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
            f"ch1Melodic={mel_ch1['verdict']} (span={mel_ch1.get('pitchSpanP90P10Semitones')}st, maxSust={mel_ch1.get('maxSustainedNoteSec')}s, width={mel_ch1.get('stereoWidth')}) "
            f"v1Ons={dyn['sections'].get('verse1',{}).get('midOnsetsPerSec')} v2Ons={dyn['sections'].get('verse2_bounce',{}).get('midOnsetsPerSec')}",
            flush=True,
        )

    (OUT_DIR / "v6_proof1_report.json").write_text(json.dumps(runs, indent=2, ensure_ascii=False))
    print("\n=== V6 F2 VOCODER PROOF 1 COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
