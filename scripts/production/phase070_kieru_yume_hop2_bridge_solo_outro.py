#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 Hop 2 — Sample-Exact Continuation from Ear-Approved `kieru_hop1_B_s7202` (`0:00..262.60s`):
  - 0:00..2:04.20  BIT-EXACT `s7101` (Reverb Arpeggio Intro -> Weeping Guitar Theme -> Verse 1 -> Pre-Chorus 1 -> Ch1 Line 1)
  - 2:04.20..4:22.60  BIT-EXACT `s7202` (Ch1 Finish -> Iconic Interlude Guitar Riff -> Dreamy Stripdown V2 -> Pre2 -> Peak Ch2)
  --- HOP 2 STARTS SAMPLE-EXACT AT 262.60s (2.08s BEFORE HOP 1 EOS, CLEAN TAIL OF "どうか眩しく"!) ---
  - 4:22.6..4:29  Chorus 2 Resolve ("消えてゆけますように" melting into deep reverb space)
  - 4:29..4:54    [Bridge] STRIPPED CONFESSION (8 bars — instruments drop away, vocal + deep hall reverb tail only!)
  - 4:54..5:26    [Guitar Solo] WEEPING PSYCHEDELIC ELECTRIC GUITAR SOLO (10 bars ~32s — screaming crying fuzz/overdrive
                  feedback bends soaring to emotional climax, audited via CPU htdemucs_6s!)
  - 5:26..6:10    [Outro] LINGERING FADING OUTRO (10 calm vocal bars finishing "どうか美しく 消えてゆけますように"
                  100% UNCLIPPED + 6 pure clean reverb electric guitar arpeggio bars recalling Intro -> natural EOS!)

Runs 2 seeds (`s7301` cfg=1.8, `s7302` cfg=2.0), checks CPU `htdemucs_6s` Guitar Solo loudness, and slices MP3s for ear audit!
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
    audit_instrumental_session_pocket,
    evaluate_production_quality_gate_v2,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

HOP1_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume/02_hop1_ch1_interlude_v2_ch2"
OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume/03_hop2_bridge_solo_outro"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_hop2")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

# `s7202_full` offset relative to `s7202_seg` is exactly +91.600s!
HOP1_FULL_OFFSET = 91.600
SEG_SLICE_START = 145.72   # full_t = 237.32s (exact 8 bars of Peak Chorus 2 before 262.60s!)
SEG_ANCHOR_END  = 171.00   # full_t = 262.60s (clean end of "どうか眩しく", 2.08s before EOS!)
FULL_ANCHOR_END = round(HOP1_FULL_OFFSET + SEG_ANCHOR_END, 3)  # 262.60s
BPM = 76.0

STYLE_HOP2_A = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, emotional slow indie alternative rock ballad, "
    "So!YoON!, Kinoko Teikoku, Yuragi and Pink Floyd inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-Bbmaj7), "
    "extreme dramatic dynamic contrast: after chorus 2 resolves gently into vast spacious reverb clouds, "
    "the bridge strips down completely to fragile intimate hushed female Japanese confession vocal floating in deep shimmering hall reverb and warm ethereal pad, "
    "then erupts into a monumental weeping crying psychedelic distorted electric guitar solo front and center in the mix "
    "with long sustained expressive pitch bends, glowing fuzz feedback, emotional bluesy wailing phrases, and soaring psychedelic climax over massive slow rock drums and deep bass, "
    "before slowly melting away into a lingering nostalgic outro with warm dreamy deep-reverb clean electric guitar arpeggio, "
    "intimate whispered final Japanese vocal lines finishing completely unclipped, and gentle clean guitar chords fading slowly into warm atmospheric silence, "
    "wide lush analog studio rock mix"
)

