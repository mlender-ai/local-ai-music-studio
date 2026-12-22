#!/usr/bin/env python3
"""DUST SIGNAL OST 05B ('Rusted Relic') — Stage 4B / Hop 3B (Active Lead-Guitar Anchor Fix).

Root-Cause Diagnosis from Hop 3 Round 1 Ear-Audit:
  - Both B_H3_1 (Spanish singing @ 252s) and B_H3_2 (rap @ 261s) leaked vocals because `232..239s` of `B_H2_1`
    was a sparse bare-guitar verse-intro pocket with an empty melodic lead slot — prompting YuE2 to fill the empty
    slot with singing/rapping!
  - Contrast: `B_H2_1` itself achieved `vocals=-76.82 dB` because its anchor (`147.52s`) sat right inside an active
    soaring weeping slide lead guitar!

Surgical Fix (Hop 3 takes 3-4 / max 6 cap):
  1. Move `START_FRAME` strictly BEFORE the sparse `232s` drop to `START_FRAME = 5740` (`229.60s`, beat @ `229.768s`),
     so `ar_context_limit = 340` (13.6s -> `216.0..229.6s`) is 100% filled with soaring weeping lead guitar (`-76.8 dB` vocals)!
  2. Strengthen `NEGATIVE_STYLE` against rap/hip-hop/singers/Spanish vocals at `cfg=2.05 / 2.15`.
  3. Target `+84.0s` (`target_length = 2100`) -> `313.60s` (`5:13.6`), leaving `~46s` for Hop 4 Epilogue (`~6:00`)!
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import validate_yue2_style_prompt
import scripts.production.dust_signal_05B_hop1_desert_slide_groove as h1mod
from scripts.production.dust_signal_05B_hop1_desert_slide_groove import (
    DATA_DIR,
    OUT_ROOT,
    run_hop,
)

# Strengthen module-level NEGATIVE_STYLE & NEGATIVE_LYRICS specifically against rap/singing
h1mod.NEGATIVE_STYLE = (
    "vocals, singing, singer, rap, rapper, rapping, hip hop, spoken word, ballad vocals, humming, choir, "
    "male voice, female voice, Spanish singing, lyrics, verse vocals, chorus vocals, "
    "trap beat, hip hop beat, glockenspiel, music box, bell, brass, trumpet, EDM, synth pop, upbeat folk"
)
h1mod.NEGATIVE_LYRICS = (
    "[verse]\nThese days of my life I been talking to god se que la muerte del camino singing rap human voice\n"
)

H2_CDIR = OUT_ROOT / "03_hop2_canyon_breakdown/ost05B_h2_1_midnight_canyon_acoustic_ctx160_cfg205_s12201"
H3B_DIR = OUT_ROOT / "04b_hop3b_active_lead_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05B_h3b"
)
for d in (H3B_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost05B_h2_1_midnight_canyon_acoustic_ctx160_cfg205_s12201"
PARENT_WAV = H2_CDIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H2_CDIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H2_CDIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H2_CDIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 5740  # 229.60s — right inside active soaring weeping lead blues-slide guitar solo, BEFORE empty 232s drop!
STOP_FRAME = int(PARENT_REQ["total_frames"])

STYLE_B_H3B_1 = (
    "Pure instrumental epic dark space-western blues-noir guitar solo climax game soundtrack, 72 bpm, A minor, "
    "continuing the soaring weeping lead bottleneck slide electric guitar solo without interruption into a monumental tragic frontier peak, "
    "with expressive sustained bent electric guitar leads singing continuously over driving dark steel-string acoustic guitar strumming, "
    "heavy slow-stomping dry live acoustic drums, deep prowling electric bass, and sweeping brooding dark low cello and symphonic string chords, "
    "raw vintage tube amplifier tone, guitar-solo-led instrumental masterpiece, strictly instrumental"
)

STYLE_B_H3B_2 = (
    "Pure instrumental atmospheric dark desert gothic progressive rock guitar solo finale OST, 72 bpm, A minor, "
    "escalating the weeping blues-noir lead guitar melody into an extended raw emotional electric slide and bent lead guitar centerpiece "
    "intertwined with shimmering twelve-string dark acoustic chords, thunderous slow half-time live rock drums with deep tom fills, "
    "thick resonant bass, and cavernous tragic dark strings, continuous lead-guitar melody from start to finish, strictly instrumental"
)


def main() -> None:
    for nm, s in [("B_H3B_1", STYLE_B_H3B_1), ("B_H3B_2", STYLE_B_H3B_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost05B_h3b_1_soaring_lead_climax_ctx340_cfg205_s12311", STYLE_B_H3B_1, 340, 2.05, 12311),
        ("ost05B_h3b_2_desert_guitar_finale_ctx360_cfg215_s12312", STYLE_B_H3B_2, 360, 2.15, 12312),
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
            target_length=2100,  # +84.0s -> 313.60s (5:13.6)!
            earliest=1975,
            longest=2200,
            allow_end=False,
            out_dir=H3B_DIR,
            aud_dir=AUD_DIR,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | prot={r['protectionPassed']} | "
            f"AI={r['audioIntegrity']} | arc={r['rmsArcDb']} | stems={r['newDemucsStemsDb']} | "
            f"voc1st={r['vocalFirstOverMinus34dBSec']} | zeroVoc={r['zeroVocalClean']} | lowDrum={r['lowDrumProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "track05B_hop3b_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
