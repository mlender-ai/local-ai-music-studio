#!/usr/bin/env python3
"""Go_Loco_TechHouse_01 Rev2 — Candidate A-Style Pure Chopped-Word DJ Tech House (4 Takes <= Policy 07 Max 6).

Directly addresses user feedback on Round 1:
  > "a로 다시 후보 3개. 피드백은 가사가 없어. 그냥 단어의 조합이야 링크 다시 들어봐.
  >  가사가없어. 제일중요해 가사가없어. 단어의 조합 챠핑 ,믹싱, 보컬은 하나의 믹싱요소야 .
  >  꼴로 세뇨리따, 로꼬 , 바운스, 우노또뜨레스 이런 단어들로만 조합해봐 후보 3개 다시 ."

Key Upgrades over Round 1 Candidate A (T4 Bazaar Bounce):
  1. ZERO sentences, ZERO storytelling lyrics, ZERO sung verses, ZERO rap bars.
  2. Voice treated strictly as a rhythmic DJ sample chop / percussive mixing texture using ONLY ultra-short
     Spanish/club trigger words ("culo", "señorita", "loco", "bounce", "uno, dos, tres", "dale", "mueve", "fuego")
     with stuttered DJ chop repeats ("lo-lo-loco", "cu-cu-culo", "se-se-señorita")!
  3. Instant club-DJ groove lock right from bar 1 (like Go Loco @ 0:02) — pounding 129 BPM four-on-the-floor
     tech-house kick, deep rubbery rolling sub-bassline, crisp offbeat open hi-hat, Latin shakers/congas,
     and explosive Balkan/Middle-Eastern/Latin saxophone, clarinet & brass hook drops!
  4. Preserves Round 1 Stage1_Candidates/ untouched; writes Rev2 into Stage1_Rev2_AChop/.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    run_yue2_native_generation,
    scan_audio_integrity,
    validate_yue2_style_prompt,
)

OUT_ROOT = REPO_ROOT / "outputs/exports/Go_Loco_TechHouse_01/Stage1_Rev2_AChop"
RAW_DIR = OUT_ROOT / "raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_01_rev2_achop"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/ref_go_loco_data"
for d in (RAW_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Strictly positive-only DJ club tech-house prompts focused on:
# - pure rhythmic chopped one-word vocal sample loops treated as a drum/mixing element
# - instant tight 129 BPM four-on-the-floor tech-house kick + fat rolling rubbery sub-bass
# - explosive Balkan / Middle-Eastern / Latin sax, brass, and clarinet riff drops (Candidate A DNA!)

STYLE_R1 = (
    "Peak-hour Ibiza minimal tech house DJ club weapon, Balkan-Latin groove house, 129 bpm, G# minor phrygian hijaz, "
    "instant pounding dry punchy four-on-the-floor club kick drum, deep fat rubbery rolling syncopated sub-bassline, "
    "crisp offbeat open hi-hat, tight club claps, lively shuffled Latin shakers and congas, "
    "minimal chopped stuttered rhythmic one-word Spanish vocal sample triggers mixed like a percussion loop, "
    "short dry DJ vocal cut drops and pitched vocal stutter risers, "
    "explosive virtuosic Balkan and Middle-Eastern solo tenor saxophone and brass riff with chromatic Hijaz trills slicing over the minimal bassline drop, "
    "stripped hypnotic underground club groove, punchy tight club DJ mix"
)

LYRICS_R1 = """[intro]
Uno, dos, tres
Loco, lo-lo-loco

[instrumental]

[chorus]
Señorita, bounce, bounce
Culo, bounce, bounce
Loco, lo-lo-loco
Uno, dos, tres

[instrumental]

[chorus]
Culo, señorita
Bounce, bounce, loco
Uno, dos, tres

[instrumental]
"""

STYLE_R2 = (
    "Underground Ibiza Latin-Balkan tech house DJ tool, minimal club bassline groove, 129 bpm, F# minor phrygian, "
    "tight dry punchy 909 four-on-the-floor kick drum locking immediately into a bouncy deep rolling sub-bassline, "
    "crisp metallic offbeat hi-hats, dry snare claps, syncopated Afro-Latin bongos and shakers, "
    "hypnotic sliced and stuttered one-word Spanish club vocal chop loop acting purely as a rhythmic mixing percussion layer, "
    "tight dry pitched DJ vocal cue triggers before drops, "
    "blazing fiery Balkan baritone saxophone and Latin trumpet hook riff with agile ornaments over the pounding minimal beat, "
    "stripped dancefloor tension and bounce, clean crisp club DJ production"
)

LYRICS_R2 = """[intro]
Señorita, se-se-señorita
Bounce, bounce

[instrumental]

[chorus]
Uno, dos, tres, bounce
Culo, culo, bounce
Señorita, loco
Lo-lo-loco, bounce

[instrumental]

[chorus]
Uno, dos, tres
Culo, señorita, loco

[instrumental]
"""

STYLE_R3 = (
    "High-energy modern Ibiza Latin tech house DJ track, minimal tribal-Balkan groove house, 129 bpm, D minor phrygian, "
    "slamming tight four-on-the-floor club kick, thick bouncy rolling analog tech-house sub-bassline, "
    "syncopated Latin conga rolls, crisp offbeat hi-hats, dry claps and energetic shaker groove, "
    "percussive chopped and stuttered Spanish one-word DJ vocal sample cuts blended tightly into the drum mix, "
    "pitched-down hypnotic vocal chop hook triggers and rapid vocal stutter build rolls, "
    "fiery virtuosic Middle-Eastern and Balkan solo clarinet, sax and Latin brass riff exploding over the stripped bassline drop, "
    "pure infectious dancefloor pocket, crisp loud modern club mix"
)

LYRICS_R3 = """[intro]
Culo, cu-cu-culo
Uno, dos, tres

