#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v2 Stage 2 — Clean Zero-Crackle Continuation from Ear-Approved `s8301` (`0:00..99.04s`):
  - 0:00..1:39.04  BIT-EXACT `s8301` (92 BPM, K:A Dmaj7-Amaj7 Intro -> Clean 4-line V1 -> Swelling Pre-Chorus 1,
                   VOC_CLEAN PASS: hf/tot=-22.74 dB, d2=0.134!)
  --- STAGE 2 STARTS AT EXACT BREATH 99.04s (BAR 38.00 RIGHT AFTER "このままで"!) ---
  - 1:39..2:05  Chorus 1 Explosion (10 bars — soaring clear vocal + warm tube-amp distortion guitar wall!)
  - 2:05..2:21  Interlude Main Guitar Riff (6 bars — s8301 crying K:A guitar motif!)
  - 2:21..2:47  Verse 2 Dreamy Strip-Down (10 bars — exact 4 paired lines verbatim, unbroken Japanese prosody!)
  - 2:47..3:03  Pre-Chorus 2 Swell (6 bars — exact 3 lines verbatim!)
  - 3:03..3:34  UNMISTAKABLY HUGE PEAK CHORUS 2 (12 bars — exact same soaring Chorus 1 hook at full wall-of-sound,
                ZERO mid-chorus dip!)
  - 3:34..3:55  Stripped Confession Bridge (8 bars — drums & distortion drop out to pure velvet vocal + reverb!)

Strict Anti-Crackle Engineering:
  - Clean low CFG (`1.20` / `1.35`) — NEVER harsh `1.9`!
  - ZERO nonlinear `tanh` clipping — pure scalar linear trim keeping headroom <= -1.2 dBFS!
  - Built-in CPU Demucs vocal crackle audit (`hf>6k/tot` & `d2_p999`) on every seed!
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import (
    audit_audio_dynamic_arc,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

S1_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v2/02_stage1b_tight4line_bookend"
OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v2/03_stage2_ch1_to_bridge"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v2_s2")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

SLICE_START_SEC = 70.36  # Start of Pre-Chorus 1 ("裂け目から漏れ出す") in s8301 (~11 bars before 99.04s)
ANCHOR_END_SEC  = 99.04  # Exact clean breath (bar 38.00, mid=0.046) right after "このままで" & before "Aah"!
BPM = 92.0

STYLE_S2_A = (
    "cinematic Japanese shoegaze, psychedelic dream-rock, emotional indie alternative rock ballad, "
    "Kinoko Teikoku, So!YoON! Hwal Hwal and Pink Floyd instrumental rock band sound, 92 bpm, A major (Dmaj7-E-C#m7-F#m7-Bm7-E-Amaj7), "
    "crystal-clear silky unclipped warm studio condenser Japanese female lead vocal sitting cleanly in front of the mix, "
    "Utada Hikaru inspired deeply emotional heartfelt delivery, natural flowing Japanese clause phrasing, and smooth clean sibilance, "
    "exploding immediately into an anthemic chorus 1 with massive warm tube-amp distortion rhythm guitar wall, crashing wash cymbals, and soaring clear high vocal hook, "
    "flowing into a crying melodic distorted main electric guitar riff interlude, "
    "dropping cleanly into dreamy spacious clean reverb guitar arpeggio and hushed fragile whisper vocal for verse 2, "
    "swelling drums and pulsing warm bass through pre-chorus 2, "
    "and erupting into an EVEN BIGGER UNMISTAKABLE ANTHEMIC PEAK CHORUS 2 with full roaring wall-of-sound distortion guitars, huge crashing cymbals, and soaring desperate emotional belt sustained all the way through the chorus, "
    "finally stripping all drums and heavy guitars away to a fragile intimate confession bridge of pure crystal-clear voice floating in warm shimmering reverb clouds, "
    "pristine clean analog studio master with smooth warm top end"
)

