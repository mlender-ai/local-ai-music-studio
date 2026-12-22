#!/usr/bin/env python3
"""DUST SIGNAL OST 05C ('Cinder Elegy' — Dark Chamber-Gothic Cello & Acoustic Frontier Elegy, ~6-Min Suite) — Stage 3 / Hop 2.

Anchored BIT-EXACT on DIRECT-EAR-AUDITED Hop 1 Winner:
  `ost05C_h1_2_sanctuary_elegy_ctx280_cfg205_s13102` (`147.759s`, `76.00 BPM` 0.000 drift, `drums=-71.21 dB`,
  zero human vocals — haunting weeping solo cello & warm E minor fingerpicked acoustic guitar chamber duet!).

Anchors at `START_FRAME = 3655` (`146.20s` — EXACTLY 28.00 bars / 7 four-bar phrases from `57.76s`, right as
Act II's weeping cello reprise gracefully resolves onto the E minor cadence!) to generate `+90.0s` (`~3:56.2`):
  - Act III — Hollow Chapel (Intimate Dark Acoustic Guitar, Low Pizzicato & Shivering Chamber Suspense):
    1. Steps back into an intimate moonlit sanctuary: intricate dark E minor / Phrygian fingerpicked acoustic
       & twelve-string guitar arpeggios paired with resonant low plucked contrabass/cello pizzicato and tender
       low-register bowed cello answers.
    2. Gradually builds aching gothic suspense across the second half with shivering bowed viola & cello
       swells, deeper minor harmonic shifts, and growing chamber richness preparing for Act IV's tragic climax.
    3. Strictly pure organic acoustic-chamber ensemble: ZERO vocals, ZERO rock/trap drums, ZERO bells/brass.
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
    OUT_ROOT,
    run_hop_05c,
)

H1_WIN_DIR = OUT_ROOT / "02_hop1_chamber_duet/ost05C_h1_2_sanctuary_elegy_ctx280_cfg205_s13102"
PARENT_STEM = "ost05C_h1_2_sanctuary_elegy_ctx280_cfg205_s13102"
PARENT_WAV = H1_WIN_DIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H1_WIN_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H1_WIN_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H1_WIN_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

H2_DIR = OUT_ROOT / "03_hop2_acoustic_reflection"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05C_h2"
)
for d in (H2_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 3655  # 146.20s — exact 28-bar cadence landing of Act II!
STOP_FRAME = TOTAL_PARENT_FRAMES

STYLE_C_H2_1 = (
    "Pure instrumental dark gothic chamber acoustic game soundtrack, 76 bpm, E minor, "
    "shifting gracefully from the cello duet into an intimate nocturnal sanctuary interlude of intricate close-mic fingerpicked steel-string and twelve-string acoustic guitar arpeggios, "
    "delicate resonant low pizzicato cello and bowed contrabass pedal tones, and shadowed E phrygian and minor modal chord progressions, "
    "gradually welcoming expressive deep solo cello counter-melodies and warm dark bowed viola swells that build aching tragic tension across the second half, "
    "spacious dusty ruin acoustics, tactile wooden string tone, strictly instrumental"
)

STYLE_C_H2_2 = (
    "Pure instrumental brooding dark acoustic and chamber strings frontier OST, 76 bpm, E minor, "
    "opening with a quiet introspective acoustic guitar solo variation and gentle plucked low cello resonance echoing in a desolate cathedral hall, "
    "slowly weaving back mournful legato solo bowed cello phrasing, shivering dark viola tremolando harmonies, and fuller resonant twelve-string acoustic chords "
    "as emotional momentum steadily rises toward a somber tragic chamber peak, "
    "organic natural acoustic ensemble, strictly instrumental"
)


def main() -> None:
    for nm, s in [("C_H2_1", STYLE_C_H2_1), ("C_H2_2", STYLE_C_H2_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost05C_h2_1_hollow_chapel_nocturne_ctx220_cfg205_s13201", STYLE_C_H2_1, 220, 2.05, 13201),
        ("ost05C_h2_2_cathedral_guitar_swell_ctx260_cfg200_s13202", STYLE_C_H2_2, 260, 2.00, 13202),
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
            target_length=2250,  # +90.0s -> ~3:56.2
            earliest=2100,
            longest=2350,
            allow_end=False,
            out_dir=H2_DIR,
            aud_dir=AUD_DIR,
            temperature=0.88,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | prot={r['protectionPassed']} | "
            f"AI={r['audioIntegrity']} | arc={r['rmsArcDb']} | stems={r['newDemucsStemsDb']} | "
            f"voc1st={r['vocalFirstOverMinus30dBSec']} | lowDrum={r['lowDrumProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "track05C_hop2_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
