#!/usr/bin/env python3
"""DUST SIGNAL OST 05C ('Cinder Elegy') — Stage 3 / Hop 2B (Root-Cause Fix for Hop 2).

Root-Cause Diagnosis of Rejected Hop 2 Round 1 Takes (Policy 07):
  - `C_H2_1` (REJECTED): Anchoring at `START_FRAME = 3655` (`146.20s`, quiet descending cadence `-19 dB`) +
    prompting a sparse drop caused two dead-silence breaks (`AI=FAIL`) and a switch into electronic synth beats.
  - `C_H2_2` (REJECTED): Leaving a bare acoustic guitar pocket led to flamenco/pop percussion at `174s` and
    unwanted male vocals ("all the way home") entering at `+78s` (`224s`).

Four Targeted Engineering Fixes in Hop 2B (Candidates 3 & 4 of max 6):
  1. Move `START_FRAME` earlier to `3498` (`139.92s`, exact beat `139.900s`, exact 26 bars from `57.76s`,
     RMS `-12.3..-14.9 dB`) right inside active weeping cello + acoustic guitar (ZERO cadence drop-off!).
  2. Expand `ar_context_limit = 340` (`13.6s` -> `126.3..139.9s`, 100% pure drumless cello + acoustic duet).
  3. Keep continuous foreground dark chamber melodies (deep low-register cello, weeping viola counterpoint,
     mournful chamber strings & warm fingerpicked E minor acoustic guitar) — shifting emotional color via
     register, Phrygian/Dorian harmony, and layered dark string harmony rather than bare pop-guitar pockets!
  4. Tighten `target_length = 2000` (`+80.0s` -> `~3:39.9`), boost `cfg_scale = 2.15 / 2.20`, and reinforce
     `NEGATIVE_STYLE` against acoustic pop, flamenco percussion, cajon, shakers, vocals, and silence breaks.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import validate_yue2_style_prompt
from scripts.production.dust_signal_05C_hop1_chamber_duet import (
    DATA_DIR,
    DEFAULT_NEGATIVE_LYRICS_05C,
    DEFAULT_NEGATIVE_STYLE_05C,
    OUT_ROOT,
    run_hop_05c,
)

H1_WIN_DIR = OUT_ROOT / "02_hop1_chamber_duet/ost05C_h1_2_sanctuary_elegy_ctx280_cfg205_s13102"
PARENT_STEM = "ost05C_h1_2_sanctuary_elegy_ctx280_cfg205_s13102"
PARENT_WAV = H1_WIN_DIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H1_WIN_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H1_WIN_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H1_WIN_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

H2B_DIR = OUT_ROOT / "03b_hop2b_chamber_nocturne"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05C_h2b"
)
for d in (H2B_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 3498  # 139.92s — exact beat 139.900s (26.00 bars from 57.76s), inside active cello + guitar!
STOP_FRAME = TOTAL_PARENT_FRAMES

NEGATIVE_STYLE_H2B = (
    DEFAULT_NEGATIVE_STYLE_05C
    + ", acoustic pop, singer-songwriter, flamenco, rumba, cajon, bongo, conga, shaker, tambourine, rimshot, "
    "percussion groove, rhythmic beat, drum loop, electronic beat, silence break, sudden stop, staccato synth"
)

STYLE_C_H2B_1 = (
    "Pure instrumental dark gothic chamber acoustic game soundtrack, 76 bpm, E minor, "
    "flowing continuously from the weeping solo cello and fingerpicked acoustic guitar into a deeper somber nocturnal variation, "
    "exploring mournful low-register bowed cello melodies answering warm dark viola counterpoint over intricate steady E minor and phrygian fingerpicked acoustic guitar arpeggios, "
    "supported by deep sustained bowed contrabass drones and delicate twelve-string acoustic resonance, "
    "gradually deepening harmonic sorrow and chamber string richness across dark echoing sanctuary acoustics, strictly instrumental"
)

STYLE_C_H2B_2 = (
    "Pure instrumental tragic dark chamber strings and fingerpicked acoustic guitar OST, 76 bpm, E minor, "
    "sustaining seamless dark emotional continuity as the solo bowed cello descends into brooding melancholic phrases intertwined with sorrowful dark viola and second cello harmonies, "
    "crisp intimate steel-string acoustic guitar fingerpicking weaving steady dark minor chord progressions beneath the weeping bowed strings, "
    "building slow organic acoustic chamber tension in cavernous dusty twilight reverb, strictly instrumental"
)


def main() -> None:
    for nm, s in [("C_H2B_1", STYLE_C_H2B_1), ("C_H2B_2", STYLE_C_H2B_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost05C_h2b_1_somber_cello_viola_ctx340_cfg215_s13211", STYLE_C_H2B_1, 340, 2.15, 13211),
        ("ost05C_h2b_2_twilight_chamber_duet_ctx320_cfg220_s13212", STYLE_C_H2B_2, 320, 2.20, 13212),
    ]:
        r = run_hop_05c(
            cid, style, ar_ctx, cfg, seed,
            parent_wav=PARENT_WAV,
            parent_tok=PARENT_TOK,
            parent_lat=PARENT_LAT,
            orig_style=PARENT_REQ["style"],
            orig_lyrics=PARENT_REQ["lyrics"],
            noise_runs=PARENT_REQ["noise_runs"],
            start_frame=START_FRAME,
            stop_frame=STOP_FRAME,
            target_length=2000,  # +80.0s -> ~3:39.9
            earliest=1880,
            longest=2100,
            allow_end=False,
            out_dir=H2B_DIR,
            aud_dir=AUD_DIR,
            negative_style=NEGATIVE_STYLE_H2B,
            negative_lyrics=DEFAULT_NEGATIVE_LYRICS_05C,
            temperature=0.87,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | prot={r['protectionPassed']} | "
            f"AI={r['audioIntegrity']} | arc={r['rmsArcDb']} | stems={r['newDemucsStemsDb']} | "
            f"voc1st={r['vocalFirstOverMinus30dBSec']} | lowDrum={r['lowDrumProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "track05C_hop2b_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
