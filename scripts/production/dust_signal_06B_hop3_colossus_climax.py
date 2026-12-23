#!/usr/bin/env python3
"""DUST SIGNAL OST 06B ('Iron Pulse' — Dark 120 BPM Industrial Synth-Metal Sci-Fi RTS Suite, ~5.5-Min) — Stage 4 / Hop 3.

Anchored BIT-EXACT on ear-approved Hop 2 winner `B_H2_2`:
  `ost06B_h2_2_foundry_stealth_crescendo_ctx140_cfg225_s15302` (`221.68s`, locked `119.68 BPM`, `0.00 BPM` drift,
  pure dark `D# Phrygian`, ZERO human vocals, `AI = PASS` — mechanical bass-engine rev -> stealth industrial
  groove -> eerie alien siren callback 2:57 -> iconic Act I Moog sequencer & palm-muted guitar chug callback
  3:01-3:17 -> half-time war stomp & rising buildup 3:17-3:41!).
  Exact downbeat anchor: `START_FRAME = 5522` (`220.88s`, 19ms aligned to strong beat `220.899s`!).

Musical Role of Track 06B Hop 3 (`+80.0s` -> cumulative `~5:00.9`):
  - Act IV — Colossus Overdrive Climax:
    1. Detonates straight out of Act III's rising crescendo into the monumental armored warfare climax of *Iron Pulse*!
    2. Unites crushing dual-tracked low-tuned industrial metal guitar riffs, a ferocious searing dark `D# Phrygian`
       lead electric guitar solo with expressive bends and aggressive phrasing, the relentless snarling 16th-note
       Moog acid bass sequencer, thunderous industrial rock drum fills & crash cymbals, and grim towering low
       orchestral brass (French horns, bass trombones) & tense minor cello ostinatos.
    3. Strictly dark brutal minor/Phrygian — ZERO bright 80s synthwave, ZERO club EDM, ZERO human vocals.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import validate_yue2_style_prompt
from scripts.production.dust_signal_06B_hop1b_dark_industrial_fix import (
    NEG_LYRICS_DARK,
    OUT_ROOT,
)
from scripts.production.dust_signal_06B_hop2_reactor_breakdown import NEG_H2_DARK
from scripts.production.dust_signal_06C_hop1_industrial_breach import (
    DATA_DIR,
    run_hop,
)

H2_CDIR = OUT_ROOT / "03_hop2_reactor_breakdown/ost06B_h2_2_foundry_stealth_crescendo_ctx140_cfg225_s15302"
H3_DIR = OUT_ROOT / "04_hop3_colossus_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06B_h3"
)
for d in (H3_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost06B_h2_2_foundry_stealth_crescendo_ctx140_cfg225_s15302"
PARENT_WAV = H2_CDIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H2_CDIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H2_CDIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H2_CDIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 5522  # 220.88s — exact strong beat 220.899s at peak of Act III's rising buildup!
STOP_FRAME = int(PARENT_REQ["total_frames"])

STYLE_B_H3_1 = (
    "Pure instrumental monumental dark sci-fi industrial metal and symphonic war climax soundtrack, 120 bpm, D# minor, "
    "detonating directly from the rising industrial crescendo into an overwhelming armored siege climax, uniting "
    "crushing heavy dual-tracked low-tuned distorted electric guitar riffs, a ferocious searing dark D# phrygian "
    "lead electric guitar solo with agonizing expressive bends and fierce sustained vibrato battling a snarling "
    "16th-note dark analog Moog acid bass sequencer, thunderous human-feel industrial rock drums with explosive tom "
    "fills and roaring crash cymbals, and grim towering low orchestral French horns, bass trombones, and dark minor "
    "cello ostinatos, ruthless brutal dark war-machine scale, strictly instrumental"
)

STYLE_B_H3_2 = (
    "Pure instrumental colossal grim 1990s cyberpunk RTS industrial progressive metal climax OST, 120 bpm, D# minor, "
    "erupting seamlessly out of the mechanical tension build into a fierce relentless final battle, driving massive "
    "palm-muted and open low overdriven metal guitar power-chords tightly locked with growling dark analog synth bass "
    "pulses, razor-edged menacing low-mid industrial synthesizer counter-riffs trading furious phrases with weeping "
    "overdriven lead electric guitar lines, hammering syncopated industrial rock percussion with metallic foundry "
    "accents, and dark dramatic low brass and minor orchestral string chords, desperate fierce combat intensity, "
    "strictly instrumental"
)


def main() -> None:
    for nm, s in [("B_H3_1", STYLE_B_H3_1), ("B_H3_2", STYLE_B_H3_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost06B_h3_1_colossus_overdrive_guitar_climax_ctx320_cfg220_s15401", STYLE_B_H3_1, 320, 2.20, 15401),
        ("ost06B_h3_2_iron_citadel_war_machine_climax_ctx260_cfg225_s15402", STYLE_B_H3_2, 260, 2.25, 15402),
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
            target_length=2000,  # +80.0s -> ~5:00.88!
            earliest=1850,
            longest=2100,
            allow_end=False,
            out_dir=H3_DIR,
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

    out_json = DATA_DIR / "track06B_hop3_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
