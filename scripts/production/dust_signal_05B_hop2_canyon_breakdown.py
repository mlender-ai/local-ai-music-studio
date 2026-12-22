#!/usr/bin/env python3
"""DUST SIGNAL OST 05B ('Rusted Relic' — Rhythmic Dark Acoustic & Desert Slide Noir, ~6-Min Suite) — Stage 3 / Hop 2.

Anchored BIT-EXACT on ear-approved Hop 1 winner `B_H1_2`:
  `ost05B_h1_2_noir_acoustic_pulse_ctx280_cfg200_s12102` (`148.56s`, `71.78 BPM`, `A minor`, `vocals=-84.06 dB`!).
  Exact beat anchor: `START_FRAME = 3688` (`147.52s`, beat @ `147.523s`, ZERO overlap seam!).

Musical Role of Track 05B Hop 2 (`+92.0s` -> cumulative `~3:59.5` of our `~6:00` suite):
  - Act III — Midnight Desert Canyon Breakdown, Haunted Acoustic Reflection & Tension Rebuild:
    1. Releases cleanly out of Act II's soaring overdriven desert slide climax into a cavernous, brooding midnight
       breakdown: bare sparse fingerpicked A minor steel-string acoustic guitar, echoing open harmonics, deep desert
       wind analog sub-drone, weeping solo cello & ghostly soft bottleneck slide sighs.
    2. Gradually re-ignites hypnotic dark acoustic strumming and ominous low bass tension toward the end of Act III,
       priming the monumental Act IV climax!
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import validate_yue2_style_prompt
from scripts.production.dust_signal_05B_hop1_desert_slide_groove import (
    DATA_DIR,
    OUT_ROOT,
    run_hop,
)

H1_CDIR = OUT_ROOT / "02_hop1_desert_slide_groove/ost05B_h1_2_noir_acoustic_pulse_ctx280_cfg200_s12102"
H2_DIR = OUT_ROOT / "03_hop2_canyon_breakdown"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05B_h2"
)
for d in (H2_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost05B_h1_2_noir_acoustic_pulse_ctx280_cfg200_s12102"
PARENT_WAV = H1_CDIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H1_CDIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H1_CDIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H1_CDIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 3688  # 147.52s — exact beat 147.523s!
STOP_FRAME = int(PARENT_REQ["total_frames"])

STYLE_B_H2_1 = (
    "Pure instrumental desolate midnight desert canyon dark acoustic breakdown game soundtrack, 72 bpm, A minor, "
    "releasing out of the soaring desert slide climax into vast quiet hollow canyon stillness, "
    "featuring intimate raw solo steel-string acoustic guitar fingerpicked arpeggios and sparse open minor harmonics "
    "over a deep ominous low analog desert wind drone, mournful low bowed solo cello counter-phrases, "
    "and ghostly distant echoing acoustic slide cries, then slowly rebuilding ominous tension through hypnotic dark "
    "twelve-string acoustic picking and brooding contrabass swells, atmospheric nocturnal desolation, strictly instrumental"
)

STYLE_B_H2_2 = (
    "Pure instrumental atmospheric dark space-western gothic acoustic interlude and tension build, 72 bpm, A minor, "
    "unwinding smoothly from the heavy slide riff into sparse haunting solo acoustic guitar chords and deep cavernous shadow, "
    "intertwining intimate melancholy fingerpicked steel acoustic guitar, aching bowed cello and dark viola drones, "
    "and wistful echoing desert slide whispers, gradually gathering dark rhythmic momentum with insistent muted acoustic strumming "
    "and deep resonant acoustic bass pulse preparing an epic storm, cinematic desert noir, strictly instrumental"
)


def main() -> None:
    for nm, s in [("B_H2_1", STYLE_B_H2_1), ("B_H2_2", STYLE_B_H2_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost05B_h2_1_midnight_canyon_acoustic_ctx160_cfg205_s12201", STYLE_B_H2_1, 160, 2.05, 12201),
        ("ost05B_h2_2_desolate_cello_rebuild_ctx220_cfg195_s12202", STYLE_B_H2_2, 220, 1.95, 12202),
    ]:
        r = run_hop(
            cid, style, ar_ctx, cfg, seed,
            parent_wav=PARENT_WAV,
            parent_tok=PARENT_TOK,
            parent_lat=PARENT_LAT,
            orig_style=PARENT_REQ["style"],
            orig_lyrics=PARENT_REQ["lyrics"],
            noise_runs=PARENT_REQ["noise_runs"],
            start_frame=START_FRAME,
            stop_frame=STOP_FRAME,
            target_length=2300,  # +92.0s -> 3:59.52!
            earliest=2150,
            longest=2400,
            allow_end=False,
            out_dir=H2_DIR,
            aud_dir=AUD_DIR,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | prot={r['protectionPassed']} | "
            f"AI={r['audioIntegrity']} | arc={r['rmsArcDb']} | stems={r['newDemucsStemsDb']} | "
            f"voc1st={r['vocalFirstOverMinus34dBSec']} | zeroVoc={r['zeroVocalClean']} | lowDrum={r['lowDrumProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "track05B_hop2_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
