#!/usr/bin/env python3
"""Go_Loco_TechHouse_02 Track C ('Sub Pit Loco' — Heavy-Bass Hypnotic Club Mix) — Stage 3 / Hop 2.

Anchored BIT-EXACT on Ear-Approved Hop 1 Winner:
  `spl_h1_1_locked_heavy_groove_ctx380_s16101`
  - Exact locked tempo: `123.05 BPM` (`0.000 BPM` drift from HB1!)
  - Anchor frame: `START_FRAME = 3032` (`121.28s`, exact Beat 88 downbeat right after H1_1's filter tension turn!)

Strict Heavy-Bass / Low-Variation Discipline:
  - Executes the ONE AND ONLY short dark warehouse breakdown of the entire track (~12-16s, mirroring Go Loco's
    single 2:20-2:31 breakdown): kick drops out cleanly into dark cavernous space, pulsing filtered sub-bass
    tension, tight snare build, and ONE ice-cold whispered "Loco." drop cue.
  - IMMEDIATELY SLAMS BACK INTO THE EXACT SAME COLOSSAL DARK ROLLING SUB-BASSLINE & DRY 123 BPM KICK at peak
    warehouse intensity (~2:16-3:07, 50+ straight seconds of locked heavy low-end!) — ZERO new wandering melodies,
    ZERO sax/brass/flute, ZERO bright synth leads, ZERO pop vocals!
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import validate_yue2_style_prompt
from scripts.production.go_loco_02C_hop1_locked_groove import (
    DATA_DIR,
    NEGATIVE_LYRICS_HEAVY_LOCK,
    NEGATIVE_STYLE_HEAVY_LOCK,
    OUT_ROOT,
    run_heavy_hop,
)

H1_CID = "spl_h1_1_locked_heavy_groove_ctx380_s16101"
H1_DIR = OUT_ROOT / "02_hop1_locked_groove" / H1_CID
H2_DIR = OUT_ROOT / "03_hop2_breakdown_return"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_02C_h2"
)
for d in (H2_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_WAV = H1_DIR / f"{H1_CID}_full.wav"
PARENT_TOK = H1_DIR / f"{H1_CID}_tokens.csv"
PARENT_LAT = H1_DIR / f"{H1_CID}_latents.vae"
PARENT_REQ = json.loads((H1_DIR / f"{H1_CID}_request.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = int(PARENT_REQ["total_frames"])
START_FRAME = 3032  # 121.28s — exact Beat 88 downbeat (121.296s) right on H1_1's filter turn!
STOP_FRAME = TOTAL_PARENT_FRAMES

NEG_H2_STRICT = (
    NEGATIVE_STYLE_HEAVY_LOCK.replace(", long ambient breakdown, quiet interlude", "")
    + ", long quiet section, second breakdown, tempo change, melodic solo, bright arpeggio"
)

STYLE_SPL_H2_1 = (
    "Dark heavy underground minimal tech house peak climax, 123 bpm, G# minor phrygian, "
    "opening directly into one brief tense kick-out dark warehouse breakdown with eerie cavernous sub-drone, "
    "low-pass filtered bassline pulsing and a crisp rising snare build punctuated by one single ice-cold whispered "
    "Spanish cue before slamming straight back into the exact same colossal gritty rolling sub-bassline riff and "
    "chest-pounding dry four-on-the-floor kick at maximum warehouse power, driving relentlessly with razor-crisp "
    "offbeat hi-hats, dry tight claps, dark analog bass distortion grit and stripped empty midrange, "
    "pure heavy low-end club hypnosis, loud punchy warehouse DJ mix"
)

STYLE_SPL_H2_2 = (
    "Heavy dark Ibiza afterhours warehouse minimal tech house climax drop, 123 bpm, G# minor phrygian, "
    "briefly pulling the kick out for a tight dark ten-second tension breakdown with filtered rolling bass pulse, "
    "sharp snare tension roll and one dry ice-cold whispered cue, then detonating directly back onto the exact same "
    "monstrous booming rolling sub-bassline motif and slamming 909 kick for an unstoppable heavy-bass peak groove "
    "with crisp metallic offbeat hi-hats, tight club claps and brooding dark resonance sweeps, "
    "massive sub-bass dominance, stripped dark midrange, tight club mastering"
)

LYRICS_H2 = """[bridge]
Loco

[instrumental]

[instrumental]

[instrumental]

[instrumental]
"""


def main() -> None:
    for nm, s in [("SPL_H2_1", STYLE_SPL_H2_1), ("SPL_H2_2", STYLE_SPL_H2_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("spl_h2_1_single_breakdown_heavy_return_ctx180_s16201", STYLE_SPL_H2_1, 180, 2.25, 16201),
        ("spl_h2_2_tight_breakdown_sub_climax_ctx220_s16202", STYLE_SPL_H2_2, 220, 2.25, 16202),
    ]:
        r = run_heavy_hop(
            cid, style, LYRICS_H2, ar_ctx, cfg, seed,
            parent_wav=PARENT_WAV,
            parent_tok=PARENT_TOK,
            parent_lat=PARENT_LAT,
            orig_style=PARENT_REQ["style"],
            orig_lyrics=PARENT_REQ["lyrics"],
            noise_runs=PARENT_REQ["noise_runs"],
            start_frame=START_FRAME,
            stop_frame=STOP_FRAME,
            target_length=1650,  # +66.0s -> ~3:07.28!
            earliest=1550,
            longest=1750,
            allow_end=False,
            out_dir=H2_DIR,
            aud_dir=AUD_DIR,
            negative_style=NEG_H2_STRICT,
            negative_lyrics=NEGATIVE_LYRICS_HEAVY_LOCK,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s | BPM={r['bpm']} | subVsMid={r['subVsMidDb']:+.2f}dB | "
            f"bass-other={r['bassMinusOtherDb']:+.2f}dB | sim4={r['motif4BarSim']} | seam={r['seamDeltaRatio']} | "
            f"prot={r['protectionPassed']} | AI={r['audioIntegrity']} | vocAct={r['vocalActivePct']}% | subArc={r['subBass35_110HzArcDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "track02C_subpitloco_hop2_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