# Exact 63-bar 92 BPM K:A ABC matching s8301's exact Pre-Chorus 1 -> s8301's OWN Chorus 1 & Interlude melody
# -> tight 4-line Dreamy V2 -> Pre2 -> HUGE PEAK CHORUS 2 -> Stripped Confession Bridge!
# Prefix: 11 bars (28.70s == [70.36..99.04s] = 28.68s!)
ABC_S2_63 = """X:1
T:Kieru Yume v2 Stage 2 (Pre1 -> Ch1 -> Interlude -> Dreamy V2 -> Pre2 -> Huge Peak Ch2 -> Stripped Bridge)
M:4/4
L:1/16
Q:1/4=92
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:A
% pre_chorus_1_prefix
V: Vocal
"Dmaj7"c'2f2f2f4f2c'2b2-|"E"b2g4g4a4b2-|"C#m7"b2g2g2e4e2b2a2-|"F#m"a2z6a2g2f2e2|
V: Ins
Z4|
V: Vocal
"Bm7"f6c'4f2f4|"E"z4e4e2f4c2-|"Amaj7"c2Bc3Bc3ec3Bc-|"A"c3z3a2a2g2a2b2|
V: Ins
Z4|
V: Vocal
"Dmaj7"c'8z2d'2c'2b2-|"E"b8-b2a4g2-|"Amaj7"g8z8|
V: Ins
Z3|
% chorus_1_explosion
V: Vocal
"Dmaj7"c'2c'2f2f2c'2c'2f2f2|"E"c'2c'2f2f2c'2c'2f2e2|"C#m7"e6b6a4-|"F#m7"a4z4c'2c'2f4|
V: Ins
Z4|
V: Vocal
"Bm7"c'2c'2f4c'2c'2f2f2|"E"c'2c'2f2f2c'3b3g2-|"Amaj7"g2a6z8|"A"z8a2g2f2e2|
V: Ins
Z4|
V: Vocal
"Dmaj7"f8z2c'2a2b2-|"E"b2g6z4a2b2|
V: Ins
Z2|
% interlude_main_guitar_riff
V: Vocal
"Dmaj7"z16|"E"z16|"C#m7"z16|"F#m7"z16|
V: Ins
f2e2c2B4c4e2-|e2c4B4c4e2-|e2c4B4A4G2-|G2A4B4c6|
V: Vocal
"Bm7"z16|"E"z16|
V: Ins
e2c4B4c4e2-|e2c4B4A6|
% verse_2_dreamy_stripdown
V: Vocal
"Dmaj7"z2c2e2f4e2c2B2|"Amaj7"c4z4A2B2c2e2|"Dmaj7"z2c2e2f4e2c2B2|"Amaj7"A8z8|
V: Ins
Z4|
V: Vocal
"Dmaj7"z2f2e2c4B2c2e2|"C#m7"e4z4B2c2e4|"Bm7"z2d2c2B2c4B2A2|"E"B8z8|
V: Ins
Z4|
V: Vocal
"Dmaj7"z2c2e2f2e4c2B2|"Amaj7"A8z8|
V: Ins
Z2|
% pre_chorus_2_swell
V: Vocal
"Dmaj7"c'2f2f2f4f2c'2b2-|"E"b2g4g4a4b2-|"C#m7"b2g2g2e4e2b2a2-|"F#m7"a2z6a2g2f2e2|
V: Ins
Z4|
V: Vocal
"Bm7"c'8z2d'2c'2b2-|"E"b8-b2a4g2|
V: Ins
Z2|
% chorus_2_huge_peak_explosion
V: Vocal
"Dmaj7"c'2c'2f2f2c'2c'2f2f2|"E"c'2c'2f2f2c'2c'2f2e2|"C#m7"e6b6a4-|"F#m7"a4z4c'2c'2f4|
V: Ins
Z4|
V: Vocal
"Bm7"c'2c'2f4c'2c'2f2f2|"E"c'2c'2f2f2c'3b3g2-|"Amaj7"g2a6z8|"A"z8a2g2f2e2|
V: Ins
Z4|
V: Vocal
"Dmaj7"e'8z2d'2c'2b2-|"E"b2g6z4e2e2|"C#m7"e4c4e4b2a2-|"F#m7"a8z8|
V: Ins
Z4|
% bridge_stripped_confession
V: Vocal
"Dmaj7"z2A2c2e2c4B2A2|"C#m7"B4z4G2A2B4|"Bm7"z2F2A2c2B4A2F2|"Amaj7"A8z8|
V: Ins
Z4|
V: Vocal
"Dmaj7"z2c2e2f2e4c2B2|"C#m7"c4z4G2A2B4|"Bm7"z2F2A2c2B4A2G2|"E"B8z8|
V: Ins
Z4|
"""

