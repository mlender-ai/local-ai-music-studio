#!/usr/bin/env python3
"""DUST SIGNAL OST 06C ('Void Protocol' — Dark Industrial Cyberpunk Sci-Fi RTS Suite, ~5.5-Min) — Stage 4 / Hop 3.

Anchored BIT-EXACT on ear-approved Hop 2 winner `C_H2_2`:
  `ost06C_h2_2_orbital_ghost_signal_rebuild_ctx200_cfg220_s14302` (`219.28s`, `90.73 BPM`, `D# Phrygian`,
  `vocals = -56.88 dB`, `AI = PASS` — true desolate deep-space sub-wind drop 2:21 -> filtered Moog sweep 2:25 ->
  moody industrial RTS march 2:45-3:27 -> explosive impact 3:27 -> spine-tingling bare solo D# Phrygian
  16th-note digital workstation arpeggio 3:30.5-3:39.2!).
  Exact arpeggio bar downbeat: `START_FRAME = 5460` (`218.40s`, 19ms from peak `218.419s` after 3 full tension bars!).

Musical Role of Track 06C Hop 3 (`+80.0s` -> cumulative `~4:58.4`):
  - Act IV — Valkyrie Siege & Monumental Dark Industrial Climax:
    1. Detonates directly out of the bare `D# Phrygian` workstation arpeggio into the full-scale climax!
    2. Converges ALL signature elements: snarling 16th-note analog bass sequencer, heavy distorted industrial
       electric guitar riffs, expressive dark minor/Phrygian lead electric guitar & menacing 1990s workstation
       synth trading dramatic call-and-response lines, thunderous industrial rock drums with crisp tom fills,
       and brooding tragic low orchestral brass & minor cello ostinatos.
    3. Strictly grim dark minor/Phrygian — ZERO bright major-key lift, ZERO EDM club drop, ZERO vocals.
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

H2_CDIR = OUT_ROOT / "03_hop2_abyss_breakdown/ost06C_h2_2_orbital_ghost_signal_rebuild_ctx200_cfg220_s14302"
H3_DIR = OUT_ROOT / "04_hop3_valkyrie_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06C_h3"
)
for d in (H3_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_STEM = "ost06C_h2_2_orbital_ghost_signal_rebuild_ctx200_cfg220_s14302"
PARENT_WAV = H2_CDIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H2_CDIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H2_CDIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H2_CDIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

START_FRAME = 5460  # 218.40s — exact bar downbeat (218.419s) of the bare rising D# Phrygian arpeggio!
STOP_FRAME = int(PARENT_REQ["total_frames"])

STYLE_C_H3_1 = (
    "Pure instrumental monumental dark cyberpunk sci-fi RTS industrial progressive rock climax soundtrack, 91 bpm, D# minor, "
    "detonating directly out of the bare digital arpeggio into an overwhelming final orbital siege, uniting crushing "
    "heavy low overdriven industrial electric guitar riffs, a searing expressive dark phrygian lead electric guitar solo "
    "with agonizing bends and sustained vibrato trading fierce call-and-response lines with menacing razor-edged 1990s "
    "digital workstation synth leads, a relentless snarling 16th-note analog Moog bass sequencer, hammering human-feel "
    "industrial rock drums with explosive tom fills and wide crash cymbals, and grim towering low orchestral French horn, "
    "bass trombone, and tense minor cello ostinatos, tragic fierce dark space warfare climax, strictly instrumental"
)

STYLE_C_H3_2 = (
    "Pure instrumental colossal grim 1990s sci-fi military industrial synth-rock and dark symphonic climax OST, 91 bpm, D# minor, "
    "erupting seamlessly from the stark echoing synth arpeggio into a relentless dark fortress battle, keeping the icy "
    "16th-note digital workstation arpeggio and growling analog bass sequencer blazing underneath massive heavy distorted "
    "rhythm guitar chugs, screaming dark minor lead electric guitar melodies, jagged sinister FM synth riffs, thunderous "
    "syncopated industrial rock percussion with dramatic drum fills, and brooding dark minor orchestral brass and string "
    "chords expanding across ominous phrygian harmonic shifts, desperate heroic dark combat scale, strictly instrumental"
)


def main() -> None:
    for nm, s in [("C_H3_1", STYLE_C_H3_1), ("C_H3_2", STYLE_C_H3_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost06C_h3_1_valkyrie_siege_guitar_climax_ctx360_cfg215_s14401", STYLE_C_H3_1, 360, 2.15, 14401),
        ("ost06C_h3_2_orbital_protocol_overload_climax_ctx320_cfg220_s14402", STYLE_C_H3_2, 320, 2.20, 14402),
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
            target_length=2000,  # +80.0s -> ~4:58.40!
            earliest=1850,
            longest=2100,
            allow_end=False,
            out_dir=H3_DIR,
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

    out_json = DATA_DIR / "track06C_hop3_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
