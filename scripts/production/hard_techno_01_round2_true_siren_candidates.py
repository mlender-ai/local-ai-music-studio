#!/usr/bin/env python3
"""HardTechno_01 Round 2 — True Electronic Siren Hard Techno Candidates (4 Takes <= Max 6).

Diagnosis from Round 1 Direct Ear Audit:
  - `ht01_s5_bunker_alarm_145_Dm_s17005` (143.55 BPM, subVsMid=+7.39 dB, AI=PASS) was a 10/10 BULLSEYE:
    literal unmistakable electronic rave siren/klaxon hook (0:05-1:00) + rising alarm pitch buildup +
    crushing 143.55 BPM heavy-sub hard techno drop + zero lyrics!
  - Root cause why S1/S4/S6 missed the siren: prompt words "wailing", "howling", "haunting" triggered
    operatic/choral human vocalise in YuE2 instead of an electronic siren synthesizer!
  - Fix: Eliminate vocal-like adjectives ("wailing/howling/haunting") completely; specify crisp
    electronic rave siren synthesizer, two-tone police alarm synth hook, air-raid klaxon pitch sweep,
    massive distorted 909 rumble kick, locked hypnotic dark bassline, and ONE dry single-word DJ cue.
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
from scripts.production.hard_techno_01_stage1_siren_candidates import (
    AUD_DIR,
    DATA_DIR,
    RAW_DIR,
    audit_techno_take,
)

# 100% positive-only, ZERO "wailing/howling/haunting" words -> pure electronic siren synths + crushing hard techno!

STYLE_R1 = (
    "Dark Berlin warehouse hard techno rave banger, 142 bpm, A minor, "
    "opening immediately with a loud sharp electronic police siren synthesizer and rising emergency alarm pitch sweep "
    "over a massive pounding distorted 909 rumble kick drum and heavy rolling sub-bassline, "
    "addictive hypnotic locked two-bar industrial techno rave riff driven by repeating two-tone rave siren synth stabs, "
    "crisp mechanical 909 open hi-hats, hard slamming warehouse claps and dark metallic percussion, "
    "instrumental peak-time hard techno with one brief dry cold robotic single-word cue before the heavy drop, "
    "massive chest-pounding underground club mastering"
)

LYRICS_R1 = """[instrumental]

[bridge]
Lockdown

[instrumental]

[instrumental]

[instrumental]

[instrumental]
"""

STYLE_R2 = (
    "Relentless cold French industrial electro hard techno weapon, 138 bpm, A minor, "
    "loud urgent electronic police siren and rave alarm synthesizer hook cutting right from bar one "
    "over a colossal punchy four-on-the-floor distorted kick drum and filthy locked robotic sub-bassline stomp, "
    "addictive stripped dark minimal industrial groove with sharp offbeat techno synth stabs, crisp 909 claps, "
    "tight offbeat hi-hats and repeating rising-pitch rave alarm sweeps, "
    "pure club instrumental hard techno punctuated by one brief deadpan dry spoken single-word cue, "
    "crushing heavy sub-bass club mix"
)

LYRICS_R2 = """[instrumental]

[instrumental]

[bridge]
Danger

[instrumental]

[instrumental]

[instrumental]
"""

STYLE_R3 = (
    "Intense peak-hour underground bunker hard techno and schranz club tool, 146 bpm, F minor, "
    "piercing electronic air-raid siren alarm and oscillating emergency klaxon synthesizer driving the intro and slicing across every drop, "
    "thunderous distorted 909 rumble kick drum, heavy booming sub-bass and hypnotic locked 16th-note dark acid-techno synth bass riff, "
    "crisp relentless 16th-note hi-hats, industrial metallic snare hits and escalating pitch-up siren riser into an explosive drop, "
    "instrumental rave techno with one isolated cold robotic single-word drop trigger, "
    "massive Berlin club sound system pressure"
)

LYRICS_R3 = """[instrumental]

[bridge]
Warning

[instrumental]

[instrumental]

[instrumental]

[instrumental]
"""

STYLE_R4 = (
    "Hypnotic dark underground warehouse hard techno rave tool, 144 bpm, G minor, "
    "rhythmic dub-techno electronic siren alarm and urgent oscillating police klaxon synth repeating as the main addictive hook, "
    "locked tightly with a monstrous chest-rattling distorted 909 kick drum, thick rolling dark sub-bass rumble and razor-sharp industrial stabs, "
    "cold stripped dark club midrange, driving crisp 909 open hi-hats, tight warehouse claps and tense rising siren sweep transitions, "
    "instrumental underground hard techno with one ultra-brief isolated dry single-word DJ cue, "
    "heavy punching low-end club mastering"
)

LYRICS_R4 = """[instrumental]

[instrumental]

[bridge]
Alert

[instrumental]

[instrumental]

[instrumental]
"""


def main() -> None:
    specs = [
        ("ht01_r1_police_siren_lockdown_142_Am_s17101", STYLE_R1, LYRICS_R1, 1.85, 17101),
        ("ht01_r2_street_alarm_danger_138_Am_s17102", STYLE_R2, LYRICS_R2, 1.85, 17102),
        ("ht01_r3_bunker_klaxon_warning_146_Fm_s17103", STYLE_R3, LYRICS_R3, 1.85, 17103),
        ("ht01_r4_dub_alarm_alert_144_Gm_s17104", STYLE_R4, LYRICS_R4, 1.85, 17104),
    ]

    for rid, style, _, _, _ in specs:
        ph = validate_yue2_style_prompt(style)
        print(f"Prompt hygiene [{rid}]: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for rid, style, lyrics, cfg, seed in specs:
        print(f"\n=== Generating HardTechno Round 2 [{rid}] (dur=60s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=RAW_DIR,
            run_id=rid,
            style=style,
            lyrics=lyrics,
            abc="",
            cot="full",
            duration_sec=60.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=900,
        )
        rep = audit_techno_take(Path(art.wav_path), rid)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        results.append(rep)
        print(
            f"  RESULT [{rid}]: BPM={rep['bpm']} ({rep['estimatedKey']}) | subVsMid={rep['subVsMidDb']:+.2f}dB | "
            f"siren1-4k={rep['bandsRmsNormDb']['siren_1k_4kHz']}dB | bass-other={rep['bassMinusOtherDb']:+.2f}dB | "
            f"sim4={rep['motif4BarRepetitionSim']} | vocAct={rep['vocalActivePctOverMinus24dB']}% | "
            f"AI={rep['audioIntegrity']} | stems={rep['demucsStemsDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_hard_techno_round2_true_siren.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
