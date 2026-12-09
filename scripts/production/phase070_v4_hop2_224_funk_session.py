#!/usr/bin/env python3
"""Phase 07 v4 — Hop 2: Dedicated 2:24-Style Authentic French Boogie-Funk Band Session + Outro.

Continues SAMPLE-EXACT from ear-verified Hop 1 winner (`v4_hop1_B_pure_tokens_s9202`,
`0:00..149.12s` — preserving Intro, V1, Ch1, Choir Post-Chorus, Groovy "Hey!" V2,
Ad-lib Ch2, Breathtaking Stripped Gospel-Soul Bridge, and 1st half of Explosive Final Chorus!)
using pure acoustic-token continuation (`cot="off"`, `abc=""`, proven superior in Hop 1!):
  - 2:29..2:38  Finishes Final Chorus ("You and I / Yeah we made it such a mess / That the reason it didn't work out")
  - 2:38..3:22  EXTENDED Dabeull 2:24-Style Authentic Analog Funk Band Session (`[instrumental]` + `[solo]`):
                * Monster thick center-locked rubbery slapping Minimoog synth-bass spotlight & crisp dry 80s LinnDrum turnaround
                * Slow, sensual, singing pitch-bent analog Minimoog synth lead with expressive legato glides, vibrato, & generous breathing pauses
                * Stepped-up crisp clean funk electric rhythm guitar licks & bluesy double-stops
                * Sparkling stereo-wide 1980s FM/DX7 bell-Rhodes electric piano riff & playful vintage talkbox call-and-response
                * ZERO frantic neoclassical arpeggios, ZERO alien wah, ZERO violin!
  - 3:22..3:38  Outro: Intimate smooth soulful male vocal delivering exact final line
                "You know there's nothing I could do" over the warm bass/drums/Rhodes funk vamp!

Generates 2 seeds (`s9301`, `s9302`) so we audition BOTH by ear and audit the instrumental
session pocket before selecting the final v4 master!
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

HOP1_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/09_v4_you_and_i_hop1_vocal_body"
HOP2_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/10_v4_you_and_i_full_song_224_session"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v4_hop2")
HOP2_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

ANCHOR_SEC = 149.12  # Exact clean breath after "No love or tenderness" (3728 frames, before 2nd "You and I" at 149.35s!)

# Strictly positive-only clean prompt laser-focused on the Dabeull 2:24-style band session!
STYLE_HOP2_A = (
    "1980s french boogie funk, lush electro-soul R&B, dabeull and chromeo style, 110 bpm, E minor, "
    "catchy deeply melodic soulful male R&B lead vocal with dreamy wide vocoder chorus harmonies, "
    "extended authentic 1980s analog funk band instrumental jam session after the final chorus featuring "
    "a monster thick rubbery slapping minimoog synth bass spotlight and tight dry 80s linn drum groove with crisp bass-drum turnaround, "
    "slow sensual singing pitch-bent analog minimoog synth lead with expressive legato glides, warm vibrato, and generous breathing pauses, "
    "stepped-up crisp clean funk electric rhythm guitar licks and bluesy double-stops trading call-and-response with "
    "sparkling stereo-wide 1980s FM bell rhodes electric piano riffs and playful vintage talkbox funk phrases, "
    "finishing with an intimate smooth soulful male vocal outro over the warm bass and drums funk vamp, "
    "warm polished Parisian analog studio mix"
)

STYLE_HOP2_B = (
    "1980s french boogie funk, modern disco soul, dabeull style, 110 bpm, E minor, "
    "smooth soulful male R&B lead vocal and lush stacked vocoder chorus harmonies, "
    "long groovy instrumental funk band breakdown and jam session at the end of the track with "
    "fat bouncy slapping analog minimoog synth bass solo fills, crisp dry 80s linn drum clap pocket, "
    "singing warm pitch-bent analog prophet synth lead with soulful bluesy bends and spacious rests, "
    "clean muted rhythmic funk electric guitar strums and sparkly chords, glossy FM rhodes electric piano, "
    "playful vintage talkbox call-and-response hooks, "
    "warm intimate soulful male vocal closing line riding out on a tight bass and drums groove fade"
)

LYRICS_HOP2_FULL = """[intro]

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