STYLE_HOP2_B = (
    "atmospheric Japanese shoegaze, psychedelic alt-rock ballad, So!YoON! Hwal Hwal, Kinoko Teikoku and David Gilmour inspired, "
    "76 bpm, Bb major (Ebmaj7-Dm7-Cm7-Bbmaj7), "
    "quiet stripped emotional confession bridge with hushed breathy female Japanese vocal bathed in wide shimmering reverb tail and soft ambient shimmer, "
    "building straight into a huge iconic weeping psychedelic fuzz electric guitar solo loud and singing in the foreground "
    "with long crying sustained vibrato bends, soaring high octave climax, and heavy crushing shoegaze rhythm guitars and crash cymbals underneath, "
    "then gradually receding into a delicate dreamy fading outro with clean reverb electric guitar arpeggio, "
    "poignant whispered final vocal lines ending cleanly, and lingering warm arpeggio chords dissolving naturally into silence, "
    "rich warm analog indie studio master"
)

# EXACT 44-BAR ABC (138.9s @ 76 BPM):
# - Bars  1..8  (25.26s == 25.28s Chorus 2 slice!): Prefix matching s7202[237.32..262.60s]
# - Bars  9..10 ( 6.32s): Chorus 2 final phrase ("消えてゆけますように")
# - Bars 11..18 (25.26s, 8 bars): Stripped Confession [Bridge] (reverb clouds + vocal only!)
# - Bars 19..28 (31.58s, 10 bars): WEEPING PSYCHEDELIC [Guitar Solo] (clean single-line crying bends -> high peak!)
# - Bars 29..38 (31.58s, 10 bars): Lingering Fading Vocal [Outro] (exact 5 lines verbatim!)
# - Bars 39..44 (18.95s,  6 bars): Pure Clean Reverb Electric Guitar Arpeggio Outro recalling Intro -> natural EOS!
ABC_HOP2_44 = """X:1
T:Kieru Yume Hop 2 (Ch2 Tail -> Stripped Bridge -> Weeping Psychedelic Guitar Solo -> Fading Outro)
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% chorus_2_prefix
V: Vocal
"Ebmaj7"b8a3f3df-|"Dm"f3z3f2b2af2d2f-|"Cm7"f3z3f2"F"b2af2d2f-|"Bbmaj7"f4-fz3d2cB2c2d-|
V: Ins
Z4|
V: Vocal
"Ebmaj7"d3zBc2d3c2Bc2d-|"Dm"d2c2Bc2d3d2cB2c-|"Cm7"cB3z2d2"F"c2Bc3BB-|"Bbmaj7"B8z8|
V: Ins
Z4|
% chorus_2_resolve
V: Vocal
"Ebmaj7"z2d2c2B2 d4c2B2|"Bbmaj7"B8z8|
V: Ins
Z2|
% bridge_stripped_confession
V: Vocal
"Ebmaj7"z2B2d2f2 d4c2B2|"Dm7"c4z4 A2c2d4|"Cm7"z2G2B2d2 c4B2G2|"Bbmaj7"B8z8|
V: Ins
Z4|
V: Vocal
"Ebmaj7"z2d2f2a2 f4d2c2|"Dm7"d4z2c2 B2A2F4|"Cm7"z2G2B2d2 f4d2c2|"F"c8z8|
V: Ins
Z4|
% guitar_solo_weeping_psychedelic
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Bbmaj7"z16|
V: Ins
d12f2g2|a8f4d4|g12f2d2|f12z4|
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z8"F"z8|"Bbmaj7"z16|
V: Ins
b12a2g2|f8d4f2a2|d'12c'2b2|a8f4d4|
V: Vocal
"Ebmaj7"z16|"F"z16|
V: Ins
b8d'4f'4|f'8d'4c'4|
% outro_lingering_vocal
V: Vocal
"Ebmaj7"z4d2c2 d4c2B2|"Dm7"c4z6B2c2d2|"Cm7"d2c2B2G2 B4c2d2|"Bbmaj7"B8z8|
V: Ins
Z4|
V: Vocal
"Ebmaj7"z4f2d2 f4d2c2|"Dm7"d4z6B2c2d2|"Cm7"c2B2G2B2 c4B4|"Bbmaj7"B8z8|
V: Ins
Z4|
V: Vocal
"Ebmaj7"z4d2c2 B4G4|"Bbmaj7"B12z4|
V: Ins
Z2|
% outro_clean_arpeggio_fade
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Bbmaj7"z16|
V: Ins
E2B2d2Bf3d2B2d2|D2A2c2Af3c2A2c2|C2G2B2Ge3B2G2B2|B,2F2A2Fd3A2F4|
V: Vocal
"Ebmaj7"z16|"Bbmaj7"z16|
V: Ins
E4B4d8|B,16|
"""

