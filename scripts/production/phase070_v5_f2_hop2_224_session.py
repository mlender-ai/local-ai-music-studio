#!/usr/bin/env python3
"""Phase 07 v5 — F2-Preserved Hop 2: Dedicated 2:24-Style Analog Funk Band Session + Outro ON F2!

Continues SAMPLE-EXACT from ear-approved `v5_f2_hop1_B_s9602` (`0:00..150.96s`, preserving
100% of F2's 108 BPM Em9-A13-Cmaj9-B9 groove, bassline, drums, improved clean funk guitar,
singing Verse 1, Chorus 1, Stop-Time Verse 2, Chorus 2, Gospel-Soul Bridge, and Explosive
Final Chorus!) into:
  - 2:31..3:12  AUTHENTIC Dabeull 2:24-Style Analog Funk Band Session OVER F2's EXACT GROOVE:
                * Monster thick center-locked F2 slapping analog Minimoog synth-bass spotlight
                  + tight dry F2 108 BPM drum groove with crisp bass/drum turnaround fill
                * Slow, sensual, singing pitch-bent analog Minimoog synth lead with expressive
                  legato glides, warm vibrato, and generous breathing pauses (ZERO frantic
                  neoclassical arpeggios, ZERO alien wah, ZERO violin!)
                * Stepped-up crisp clean funk electric rhythm guitar licks & bluesy double-stops
                * Sparkling stereo-wide 1980s FM bell-Rhodes chords & playful vintage talkbox phrases
  - 3:12..3:26  Outro: Intimate smooth soulful male vocal delivering exact closing line
                "You know there's nothing I could do" over the warm F2 bass & drums vamp!

Runs 2 seeds (`s9701`, `s9702`) so we audition BOTH by ear before finalizing!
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
    audit_instrumental_session_pocket,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

HOP1_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/12_v5_f2_preserved_hop1"
HOP2_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/13_v5_f2_preserved_full_song"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v5_f2_hop2")
HOP2_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

ANCHOR_SEC = 150.96  # Exact release of Final Chorus "didn't work out" (3774 frames) before silence!
BPM = 108.0

STYLE_F2_HOP2_A = (
    "1980s french boogie funk, lush electro-soul R&B, dabeull and chromeo style, 108 bpm, E minor, "
    "preserving the exact 108 bpm Em9-A13-Cmaj9-B9 bassline, tight dry drum pocket, and warm rhodes groove, "
    "launching right after the final chorus into an extended authentic 1980s Parisian analog funk band instrumental jam session featuring "
    "a fat bouncy rubbery slapping minimoog synth bass spotlight and crisp drum turnaround fill, "
    "slow sensual singing pitch-bent analog minimoog synth lead with expressive legato glides, warm vibrato, and generous breathing pauses, "
    "stepped-up crisp clean funk electric rhythm guitar licks and bluesy double-stops trading call-and-response with "
    "sparkling stereo-wide 1980s FM bell rhodes electric piano riffs and playful vintage talkbox funk phrases, "
    "finishing with an intimate smooth soulful male vocal outro line over the warm bass and drums funk vamp"
)

STYLE_F2_HOP2_B = (
    "1980s french boogie funk, modern disco soul, dabeull style, 108 bpm, E minor, "
    "continuing the exact 108 bpm bassline and tight drum groove seamlessly into a long groovy instrumental funk band breakdown and jam session with "
    "thick center-locked slapping analog minimoog synth bass fills, crisp dry 80s drum clap pocket, "
    "singing warm pitch-bent analog prophet synth lead with soulful bluesy bends and spacious rests, "
    "clean muted rhythmic funk electric guitar strums and sparkly double-stops, glossy FM rhodes chords, "
    "playful vintage talkbox call-and-response licks, "
    "closing cleanly with an intimate smooth soulful male vocal closing line riding out on the tight bass and drums groove"
)

LYRICS_FULL = """[intro]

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


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    for tag, ss, ln in [
        ("144_184s", 144.0, min(40.0, max(1.0, dur - 144.0))),
        ("180_end", 180.0, max(1.0, dur - 180.0)),
    ]:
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
    for lbl, st in [("A", STYLE_F2_HOP2_A), ("B", STYLE_F2_HOP2_B)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {lbl} failed hygiene: {ph}"
    print("[Pre-Flight] F2 Hop 2 2:24-Session prompts passed hygiene!", flush=True)

    parent_wav = HOP1_DIR / "v5_f2_hop1_B_s9602.wav"
    parent_tok = (HOP1_DIR / "v5_f2_hop1_B_s9602_tokens.csv").read_text().strip()
    chords_eval = ["Em9", "A13", "Cmaj9", "B9", "Am9", "D13", "Cmaj9", "B9"] * 14

    runs = [
        {"run_id": "v5_f2_hop2_224session_A_s9701", "style": STYLE_F2_HOP2_A, "lm_seed": 9701, "seed": 10701},
        {"run_id": "v5_f2_hop2_224session_B_s9702", "style": STYLE_F2_HOP2_B, "lm_seed": 9702, "seed": 10702},
    ]

    results = []
    for cfg in runs:
        rid = cfg["run_id"]
        print(f"\n>>> Running {rid} (SAMPLE-EXACT F2 Hop 1 B anchor={ANCHOR_SEC}s -> 215.0s)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=HOP2_DIR,
            style=cfg["style"],
            lyrics=LYRICS_FULL,
            abc="",
            cot="off",
            duration_sec=215.0,
            lm_seed=cfg["lm_seed"],
            seed=cfg["seed"],
            steps=32,
            source_tokens_csv=parent_tok,
            source_start_sec=0.0,
            source_end_sec=ANCHOR_SEC,
            parent_run_id="v5_f2_hop1_B_s9602",
            parent_wav_for_exact_prefix=parent_wav,
            timeout_sec=1400,
        )
        wav_p = Path(art.wav_path)
        mp3s = make_slices(wav_p, rid)
        a_out, sr = sf.read(str(wav_p), dtype="float64", always_2d=True)
        dur = len(a_out) / float(sr)

        qg = evaluate_production_quality_gate_v2(
            wav_p, expected_bpm=BPM, bar_chords=chords_eval, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            a_out, sr,
            {
                "f2_intro": (0.1, 17.8),
                "verse1": (17.8, 36.0),
                "chorus1": (36.0, 55.0),
                "verse2": (55.0, 73.0),
                "chorus2": (77.8, 102.0),
                "bridge": (102.0, 135.0),
                "final_ch": (135.0, 151.0),
                "session_224": (151.0, min(195.0, dur - 1.0)),
                "outro": (min(195.0, dur - 5.0), dur - 0.5),
            },
        )
        s0 = int(min(151.5, dur - 3.0) * sr)
        s1 = int(min(195.0, dur - 1.0) * sr)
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

    out_json = HOP2_DIR / "v5_f2_hop2_report.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"\n=== V5 F2 HOP 2 COMPLETE: {out_json} ===", flush=True)


if __name__ == "__main__":
    main()
