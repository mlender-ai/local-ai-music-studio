#!/usr/bin/env python3
"""Phase 07 v5 — F2-Preserved Hop 1: Mid-Song Chorus 2 -> Stripped Bridge -> Final Chorus.

Preserves ALL 0:00..77.76s of ear-approved `v5_f2_proof1_C_4bar_s9503` SAMPLE-EXACT
(which itself preserves F2's 108 BPM Em9-A13-Cmaj9-B9 beat, bassline, chords, + improved
clean funk electric guitar groove + expressive Verse 1 + Chorus 1 + Stop-Time Verse 2!),
then continues via pure semantic-token continuation (`cot="off"`, `abc=""`) right on Bar 36:
  - 1:18..1:38  Mid-Song Chorus 2 (lifted harmonies & subtle vintage vocoder shimmer over F2 groove)
  - 1:38..1:58  Stripped Dreamy Rhodes + Gospel-Soul Vocal Harmony Breakdown Bridge (drums pull back!)
  - 1:58..2:22  Explosive Final Chorus Climax returning to full F2 pocket at peak energy!

Runs 2 seeds (`s9601`, `s9602`) so we audition BOTH by ear before adding Hop 2's
dedicated 2:24-style F2 analog funk band session + "You know there's nothing I could do" outro!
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

PROOF1_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/11_v5_f2_preserved_proof1"
HOP1_DIR = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery/12_v5_f2_preserved_hop1"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v5_f2_hop1")
HOP1_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

ANCHOR_SEC = 77.76  # Exact Bar 35 boundary (1944 frames) in pure F2+guitar groove before Chorus 2!
BPM = 108.0

STYLE_F2_HOP1_A = (
    "1980s french boogie funk, lush electro-soul R&B, dabeull and chromeo style, 108 bpm, E minor, "
    "preserving the exact deep analog synth bass groove, crisp tight drum pocket, clean muted funk electric guitar, "
    "and warm rhodes chords from the intro and verse, "
    "catchy deeply melodic soulful male R&B lead vocal with effortless emotional phrasing and warm vibrato, "
    "soaring held hook notes on chorus 2 wrapped in dreamy wide stacked vocal harmonies and subtle vintage vocoder shimmer, "
    "stripped intimate rhodes and floating gospel-soul vocal harmony breakdown bridge with drums pulling back for real tension, "
    "building into an explosive soaring final chorus climax with full F2 band energy and falsetto ad-libs, "
    "warm polished Parisian analog studio mix"
)

STYLE_F2_HOP1_B = (
    "1980s french boogie funk, soulful modern R&B disco, dabeull style, 108 bpm, E minor, "
    "maintaining the exact 108 bpm bassline, tight drum groove, clean rhythmic funk guitar, and warm rhodes harmony, "
    "expressive lyrical singing smooth soulful male R&B tenor vocal with rich stacked chorus harmonies and vintage talkbox accent, "
    "dreamy drums-dropped rhodes and layered soulful vocal ad-lib bridge before dropping hard back into a triumphant final chorus climax, "
    "generous breathing space between vocal phrases, warm polished analog studio acoustics"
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


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    for tag, ss, ln in [
        ("72_112s", 72.0, min(40.0, max(1.0, dur - 72.0))),
        ("108_end", 108.0, max(1.0, dur - 108.0)),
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
    for lbl, st in [("A", STYLE_F2_HOP1_A), ("B", STYLE_F2_HOP1_B)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {lbl} failed hygiene: {ph}"
    print("[Pre-Flight] F2 Hop 1 prompts passed hygiene!", flush=True)

    parent_wav = PROOF1_DIR / "v5_f2_proof1_C_4bar_s9503.wav"
    parent_tok = (PROOF1_DIR / "v5_f2_proof1_C_4bar_s9503_tokens.csv").read_text().strip()
    chords_eval = ["Em9", "A13", "Cmaj9", "B9", "Am9", "D13", "Cmaj9", "B9"] * 10

    runs = [
        {"run_id": "v5_f2_hop1_A_s9601", "style": STYLE_F2_HOP1_A, "lm_seed": 9601, "seed": 10601},
        {"run_id": "v5_f2_hop1_B_s9602", "style": STYLE_F2_HOP1_B, "lm_seed": 9602, "seed": 10602},
    ]

    report = []
    for cfg in runs:
        rid = cfg["run_id"]
        print(f"\n>>> Running {rid} (SAMPLE-EXACT F2 Proof 1 C anchor={ANCHOR_SEC}s -> 152.0s)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=HOP1_DIR,
            style=cfg["style"],
            lyrics=LYRICS_HOP1,
            abc="",
            cot="off",
            duration_sec=152.0,
            lm_seed=cfg["lm_seed"],
            seed=cfg["seed"],
            steps=32,
            source_tokens_csv=parent_tok,
            source_start_sec=0.0,
            source_end_sec=ANCHOR_SEC,
            parent_run_id="v5_f2_proof1_C_4bar_s9503",
            parent_wav_for_exact_prefix=parent_wav,
            timeout_sec=1200,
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
                "chorus2": (77.8, min(98.0, dur - 2.0)),
                "bridge": (min(98.0, dur - 4.0), min(122.0, dur - 1.0)),
                "final_ch": (min(122.0, dur - 3.0), dur - 0.5),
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

    out_json = HOP1_DIR / "v5_f2_hop1_report.json"
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\n=== V5 F2 HOP 1 COMPLETE: {out_json} ===", flush=True)


if __name__ == "__main__":
    main()
