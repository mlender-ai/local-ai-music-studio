#!/usr/bin/env python3
"""DUST SIGNAL OST 06C ('Void Protocol' — Dark Industrial Cyberpunk Sci-Fi RTS Suite, ~5.5-Min) — Stage 3 / Hop 2.

Anchored BIT-EXACT on ear-approved Hop 1 winner `C_H1_1`:
  `ost06C_h1_1_industrial_breach_riffevol_ctx320_cfg210_s14201` (`142.96s`, `90.0 BPM`, `D# Phrygian`,
  `vocals = -73.86 dB`, `AI = PASS`, seamless `0:59.36` join + `1:05` siren break + `1:48` industrial assault
  + `2:09-2:21.5` filtered breakdown into cavernous low sub-bass impact drop!).
  Exact sub-drop anchor: `START_FRAME = 3532` (`141.28s`, right inside the resonating `-17.5 dB` `D#` sub-drop tail
  before silence!).

Musical Role of Track 06C Hop 2 (`+78.0s` -> cumulative `~3:39.3`):
  - Act III — Zero-Gravity Signal & Cold Abyss Breakdown -> Tension Rebuild:
    1. Releases cleanly out of Act II's cavernous sub-bass drop into eerie desolate deep-space stillness
       (creating huge dynamic relief & mirroring Act I's `0:00-0:21` cold orbital atmosphere!).
    2. Features stark echoing metallic sonar percussion, distant eerie high sci-fi synth siren callbacks,
       cold dark minor 1990s FM workstation bell arpeggios, brooding low cello/sub-drones & shadowy clean
       minor guitar arpeggios in `D# Phrygian`.
    3. Steadily re-ignites a filtered prowling 16th-note analog Moog bass sequencer and rising metallic
       industrial breach drums in the second half of Act III, priming Act IV's massive climax!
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
    OUT_ROOT,
    run_hop,
)

H1_CDIR = OUT_ROOT / "02_hop1_industrial_breach/ost06C_h1_1_industrial_breach_riffevol_ctx320_cfg210_s14201"
H2_DIR = OUT_ROOT / "03_hop2_abyss_breakdown"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06C_h2"
)
for d in (H2_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost06C_h1_1_industrial_breach_riffevol_ctx320_cfg210_s14201"
PARENT_WAV = H1_CDIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H1_CDIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H1_CDIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H1_CDIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 3532  # 141.28s — inside C_H1_1's cavernous resonating D# sub-drop tail (before fade-out!)
STOP_FRAME = int(PARENT_REQ["total_frames"])

STYLE_C_H2_1 = (
    "Pure instrumental desolate deep-space sci-fi RTS atmospheric breakdown and dark tension build, 90 bpm, D# minor, "
    "emerging smoothly from the cavernous sub-bass drop into stark hollow orbital silence and cold metallic echoes, "
    "featuring distant eerie high analog synth siren swells, sparse ghostly dark phrygian 1990s digital FM bell "
    "arpeggios, brooding low cello and shadowed deep-space analog sub-drones, and stark echoing metallic industrial "
    "sonar hits, then gradually re-awakening a filtered prowling 16th-note analog Moog bass sequencer with rising "
    "syncopated metallic percussion and snare tension rolls preparing an impending industrial assault, cold grim "
    "cyberpunk space-fortress atmosphere, strictly instrumental"
)

STYLE_C_H2_2 = (
    "Pure instrumental cold ominous 1990s cyberpunk space-station interlude and slow mechanical escalation, 90 bpm, D# minor, "
    "releasing out of the heavy industrial drop into vast shadowy zero-gravity stillness, weaving dark reverb-drenched "
    "clean electric guitar minor arpeggios, icy dissonant workstation synth pads, ominous low orchestral French horn "
    "and bowed contrabass whispers in D# phrygian, and sparse echoing metallic clangs, then steadily gathering dark "
    "momentum as a snarling low-pass-filtered 16th-note analog bass pulse and heavy tactical industrial tom fills "
    "surge back in for combat, bleak futuristic military suspense, strictly instrumental"
)


def main() -> None:
    for nm, s in [("C_H2_1", STYLE_C_H2_1), ("C_H2_2", STYLE_C_H2_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost06C_h2_1_zero_g_abyss_breakdown_ctx240_cfg215_s14301", STYLE_C_H2_1, 240, 2.15, 14301),
        ("ost06C_h2_2_orbital_ghost_signal_rebuild_ctx200_cfg220_s14302", STYLE_C_H2_2, 200, 2.20, 14302),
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
            target_length=1950,  # +78.0s -> ~3:39.28!
            earliest=1800,
            longest=2050,
            allow_end=False,
            out_dir=H2_DIR,
            aud_dir=AUD_DIR,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | "
            f"cent={r['darkness']['spectralCentroidHz']}Hz | topChroma={r['darkness']['topChroma'][:3]} | "
            f"prot={r['protectionPassed']} | AI={r['audioIntegrity']} | arc={r['rmsArcDb']} | "
            f"stems={r['newDemucsStemsDb']} | voc1st={r['vocalFirstOverMinus34dBSec']} | zeroVoc={r['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "track06C_hop2_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