LYRICS_S2 = """[pre-chorus]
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

[bridge]
砕けたかけらさえ 光を放っているよ
刹那に咲いては散る 火花のように
とんぼを追いかけた あの夏の記憶のように
確かにここにあったと 言えますように
"""


def audit_vocal_crackle(wav_path: Path, rid: str) -> dict:
    sep_dir = OUT_DIR / f"voc_audit_{rid}"
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs", "--two-stems", "vocals", "-d", "cpu",
         "-o", str(sep_dir), str(wav_path)],
        check=True,
    )
    voc, sr = sf.read(str(sep_dir / "htdemucs" / wav_path.stem / "vocals.wav"), dtype="float64", always_2d=True)
    vm = np.mean(voc, axis=1)
    sos_hf = signal.butter(4, 6000, btype="highpass", fs=sr, output="sos")
    vhf = signal.sosfiltfilt(sos_hf, vm)
    # Check specifically the newly generated part (99s -> end) so we catch any Stage 2 crackle!
    s0 = int(99.0 * sr)
    vm_new = vm[s0:]
    vhf_new = vhf[s0:]
    rms_all = float(np.sqrt(np.mean(vm_new ** 2) + 1e-12))
    rms_hf = float(np.sqrt(np.mean(vhf_new ** 2) + 1e-12))
    hf_ratio = round(20.0 * float(np.log10(rms_hf / max(rms_all, 1e-12))), 2)
    d2_p999 = round(float(np.percentile(np.abs(np.diff(vm_new, n=2)), 99.9)), 5)
    return {
        "newPartVocRmsDb": round(20.0 * float(np.log10(rms_all)), 2),
        "newPartHfToTotDb": hf_ratio,
        "newPartD2CrackleP999": d2_p999,
        "cleanVocalPass": bool(hf_ratio <= -15.5 and d2_p999 <= 0.19),
    }


def splice_clean_linear(
    s1_wav: Path,
    seg_wav: Path,
    out_wav: Path,
    *,
    slice_start_sec: float,
    anchor_end_sec: float,
    xfade_ms: float = 15.0,
) -> dict:
    """ZERO nonlinear tanh clipping! Pure scalar linear headroom normalization (-1.2 dBFS = 0.871)."""
    h1, sr1 = sf.read(str(s1_wav), dtype="float64", always_2d=True)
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

    # Pure LINEAR scalar headroom trim ONLY — ZERO nonlinear tanh waveshaping!
    pk = float(np.max(np.abs(full)))
    master_gain = 1.0 if pk <= 0.871 else (0.871 / pk)
    full = full * master_gain

    sf.write(str(out_wav), full.astype(np.float32), sr1, format="WAV", subtype="PCM_24")
    return {
        "durationSec": round(len(full) / float(sr1), 3),
        "joinSec": round(n_join_h1 / float(sr1), 4),
        "tailGainMatch": round(gain, 5),
        "linearHeadroomGain": round(master_gain, 5),
        "peakLinear": round(float(np.max(np.abs(full))), 5),
        "peakDbfs": round(20.0 * float(np.log10(max(float(np.max(np.abs(full))), 1e-12))), 2),
    }


