#!/usr/bin/env python3
"""DUST SIGNAL OST 06B ('Iron Pulse' — Dark 120 BPM Industrial Synth-Metal Sci-Fi RTS Suite, ~5.5-Min) — Stage 2B / Hop 1B.

DIRECT EAR-AUDIT ROOT-CAUSE FIX ON HOP 1:
  - In `D2` (`ost06_rev2_D2_iron_pulse_dark_seq_Dm_s14102`), `0:00.00-0:56.42` is 100% ice-cold dark `D# Phrygian`
    prowling 16th-note Moog acid sequencer (`0:00-0:40`) + 8 exact bars of crushing palm-muted industrial metal
    guitar chugs (`0:40.42-0:56.42`) with ZERO bright synth!
  - At `0:56.43`, a shimmering bright high synth entered; anchoring Hop 1 at `58.44s` fed those 2 seconds into AR
    context and caused `0:56-1:24` to carry a bright synth melody.
  - FIX: Anchor BIT-EXACT at **`START_FRAME = 1411` (`56.44s`, exact Bar 9 Beat 1 — immediately before the bright
    synth!)**, so AR context (`ar_ctx = 300 / 240`, covering `44.4-56.4s`) hears ONLY crushing dark `D# Phrygian`
    industrial metal guitar chugs + snarling 16th-note Moog bass!

Musical Role of Hop 1B (`+88.0s` -> cumulative `~2:24.4`):
  - Act II — Dark Iron Foundry Siege (100% Dark `D# Phrygian`, ZERO bright shimmering synth):
    1. Slams heavy tight industrial rock drums directly onto `D2`'s crushing `0:40-0:56.44` palm-muted guitar & Moog chug.
    2. Evolves through ruthless mechanized dual-guitar power riffs, snarling low-register analog acid bass sequences,
       sinister dark metallic industrial clangs & tom fills, gritty brooding overdriven guitar counter-riffs, and
       ominous shadowed low orchestral brass/cello hits.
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
H1B_DIR = OUT_ROOT / "02b_hop1b_dark_foundry_siege"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06B_h1b"
)
for d in (H1B_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost06_rev2_D2_iron_pulse_dark_seq_Dm_s14102"
PARENT_WAV = S1_DIR / f"{PARENT_STEM}.wav"
PARENT_TOK = S1_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = S1_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((S1_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 1411  # 56.44s — exact Bar 9 Beat 1 (56.427s, immediately BEFORE the bright high synth!)
STOP_FRAME = TOTAL_PARENT_FRAMES

STYLE_B_H1B_1 = (
    "Pure instrumental brutal dark 1990s sci-fi industrial metal and snarling analog bass soundtrack, 120 bpm, D# minor, "
    "slamming heavy punchy industrial rock drums directly onto the crushing palm-muted distorted electric guitar chug "
    "and prowling 16th-note dark Moog acid bass sequencer, driving through relentless low-tuned D# phrygian industrial "
    "metal guitar riffs, gritty rhythmic syncopated snare and thunderous tom fills, raw clanging metallic foundry "
    "percussion, growling sub-bass synth pulses, and sinister low-register brooding dark brass stabs, bleak oppressive "
    "armored warfare tension, thick dark aggressive studio mix, strictly instrumental"
)

STYLE_B_H1B_2 = (
    "Pure instrumental grim mechanized cyberpunk RTS industrial rock and dark acid synth OST, 120 bpm, D# minor, "
    "exploding cleanly out of the palm-muted metal guitar riff with heavy stomping industrial rock drums and razor-tight "
    "groove, weaving menacing dual low distorted electric guitar riffs in D# phrygian with snarling resonant 16th-note "
    "analog Moog bass filter sweeps, jagged dark low-mid industrial synthesizer stabs, pounding syncopated drum breaks "
    "with metallic hits, and dark brooding low cello ostinatos, ruthless cold iron war-machine momentum, strictly instrumental"
)

NEG_B_ULTRA_DARK = (
    NEGATIVE_STYLE
    + ", shimmering synth pad, bright high synth lead, 80s retro synthwave melody, glittering arpeggio, bell melody, "
    "chime, bright keyboard, uplifting chords, major third, happy rock anthem, synthpop, eurodance, trance lead"
)

NEG_LYRICS_DARK = (
    "[verse]\nSinging vocals lyrics choir over bright shimmering 80s synthwave happy major key pop keyboard melody\n"
)


def main() -> None:
    for nm, s in [("B_H1B_1", STYLE_B_H1B_1), ("B_H1B_2", STYLE_B_H1B_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    base_noise_runs = [[int(PARENT_REQ["seed"]), 0, TOTAL_PARENT_FRAMES]]
    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost06B_h1b_1_brutal_foundry_chug_ctx300_cfg220_s15211", STYLE_B_H1B_1, 300, 2.20, 15211),
        ("ost06B_h1b_2_mechanized_acid_metal_ctx240_cfg225_s15212", STYLE_B_H1B_2, 240, 2.25, 15212),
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
            target_length=2200,  # +88.0s -> ~2:24.44!
            earliest=2050,
            longest=2300,
            allow_end=False,
            out_dir=H1B_DIR,
            aud_dir=AUD_DIR,
            negative_style=NEG_B_ULTRA_DARK,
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

    out_json = DATA_DIR / "track06B_hop1b_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
