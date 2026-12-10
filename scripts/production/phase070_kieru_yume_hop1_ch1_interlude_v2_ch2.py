#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 Hop 1 — Sample-Exact Continuation from Ear-Approved `kieru_proof1_A_cotfull_s7101`
(`0:00..124.20s` = Intro + Weeping Guitar Theme + Verse 1 + Pre-Chorus 1 + Chorus 1 Explosion Line 1):

Slices `s7101` tokens to `[91.60s..124.20s]` (32.60s: 1-bar V1 breath + full Pre-Chorus 1 + Chorus 1 Explosion)
and extends using `s7101_score.abc`'s OWN 76 BPM Bb-major (`Ebmaj7-Dm7-Cm7-Bbmaj7`) CoT Chorus & Guitar Motif:
  - 2:04..2:32  Finish Chorus 1 Explosion (lines 2-5 verbatim, same soaring Chorus melody!)
  - 2:32..2:54  Signature Interlude — Long Weeping Distorted Main Guitar Riff Theme (s7101 iconic motif!)
  - 2:54..3:20  Verse 2 — Dreamy Reverb Strip-Down (distortion drops away -> clean reverb arpeggio & whisper!)
  - 3:20..3:39  Pre-Chorus 2 — Drums & bass swelling again
  - 3:39..4:12  Chorus 2 — Peak Heavy Distortion Guitar Wall & Soaring Desperate Emotional Vocal!

Preserves `s7101[0:00..124.20s]` 100% BIT-EXACT with a 15ms equal-power cosine splice right at the clean
vocal breath (`124.20s`). Runs 2 seeds (`s7201`, `s7202`) and slices MP3s for mandatory direct ear audit!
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

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import (
    audit_audio_dynamic_arc,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

PROOF1_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume/01_proof1_intro_to_interlude"
OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume/02_hop1_ch1_interlude_v2_ch2"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_hop1")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

SLICE_START_SEC = 91.60   # 1-bar V1 breath before Pre-Chorus 1 ("裂け目から漏れ出す")
ANCHOR_END_SEC = 124.20   # Exact clean breath right after "散るだけなのか" and before "いちばん" (mid=0.0406)
BPM = 76.0

STYLE_HOP1 = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock ballad, "
    "Kinoko Teikoku, Yuragi, So!YoON! and Pink Floyd inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-Bbmaj7), "
    "massive wall of heavy gritty fuzzy distortion electric guitar riffs, crashing wash cymbals, and raw aching soaring female Japanese indie-rock vocal "
    "finishing chorus 1 at full emotional intensity, flowing directly into a long singing weeping distorted lead electric guitar main riff interlude "
    "with sustained expressive psychedelic bends and deep spring reverb, "
    "then dropping dramatically back into dreamy spacious clean hall-reverb electric guitar arpeggio, warm low humming bass, "
    "and intimate whispered fragile Japanese vocal for verse 2, "
    "gradually swelling acoustic drums and pulsing bass through pre-chorus 2, "
    "and erupting into an even bigger peak distortion guitar wall and desperate soaring emotional vocal for chorus 2, "
    "rich warm analog studio rock production"
)

