#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.4 Stage B2 — Native `Hop 1B` (from `h1a_rec_s8423`) + Exact-4-Beat `Hop 2B` (from `h2a_hush_s8502`).

1. Hop 1B (Pre-Chorus 1):
   Continues natively from ear-verified `h1a_rec_s8423_cfg155` (`tokens[3.16..21.40s]` = end of Verse 1 +
   `深く沈むのか` + dramatic drum-drop shimmering clean guitar break!) so `壊れてしまってもいいよ、このままで`
   enters right on Beat 1 after an EXACT 4-beat (~3.2s) musical suspension -> explosive Chorus 1!
2. Hop 2B Tight (Pre-Chorus 2):
   Continues natively from ear-verified `h2a_hush_s8502` (`tokens[3.12..21.00s]` = `名前を失ってゆくよ` +
   3 beats of shimmering clean guitar break so `飲み込まれてもいいよ、このままで` enters right at an EXACT
   4-beat (~3.2s) pause -> explosive Chorus 2), to compare directly with our gorgeous `h2b_entry_s8601`!
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import run_yue2_native_generation, validate_yue2_style_prompt

HOPA_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_HopA"
STAGEB_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_StageB"
H1A_WIN_TOKENS = STAGEB_DIR / "hop1a_h2a_recipe/h1a_rec_s8423_cfg155_tokens.csv"
H2A_WIN_TOKENS = HOPA_DIR / "hop2a_pre2_break/h2a_hush_s8502_cfg128_tokens.csv"

OUT_ROOT = STAGEB_DIR
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/rev64_hop1b_2btight")
AUD_DIR.mkdir(parents=True, exist_ok=True)

STYLE_H1B = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly right out of the hushed drum-drop shimmering clean guitar break with the exact same "
    "fragile intimate breathy Japanese female vocal entering immediately and tenderly over atmospheric clean guitar, "
    "singing unhurriedly and achingly before swelling with a crisp drum fill into a massive explosive fuzz-distorted "
    "electric guitar rock chorus wall, warm crystal-clear studio rock mix"
)

LYRICS_H1B = """[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
[pre-chorus]
壊れてしまってもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
"""

ABC_H1B = """X:1
T:Hop1B Native PreChorus1 Entry Right After 4Beat DrumDrop Break
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_5p8bars_h1a_s8423_3p16_to_21p40s
V: Vocal
"Bbmaj7"B8z8|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
"Ebmaj7"z16|
V: Ins
Z5|E2B2g2f2e4d4|
% NEW_immediate_entry_after_4beat_break_into_explosive_chorus1
V: Vocal
"Dm7"A2B2c2d2c4B2A2|"Cm7"c4B2A2"F7"G6A2|
"Ebmaj7"d8c4B4|"Dm7"c4B2A2B4z4|"Cm7"z2G2A2B2c4d4|"Bbmaj7"d8z8|
V: Ins
D2A2f2e2d4z4|C2G2e2d2c4F2A2|
E2B2e2g2b4e4|D2A2d2f2a4d4|C2G2c2e2g4c4|B,2F2B2d2f4B4|
"""

STYLE_H2B_TIGHT = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 77 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly right out of the 4-beat shimmering clean guitar instrumental break with the exact same "
    "intimate emotional Japanese female vocal entering immediately and tenderly over hushed atmospheric guitar, "
    "singing achingly before soaring with a rising drum fill into a massive explosive fuzz-distorted electric guitar "
    "rock chorus wall, warm crystal-clear studio rock mix"
)

LYRICS_H2B = """[verse]
どうして僕らはあれほど 求め合ったのだろう
[pre-chorus]
震える眼差しが 触れ合うこの瞬間
すべての虚無が 名前を失ってゆくよ
[instrumental]
[pre-chorus]
飲み込まれてもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
"""

ABC_H2B_TIGHT = """X:1
T:Hop2B Tight 4Beat Break Entry Into Chorus2
M:4/4
L:1/16
Q:1/4=77
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_5p75bars_h2a_s8502_3p12_to_21p00s
V: Vocal
"Bbmaj7"B8z8|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
"Ebmaj7"z16|
V: Ins
Z5|E2B2g2f2e4d4|
% NEW_immediate_entry_on_beat1_after_4beat_rest_into_chorus2
V: Vocal
"Dm7"A2B2c2d2c4B2A2|"Cm7"c4B2A2"F7"G6c2|
"Ebmaj7"d8c4B4|"Dm7"c4B2A2B4z4|"Cm7"z2G2A2B2c4d4|"Bbmaj7"d8z8|
V: Ins
D2A2f2e2d4z4|C2G2e2d2c4F2A2|
E2B2e2g2b4e4|D2A2d2f2a4d4|C2G2c2e2g4c4|B,2F2B2d2f4B4|
"""