[instrumental]

[solo]

[outro]
You know there's nothing I could do
"""


def make_session_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    windows = [
        ("142_182s", 142.0, min(40.0, max(1.0, dur - 142.0))),
        ("178_end", 178.0, max(1.0, dur - 178.0)),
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
    for lbl, st in [("A", STYLE_HOP2_A), ("B", STYLE_HOP2_B)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {lbl} failed hygiene: {ph}"
    print("[Pre-Flight] Both Hop 2 2:24-Session prompts passed hygiene!", flush=True)

    parent_wav = HOP1_DIR / "v4_hop1_B_pure_tokens_s9202.wav"
    parent_tok = (HOP1_DIR / "v4_hop1_B_pure_tokens_s9202_tokens.csv").read_text().strip()

    runs = [
        {"run_id": "v4_hop2_224session_A_s9301", "style": STYLE_HOP2_A, "lm_seed": 9301, "seed": 10301},
        {"run_id": "v4_hop2_224session_B_s9302", "style": STYLE_HOP2_B, "lm_seed": 9302, "seed": 10302},
    ]

    chords_eval = ["Am7", "Am7", "Em7", "Em7"] * 28
    results = []
    for cfg in runs:
        rid = cfg["run_id"]
        print(f"\n>>> Running {rid} (anchor={ANCHOR_SEC}s -> 218.0s, pure tokens cot=off)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=HOP2_DIR,
            style=cfg["style"],
            lyrics=LYRICS_HOP2_FULL,
            abc="",
            cot="off",
            duration_sec=218.0,
            lm_seed=cfg["lm_seed"],
            seed=cfg["seed"],
            steps=32,
            source_tokens_csv=parent_tok,
            source_start_sec=0.0,
            source_end_sec=ANCHOR_SEC,
            parent_run_id="v4_hop1_B_pure_tokens_s9202",
            parent_wav_for_exact_prefix=parent_wav,
            timeout_sec=1400,
        )
        wav_p = Path(art.wav_path)
        mp3s = make_session_slices(wav_p, rid)

        a_out, sr = sf.read(str(wav_p), dtype="float64", always_2d=True)
        dur = len(a_out) / float(sr)

        qg = evaluate_production_quality_gate_v2(
            wav_p, expected_bpm=110.0, bar_chords=chords_eval, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            a_out, sr,
            {
                "intro": (0.1, 18.5),
                "verse1": (18.5, 36.0),
                "chorus1": (36.0, 53.5),
                "post_ch1": (53.5, 69.0),
                "verse2": (69.0, 86.0),
                "chorus2": (86.0, 104.0),
                "bridge": (104.0, 140.0),
                "final_ch": (140.0, min(160.0, dur - 1.0)),
                "session_224": (min(160.0, dur - 5.0), min(202.0, dur - 1.0)),
                "outro": (min(202.0, dur - 5.0), dur - 0.5),
            },
        )
        s0 = int(min(158.0, dur - 3.0) * sr)
        s1 = int(min(202.0, dur - 1.0) * sr)
        pocket = audit_instrumental_session_pocket(a_out[s0:s1], sr) if s1 > s0 + sr else {"verdict": "SKIP"}

        rec = {
            "runId": rid,
            "artifact": art.to_dict(),
            "auditionMp3s": mp3s,
            "qualityGateV2": qg,
            "dynamicArc": dyn,
            "sessionMixPocketQuick": pocket,
        }
        results.append(rec)
        print(
            f"  DONE {rid}: dur={art.duration_sec}s elapsed={art.elapsed_sec}s prefixExact={art.prefix_pcm_exact} "
            f"stop={art.stop_reason} audioInt={qg['pillars']['audioIntegrity']['status']} "
            f"harmAvoid={qg['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}% "
            f"dynRange={dyn['sectionRmsRangeDb']}dB",
            flush=True,
        )

    out_json = HOP2_DIR / "v4_hop2_report.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"\n=== V4 HOP 2 COMPLETE: {out_json} ===", flush=True)


if __name__ == "__main__":
    main()