# Exact 76 BPM Bb-major ABC directly extending `s7101_score.abc` (using YuE2's own CoT melody & iconic guitar riff!):
# - Prefix (11 bars = 34.7s matching [91.60..124.20s]): 1 bar breath + 8-bar Pre-Chorus 1 + 2-bar Chorus 1 line 1
# - Bars 12..21 (10 bars): Finish Chorus 1 (exact s7101 CoT Chorus melody!)
# - Bars 22..29 ( 8 bars): Signature Interlude Main Guitar Riff (exact s7101 weeping guitar theme `d16 | z4 f4 c4 d4 | B16 | z4 a4 f4 c4`!)
# - Bars 30..37 ( 8 bars): Dreamy Strip-Down Verse 2 (delicate high-space clean arpeggio & whisper melody)
# - Bars 38..45 ( 8 bars): Swelling Pre-Chorus 2 (building tension)
# - Bars 46..57 (12 bars): Peak Chorus 2 Explosion (soaring full-band distortion wall!)
ABC_HOP1_57 = """X:1
T:Kieru Yume Hop 1 (Pre1+Ch1 -> Interlude Riff -> Dreamy V2 -> Pre2 -> Peak Ch2)
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% v1_tail
V: Vocal
"Bbmaj7"z16|
V: Ins
Z|
% pre-chorus
V: Vocal
"Ebmaj7"b2ab2ab4a2ba2f-|"Dm"f3z6zd2fd2f-|"Cm7"f3zd2f6d2d2-|"Bb"d2z8d2cB2c-|
V: Ins
Z4|
V: Vocal
"Ebmaj7"c2d2cB2c3d2cB2B|"Dm"c2d2cB2c2BB2z2d2|"Cm7"fd2f3df3d2fd2f-|"Bb"f2g4z2b2af2df2|
V: Ins
Z4|
% chorus_1
V: Vocal
"Ebmaj7"b8a3f3df-|"Dm"f3z4zb2af3df-|"Cm7"f2d2fd2f-"F"f2d2cB2c-|"Bbmaj7"c2d2cB2B4z3ff|
V: Ins
Z4|
V: Vocal
"Ebmaj7"b8a3f3df-|"Dm"f3z3f2b2af2d2f-|"Cm7"f3z3f2"F"b2af2d2f-|"Bbmaj7"f4-fz3d2cB2c2d-|
V: Ins
Z4|
V: Vocal
"Ebmaj7"d3zBc2d3c2Bc2d-|"Dm"d2c2Bc2d3d2cB2c-|"Cm7"cB3z2d2"F"c2Bc3BB-|"Bbmaj7"B3z13|
V: Ins
Z4|
% interlude_main_guitar_riff
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Bbmaj7"z16|
V: Ins
d16|z4f4c4d4|B16|z4a4f4c4|
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z8"F"z8|"Bbmaj7"z16|
V: Ins
d12f2g2|a8f4d4|c12B2c2|d12z4|
% verse_2_dreamy_stripdown
V: Vocal
"Ebmaj7"z2d2c2d4c2d2c2|"Dm7"d2c2d4z4B2d2|"Cm7"d2c2d2c2d4c2B2|"Bbmaj7"c2d4z6B2d2|
V: Ins
Z4|
V: Vocal
"Ebmaj7"b2a2f2d2f4d2f2|"Dm7"b2a2f2d2f4c2B2|"Cm7"c2B2c2B2c2d4c2|"Bbmaj7"B8z8|
V: Ins
Z4|
% pre-chorus_2
V: Vocal
"Ebmaj7"b2ab2ab4a2ba2f-|"Dm"f3z6zd2fd2f-|"Cm7"f3zd2f6d2d2-|"Bb"d2z8d2cB2c-|
V: Ins
Z4|
V: Vocal
"Ebmaj7"c2d2cB2c3d2cB2B|"Dm"c2d2cB2c2BB2z2d2|"Cm7"fd2f3df3d2fd2f-|"Bb"f2g4z2b2af2df2|
V: Ins
Z4|
% chorus_2_peak_explosion
V: Vocal
"Ebmaj7"b8a3f3df-|"Dm"f3z4zb2af3df-|"Cm7"f2d2fd2f-"F"f2d2cB2c-|"Bbmaj7"c2d2cB2B4z3ff|
V: Ins
Z4|
V: Vocal
"Ebmaj7"b8a3f3df-|"Dm"f3z3f2b2af2d2f-|"Cm7"f3z3f2"F"b2af2d2f-|"Bbmaj7"f4-fz3d2cB2c2d-|
V: Ins
Z4|
V: Vocal
"Ebmaj7"d3zBc2d3c2Bc2d-|"Dm"d2c2Bc2d3d2cB2c-|"Cm7"cB3z2d2"F"c2Bc3BB-|"Bbmaj7"B8z8|
V: Ins
Z4|
"""

