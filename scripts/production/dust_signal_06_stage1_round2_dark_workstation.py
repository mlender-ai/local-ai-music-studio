#!/usr/bin/env python3
"""DUST SIGNAL OST 06 — Stage 1 Round 2 Targeted Fix for Slot B (Replacing Rejected Disco-Pop T2).

Round 1 Ear-Audit Summary:
  - T1 (`ost06_s1_T1_starport_ignition_ind_funk_Dm_cfg160_s14001`): LOCKED PASS (123.05 BPM, E minor, vocals=-80.87 dB —
    gritty 1998 industrial space-dock synth-bass groove + distorted guitar power-chugs + sharp workstation stabs!).
  - T2 (`ost06_s1_T2_orbital_overdrive_synth_funk_Gm_cfg160_s14002`): REJECTED (drifted into cheerful 80s/90s disco-pop
    due to "funk-rock / slapping / clean funky guitar chops" wording).
  - T3 (`ost06_s1_T3_nebula_drydock_cosmic_prog_Dm_cfg160_s14003`): LOCKED PASS (117.45 BPM, D# minor, vocals=-86.67 dB —
    shimmering cosmic 90s space arpeggio -> tight RTS rock drums -> explosive prog-rock & symphonic brass detonation!).

Round 2 generates 2 targeted takes (T4, T5 — total 5 takes <= Policy 07 max 6) removing ALL disco/funk-pop triggers
and focusing squarely on Terran Two's gritty 1998 progressive dark workstation synth-rock, industrial bass & dark brass!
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
from scripts.production.dust_signal_06_stage1_terran2_candidates import (
    DATA_DIR,
    LYRICS_STRICT_INST,
    RAW_DIR,
    audit_take,
)

STYLE_T4 = (
    "Pure instrumental dark gritty 1990s sci-fi military real-time strategy game progressive synthesizer rock soundtrack, "
    "123 bpm, D minor, tight aggressive syncopated rock drum kit and snarling dark analog Moog synth-bass ostinato, "
    "prominent biting 1990s digital workstation FM keyboard lead riffs and edgy brassy poly-synth stabs playing intricate modal progressive rock melodies, "
    "crunchy overdriven electric guitar power-chord accents, brooding orchestral horn counter-hits, "
    "industrial starfleet tactical combat intensity, tight studio punch, strictly instrumental"
)

STYLE_T5 = (
    "Pure instrumental dark brooding 1990s sci-fi strategy game progressive rock and symphonic industrial synthesizer soundtrack, "
    "120 bpm, D minor, opening with ominous low French horn swells, cavernous metallic industrial percussion hits, and deep buzzing analog synth-bass, "
    "erupting into tight syncopated palm-muted distorted electric guitar riffs, pounding acoustic rock drums, "
    "dramatic staccato dark orchestral brass fanfare hits, and sharp expressive 1990s digital workstation synth lead lines, "
    "gritty futuristic space warfare tension, strictly instrumental"
)


def main() -> None:
    specs = [
        ("ost06_s1_T4_valkyrie_fusion_dark_prog_synth_Dm_cfg165_s14004", STYLE_T4, 1.65, 14004),
        ("ost06_s1_T5_bunker_vanguard_ind_brass_rock_Dm_cfg165_s14005", STYLE_T5, 1.65, 14005),
    ]
    for rid, s, _, _ in specs:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {rid}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for rid, style, cfg, seed in specs:
        print(f"\n=== Generating OST 06 Stage 1 Round 2 [{rid}] (dur=60s, cfg={cfg}, seed={seed}) ===", flush=True)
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
            f"voc1st={rep['vocalFirstOverMinus34dBSec']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_round2_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