def make_slices(wav_path: Path, prefix: str) -> list[str]:
    dur = sf.info(str(wav_path)).duration
    out = []
    t = 94.0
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
    ph = validate_yue2_style_prompt(STYLE_S2_A)
    assert ph["safeForYue2"], f"Prompt blocked: {ph}"
    print("[Pre-Flight] v2 Stage 2 prompt passed hygiene!", flush=True)

    s1_wav = S1_DIR / "kieru_v2_s1b_A_cfg115_s8301.wav"
    s1_tok = (S1_DIR / "kieru_v2_s1b_A_cfg115_s8301_tokens.csv").read_text().strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        s1_tok, source_start_sec=SLICE_START_SEC, source_end_sec=ANCHOR_END_SEC
    )
    print(f"[Context Slice] Pre1 tokens: [{act_s}s..{act_e}s] = {n_toks} frames ({round(act_e-act_s,3)}s)", flush=True)

    results = []
    for rid, cfg, sd in [
        ("kieru_v2_s2_A_cfg120_s8401", 1.20, 8401),
        ("kieru_v2_s2_B_cfg135_s8402", 1.35, 8402),
    ]:
        print(f"\n>>> Running {rid} (28.7s Pre1 context, cfg={cfg}, dur_cap=195.0s, cot=full)...", flush=True)
        art = run_yue2_native_generation(
            run_id=f"{rid}_seg",
            out_dir=OUT_DIR,
            style=STYLE_S2_A,
            lyrics=LYRICS_S2,
            abc=ABC_S2_63,
            cot="full",
            duration_sec=195.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=round(act_e - act_s, 3),
            parent_run_id="kieru_v2_s1b_A_cfg115_s8301_pre1_slice",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1000,
        )
        full_wav = OUT_DIR / f"{rid}_full.wav"
        sp = splice_clean_linear(
            s1_wav, Path(art.wav_path), full_wav, slice_start_sec=act_s, anchor_end_sec=act_e
        )
        mp3s = make_slices(full_wav, rid)
        crackle = audit_vocal_crackle(full_wav, rid)
        a_out, sr = sf.read(str(full_wav), dtype="float64", always_2d=True)
        dur = len(a_out) / float(sr)
        qg = evaluate_production_quality_gate_v2(
            full_wav, expected_bpm=BPM, bar_chords=["Dmaj7", "E", "C#m7", "F#m7"] * 22, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            a_out, sr,
            {
                "intro": (0.2, 21.0),
                "verse1": (21.0, 69.0),
                "pre1": (69.0, 99.0),
                "chorus1": (99.0, min(126.0, dur - 2.0)),
                "interlude": (min(126.0, dur - 5.0), min(142.0, dur - 2.0)),
                "verse2": (min(142.0, dur - 5.0), min(172.0, dur - 2.0)),
                "chorus2": (min(172.0, dur - 5.0), min(210.0, dur - 2.0)),
                "bridge": (min(210.0, dur - 5.0), max(1.0, dur - 0.5)),
            },
        )
        results.append({
            "runId": rid,
            "cfgScale": cfg,
            "segmentArtifact": art.to_dict(),
            "fullSplice": sp,
            "fullWavPath": str(full_wav),
            "auditionMp3s": mp3s,
            "vocalCrackleAudit": crackle,
            "qualityGateV2": qg,
            "dynamicArc": dyn,
        })
        print(
            f"  DONE {rid}: fullDur={sp['durationSec']}s segDur={art.duration_sec}s elapsed={art.elapsed_sec}s "
            f"stop={art.stop_reason} audioInt={qg['pillars']['audioIntegrity']['status']} "
            f"VOC_CLEAN[hf/tot={crackle['newPartHfToTotDb']}dB d2={crackle['newPartD2CrackleP999']} pass={crackle['cleanVocalPass']}] "
            f"dynRange={dyn['sectionRmsRangeDb']}dB",
            flush=True,
        )

    (OUT_DIR / "kieru_v2_s2_report.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
    )
    print("\n=== KIERU YUME V2 STAGE 2 COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