def run_batch(spot_name: str, tok_csv: str, pref_dur: float, jobs: list[tuple[str, str, str, str, int, float, float]]) -> list[dict]:
    spot_dir = OUT_ROOT / spot_name
    spot_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for rid, style, lyrics, abc, seed, cfg, dur in jobs:
        v = validate_yue2_style_prompt(style)
        assert v["safeForYue2"], f"Prompt unsafe: {v}"
        out_wav = spot_dir / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=spot_dir,
                style=style,
                lyrics=lyrics,
                abc=abc,
                cot="off",
                duration_sec=dur,
                lm_seed=seed,
                seed=seed + 1000,
                steps=28,
                cfg_scale=cfg,
                source_tokens_csv=tok_csv,
                source_start_sec=0.0,
                source_end_sec=pref_dur,
                parent_run_id=spot_name,
                parent_wav_for_exact_prefix=None,
                timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)

        arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
        post = arr[int(round(pref_dur * sr)) :]
        rms_1s = [round(float(20 * np.log10(np.sqrt(np.mean(post[s * sr : (s + 1) * sr] ** 2) + 1e-12))), 1)
                  for s in range(0, min(15, int(len(post) / sr)))]
        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0.0, pref_dur - 7.0):.2f}",
             "-i", str(out_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({"runId": rid, "wav": str(out_wav), "auditionMp3": str(aud_mp3), "prefixDurSec": pref_dur, "rms1s": rms_1s})
        print(f"    -> RMS 1s post-prefix: {rms_1s}", flush=True)
    return rows


def main() -> None:
    t0 = time.time()
    tok_h1a = H1A_WIN_TOKENS.read_text(encoding="utf-8").strip()
    ctx1b, a1b, b1b, n1b = trim_semantic_tokens_for_range(tok_h1a, source_start_sec=3.16, source_end_sec=21.40)
    p1b = round(b1b - a1b, 3)
    print(f"\n=== HOP 1B (From h1a_rec_s8423 Drum-Drop Break -> 壊れてしまってもいいよ -> Chorus 1) Prefix [{a1b}..{b1b}s] = {p1b}s ({n1b} frames) ===", flush=True)
    r1b = run_batch("hop1b_pre1_to_ch1", ctx1b, p1b, [
        ("h1b_entry_s8701_cfg120", STYLE_H1B, LYRICS_H1B, ABC_H1B, 8701, 1.20, 34.0),
        ("h1b_entry_s8702_cfg124", STYLE_H1B, LYRICS_H1B, ABC_H1B, 8702, 1.24, 34.0),
        ("h1b_entry_s8703_cfg128", STYLE_H1B, LYRICS_H1B, ABC_H1B, 8703, 1.28, 34.0),
    ])

    tok_h2a = H2A_WIN_TOKENS.read_text(encoding="utf-8").strip()
    ctx2t, a2t, b2t, n2t = trim_semantic_tokens_for_range(tok_h2a, source_start_sec=3.12, source_end_sec=21.00)
    p2t = round(b2t - a2t, 3)
    print(f"\n=== HOP 2B TIGHT (From h2a_hush_s8502 Exact-4-Beat Break -> 飲み込まれてもいいよ -> Chorus 2) Prefix [{a2t}..{b2t}s] = {p2t}s ({n2t} frames) ===", flush=True)
    r2t = run_batch("hop2b_tight_pre2_to_ch2", ctx2t, p2t, [
        ("h2b_tight_s8604_cfg122", STYLE_H2B_TIGHT, LYRICS_H2B, ABC_H2B_TIGHT, 8604, 1.22, 34.0),
        ("h2b_tight_s8605_cfg126", STYLE_H2B_TIGHT, LYRICS_H2B, ABC_H2B_TIGHT, 8605, 1.26, 34.0),
    ])

    (OUT_ROOT / "v1rev64_stageB2_summary.json").write_text(json.dumps({"hop1b": r1b, "hop2b_tight": r2t, "elapsedSec": round(time.time() - t0, 1)}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSTAGE B2 COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
