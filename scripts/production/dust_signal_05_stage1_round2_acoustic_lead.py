#!/usr/bin/env python3
"""DUST SIGNAL OST 05 — Stage 1 Round 2: Focused Dark 12-String & Fingerpicked Acoustic Guitar Lead Takes (E4, E5).

Root-Cause Diagnosis from Round 1 Direct Ear-Audit:
  - E1 (`Ashen Outpost`): Gorgeous haunting solo cello (0:00-0:37) + dark fingerpicked acoustic guitar (0:38-1:00),
    zero vocals, zero drums — strong cello+acoustic lament, but cello delayed acoustic guitar entry until 0:38.
  - E2 (`Withered Relic`): REJECTED — repetitive dry bassoon/low-cello etude, guitar suppressed (-37.31 dB).
  - E3 (`Forsaken Frontier`): Spine-tingling echoing desert slide/baritone guitar over dark desert void (0:00-0:32) ->
    brooding pulsing dark bass/string dread (0:33-1:00), zero vocals, zero drums — strong desert noir pick!

Surgical Fix (Total takes = 5 <= 6 cap):
  - Remove competing bowed-string/woodwind foreground terms so 12-string & steel-string dark acoustic guitar
    leads unmistakably from 0:00 with shimmering gothic/dissonant open-string arpeggios, dark fingerpicking,
    and subtle cavernous atmosphere (closest to Tristram's core guitar soul, 100% original).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)
from scripts.production.dust_signal_05_stage1_tristram_dark_acoustic import (
    DATA_DIR,
    LYRICS_STRICT_INST,
    RAW_DIR,
    audit_take,
)

# 100% positive-only prompts putting dark 12-string / fingerpicked acoustic guitar unmistakably in the lead from 0:00
STYLE_E4 = (
    "Pure instrumental solo twelve-string steel acoustic guitar dark gothic game soundtrack, 76 bpm, A minor, "
    "haunting desolate abandoned town atmosphere, shimmering reverb-drenched twelve-string acoustic guitar "
    "playing slow ringing darkly dissonant open-string minor chords, brooding hypnotic fingerpicked arpeggios, "
    "and sparse melancholic low acoustic guitar bass notes, subtle eerie dark wind ambience and faint distant metallic chime resonance, "
    "raw intimate acoustic guitar tone, dark tragic melancholy, strictly instrumental"
)

STYLE_E5 = (
    "Pure instrumental dark gothic acoustic guitar duo soundtrack, 80 bpm, D minor, "
    "close-mic raw steel-string acoustic guitar fingerpicking an eerie brooding minor and phrygian arpeggio motif "
    "with chromatic harmonic dissonance, interwoven with shimmering dark twelve-string acoustic chord swells "
    "and haunted plucked acoustic mandolin tremolo counter-lines, deep resonant acoustic guitar bass notes, "
    "cavernous spacious dark hall reverb, somber desolate frontier mood, strictly instrumental"
)


def main() -> None:
    specs = [
        ("ost05_s1_E4_tristram_soul_12string_Am_cfg150_s11004", STYLE_E4, 1.50, 11004),
        ("ost05_s1_E5_rusted_relic_acoustic_tremolo_Dm_cfg150_s11005", STYLE_E5, 1.50, 11005),
    ]
    for rid, s, _, _ in specs:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {rid}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for rid, style, cfg, seed in specs:
        print(f"\n=== Generating OST 05 Stage 1 Round 2 [{rid}] (dur=60s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=RAW_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_STRICT_INST,
            abc="",
            cot="full",
            duration_sec=60.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=900,
        )
        rep = audit_take(Path(art.wav_path), rid)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s | BPM={rep['bpm']} | key={rep['keyEstimate']} | "
            f"AI={rep['audioIntegrity']} | arc={rep['rmsArcDb']} | stems={rep['demucsStemsDb']} | "
            f"voc1st={rep['vocalFirstOverMinus34dBSec']} | zeroVoc={rep['zeroVocalClean']} | lowDrum={rep['lowDrumTristramProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_round2_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