# Exact user lyrics verbatim (resolved furigana: かけら, とんぼ)
LYRICS_HOP2 = """[chorus]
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

[solo]

[outro]
深い闇の奥を ただ見つめていたのか
どうして消えゆく夢ばかり 追いかけてしまうのだろう
いちばん鮮やかに 燃え尽きるためなのか
めらめらと、
どうか美しく 消えてゆけますように

[instrumental]
"""


def db_rms(x: np.ndarray) -> float:
    return round(float(20.0 * np.log10(np.sqrt(np.mean(x ** 2) + 1e-12) + 1e-12)), 2)


def splice_full_song_sample_exact(
    hop1_full_wav: Path,
    seg_wav: Path,
    out_wav: Path,
    *,
    full_slice_start_sec: float,
    full_anchor_end_sec: float,
    xfade_ms: float = 20.0,
) -> dict:
    h1, sr1 = sf.read(str(hop1_full_wav), dtype="float64", always_2d=True)
    h2, sr2 = sf.read(str(seg_wav), dtype="float64", always_2d=True)
    assert sr1 == sr2
    ctx_span = full_anchor_end_sec - full_slice_start_sec
    n_join_h1 = int(round(full_anchor_end_sec * sr1))
    n_join_h2 = int(round(ctx_span * sr2))
    n_s0 = int(round(full_slice_start_sec * sr1))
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
    t = 258.0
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


def audit_guitar_solo_6stem(wav_path: Path, rid: str, start_sec: float = 290.0, end_sec: float = 330.0) -> dict:
    a, sr = sf.read(str(wav_path), always_2d=True)
    dur = len(a) / float(sr)
    s0 = max(0, int(min(start_sec, dur - 10.0) * sr))
    s1 = int(min(end_sec, dur) * sr)
    clip_p = OUT_DIR / f"{rid}_solo_clip.wav"
    sf.write(str(clip_p), a[s0:s1], sr, subtype="PCM_24")
    sep_dir = OUT_DIR / f"stems6_{rid}_solo"
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(clip_p)],
        check=True,
    )
    sroot = sep_dir / "htdemucs_6s" / clip_p.stem
    st_db = {}
    gtr_arr = None
    for nm in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        arr, gsr = sf.read(str(sroot / f"{nm}.wav"), always_2d=True)
        st_db[nm] = db_rms(arr)
        if nm == "guitar":
            gtr_arr = arr
    return {
        "windowSec": [round(s0 / sr, 2), round(s1 / sr, 2)],
        "stemsRmsDbfs": st_db,
        "guitarPocket": audit_instrumental_session_pocket(gtr_arr, gsr),
    }


