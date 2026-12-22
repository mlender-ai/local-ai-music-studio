#!/usr/bin/env python3
"""DUST SIGNAL OST 05B ('Rusted Relic' — Rhythmic Dark Acoustic & Desert Slide Noir, ~6-Min Suite) — Stage 5 / Hop 4.

Anchored BIT-EXACT on ear-approved Hop 3B winner `B_H3B_1` (`313.60s`, `71.78 BPM`, `A minor`, `vocals=-62.69 dB`):
  - Exact beat anchor: `START_FRAME = 7799` (`311.96s`, beat @ `311.951s`), preserving ALL 5:12 of Acts I-IV
    100% BIT-EXACT (ZERO overlap crossfade seams across the ENTIRE 6-minute track!!).
  - Applies BOTH proven acoustic-epilogue safeguards:
      1. Strictly `lyrics="[instrumental]\n\n[instrumental]\n"` (ZERO `[outro]` tag!).
      2. Strong `score_contrastive` suppression of vocals/rap/singing/drums/beats/bells/glockenspiel/brass +
         low `ar_context_limit = 90 / 135` frames (`3.6s / 5.4s`).
  - Target `+46.0s` (`target_length = 1150`) -> Full Master **`~5:59.5`** (`~6:00` bullseye!) dissolving smoothly
    back into stark solitary `A minor` steel-string acoustic guitar plucks + one faint ghostly desert slide whisper
    mirroring Stage 1 `E5 @ 0:00` for an invisible Gameplay Loop!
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

# Strongest contrastive suppression for pure drumless, zero-vocal lone acoustic bookend epilogue
h1mod.NEGATIVE_STYLE = (
    "vocals, singing, singer, rap, rapper, rapping, hip hop, spoken word, ballad vocals, humming, choir, "
    "male voice, female voice, Spanish vocals, lyrics, "
    "drums, kick, snare, rimshot, hi-hat, tom, cymbal beat, drum loop, trap beat, hip hop beat, rhythm section, "
    "glockenspiel, music box, celesta, bell, chime, brass, trumpet, EDM, synth pop, upbeat folk"
)
h1mod.NEGATIVE_LYRICS = (
    "[verse]\nSinging human voice lyrics rap drums beat snare hi-hat bells music box\n"
)

H3B_CDIR = OUT_ROOT / "04b_hop3b_active_lead_climax/ost05B_h3b_1_soaring_lead_climax_ctx340_cfg205_s12311"
H4_DIR = OUT_ROOT / "05_hop4_rusted_epilogue"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05B_h4"
)
for d in (H4_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost05B_h3b_1_soaring_lead_climax_ctx340_cfg205_s12311"
PARENT_WAV = H3B_CDIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H3B_CDIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H3B_CDIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H3B_CDIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 7799  # 311.96s — exact beat 311.951s!
STOP_FRAME = int(PARENT_REQ["total_frames"])

STYLE_B_EPILOGUE = (
    "Pure instrumental solo steel-string acoustic guitar dark desert epilogue soundtrack, 72 bpm, A minor, "
    "releasing gently out of the final weeping guitar bend into vast quiet midnight frontier stillness, "
    "returning to stark intimate solitary fingerpicked steel-string acoustic guitar plucking slow sparse open A minor notes "
    "with real natural wooden resonance and wide cavernous reverb, "
    "accompanied only by one faint distant echoing acoustic resonator slide whisper and soft fading low bass warmth, "
    "tapering peacefully down to final solitary ringing A minor acoustic guitar plucks and silent desert night, "
    "unhurried desolate solo acoustic guitar resolution, strictly instrumental"
)


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_B_EPILOGUE)
    print(f"Prompt hygiene: {ph}", flush=True)
    assert ph["safeForYue2"], ph

    reps = []
    for cid, ar_ctx, cfg, seed in [
        ("ost05B_h4_1_rusted_solo_acoustic_3p6sctx_cfg215_s12401", 90, 2.15, 12401),
        ("ost05B_h4_2_rusted_slide_fade_5p4sctx_cfg205_s12402", 135, 2.05, 12402),
    ]:
        r = run_hop(
            cid, STYLE_B_EPILOGUE, ar_ctx, cfg, seed,
            parent_wav=PARENT_WAV,
            parent_tok=PARENT_TOK,
            parent_lat=PARENT_LAT,
            orig_style=PARENT_REQ["style"],
            orig_lyrics=PARENT_REQ["lyrics"],
            noise_runs=PARENT_REQ["noise_runs"],
            start_frame=START_FRAME,
            stop_frame=STOP_FRAME,
            target_length=1150,  # +46.0s -> 357.96s (5:57.96) + 1.5s tail = 5:59.46!
            earliest=1025,       # 41.0s min
            longest=1250,        # 50.0s max
            allow_end=True,
            out_dir=H4_DIR,
            aud_dir=AUD_DIR,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | "
            f"endedNat={r['endedNaturally']} | prot={r['protectionPassed']} | AI={r['audioIntegrity']} | "
            f"arc={r['rmsArcDb']} | stems={r['newDemucsStemsDb']} | "
            f"voc1st={r['vocalFirstOverMinus34dBSec']} | zeroVoc={r['zeroVocalClean']} | lowDrum={r['lowDrumProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "track05B_hop4_outro_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
