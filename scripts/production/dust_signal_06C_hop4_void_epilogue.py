#!/usr/bin/env python3
"""DUST SIGNAL OST 06C ('Void Protocol' — Dark Industrial Cyberpunk Sci-Fi RTS Suite, ~5.5-Min) — Stage 5 / Hop 4.

Anchored BIT-EXACT on ear-approved Hop 3 winner `C_H3_1`:
  `ost06C_h3_1_valkyrie_siege_guitar_climax_ctx360_cfg215_s14401` (`298.40s`, `91.2 BPM`, `D# Phrygian`,
  `vocals = -81.19 dB`, `AI = PASS` — explosive dark industrial assault over 16th-note arpeggio 3:38 ->
  soaring weeping dark Phrygian electric guitar solo with whammy divebomb 4:15-4:37 -> bare haunting
  arpeggio + pulsing sub-bass build 4:37-4:56.5 -> dramatic 1s break -> explosive snare fill @ 4:57.49!).
  Exact fill downbeat anchor: `START_FRAME = 7437` (`297.48s`, 13ms aligned to `297.493s`!).

Musical Role of Track 06C Hop 4 (`+46.0s` target, `allow_end = True` natural EOS -> cumulative `~5:36-5:50`):
  - Act V — Signal Lost & Void Protocol Bookend Epilogue:
    1. Resolves Act IV's massive Valkyrie Siege climax with dramatic finality — ZERO sudden cut-off!
    2. Gradually strips distorted guitars & industrial drums away, returning full-circle to Act I's desolate
       deep-space `D#` analog sub-drone, eerie distant cold sci-fi synth siren echoes, and stark echoing
       dark minor workstation decay -> natural EOS stillness (mirroring `D4 @ 0:00` for an invisible
       seamless Gameplay Loop!).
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
    OUT_ROOT,
    run_hop,
)

H3_CDIR = OUT_ROOT / "04_hop3_valkyrie_climax/ost06C_h3_1_valkyrie_siege_guitar_climax_ctx360_cfg215_s14401"
H4_DIR = OUT_ROOT / "05_hop4_void_epilogue"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06C_h4"
)
for d in (H4_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost06C_h3_1_valkyrie_siege_guitar_climax_ctx360_cfg215_s14401"
PARENT_WAV = H3_CDIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H3_CDIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H3_CDIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H3_CDIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 7437  # 297.48s — exact downbeat of the explosive snare fill (297.493s)!
STOP_FRAME = int(PARENT_REQ["total_frames"])

STYLE_C_EPILOGUE_1 = (
    "Pure instrumental dark desolate deep-space sci-fi industrial soundtrack finale and quiet void epilogue, 91 bpm, D# minor, "
    "catching the final heavy industrial crash cadence in grim D# phrygian with one last resonant dark power-chord and "
    "low brass resolve, then stripping the drums and distorted guitars completely away into vast cold abandoned orbital "
    "stillness, returning to a deep rumbling D# analog sub-drone, eerie distant high sci-fi synth siren whispers, "
    "sparse echoing dark minor workstation chord decays, and solitary metallic sonar pings tapering peacefully down "
    "to silent deep-space void, haunting atmospheric sci-fi resolution, strictly instrumental"
)

STYLE_C_EPILOGUE_2 = (
    "Pure instrumental cold desolate deep-space ambient sci-fi epilogue soundtrack, 90 bpm, D# minor, "
    "releasing immediately out of the final metallic crash into vast hollow orbital darkness, letting the distorted "
    "guitars and drum beat vanish completely so only stark echoing cold D# phrygian digital workstation synth decays, "
    "a deep brooding shadowed analog space sub-drone, and one haunting distant eerie high sci-fi synth siren remain, "
    "slowly dissolving into quiet empty interstellar stillness and natural resonant silence, strictly instrumental"
)

NEG_EPILOGUE_1 = (
    NEGATIVE_STYLE
    + ", rap, rapper, rapping, hip hop, spoken word, ballad vocals, EDM drop, club kick, upbeat synthwave"
)
NEG_EPILOGUE_2 = (
    NEG_EPILOGUE_1
    + ", heavy drums, drum beat, snare loop, blast beat, double bass drum, rock drum kit, fast guitar shred"
)
NEG_LYRICS_EPILOGUE = (
    "[verse]\nSinging human voice lyrics choir rap hip hop over bright happy pop upbeat dance beat\n"
)


def main() -> None:
    for nm, s in [("C_H4_1", STYLE_C_EPILOGUE_1), ("C_H4_2", STYLE_C_EPILOGUE_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, neg_style, ar_ctx, cfg, seed in [
        ("ost06C_h4_1_void_signal_bookend_ctx200_cfg215_s14501", STYLE_C_EPILOGUE_1, NEG_EPILOGUE_1, 200, 2.15, 14501),
        ("ost06C_h4_2_cold_abyss_dissolve_ctx120_cfg220_s14502", STYLE_C_EPILOGUE_2, NEG_EPILOGUE_2, 120, 2.20, 14502),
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
            target_length=1150,  # +46.0s -> ~5:43.5!
            earliest=950,        # +38.0s min -> ~5:35.5
            longest=1300,        # +52.0s max -> ~5:49.5
            allow_end=True,
            out_dir=H4_DIR,
            aud_dir=AUD_DIR,
            negative_style=neg_style,
            negative_lyrics=NEG_LYRICS_EPILOGUE,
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

    out_json = DATA_DIR / "track06C_hop4_outro_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
