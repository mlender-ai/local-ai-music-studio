#!/usr/bin/env python3
"""DUST SIGNAL OST 05C ('Cinder Elegy' — Dark Chamber-Gothic Cello & Acoustic Frontier Elegy, ~6-Min Suite) — Stage 5 / Hop 4 (Circular Epilogue).

Anchored BIT-EXACT on DIRECT-EAR-AUDITED Hop 3 Winner:
  `ost05C_h3_2_soaring_gothic_strings_ctx300_cfg220_s13302` (`306.839s`, `76.00 BPM` 0.000 drift, `AI=PASS`,
  `vocals=-68.94 dB` `voc1st=None` — soaring heartbreaking violin+cello climax -> dual acoustic guitar heroic
  counter-melody -> grand symphonic reprise -> strips cleanly to delicate solo E minor acoustic guitar at `301..306.8s`!).

Anchors at `START_FRAME = 7640` (`305.60s`, exact beat `305.596s`, inside the delicate drumless solo E minor
fingerpicked acoustic guitar epilogue motif!) with `allow_end = True` and `lyrics = "[instrumental]\\n\\n[instrumental]\\n"`
(ZERO `[outro]` tag — proven anti-vocal rule!) to generate `+36..54s` (`target_length = 1150` -> cumulative `~5:51.6`):
  - Act V — Lone Cello in the Dust (Circular Epilogue):
    1. Gently carries forward the quiet fingerpicked E minor acoustic guitar while welcoming back the lone
       weeping solo bowed cello theme from Act I (`E1 @ 0:00`).
    2. Gradually slows and thins to sparse echoing acoustic notes and a solitary mournful solo cello fading
       naturally (`<|music_end|>`) into dark cavernous desert resonance — creating a breathtaking circular Master
       ending AND an invisible seamless Gameplay Loop back to `0:00`!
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
    OUT_ROOT,
    run_hop_05c,
)
from scripts.production.dust_signal_05C_hop3_tragic_chamber_climax import NEGATIVE_STYLE_H3

H3_WIN_DIR = OUT_ROOT / "04_hop3_tragic_chamber_climax/ost05C_h3_2_soaring_gothic_strings_ctx300_cfg220_s13302"
PARENT_STEM = "ost05C_h3_2_soaring_gothic_strings_ctx300_cfg220_s13302"
PARENT_WAV = H3_WIN_DIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H3_WIN_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H3_WIN_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H3_WIN_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

H4_DIR = OUT_ROOT / "05_hop4_cinder_cello_epilogue"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05C_h4"
)
for d in (H4_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 7640  # 305.60s — exact beat 305.596s inside delicate drumless solo E minor acoustic guitar!
STOP_FRAME = TOTAL_PARENT_FRAMES

NEGATIVE_STYLE_H4 = (
    NEGATIVE_STYLE_H3
    + ", whistle, flute solo, piano ballad, organ, accordion, harp glissando, upbeat major ending, rock finale"
)

STYLE_C_H4_1 = (
    "Pure instrumental desolate dark chamber acoustic epilogue, 76 bpm, E minor, "
    "gently carrying forward the sparse intimate fingerpicked E minor acoustic guitar while welcoming back a lone weeping solo bowed cello sighing slowly across shadowy minor harmonies, "
    "gradually thinning out the acoustic guitar into rare ringing single notes and leaving one solitary mournful sustained low cello note decaying naturally into quiet cavernous desert wind resonance, "
    "peaceful tragic circular resolution, strictly instrumental"
)

STYLE_C_H4_2 = (
    "Pure instrumental dark gothic solo cello and sparse acoustic guitar closing coda, 76 bpm, E minor, "
    "unwinding tenderly from the delicate plucked E minor acoustic guitar into an elegiac final dialogue with a quiet mournful solo bowed cello and warm contrabass pedal hum, "
    "progressively softer and slower until one final lingering E minor cello resonance and distant acoustic string decay fade gently into dark stillness, "
    "intimate somber sanctuary silence, strictly instrumental"
)


def main() -> None:
    for nm, s in [("C_H4_1", STYLE_C_H4_1), ("C_H4_2", STYLE_C_H4_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost05C_h4_1_lone_cello_dust_epilogue_ctx200_cfg215_s13401", STYLE_C_H4_1, 200, 2.15, 13401),
        ("ost05C_h4_2_cinder_sanctuary_coda_ctx120_cfg220_s13402", STYLE_C_H4_2, 120, 2.20, 13402),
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
            target_length=1150,  # +46.0s -> ~5:51.6
            earliest=900,        # +36.0s -> ~5:41.6
            longest=1350,        # +54.0s -> ~5:59.6
            allow_end=True,
            out_dir=H4_DIR,
            aud_dir=AUD_DIR,
            lyrics="[instrumental]\n\n[instrumental]\n",  # NEVER [outro]!
            negative_style=NEGATIVE_STYLE_H4,
            negative_lyrics=DEFAULT_NEGATIVE_LYRICS_05C,
            temperature=0.86,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | endedNat={r['endedNaturally']} | "
            f"BPM={r['bpm']} | prot={r['protectionPassed']} | AI={r['audioIntegrity']} | "
            f"arc={r['rmsArcDb']} | stems={r['newDemucsStemsDb']} | voc1st={r['vocalFirstOverMinus30dBSec']} | lowDrum={r['lowDrumProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "track05C_hop4_outro_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
