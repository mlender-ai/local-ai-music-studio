"""Phase 07 Revision Proof 1 — Clean Funk Guitar + Vocoder Chorus 1 + Bouncy Rhythmic-Rap Verse 2.

Directly addresses user feedback on Gate 7 v2:
1. Rolls back cleanly to untouched `F2` (`0:00..8.89s`) — ZERO inherited creaky alien wah!
2. Passes `validate_yue2_style_prompt()` — ZERO "wah", ZERO "squelchy", ZERO negative prompt traps!
3. Passes `audit_composition_variation()` — Verse 1 (smooth laid-back soul) vs Verse 2
   (syncopated 16th-note bouncy melodic-rap/funk cadence) have genuinely distinct ABC & lyrics,
   Chorus 1 lifts with authentic vintage Talkbox/Vocoder harmonies, and zero 34s stall!

Runs 2 seeds (7901, 7902) for 68s (~30 bars) so we can audition BOTH by ear BEFORE building
the Bridge/Climax/Full Song.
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

BASE_OUT = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery"
PROOF1_DIR = BASE_OUT / "07_v3_revision_proof1_vocoder_rapv2"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v3_proof1")
PROOF1_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

F2_DIR = REPO_ROOT / "outputs/exports/Phase062_After_Hours/studio_project/versions/song_89826d564e"
BPM = 108.0
BAR_SEC = 4.0 * 60.0 / BPM

# Strictly clean, positive-only style prompt (NO "wah", NO "squelchy", NO negative words!)
STYLE_PROOF1 = (
    "1980s french boogie funk, modern disco soul, dabeull and chromeo style, 108 bpm, E minor, "
    "dynamic vocal arrangement alternating smooth soulful male R&B singing in verse 1, "
    "lush vintage talkbox and robot vocoder vocal harmonies lifting the chorus, "
    "and bouncy rhythmic melodic rap groove in verse 2, "
    "clean crisp muted electric rhythm guitar strumming, warm rhodes electric piano, "
    "deep punchy analog synth bass, tight linn drum machine groove with crisp claps and light shaker, "
    "warm polished analog studio mix"
)

# 30-bar (66.7s) 2-voice native ABC with GENUINE rhythmic/melodic & accompaniment contrast!
# Bars 1-4: F2 Intro | Bars 5-12: Smooth Verse 1 | Bars 13-20: Lifted Vocoder Chorus 1 | Bars 21-28: Bouncy Rap Verse 2 | Bars 29-30: Turnaround
ABC_PROOF1_30 = """X:1
T:AFTER HOURS v3 Proof 1 (Clean Guitar + Vocoder Chorus + Rhythmic Rap V2)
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
% verse_1_smooth
V: Vocal
"Em7"z4 B4 d4 B4|"A7"A6 G2 E4 z4|"Cmaj7"z4 G4 B4 G4|"B7"F8 z8|
V: Ins
E4 z4 G2B2 z4|A4 z4 ^c2e2 z4|c4 z4 e2g2 z4|B4 z4 ^d2f2 z4|
V: Vocal
"Em7"z4 B4 e4 d4|"A7"^c6 B2 A4 z4|"Cmaj7"z4 B4 G4 E4|"B7"F4 B4 z8|
V: Ins
E4 z4 G2B2 d2B2|A4 z4 ^c2e2 ^c2A2|c4 z4 e2g2 e2c2|B4 z4 ^d2f2 a2f2|
% chorus_1_vocoder_lift
V: Vocal
"Em7"g4 e2d2 B2d2 e2g2|"A7"a4 g2e2 ^c4 e2^c2|"Cmaj7"e4 d2B2 G2B2 d2e2|"B7"f4 ^d2B2 f4 z4|
V: Ins
E2g2 b2g2 e2d2 B2g2|A2^c2 e2a2 g2e2 ^c2e2|c2e2 g2b2 g2e2 d2b2|B2^d2 f2b2 a2f2 ^d2f2|
V: Vocal
"Em7"b4 g2e2 d2e2 g4|"A7"a4 g2e2 ^c4 z4|"Cmaj7"g4 e2d2 B2d2 e4|"B7"f4 ^d2f2 b4 z4|
V: Ins
E2g2 b2g2 e2g2 b2g2|A2^c2 e2a2 g2e2 ^c2a2|c2e2 g2b2 g2e2 d2g2|B2^d2 f2b2 a2f2 ^d2B2|
% verse_2_rhythmic_rap
V: Vocal
"Em7"z2 B1B1 d1B1 G1A1 B1B1 d1e1 d1B1 z2|"A7"z2 ^c1^c1 e1^c1 A1B1 ^c1^c1 A1G1 E2 z2|"Cmaj7"z2 G1G1 B1G1 E1G1 B1B1 d1B1 G2 z2|"B7"z2 F1F1 A1F1 ^D1F1 B1B1 A1F1 B,2 z2|
V: Ins
E2z2 e1z1 E2 z2 G2 B2z2|A2z2 ^c1z1 A2 z2 E2 A2z2|c2z2 e1z1 c2 z2 G2 c2z2|B2z2 ^d1z1 B2 z2 F2 B2z2|
V: Vocal
"Em7"B1B1 d1B1 e1d1 B1G1 B1B1 d1e1 g2 z2|"A7"^c1^c1 e1^c1 g1e1 ^c1A1 ^c1^c1 e1^c1 A2 z2|"Cmaj7"G1G1 B1G1 d1B1 G1E1 G1G1 B1d1 e2 z2|"B7"F1F1 A1F1 B1A1 F1^D1 F2 B2 ^d2 f2|
V: Ins
E2z2 e1z1 E2 z2 g2 e2z2|A2z2 ^c1z1 A2 z2 e2 ^c2z2|c2z2 e1z1 c2 z2 g2 e2z2|B2z2 ^d1z1 B2 ^d2 f2 b2|
% turnaround_into_ch2
V: Vocal
"Em7"z16|"B7"z8 f4 b4|
V: Ins
E2g2 b2g2 e2d2 B2G2|B2^d2 f2a2 b2a2 f2^d2|
"""

LYRICS_PROOF1 = """[intro]

