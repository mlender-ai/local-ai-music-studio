#!/usr/bin/env python3
"""DUST SIGNAL OST 06B ('Iron Pulse' — Dark 120 BPM Industrial Synth-Metal Sci-Fi RTS Suite, ~5.5-Min) — Stage 3 / Hop 2.

Anchored BIT-EXACT on ear-approved Hop 1B winner `B_H1B_1`:
  `ost06B_h1b_1_brutal_foundry_chug_ctx300_cfg220_s15211` (`144.44s`, locked `119.68 BPM`, `0.00 BPM` drift,
  pure dark `D# Phrygian`, ZERO bright 80s synth, ZERO human vocals, `AI = PASS`:
  - `0:00-0:56.44`: prowling Moog acid sequencer + 8 bars crushing palm-muted guitar chugs (`D2` bit-exact)
  - `0:56.44-2:09`: eerie alien synth siren + brutal cyber-glitch risers + Mick Gordon-style industrial synth-metal
  - `2:09-2:23.68`: stripped minimal industrial stomp + 2-bar rising cyber-glitch sweep!)
  Exact riser-peak anchor: `START_FRAME = 3592` (`143.68s`, right as the 2-bar cyber-glitch riser peaks into Bar downbeat!).

Musical Role of Track 06B Hop 2 (`+78.0s` -> cumulative `~3:41.7`):
  - Act III — Reactor Core Stealth Breakdown & Tension Rebuild:
    1. Releases dramatically out of Act II's cyber-glitch riser into a cavernous, tense dark foundry/reactor-core
       stealth breakdown — dropping heavy distorted guitars and pounding rock drums back to create huge dynamic contrast!
    2. Features low-pass-filtered prowling 16th-note analog Moog acid bass (echoing Act I `0:00`), stark echoing
       metallic foundry pings, brooding low bowed cello & ominous dark analog sub-drones, and eerie pitch-bent
       sci-fi warning synths in `D# Phrygian`.
    3. Steadily opens the resonant Moog filter & builds crisp syncopated industrial tom/snare rolls and ominous
       dark low brass swells in the second half of Act III, launching straight into Act IV's colossal climax!
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import validate_yue2_style_prompt
from scripts.production.dust_signal_06B_hop1b_dark_industrial_fix import (
    NEG_B_ULTRA_DARK,
    NEG_LYRICS_DARK,
    OUT_ROOT,
)
from scripts.production.dust_signal_06C_hop1_industrial_breach import (
    DATA_DIR,
    run_hop,
)

H1B_CDIR = OUT_ROOT / "02b_hop1b_dark_foundry_siege/ost06B_h1b_1_brutal_foundry_chug_ctx300_cfg220_s15211"
H2_DIR = OUT_ROOT / "03_hop2_reactor_breakdown"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06B_h2"
)
for d in (H2_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost06B_h1b_1_brutal_foundry_chug_ctx300_cfg220_s15211"
PARENT_WAV = H1B_CDIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H1B_CDIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H1B_CDIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H1B_CDIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 3592  # 143.68s — right at peak of B_H1B_1's 2-bar cyber-glitch riser!
STOP_FRAME = int(PARENT_REQ["total_frames"])

STYLE_B_H2_1 = (
    "Pure instrumental tense dark sci-fi reactor-core stealth breakdown and ominous industrial rebuild soundtrack, "
    "120 bpm, D# minor, dropping suddenly out of the cybernetic riser impact into cavernous shadowed space-foundry "
    "stillness, featuring a muffled low-pass-filtered 16th-note analog Moog acid bass pulse echoing across empty "
    "metal chambers, sparse clanging industrial sonar percussion, brooding low bowed cello and deep ominous dark "
    "analog sub-drones, and eerie faint alien synth pitch bends in D# phrygian, then steadily sweeping open the "
    "snarling resonant acid bass filter with rising metallic industrial snare and tom tension rolls preparing an "
    "explosive armored assault, cold bleak sci-fi suspense, strictly instrumental"
)

STYLE_B_H2_2 = (
    "Pure instrumental cold ominous 1990s cyberpunk military fortress atmospheric interlude and relentless mechanical "
    "crescendo OST, 120 bpm, D# minor, unwinding cleanly from the heavy glitch drop into dark pulsing subterranean "
    "tension, weaving stripped-back prowling dark analog acid bass sequencer lines, shadowed echoing metallic "
    "percussion hits, dark reverb-soaked clean electric guitar phrygian harmonics, and grim low orchestral French horn "
    "and contrabass swells, gradually igniting heavy filtered palm-muted guitar chugs and thunderous syncopated "
    "industrial drum fills building toward a massive dark battle climax, strictly instrumental"
)

NEG_H2_DARK = (
    NEG_B_ULTRA_DARK
    + ", four on the floor club kick, techno beat, house beat, spoken voice, robotic speech, radio chatter"
)


def main() -> None:
    for nm, s in [("B_H2_1", STYLE_B_H2_1), ("B_H2_2", STYLE_B_H2_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost06B_h2_1_reactor_core_stealth_ctx180_cfg220_s15301", STYLE_B_H2_1, 180, 2.20, 15301),
        ("ost06B_h2_2_foundry_stealth_crescendo_ctx140_cfg225_s15302", STYLE_B_H2_2, 140, 2.25, 15302),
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
            target_length=1950,  # +78.0s -> ~3:41.68!
            earliest=1800,
            longest=2050,
            allow_end=False,
            out_dir=H2_DIR,
            aud_dir=AUD_DIR,
            negative_style=NEG_H2_DARK,
            negative_lyrics=NEG_LYRICS_DARK,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | "
            f"cent={r['darkness']['spectralCentroidHz']}Hz | topChroma={r['darkness']['topChroma'][:3]} | "
            f"prot={r['protectionPassed']} | AI={r['audioIntegrity']} | arc={r['rmsArcDb']} | "
            f"stems={r['newDemucsStemsDb']} | voc1st={r['vocalFirstOverMinus34dBSec']} | zeroVoc={r['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "track06B_hop2_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
