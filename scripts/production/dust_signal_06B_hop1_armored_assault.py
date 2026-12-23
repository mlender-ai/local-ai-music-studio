#!/usr/bin/env python3
"""DUST SIGNAL OST 06B ('Iron Pulse' — Dark 120 BPM Industrial Synth-Metal Sci-Fi RTS Suite, ~5.5-Min) — Stage 2 / Hop 1.

Anchored BIT-EXACT on USER-SELECTED Rev2 Candidate B:
  `ost06_rev2_D2_iron_pulse_dark_seq_Dm_s14102`
  (Measured exact groove: `119.68 BPM` (`~120 BPM`), pure dark `D# Phrygian` (`D#, E, A#, B`), `vocals = -85.84 dB`:
   - `0:00-0:24`: relentless prowling dark 16th-note analog acid/Moog bass sequencer
   - `0:24-0:40`: resonant metallic industrial filter sweep rising over pulsing sequencer
   - `0:40.42-0:56.42`: EXACT 8 bars of crushing palm-muted `D# Phrygian` industrial metal guitar chugs
   - `0:56.43-0:58.44`: full industrial rock drums & dark synth explosion on Bar 9 Beat 1!)

Uses Apple Metal `yue-edit` (`cfg_mode="score_contrastive"`) at exact Bar 10 Beat 1 (`START_FRAME = 1461`, `58.44s`,
preserving `0:00..0:58.44` BIT-EXACT with ZERO overlap seam!) to generate Act II (`+86.0s`, cumulative `~2:24.4`):
  - Act II — Armored Foundry Assault:
    1. Rides straight off `0:56.43`'s full-drum explosion at locked `120 BPM` `D# Phrygian`.
    2. Unleashes crushing dual-tracked palm-muted & open industrial metal electric guitar riffs interlocked
       with the snarling 16th-note Moog bass sequencer, razor-sharp menacing 1990s digital FM workstation
       counter-riffs, hammering syncopated industrial rock drums with tight tom fills, and ominous low brass stabs.
    3. Strictly dark minor/Phrygian — ZERO bright 80s synthwave / major-key drift, ZERO vocals.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import validate_yue2_style_prompt
from scripts.production.dust_signal_06C_hop1_industrial_breach import (
    DATA_DIR,
    NEGATIVE_STYLE,
    run_hop,
)

S1_DIR = REPO_ROOT / "outputs/exports/DUST_SIGNAL_06_Theme06/Stage1_Rev2_DarkB/raw_takes"
OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_06_Theme06/Track06B_IronPulse_Suite"
H1_DIR = OUT_ROOT / "02_hop1_armored_assault"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06B_h1"
)
for d in (H1_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost06_rev2_D2_iron_pulse_dark_seq_Dm_s14102"
PARENT_WAV = S1_DIR / f"{PARENT_STEM}.wav"
PARENT_TOK = S1_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = S1_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((S1_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 1461  # 58.44s — exact Bar 10 Beat 1 (58.421s, right after Bar 9's 56.43s full-drum explosion!)
STOP_FRAME = TOTAL_PARENT_FRAMES

STYLE_B_H1_1 = (
    "Pure instrumental dark heavy 1990s sci-fi military industrial synth-metal soundtrack, 120 bpm, D# minor, "
    "driving forward relentlessly from the crashing rock drum explosion into an armored mechanized war assault, "
    "uniting crushing dual-tracked palm-muted and open low-tuned distorted electric guitar riffs tightly locked "
    "to the snarling 16th-note dark analog Moog acid bass sequencer, hammering punchy syncopated industrial rock "
    "drums with crisp metallic percussion and dynamic tom fills, menacing jagged D# phrygian 1990s digital FM "
    "workstation keyboard counter-riffs, and grim low orchestral brass stabs, fierce hostile space foundry combat "
    "momentum, tight raw industrial studio mix, strictly instrumental"
)

STYLE_B_H1_2 = (
    "Pure instrumental gritty cyberpunk RTS industrial progressive metal and dark analog synth OST, 120 bpm, D# minor, "
    "surging straight out of the heavy distorted guitar chug and drum slam with intense evolving mechanized riffs, "
    "intertwining razor-sharp low overdriven rhythm electric guitar power-chords, growling resonant analog bass "
    "sequencer pulses, sinister dissonant phrygian lead synthesizer themes trading bars with biting overdriven "
    "guitar licks, relentless driving human-feel rock drums with sharp snare accents and metallic clangs, and "
    "ominous dark cello and shadowed low brass chords, grim relentless armored advance, strictly instrumental"
)

NEG_B_STRICT = (
    NEGATIVE_STYLE
    + ", 80s retro pop synth lead, bright synthwave chords, cheerful arpeggio, major third, happy rock anthem"
)


def main() -> None:
    for nm, s in [("B_H1_1", STYLE_B_H1_1), ("B_H1_2", STYLE_B_H1_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    base_noise_runs = [[int(PARENT_REQ["seed"]), 0, TOTAL_PARENT_FRAMES]]
    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost06B_h1_1_armored_foundry_assault_ctx320_cfg215_s15201", STYLE_B_H1_1, 320, 2.15, 15201),
        ("ost06B_h1_2_mechanized_phrygian_riffevol_ctx260_cfg220_s15202", STYLE_B_H1_2, 260, 2.20, 15202),
    ]:
        r = run_hop(
            cid, style, ar_ctx, cfg, seed,
            parent_wav=PARENT_WAV,
            parent_tok=PARENT_TOK,
            parent_lat=PARENT_LAT,
            orig_style=PARENT_REQ["style"],
            orig_lyrics=PARENT_REQ["lyrics"],
            noise_runs=base_noise_runs,
            start_frame=START_FRAME,
            stop_frame=STOP_FRAME,
            target_length=2150,  # +86.0s -> ~2:24.44!
            earliest=2000,
            longest=2250,
            allow_end=False,
            out_dir=H1_DIR,
            aud_dir=AUD_DIR,
            negative_style=NEG_B_STRICT,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | "
            f"cent={r['darkness']['spectralCentroidHz']}Hz | topChroma={r['darkness']['topChroma'][:3]} | "
            f"prot={r['protectionPassed']} | AI={r['audioIntegrity']} | arc={r['rmsArcDb']} | "
            f"stems={r['newDemucsStemsDb']} | voc1st={r['vocalFirstOverMinus34dBSec']} | zeroVoc={r['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "track06B_hop1_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
