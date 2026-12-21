#!/usr/bin/env python3
"""DUST SIGNAL OST 05A ('Ashen Outpost' — Dark Gothic Acoustic Frontier, 6-Minute Suite) — Stage 3 / Hop 2.

Anchored on ear-approved Hop 1 winner:
  `ost05A_h1_2_layered_12string_void_cfg152_s11102` (`152.0 / 76.0 BPM`, `D# minor`, `drums=-77.60 dB`,
  0% vocals — solo bowed cello gliding over E4's shimmering dark 12-string acoustic fingerpicking!).

Exact 4-bar reduced-inertia context slice: `75.36..88.00s` (`12.64s`, `316` frames = exact 4 bars at 76.0 BPM)
so key, tempo, and acoustic tone stay 100% locked while breaking 4-bar ostinato inertia for genuine Act III
harmonic progression & new gothic chamber colors!

Musical Role of Track 05A Hop 2 (`dur=112.0s` -> `+99.36s` new music, cumulative `~3:45` of a `~6:00` suite):
  - Act III — Mournful Woodwind Lament, Harmonic Evolution & Haunted Plucked-String Tremolo:
    1. Seamless handoff from Act II's dark 12-string acoustic guitar + weeping solo cello duet.
    2. Modulates into a richer, deeper tragic D# minor / Phrygian chord journey (moving away from 2-chord stasis!).
    3. Introduces aching breathy wooden flute / chamber viola lament + restless dark plucked acoustic mandolin/12-string
       tremolo runs & haunted metallic chimes, building authentic Tristram-style middle-act suspense without modern drums.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import (
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)
from scripts.production.dust_signal_05A_hop1_desert_wind_and_cello import (
    DATA_DIR,
    LYRICS_STRICT_INST,
    OUT_ROOT,
    audit_hop,
)

H1_DIR = OUT_ROOT / "02_hop1_desert_wind_and_cello"
H2_DIR = OUT_ROOT / "03_hop2_woodwind_and_tremolo"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05A_h2"
)
for d in (H2_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

H1_TOKENS = H1_DIR / "ost05A_h1_2_layered_12string_void_cfg152_s11102_tokens.csv"
CTX_START = 75.36  # frame 1884 (beat @ 75.372s)
CTX_END = 88.00    # frame 2200 (beat @ 88.004s -> 316 frames = 12.64s = exact 4 bars at 76 BPM!)

STYLE_H2_1 = (
    "Pure instrumental dark gothic acoustic chamber game soundtrack, 76 bpm, D# minor, "
    "evolving gracefully out of the dark twelve-string acoustic guitar and low solo cello duet into a deeper tragic modal harmonic progression, "
    "featuring mournful breathy wooden flute lament phrases and aching solo viola countermelodies conversing with shimmering fingerpicked steel-string guitar, "
    "then building unsettling haunted suspense through rapid dark plucked acoustic mandolin and twelve-string tremolo arpeggios, "
    "deep ominous bowed contrabass pedal swells, distant rusted iron wind chimes, and cavernous dark desert ambience, "
    "intricate evolving acoustic storytelling, strictly instrumental"
)

STYLE_H2_2 = (
    "Pure instrumental dark melancholic gothic frontier acoustic and chamber strings OST, 76 bpm, D# minor, "
    "developing the brooding twelve-string fingerpicked guitar and cello motif through shifting shadowy minor and phrygian chords, "
    "introducing ghostly weeping acoustic resonator slide swells, plaintive solo cello and dark chamber string harmonies, "
    "delicate crystalline acoustic guitar harmonic chimes, and urgent hypnotic plucked acoustic string tremolo runs "
    "creating rising haunted desolation and mystery over cavernous dark wind resonance, rich acoustic depth, strictly instrumental"
)


def main() -> None:
    for nm, s in [("H2_1", STYLE_H2_1), ("H2_2", STYLE_H2_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    h1_tok = H1_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        h1_tok, source_start_sec=CTX_START, source_end_sec=CTX_END
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"Track 05A Hop 1 H1_2 context: [{act_s}..{act_e}s] -> {n_toks} frames ({pref_dur}s)", flush=True)

    results = []
    for rid, style, cfg, seed in [
        ("ost05A_h2_1_woodwind_mandolin_tremolo_cfg155_s11201", STYLE_H2_1, 1.55, 11201),
        ("ost05A_h2_2_chamber_strings_acoustic_tremolo_cfg158_s11202", STYLE_H2_2, 1.58, 11202),
    ]:
        print(f"\n=== Generating Track 05A Hop 2 [{rid}] (dur=112s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=H2_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=112.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="ost05A_h1_2_layered_12string_void_cfg152_s11102",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1500,
        )
        rep = audit_hop(Path(art.wav_path), rid, pref_dur, H2_DIR, AUD_DIR)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        rep["contextStartSec"] = act_s
        rep["contextEndSec"] = act_e
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s (+{rep['newMusicSec']}s) | BPM={rep['bpm']} | key={rep['keyEstimate']} | "
            f"AI={rep['audioIntegrity']} | arc={rep['rmsArcDb']} | stems={rep['demucsStemsDb']} | "
            f"voc1st={rep['vocalFirstOverMinus34dBSec']} | zeroVoc={rep['zeroVocalClean']} | lowDrum={rep['lowDrumProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "track05A_hop2_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
