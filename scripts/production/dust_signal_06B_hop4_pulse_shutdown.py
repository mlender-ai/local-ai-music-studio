#!/usr/bin/env python3
"""DUST SIGNAL OST 06B ('Iron Pulse' — Dark 120 BPM Industrial Synth-Metal Sci-Fi RTS Suite, ~5.5-Min) — Stage 5 / Hop 4.

Anchored BIT-EXACT on ear-approved Hop 3 winner `B_H3_1`:
  `ost06B_h3_1_colossus_overdrive_guitar_climax_ctx320_cfg220_s15401` (`300.88s`, locked `119.68 BPM`, `0.00 BPM` drift,
  pure dark `D# Phrygian`, ZERO human vocals, `AI = PASS` — cyber-laser detonation 3:48 -> industrial cyber-metal drop ->
  cavern sub-drop & space alarm 4:05 -> brutal Mick Gordon-style Phrygian industrial metal guitar riff 4:10-4:40 ->
  orbital air-raid siren 4:41 -> final full-throttle war assault 4:45-4:58 -> stripped pulsing sequencer 4:58-5:00.36!).
  Exact beat anchor: `START_FRAME = 7509` (`300.36s`, 8ms aligned to beat `300.352s`!).

Musical Role of Track 06B Hop 4 (`+44.0s` target, `allow_end = True` natural EOS -> cumulative `~5:40-5:48`):
  - Act V — Pulse Shutdown & Analog Moog Sequencer Bookend Epilogue:
    1. Resolves Act IV's massive industrial warfare climax with dramatic finality — ZERO abrupt cut-off!
    2. Strips drums & distorted guitars away, returning full-circle to Act I's (`0:00`) lone prowling dark `D# Phrygian`
       16th-note analog Moog acid bass sequencer gradually closing its resonant low-pass filter down into shadowed
       deep-foundry stillness -> natural EOS resolution (mirroring `D2 @ 0:00` for a seamless Gameplay Loop!).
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
H4_DIR = OUT_ROOT / "05_hop4_pulse_shutdown"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06B_h4"
)
for d in (H4_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost06B_h3_1_colossus_overdrive_guitar_climax_ctx320_cfg220_s15401"
PARENT_WAV = H3_CDIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H3_CDIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H3_CDIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H3_CDIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 7509  # 300.36s — exact beat 300.352s inside B_H3_1's stripped pulsing sequencer!
STOP_FRAME = int(PARENT_REQ["total_frames"])

STYLE_B_EPILOGUE_1 = (
    "Pure instrumental dark sci-fi industrial soundtrack finale and lone analog sequencer shutdown epilogue, 120 bpm, D# minor, "
    "resolving the final heavy industrial war-machine impact with one last grim resonant D# phrygian power-chord cadence, "
    "then stripping the rock drums and distorted guitars completely away so only the lone prowling 16th-note dark analog "
    "Moog acid bass sequencer remains, gradually closing its resonant low-pass filter darker and softer over echoing "
    "distant metallic foundry pings and a deep fading D# sub-drone until tapering cleanly into silent dark space, "
    "cold bleak sci-fi mechanical shutdown resolution, strictly instrumental"
)

STYLE_B_EPILOGUE_2 = (
    "Pure instrumental bleak cold analog synthesizer dark sci-fi epilogue soundtrack, 120 bpm, D# minor, "
    "releasing immediately from the pulsing sequencer drop into stark empty iron-fortress aftermath with zero drums and "
    "zero heavy guitars, leaving only the solitary hypnotic 16th-note dark D# phrygian analog Moog bass pulse filtering "
    "slowly downward into shadowed deep-space sub-resonance, sparse echoing metallic sonar decay, and natural quiet "
    "stillness, eerie desolate cyberpunk resolution, strictly instrumental"
)

NEG_EPILOGUE_1 = (
    NEG_H2_DARK
    + ", rap, rapper, rapping, hip hop, shouting, hey, scream, vocal chop, EDM drop"
)
NEG_EPILOGUE_2 = (
    NEG_EPILOGUE_1
    + ", heavy drums, rock drum kit, snare beat, kick beat, cymbal crash, drum fill, fast metal guitar"
)


def main() -> None:
    for nm, s in [("B_H4_1", STYLE_B_EPILOGUE_1), ("B_H4_2", STYLE_B_EPILOGUE_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, neg_style, ar_ctx, cfg, seed in [
        ("ost06B_h4_1_iron_pulse_shutdown_bookend_ctx160_cfg220_s15501", STYLE_B_EPILOGUE_1, NEG_EPILOGUE_1, 160, 2.20, 15501),
        ("ost06B_h4_2_cold_moog_shutdown_dissolve_ctx115_cfg225_s15502", STYLE_B_EPILOGUE_2, NEG_EPILOGUE_2, 115, 2.25, 15502),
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
            target_length=1100,  # +44.0s -> ~5:44.4!
            earliest=925,        # +37.0s min -> ~5:37.4
            longest=1250,        # +50.0s max -> ~5:50.4
            allow_end=True,
            out_dir=H4_DIR,
            aud_dir=AUD_DIR,
            negative_style=neg_style,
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

    out_json = DATA_DIR / "track06B_hop4_outro_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
