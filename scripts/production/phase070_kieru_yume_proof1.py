#!/usr/bin/env python3
"""Original Japanese Shoegaze / Psychedelic Alt-Rock Composition — 〈消えゆく夢を抱いて〉
Reference Intelligence V2 Source: Hwang Soyoon (So!YoON!) - 'Hwal Hwal (활활)' (SIIuhCARkE4)
(Measured: 119.68 BPM / slow 6/8 sway ~60 BPM half-time feel, D major / B minor with chromatic
IV->iv G->Gm->D emotional turn, +5.24 dB quiet->loud Chorus wall surge, weeping -18.6 dB guitar interlude).

Proof 1 (Intro -> Verse 1 -> Pre-Chorus 1 -> Chorus 1 Explosion -> Interlude Main Guitar Riff):
  - 100% original melody & composition (NEVER copying Hwal Hwal's melody or lyrics).
  - Exact user Japanese lyrics verbatim (parenthetical furigana resolved cleanly to intended spoken
    readings: 蜻蛉(とんぼ)->とんぼ, 時代(とき)->とき so YuE2 never double-sings parentheses!).
  - Tests 3 candidates (~115s budget) to audition directly by ear BEFORE extending into Full Song:
      A (`s7101`, `cot="full"`, `abc=""`, `cfg_scale=1.6`): YuE2 3B CoT autonomous Japanese melody + shoegaze rock
      B (`s7102`, `cot="full"`, `abc=""`, `cfg_scale=1.8`): Stronger prompt adherence for quiet->loud distortion wall + riff
      C (`s7103`, `cot="off"`,  `abc=""`, `cfg_scale=1.8`): Pure acoustic/timbral shoegaze generation comparison
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    CompositionPlan,
    MotifDevelopmentStep,
    SectionArrangement,
    audit_audio_dynamic_arc,
    audit_composition_variation,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume/01_proof1_intro_to_interlude"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_proof1")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

# Clean positive-only style prompts (zero negative timbre words, zero wah/squelchy triggers!)
STYLE_SHOEGAZE_A = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock ballad, "
    "Kinoko Teikoku, Yuragi, So!YoON! and Pink Floyd inspired, slow hypnotic 6/8 sway 118 bpm (59 bpm half-time rock feel), "
    "D major and B minor with bittersweet nostalgic minor-four chord turns, "
    "dramatic quiet-to-loud dynamic contrast: opens with lush deep hall reverb dreamy clean electric guitar arpeggio "
    "and low warm humming electric bass guitar, intimate hushed smoky breathy female Japanese indie-rock vocal "
    "whispering quietly in verse 1 like a fragile monologue over spacious reverb clouds, "
    "slow heavy acoustic drums and deep pulsing bass gradually swelling in the pre-chorus, "
    "exploding into a massive wall of heavy gritty fuzzy distortion electric guitar riffs, crashing wash cymbals, "
    "and raw aching soaring emotional Japanese vocal in the chorus, "
    "followed by a long weeping singing distorted lead electric guitar main riff interlude with sustained bends and deep spring reverb, "
    "rich warm analog indie studio rock mix"
)

STYLE_SHOEGAZE_B = (
    "atmospheric Japanese shoegaze, dreamy psychedelic alt-rock, emotional slow-burn indie rock ballad, "
    "So!YoON!, Kinoko Teikoku and Radiohead inspired, slow dramatic 118 bpm half-time rock pulse, D major and B minor, "
    "extreme quiet-to-loud arrangement: starts gently with shimmering deep-reverb clean electric guitar arpeggio "
    "and low warm resonant bass, fragile breathy smoky husky female Japanese vocal singing quietly in verse 1, "
    "steady acoustic drums and warm overdrive bass building tension through the pre-chorus, "
    "erupting in the chorus with thick crunchy fuzz distortion rhythm guitar power chords, wide wall-of-sound shoegaze guitars, "
    "crashing cymbals, and desperate soaring high emotional Japanese vocal, "
    "leading directly into an iconic singing mournful fuzz lead guitar riff interlude with long crying pitch bends, "
    "cinematic wide analog studio rock production"
)

# Exact user Japanese lyrics for Intro -> Verse 1 -> Pre-Chorus -> Chorus -> Interlude
# (Parenthetical furigana resolved cleanly to intended sung readings: とんぼ, とき)
LYRICS_PROOF1 = """[intro]