LYRICS_HOP1 = """[pre-chorus]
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

[verse]
ひび割れた窓辺に滲む 夕焼けのように
手にしていた季節は どこへ行ってしまったの
結局なにも残らないと 知っていながら
どうして僕らはあれほど 求め合ったのだろう

[pre-chorus]
震える眼差しが 触れ合うこの瞬間
すべての虚無が 名前を失ってゆくよ
飲み込まれてもいいよ、このままで

[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
哀しくも儚い この生の果てで
めらめらと、灰になるまで
どうか眩しく 消えてゆけますように
"""


def splice_full_song_sample_exact(
    p1_wav: Path,
    seg_wav: Path,
    out_wav: Path,
    *,
    slice_start_sec: float,
    anchor_end_sec: float,
    xfade_ms: float = 15.0,
) -> dict:
    h1, sr1 = sf.read(str(p1_wav), dtype="float64", always_2d=True)
    h2, sr2 = sf.read(str(seg_wav), dtype="float64", always_2d=True)
    assert sr1 == sr2
    ctx_span = anchor_end_sec - slice_start_sec
    n_join_h1 = int(round(anchor_end_sec * sr1))
    n_join_h2 = int(round(ctx_span * sr2))
    n_s0 = int(round(slice_start_sec * sr1))
    n_xf = max(16, int(round(xfade_ms * 0.001 * sr1)))

    ref_seg = h1[n_s0:n_join_h1]
    gen_seg = h2[: min(n_join_h2, len(h2))]
    ml = min(len(ref_seg), len(gen_seg))
    rms_ref = float(np.sqrt(np.mean(ref_seg[:ml] ** 2) + 1e-12))
    rms_gen = float(np.sqrt(np.mean(gen_seg[:ml] ** 2) + 1e-12))
    gain = float(np.clip(rms_ref / max(rms_gen, 1e-6), 0.72, 1.38))
    h2_m = h2 * gain

    prefix = h1[:n_join_h1]
    h1_xf = h1[n_join_h1 : n_join_h1 + n_xf]
    h2_xf = h2_m[n_join_h2 : n_join_h2 + n_xf]
    t = np.linspace(0.0, 1.0, n_xf, dtype=np.float64)[:, None]
    xf_seg = h1_xf * np.cos(0.5 * np.pi * t) + h2_xf * np.sin(0.5 * np.pi * t)
    tail = h2_m[n_join_h2 + n_xf :]
    full = np.vstack([prefix, xf_seg, tail])
    # Gentle soft ceiling ONLY on tail if tail exceeds 0.92, keeping prefix 100% bit-exact
    if float(np.max(np.abs(tail))) > 0.92:
        tail = np.where(np.abs(tail) > 0.86, np.sign(tail) * (0.86 + 0.05 * np.tanh((np.abs(tail) - 0.86) / 0.05)), tail)
        full = np.vstack([prefix, xf_seg, tail])

    sf.write(str(out_wav), full.astype(np.float32), sr1, format="WAV", subtype="PCM_24")
    chk, _ = sf.read(str(out_wav), dtype="float64", always_2d=True)
    max_diff = float(np.max(np.abs(chk[:n_join_h1] - h1[:n_join_h1])))
    return {
        "durationSec": round(len(full) / float(sr1), 3),
        "joinSec": round(n_join_h1 / float(sr1), 4),
        "gainMatchApplied": round(gain, 5),
        "maxPrefixDiff": round(max_diff, 8),
        "prefixPcmExact": bool(max_diff <= 2e-5),
        "peakLinear": round(float(np.max(np.abs(full))), 5),
    }


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    t = 118.0
    idx = 1
    while t < dur - 0.5:
        ln = min(46.0, dur - t)
        mp3 = AUD_DIR / f"{prefix}_s{idx}_{int(t):03d}_{int(t+ln):03d}s.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-t", f"{ln:.2f}",
             "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        out.append(str(mp3))
        t += 42.0
        idx += 1
    return out


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_HOP1)
    assert ph["safeForYue2"], f"Prompt blocked: {ph}"
    print("[Pre-Flight] Hop 1 prompt passed hygiene!", flush=True)

    p1_wav = PROOF1_DIR / "kieru_proof1_A_cotfull_s7101.wav"
    p1_tok_full = (PROOF1_DIR / "kieru_proof1_A_cotfull_s7101_tokens.csv").read_text().strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        p1_tok_full, source_start_sec=SLICE_START_SEC, source_end_sec=ANCHOR_END_SEC
    )
    print(f"[Context Slice] Pre1+Ch1Start tokens: [{act_s}s..{act_e}s] = {n_toks} frames ({round(act_e-act_s,3)}s)", flush=True)

    ch_bb = ["Ebmaj7", "Dm7", "Cm7", "Bbmaj7"]
    results = []
    for rid, cfg, sd in [
        ("kieru_hop1_A_s7201", 1.7, 7201),
        ("kieru_hop1_B_s7202", 1.9, 7202),
    ]:
        print(f"\n>>> Running {rid} (32.6s Pre1+Ch1 context, cfg={cfg}, dur_cap=215.0s, cot=full)...", flush=True)
        art = run_yue2_native_generation(
            run_id=f"{rid}_seg",
            out_dir=OUT_DIR,
            style=STYLE_HOP1,
            lyrics=LYRICS_HOP1,
            abc=ABC_HOP1_57,
            cot="full",
            duration_sec=215.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=round(act_e - act_s, 3),
            parent_run_id="kieru_proof1_A_cotfull_s7101_pre1_slice",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1100,
        )
        full_wav = OUT_DIR / f"{rid}_full.wav"
        sp = splice_full_song_sample_exact(
            p1_wav, Path(art.wav_path), full_wav, slice_start_sec=act_s, anchor_end_sec=act_e
        )
        mp3s = make_slices(full_wav, rid)
        a_out, sr = sf.read(str(full_wav), dtype="float64", always_2d=True)
        dur = len(a_out) / float(sr)
        qg = evaluate_production_quality_gate_v2(
            full_wav, expected_bpm=BPM, bar_chords=ch_bb * 22, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            a_out, sr,
            {
                "intro": (0.2, 36.0),
                "verse1": (36.0, 91.6),
                "pre1": (91.6, 117.0),
                "chorus1": (117.0, min(155.0, dur - 2.0)),
                "interlude": (min(155.0, dur - 5.0), min(180.0, dur - 2.0)),
                "verse2": (min(180.0, dur - 5.0), min(210.0, dur - 2.0)),
                "chorus2": (min(210.0, dur - 5.0), max(1.0, dur - 0.5)),
            },
        )
        results.append({
            "runId": rid,
            "cfgScale": cfg,
            "segmentArtifact": art.to_dict(),
            "fullSplice": sp,
            "fullWavPath": str(full_wav),
            "auditionMp3s": mp3s,
            "qualityGateV2": qg,
            "dynamicArc": dyn,
        })
        print(
            f"  DONE {rid}: fullDur={sp['durationSec']}s segDur={art.duration_sec}s elapsed={art.elapsed_sec}s "
            f"prefixExact={sp['prefixPcmExact']} stop={art.stop_reason} "
            f"audioInt={qg['pillars']['audioIntegrity']['status']} dynRange={dyn['sectionRmsRangeDb']}dB",
            flush=True,
        )

    (OUT_DIR / "kieru_hop1_report.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
    )
    print("\n=== KIERU YUME HOP 1 COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