def main() -> None:
    for nm, st in [("A", STYLE_HOP2_A), ("B", STYLE_HOP2_B)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Prompt {nm} blocked: {ph}"
    print("[Pre-Flight] Both Hop 2 prompts passed hygiene!", flush=True)

    hop1_full_wav = HOP1_DIR / "kieru_hop1_B_s7202_full.wav"
    hop1_seg_tok = (HOP1_DIR / "kieru_hop1_B_s7202_seg_tokens.csv").read_text().strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        hop1_seg_tok, source_start_sec=SEG_SLICE_START, source_end_sec=SEG_ANCHOR_END
    )
    full_s = round(HOP1_FULL_OFFSET + act_s, 3)
    full_e = round(HOP1_FULL_OFFSET + act_e, 3)
    print(f"[Context Slice] Chorus 2 tail tokens: seg[{act_s}s..{act_e}s] -> full[{full_s}s..{full_e}s] = {n_toks} frames ({round(act_e-act_s,3)}s)", flush=True)

    ch_bb = ["Ebmaj7", "Dm7", "Cm7", "Bbmaj7"]
    results = []
    for rid, st, cfg, sd in [
        ("kieru_hop2_A_s7301", STYLE_HOP2_A, 1.8, 7301),
        ("kieru_hop2_B_s7302", STYLE_HOP2_B, 2.0, 7302),
    ]:
        print(f"\n>>> Running {rid} (25.3s Ch2 context, cfg={cfg}, dur_cap=195.0s, cot=full)...", flush=True)
        art = run_yue2_native_generation(
            run_id=f"{rid}_seg",
            out_dir=OUT_DIR,
            style=st,
            lyrics=LYRICS_HOP2,
            abc=ABC_HOP2_44,
            cot="full",
            duration_sec=195.0,  # Generous ceiling for 139s segment -> guaranteed unclipped natural EOS!
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=round(act_e - act_s, 3),
            parent_run_id="kieru_hop1_B_s7202_ch2_slice",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1100,
        )
        full_wav = OUT_DIR / f"{rid}_full.wav"
        sp = splice_full_song_sample_exact(
            hop1_full_wav, Path(art.wav_path), full_wav,
            full_slice_start_sec=full_s, full_anchor_end_sec=full_e,
        )
        mp3s = make_slices(full_wav, rid)
        solo_6 = audit_guitar_solo_6stem(full_wav, rid, start_sec=292.0, end_sec=330.0)

        a_out, sr = sf.read(str(full_wav), dtype="float64", always_2d=True)
        dur = len(a_out) / float(sr)
        qg = evaluate_production_quality_gate_v2(
            full_wav, expected_bpm=BPM, bar_chords=ch_bb * 32, start_offset_sec=0.10, is_full_mix=True
        )
        dyn = audit_audio_dynamic_arc(
            a_out, sr,
            {
                "intro": (0.2, 36.0),
                "verse1": (36.0, 91.6),
                "chorus1": (117.0, 155.0),
                "interlude": (155.0, 180.0),
                "verse2": (180.0, 218.0),
                "chorus2": (237.0, 262.6),
                "bridge": (262.6, min(295.0, dur - 2.0)),
                "guitar_solo": (min(295.0, dur - 5.0), min(330.0, dur - 2.0)),
                "outro": (min(330.0, dur - 6.0), max(1.0, dur - 0.5)),
            },
        )
        results.append({
            "runId": rid,
            "cfgScale": cfg,
            "segmentArtifact": art.to_dict(),
            "fullSplice": sp,
            "fullWavPath": str(full_wav),
            "auditionMp3s": mp3s,
            "guitarSolo6Stem": solo_6,
            "qualityGateV2": qg,
            "dynamicArc": dyn,
        })
        st_db = solo_6["stemsRmsDbfs"]
        print(
            f"  DONE {rid}: fullDur={sp['durationSec']}s segDur={art.duration_sec}s elapsed={art.elapsed_sec}s "
            f"prefixExact={sp['prefixPcmExact']} stop={art.stop_reason} "
            f"audioInt={qg['pillars']['audioIntegrity']['status']} "
            f"SOLO_6STEM[gtr={st_db['guitar']}dB drm={st_db['drums']}dB bas={st_db['bass']}dB voc={st_db['vocals']}dB] "
            f"dynRange={dyn['sectionRmsRangeDb']}dB",
            flush=True,
        )

    (OUT_DIR / "kieru_hop2_report.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
    )
    print("\n=== KIERU YUME HOP 2 COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
