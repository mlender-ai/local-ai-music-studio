#!/usr/bin/env python3
"""DUST SIGNAL OST 06B ('Iron Pulse' — Dark 120 BPM Industrial Synth-Metal Sci-Fi RTS Suite, ~5.5-Min) — Stage 5B / Hop 4B.

DIRECT EAR-AUDIT ROOT-CAUSE FIX ON HOP 4:
  - In `B_H3_1`, `298.5-300.36s` is a rising cyber-sequencer buildup. Anchoring Hop 4 at `300.36s` fed that riser
    into AR context, making YuE2 predict another big dubstep/industrial drop instead of resolving to EOS.
  - FIX: Anchor BIT-EXACT at **`START_FRAME = 7452` (`298.08s`, exact Beat 1 right at the end of `B_H3_1`'s
    `4:45-4:58` full-throttle climax — cleanly BEFORE the riser!)** with ultra-low inertia (`ar_ctx = 85 / 65`
    frames = `3.4s / 2.6s`) and strict `score_contrastive` suppression of drops/risers/beats/vocals!

Musical Role of Hop 4B (`+42.0s` target, `allow_end = True` natural EOS -> cumulative `~5:36-5:45`):
  - Act V — True Pulse Shutdown & Lone Analog Moog Bookend Epilogue:
    1. Resolves Act IV's `4:45-4:58` climax on one final dark `D# Phrygian` power-chord impact, then immediately
       drops ALL heavy drums and distorted guitars away.
    2. Returns full-circle to Act I's (`0:00`) lone prowling dark 16th-note analog Moog bass pulse + shadowed
       deep-space `D#` sub-drone, filtering slower and darker to natural EOS silence!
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

H3_CDIR = OUT_ROOT / "04_hop3_colossus_climax/ost06B_h3_1_colossus_overdrive_guitar_climax_ctx320_cfg220_s15401"
H4B_DIR = OUT_ROOT / "05b_hop4b_true_shutdown_eos"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06B_h4b"
)
for d in (H4B_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost06B_h3_1_colossus_overdrive_guitar_climax_ctx320_cfg220_s15401"
PARENT_WAV = H3_CDIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H3_CDIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H3_CDIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H3_CDIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 7452  # 298.08s — exact beat 298.091s at end of 4:45-4:58 climax (cutting off the 298.5-300.36s riser!)
STOP_FRAME = int(PARENT_REQ["total_frames"])

STYLE_B_H4B_1 = (
    "Pure instrumental quiet beatless dark ambient sci-fi analog synthesizer epilogue soundtrack, 120 bpm, D# minor, "
    "ending the battle immediately on one final fading dark D# minor crash resonance into vast hollow abandoned space "
    "stillness, featuring only a solitary muffled low-pass-filtered 16th-note dark analog Moog bass pulse repeating "
    "softer and darker over a deep desolate D# sub-bass drone and sparse ghostly echoing metallic sonar decay, "
    "gradually shutting down and tapering gently into silent deep-space void, bleak solitary resolution, strictly instrumental"
)

STYLE_B_H4B_2 = (
    "Pure instrumental desolate cold space-fortress analog synth shutdown coda soundtrack, 120 bpm, D# minor, "
    "releasing out of the climax into complete drumless atmospheric stillness with a deep rumbling shadowed D# minor "
    "analog drone, a fading lone filtered dark Moog bass sequence pulsing quietly into the distance, eerie faint "
    "cold minor workstation chord tails, and slow peaceful decay to complete natural silence, grim sci-fi epilogue, "
    "strictly instrumental"
)

NEG_SHUTDOWN_STRICT = (
    NEG_H2_DARK
    + ", dubstep drop, bass drop, riser, build up, laser fx, glitch sweep, wobble bass, heavy drums, drum beat, "
    "kick drum, snare beat, hi-hat beat, cymbal crash loop, rock drum kit, heavy metal riff, distorted guitar riff, "
    "vocals, singing, shouting, hey, scream, rap, voice, speech"
)


def main() -> None:
    for nm, s in [("B_H4B_1", STYLE_B_H4B_1), ("B_H4B_2", STYLE_B_H4B_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost06B_h4b_1_lone_moog_shutdown_ctx85_cfg230_s15511", STYLE_B_H4B_1, 85, 2.30, 15511),
        ("ost06B_h4b_2_void_drone_shutdown_ctx65_cfg235_s15512", STYLE_B_H4B_2, 65, 2.35, 15512),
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
            target_length=1050,  # +42.0s -> ~5:40.1!
            earliest=875,        # +35.0s min -> ~5:33.1
            longest=1200,        # +48.0s max -> ~5:46.1
            allow_end=True,
            out_dir=H4B_DIR,
            aud_dir=AUD_DIR,
            negative_style=NEG_SHUTDOWN_STRICT,
            negative_lyrics=NEG_LYRICS_DARK,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | "
            f"endedNat={r['endedNaturally']} | cent={r['darkness']['spectralCentroidHz']}Hz | "
            f"topChroma={r['darkness']['topChroma'][:3]} | prot={r['protectionPassed']} | AI={r['audioIntegrity']} | "
            f"arc={r['rmsArcDb']} | stems={r['newDemucsStemsDb']} | "
            f"voc1st={r['vocalFirstOverMinus34dBSec']} | zeroVoc={r['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "track06B_hop4b_outro_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
