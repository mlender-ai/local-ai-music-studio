#!/usr/bin/env python3
"""DUST SIGNAL OST 05B ('Rusted Relic' — Rhythmic Dark Acoustic & Desert Slide Noir, ~6-Min Suite) — Stage 4 / Hop 3.

Anchored BIT-EXACT on ear-approved Hop 2 winner `B_H2_1`:
  `ost05B_h2_1_midnight_canyon_acoustic_ctx160_cfg205_s12201` (`239.52s`, `71.78 BPM`, `A minor`, `vocals=-76.82 dB`).
  Exact beat anchor: `START_FRAME = 5964` (`238.56s`, beat @ `238.568s` inside the bare solo dark acoustic riff!).

Musical Role of Track 05B Hop 3 (`+76.0s` -> cumulative `~5:14.5` of our `~6:00` suite):
  - Act IV — Monumental Desert Nocturne & Weeping Slide Climax:
    1. Erupts organically out of Act III's bare solo A minor acoustic guitar riff into Track 05B's emotional peak:
       soaring, raw, soul-rending weeping overdriven bottleneck slide electric guitar soloing above dual shimmering
       dark acoustic strumming guitars, massive slow-stomping 72 BPM frontier drums, deep prowling electric/acoustic
       bass, and sweeping brooding dark low cello & symphonic strings!
    2. Strictly ZERO vocals, ZERO trap/EDM beats, ZERO bright brass/glockenspiel!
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

H2_CDIR = OUT_ROOT / "03_hop2_canyon_breakdown/ost05B_h2_1_midnight_canyon_acoustic_ctx160_cfg205_s12201"
H3_DIR = OUT_ROOT / "04_hop3_desert_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05B_h3"
)
for d in (H3_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost05B_h2_1_midnight_canyon_acoustic_ctx160_cfg205_s12201"
PARENT_WAV = H2_CDIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H2_CDIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H2_CDIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H2_CDIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 5964  # 238.56s — exact beat 238.568s inside bare solo acoustic guitar riff!
STOP_FRAME = int(PARENT_REQ["total_frames"])

STYLE_B_H3_1 = (
    "Pure instrumental epic dark space-western acoustic and blues-noir rock climax game soundtrack, 72 bpm, A minor, "
    "building powerfully out of the stark solo dark acoustic guitar riff into a monumental tragic desert nocturne climax, "
    "featuring dual driving steel-string and twelve-string acoustic guitars locked with massive slow-stomping dry live acoustic rock drums, "
    "deep resonant prowling bass, sweeping tragic brooding dark cello and low symphonic string chords, "
    "and an unforgettable soaring raw weeping overdriven blues-noir bottleneck slide lead guitar solo climbing to emotional peak grandeur, "
    "cinematic desolate frontier majesty, warm vintage tube amp tone, strictly instrumental"
)

STYLE_B_H3_2 = (
    "Pure instrumental brooding atmospheric dark desert frontier climax OST, 72 bpm, A minor, "
    "erupting from the solitary acoustic picking into a colossal slow-burning gothic western rock anthem "
    "driven by hypnotic pounding dark acoustic strumming, thunderous slow half-time acoustic drums with deep tom swells, "
    "thick warm electric bass, cavernous dark low string pads, and searing expressive weeping lead slide electric guitar bends "
    "reaching tragic heroic heights across the barren frontier, raw studio weight, strictly instrumental"
)


def main() -> None:
    for nm, s in [("B_H3_1", STYLE_B_H3_1), ("B_H3_2", STYLE_B_H3_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost05B_h3_1_epic_slide_strings_climax_ctx240_cfg190_s12301", STYLE_B_H3_1, 240, 1.90, 12301),
        ("ost05B_h3_2_gothic_western_anthem_ctx320_cfg195_s12302", STYLE_B_H3_2, 320, 1.95, 12302),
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
            target_length=1900,  # +76.0s -> 5:14.56!
            earliest=1775,
            longest=2000,
            allow_end=False,
            out_dir=H3_DIR,
            aud_dir=AUD_DIR,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | prot={r['protectionPassed']} | "
            f"AI={r['audioIntegrity']} | arc={r['rmsArcDb']} | stems={r['newDemucsStemsDb']} | "
            f"voc1st={r['vocalFirstOverMinus34dBSec']} | zeroVoc={r['zeroVocalClean']} | lowDrum={r['lowDrumProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "track05B_hop3_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
