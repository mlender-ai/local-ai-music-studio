#!/usr/bin/env python3
"""Go_Loco_TechHouse_01 Track C ('Bazaar Reed 129' — Full Ibiza Club Mix) — Stage 5 / Hop 4 (True Natural EOS Coda).

Anchored BIT-EXACT on Ear-Approved Hop 3 Winner:
  `th01C_h3_1_dj_stripdown_reed_outro_ctx90_s15501`
  - Exact locked tempo: `129.20 BPM` (`0.000 BPM` drift from 0:00 through 3:41.9!)
  - Anchor frame: `START_FRAME = 5485` (`219.40s`, exact Beat 48 downbeat inside H3_1's minimal DJ outro groove).

Hop 4 (`+12..20s`, `allow_end = True`, low-inertia `ar_ctx = 50 / 40`, drum-contrastive CFG):
  - Drops the four-on-the-floor kick cleanly on Beat 48, leaving warm echoing Afro-Latin hand percussion
    and a final solitary Middle-Eastern/Balkan reed note decaying naturally into complete silence —
    bookending 0:00-0:07 with true organic club-mix closure (ZERO artificial fade-out, ZERO vocals)!
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import validate_yue2_style_prompt
from scripts.production.go_loco_01C_hop1_groove_evolution import (
    DATA_DIR,
    NEGATIVE_LYRICS_CLUB,
    NEGATIVE_STYLE_CLUB,
    OUT_ROOT,
    run_club_hop,
)

H3_CID = "th01C_h3_1_dj_stripdown_reed_outro_ctx90_s15501"
H3_DIR = OUT_ROOT / "04_hop3_dj_outro" / H3_CID
H4_DIR = OUT_ROOT / "05_hop4_natural_eos"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_01C_h4"
)
for d in (H4_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_WAV = H3_DIR / f"{H3_CID}_full.wav"
PARENT_TOK = H3_DIR / f"{H3_CID}_tokens.csv"
PARENT_LAT = H3_DIR / f"{H3_CID}_latents.vae"
PARENT_REQ = json.loads((H3_DIR / f"{H3_CID}_request.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = int(PARENT_REQ["total_frames"])
START_FRAME = 5485  # 219.40s — exact Beat 48 downbeat (219.406s)!
STOP_FRAME = TOTAL_PARENT_FRAMES

NEG_EOS_DRUMLESS = (
    NEGATIVE_STYLE_CLUB
    + ", four-on-the-floor kick, loud kick drum, pounding club beat, full drum kit, snare roll, tension riser, "
    "drop, climax, loud brass, continuous loop, male voice, female voice, human voice"
)

STYLE_C_H4_1 = (
    "Pure instrumental quiet drumless ambient Middle-Eastern and Balkan solo reed closing coda, D# phrygian minor, "
    "immediately releasing the club beat into spacious echoing room decay, soft sparse fading Afro-Latin conga taps "
    "and one solitary expressive clarinet and reed farewell phrase softly trailing off into complete calm silence, "
    "minimal natural studio ending, strictly instrumental"
)

STYLE_C_H4_2 = (
    "Pure instrumental beatless late-night Ibiza ambient outro tail, D# phrygian minor, "
    "peeling away the club groove cleanly into soft echoing hand percussion, gentle warm low sub resonance and a "
    "final lingering exotic Balkan reed note fading organically to total stillness and silence, strictly instrumental"
)

LYRICS_EOS = "[outro]\n"


def main() -> None:
    for nm, s in [("C_H4_1", STYLE_C_H4_1), ("C_H4_2", STYLE_C_H4_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("th01C_h4_1_reed_conga_natural_eos_ctx50_s15601", STYLE_C_H4_1, 50, 2.35, 15601),
        ("th01C_h4_2_ambient_tail_natural_eos_ctx40_s15602", STYLE_C_H4_2, 40, 2.40, 15602),
    ]:
        r = run_club_hop(
            cid, style, LYRICS_EOS, ar_ctx, cfg, seed,
            parent_wav=PARENT_WAV,
            parent_tok=PARENT_TOK,
            parent_lat=PARENT_LAT,
            orig_style=PARENT_REQ["style"],
            orig_lyrics=PARENT_REQ["lyrics"],
            noise_runs=PARENT_REQ["noise_runs"],
            start_frame=START_FRAME,
            stop_frame=STOP_FRAME,
            target_length=420,  # +16.8s -> ~3:56!
            earliest=200,
            longest=520,
            allow_end=True,
            out_dir=H4_DIR,
            aud_dir=AUD_DIR,
            negative_style=NEG_EOS_DRUMLESS,
            negative_lyrics=NEGATIVE_LYRICS_CLUB,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | seam={r['seamDeltaRatio']} | "
            f"prot={r['protectionPassed']} | AI={r['audioIntegrity']} | vocAct={r['vocalActivePct']}% | "
            f"stop={r['stopReason']} | stems={r['newDemucsStemsDb']} | arc={r['rmsArcDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "trackC_hop4_eos_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