[instrumental]

[chorus]
Loco, bounce, loco, bounce
Señorita, dale, bounce
Uno, dos, tres, loco
Culo, bounce

[instrumental]

[chorus]
Señorita, cu-cu-culo
Loco, bounce, bounce

[instrumental]
"""

STYLE_R4 = (
    "Sleek peak-hour underground Latin-Balkan tech house DJ anthem, minimal club bassline weapon, 130 bpm, E minor phrygian, "
    "instant heavy dry four-on-the-floor tech-house kick and deep rubbery syncopated rolling sub-bass pocket, "
    "crisp offbeat open hi-hat, tight dry claps, shuffled Latin shakers, timbale accents and conga percussion, "
    "ultra-minimal chopped rhythmic Spanish club vocal sample loops and dry stuttered DJ voice cuts functioning purely as a mixing texture, "
    "explosive funky Balkan-Latin saxophone and punchy horn riff hook slicing cleanly over the stripped dark-club bassline, "
    "hypnotic club DJ mix, tight punchy low-end"
)

LYRICS_R4 = """[intro]
Bounce, bounce, uno, dos, tres
Lo-lo-loco

[instrumental]

[chorus]
Culo, señorita, bounce
Loco, lo-lo-loco
Uno, dos, tres, bounce
Señorita, culo

[instrumental]

[chorus]
Bounce, bounce, loco
Uno, dos, tres

[instrumental]
"""


def estimate_top_key(y22: np.ndarray, sr22: int) -> dict:
    chroma = librosa.feature.chroma_cqt(y=y22, sr=sr22).mean(axis=1)
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    maj_p = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    min_p = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    best_maj, best_min = ("", -2.0), ("", -2.0)
    for i, n in enumerate(names):
        cm = float(np.corrcoef(chroma, np.roll(maj_p, i))[0, 1])
        cn = float(np.corrcoef(chroma, np.roll(min_p, i))[0, 1])
        if cm > best_maj[1]:
            best_maj = (f"{n} major", round(cm, 3))
        if cn > best_min[1]:
            best_min = (f"{n} minor", round(cn, 3))
    top = best_min if best_min[1] >= best_maj[1] else best_maj
    return {
        "topKey": f"{top[0]} ({top[1]})",
        "bestMinor": f"{best_min[0]} ({best_min[1]})",
        "bestMajor": f"{best_maj[0]} ({best_maj[1]})",
    }


def audit_take(wav_path: Path, rid: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr_n[int(2 * sr) : int((dur - 1) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050, start_bpm=129.0)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)
    key_info = estimate_top_key(y22, 22050)
    cent = round(float(np.mean(librosa.feature.spectral_centroid(y=y22, sr=22050))), 1)

    arc = {}
    for k, (a, b) in enumerate([(0.5, 20.0), (20.0, 40.0), (40.0, dur - 0.5)]):
        seg = arr_n[int(a * sr) : min(len(arr_n), int(b * sr))]
        arc[f"seg{k+1}_{int(a)}_{int(min(b, dur))}s"] = round(
            20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2
        )

    sep_dir = RAW_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
        check=True,
    )
    stems = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int(1.0 * ssr) : int((dur - 1.0) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
    shutil.rmtree(sep_dir, ignore_errors=True)

    tmp = RAW_DIR / f"_tmp_{rid}.wav"
    sf.write(str(tmp), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud = AUD_DIR / f"{rid}_00_60s.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud)],
        check=True,
    )
    tmp.unlink(missing_ok=True)

    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "durationSec": round(dur, 3),
        "bpm": bpm,
        "keyGlobal": key_info,
        "spectralCentroidHz": cent,
        "audioIntegrity": ai["verdict"],
        "rmsArcDb": arc,
        "demucsStemsDb": stems,
        "auditionClip": str(aud),
    }


def main() -> None:
    specs = [
        ("th01_rev2_R1_uno_dos_tres_loco_Gsm_s15101", STYLE_R1, LYRICS_R1, 1.75, 15101),
        ("th01_rev2_R2_senorita_bounce_Fsm_s15102", STYLE_R2, LYRICS_R2, 1.75, 15102),
        ("th01_rev2_R3_culo_fuego_chop_Dm_s15103", STYLE_R3, LYRICS_R3, 1.75, 15103),
        ("th01_rev2_R4_bazaar_chop_drop_Em_s15104", STYLE_R4, LYRICS_R4, 1.75, 15104),
    ]

    for rid, style, _, _, _ in specs:
        ph = validate_yue2_style_prompt(style)
        print(f"Prompt hygiene [{rid}]: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for rid, style, lyrics, cfg, seed in specs:
        print(f"\n=== Generating TechHouse 01 Rev2 [{rid}] (dur=60s, cfg={cfg}, seed={seed}) ===", flush=True)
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
        rep = audit_take(Path(art.wav_path), rid)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s | BPM={rep['bpm']} | key={rep['keyGlobal']['topKey']} | "
            f"cent={rep['spectralCentroidHz']}Hz | AI={rep['audioIntegrity']} | stems={rep['demucsStemsDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_rev2_achop_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