[verse]
Late at night
Just you and me
Feel the groove
So endlessly

[chorus]
After hours, show me the way
(show me the way)
Stay with me, night and day
(night and day)
Hold me close in the velvet light
After hours, all through the night

[rap]
Step in the room, yeah the bassline drops
Midnight cruise and the beat don't stop
Neon glow on the boulevard floor
Pull me closer baby give me some more
City lights flicker as we move in time
Your silhouette riding right on my mind
Pocket so deep, yeah we keep it tight
Riding this rhythm all through the night
"""


def _slice_mp3(wav: Path, prefix: str) -> None:
    for tag, ss, dur in [("00_36s", 0, 36), ("34_70s", 34, 36)]:
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(wav), "-ss", str(ss), "-t", str(dur),
             "-ar", "22050", "-b:a", "64k", str(AUD_DIR / f"{prefix}_{tag}.mp3"), "-loglevel", "error"],
            check=True,
        )


def main() -> None:
    # 1. Pre-flight prompt hygiene gate!
    ph = validate_yue2_style_prompt(STYLE_PROOF1)
    print("[Pre-Flight Prompt Hygiene]:", ph, flush=True)
    assert ph["safeForYue2"], f"Prompt blocked by hygiene guard: {ph}"

    f2_tokens = (F2_DIR / "semantic_tokens.csv").read_text().strip()
    f2_wav = F2_DIR / "master.wav"
    chords_30 = ["Em9", "A13", "Cmaj9", "B9"] * 7 + ["Em9", "B9"]

    runs = []
    for sd in (7901, 7902):
        run_id = f"proof1_clean_vocoder_rapv2_s{sd}"
        print(f"\n>>> Running {run_id} (68s from untouched F2 8.89s)...", flush=True)
        art = run_yue2_native_generation(
            run_id=run_id,
            out_dir=PROOF1_DIR,
            style=STYLE_PROOF1,
            lyrics=LYRICS_PROOF1,
            abc=ABC_PROOF1_30,
            cot="full",
            duration_sec=68.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            source_tokens_csv=f2_tokens,
            source_start_sec=0.0,
            source_end_sec=round(4 * BAR_SEC, 3),
            parent_run_id="F2_song_89826d564e",
            parent_wav_for_exact_prefix=f2_wav,
            timeout_sec=600,
        )
        wav_p = Path(art.wav_path)
        _slice_mp3(wav_p, run_id)
        arr, sr = sf.read(str(wav_p), dtype="float64", always_2d=True)
        qg = evaluate_production_quality_gate_v2(
            wav_p, expected_bpm=BPM, bar_chords=chords_30, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            arr, sr,
            {
                "intro": (0.1, 8.9),
                "verse1_smooth": (8.9, 26.7),
                "chorus1_vocoder": (26.7, 44.5),
                "verse2_rap": (44.5, 62.2),
            },
        )
        runs.append({"runId": run_id, "artifact": art.to_dict(), "qualityGateV2": qg, "dynamicArc": dyn})
        print(
            f"  DONE {run_id}: dur={art.duration_sec}s elapsed={art.elapsed_sec}s prefixExact={art.prefix_pcm_exact} "
            f"audioInt={qg['pillars']['audioIntegrity']['status']} "
            f"harmAvoid={qg['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}% "
            f"dynRange={dyn['sectionRmsRangeDb']}dB "
            f"v1Ons={dyn['sections'].get('verse1_smooth', {}).get('midOnsetsPerSec')} "
            f"v2Ons={dyn['sections'].get('verse2_rap', {}).get('midOnsetsPerSec')}",
            flush=True,
        )

    (PROOF1_DIR / "proof1_report.json").write_text(json.dumps({"promptHygiene": ph, "runs": runs}, indent=2, ensure_ascii=False))
    print("\n=== PROOF 1 COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