[verse]
深いモニターばかり見つめていた
ひび割れているとも気づかずに
冷たい光に閉じ込められ
心まで鈍くなってゆくよ
とんぼが消えてゆく
いつの間にかそんなときが来たんだ
どうして消えゆく夢ばかり
追いかけてしまうのだろう

[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
壊れてしまってもいいよ、このままで

[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
哀しくも儚い この生の果てで
めらめらと、灰になるまで
どうか眩しく 消えてゆけますように

[instrumental]
"""


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    t = 0.0
    idx = 1
    while t < dur - 0.5:
        ln = min(44.0, dur - t)
        mp3 = AUD_DIR / f"{prefix}_s{idx}_{int(t):03d}_{int(t+ln):03d}s.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
        t += 40.0
        idx += 1
    return out


def main() -> None:
    for nm, st in [("A", STYLE_SHOEGAZE_A), ("B", STYLE_SHOEGAZE_B)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {nm} blocked: {ph}"
    print("[Pre-Flight] Both shoegaze/psychedelic rock prompts passed YuE2 prompt hygiene!", flush=True)

    # Full-song Composition Plan pre-flight check (Phase 04 & 06)
    ch_main = ["D", "Bm", "G", "Gm"]
    ch_pre = ["Em", "G", "A", "A"]
    ch_br = ["Bm", "G", "D", "A", "Em", "Gm", "D", "A"]
    plan = CompositionPlan(
        title="消えゆく夢を抱いて (Holding Fading Dreams)",
        bpm=118.0,
        key="D major",
        meter="4/4",
        signature_hook="ああ、すべてが煙のように散るだけなのか / めらめらと、灰になるまで",
        main_motif_notes=["D", "F#", "A", "B", "Bb"],
        bassline_identity="Low warm humming root-fifth shoegaze bass swelling on pre-chorus and anchoring wall-of-sound fuzz chorus",
        core_chord_cycle=ch_main,
        rhythmic_identity="Slow hypnotic half-time indie-rock sway (~118 BPM / 59 BPM felt pulse)",
        tension_release_arc="Reverb Arpeggio Intro -> Whisper Monologue V1 -> Swelling Pre-Chorus -> Fuzz Wall Chorus 1 -> Weeping Guitar Riff Interlude -> Dreamy Stripdown V2 -> Pre-Chorus 2 -> Peak Chorus 2 -> Stripped Confession Bridge -> Weeping Psychedelic Guitar Solo -> Fading Arpeggio Outro",
        motif_developments=[
            MotifDevelopmentStep("Chorus 1", "dynamic_explosion", "Massive gritty distortion guitar wall & soaring vocal cry"),
            MotifDevelopmentStep("Interlude", "instrumental_theme", "Long singing mournful distorted lead guitar main riff"),
            MotifDevelopmentStep("Verse 2", "texture_stripdown", "Distortion drops away into dreamy reverb space"),
            MotifDevelopmentStep("Bridge", "stripped_confession", "Instruments recede to vocal + deep reverb tail only"),
            MotifDevelopmentStep("Guitar Solo", "psychedelic_climax", "Weeping, sustained, long-reaching psychedelic feedback guitar solo"),
        ],
        sections=[
            SectionArrangement("Intro", "Intro", 1, 8, ch_main * 2, "reverb_clean_guitar_arpeggio", ["low_humming_bass"], ["drums"], 0.28, False),
            SectionArrangement("Verse 1", "Verse", 9, 24, ch_main * 4, "quiet_monologue_whisper_vocal", ["reverb_clean_guitar", "warm_bass"], ["distortion"], 0.36, True, melody_abc_bars=['"D"z4 F4 A4 B4']),
            SectionArrangement("Pre-Chorus 1", "Pre-Chorus", 25, 32, ch_pre * 2, "swelling_vocal", ["drums_enter", "pulsing_bass", "clean_guitar"], [], 0.58, True),
            SectionArrangement("Chorus 1", "Chorus", 33, 48, ch_main * 4, "soaring_emotional_vocal+fuzz_guitar_wall", ["heavy_distortion_guitars", "wash_cymbals", "bass"], [], 0.90, True),
            SectionArrangement("Interlude", "Post-Chorus", 49, 56, ch_main * 2, "weeping_distorted_main_guitar_riff", ["rock_drums", "bass", "rhythm_distortion"], ["lead_vocal"], 0.86, False),
            SectionArrangement("Verse 2", "Verse", 57, 72, ch_main * 4, "dreamy_intimate_vocal", ["shimmer_reverb_guitar", "deep_bass"], ["distortion"], 0.42, True, melody_abc_bars=['"D"z2 A4 B2 d4 B4']),
            SectionArrangement("Pre-Chorus 2", "Pre-Chorus", 73, 80, ch_pre * 2, "building_emotional_vocal", ["drums", "bass", "overdrive_guitar"], [], 0.66, True),
            SectionArrangement("Chorus 2", "Chorus", 81, 96, ch_main * 4, "peak_soaring_vocal+guitar_riff", ["heavy_distortion_guitars", "crash_cymbals", "bass"], [], 0.96, True),
            SectionArrangement("Bridge", "Bridge", 97, 108, ch_br + ch_main, "stripped_confession_vocal", ["reverb_tail", "ambient_pad"], ["drums", "distortion"], 0.30, True),
            SectionArrangement("Guitar Solo", "Instrumental Solo", 109, 124, ch_main * 4, "weeping_psychedelic_lead_guitar_solo", ["wall_of_sound_rhythm", "crash_drums", "bass"], ["lead_vocal"], 0.98, False),
            SectionArrangement("Outro", "Outro", 125, 136, ch_main * 3, "lingering_fading_vocal->clean_arpeggio", ["reverb_clean_guitar", "warm_pad"], ["distortion"], 0.25, True),
        ],
    )
    vg = audit_composition_variation(plan)
    print("[Pre-Flight Composition Variation]:", vg, flush=True)
    assert vg["verdict"] == "PASS", f"Plan failed: {vg}"

    results = []
    for rid, st, cot_mode, cfg, sd in [
        ("kieru_proof1_A_cotfull_s7101", STYLE_SHOEGAZE_A, "full", 1.6, 7101),
        ("kieru_proof1_B_cotfull_s7102", STYLE_SHOEGAZE_B, "full", 1.8, 7102),
        ("kieru_proof1_C_cotoff_s7103",  STYLE_SHOEGAZE_B, "off",  1.8, 7103),
    ]:
        print(f"\n>>> Running {rid} (cot={cot_mode}, cfg={cfg}, dur_cap=125.0s)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_DIR,
            style=st,
            lyrics=LYRICS_PROOF1,
            abc="",  # Autonomous YuE2 songwriting (Policy Rule 12 — natural melody & prosody!)
            cot=cot_mode,
            duration_sec=125.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=720,
        )
        wav_p = Path(art.wav_path)
        mp3s = make_slices(wav_p, rid)
        a_out, sr = sf.read(str(wav_p), dtype="float64", always_2d=True)
        dur = len(a_out) / float(sr)
        dyn = audit_audio_dynamic_arc(
            a_out, sr,
            {
                "intro": (0.2, min(14.0, dur * 0.15)),
                "verse1": (min(14.0, dur * 0.15), min(45.0, dur * 0.45)),
                "pre_chorus": (min(45.0, dur * 0.45), min(64.0, dur * 0.62)),
                "chorus1": (min(64.0, dur * 0.62), min(92.0, dur * 0.85)),
                "interlude": (min(92.0, dur * 0.85), max(1.0, dur - 0.5)),
            },
        )
        qg = evaluate_production_quality_gate_v2(
            wav_p, expected_bpm=118.0, bar_chords=ch_main * 14, start_offset_sec=0.10, is_full_mix=True
        )
        results.append({
            "runId": rid,
            "cot": cot_mode,
            "cfgScale": cfg,
            "artifact": art.to_dict(),
            "auditionMp3s": mp3s,
            "dynamicArc": dyn,
            "qualityGateV2": qg,
        })
        print(
            f"  DONE {rid}: dur={art.duration_sec}s elapsed={art.elapsed_sec}s stop={art.stop_reason} "
            f"audioInt={qg['pillars']['audioIntegrity']['status']} dynRange={dyn['sectionRmsRangeDb']}dB",
            flush=True,
        )

    (OUT_DIR / "kieru_proof1_report.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
    )
    print("\n=== KIERU YUME PROOF 1 COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
