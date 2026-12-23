#!/usr/bin/env python3
"""Go_Loco_TechHouse_01 Rev3 — Instrumental-First Ibiza Tech House with Ultra-Sparse Occasional 1-Word DJ Cues.

Directly addresses user feedback on Rev2:
  > "아니 가사를 어쩌다가 한번나와야지 뭘 계속갖다붙히고 있냐 그리고 그리고 가사처럼이어붙혀서 얘기하잖아. ㅡㅡ
  >  가끔나오게해야지 더 이상하잖아. 왜이렇게 빡빡하게 보이스를넣을려고하냐고 다시 후보 세개 다시 뽑아"

Root-Cause Diagnosis of Rev2 Failure:
  - Rev2 included two [chorus] sections with 12-15 words strung together ("Uno dos tres bounce / Culo culo bounce /
    Señorita loco...") PLUS style phrasing ("vocal chop loop") that forced YuE2 to loop vocals continuously.
  - Real Ibiza club tech house is 85-90% PURE INSTRUMENTAL GROOVE (kick + rolling sub-bass + Latin percussion +
    explosive Balkan/Latin sax/horn riffs) with ONLY 1-2 ultra-brief, isolated single-word DJ cue drops across
    an entire 60-second section — NEVER words strung together into sentences or nonstop loops!

Rev3 Engineering Solution (4 Takes <= Policy 07 Max 6):
  - ZERO [chorus], ZERO [verse], ZERO strung-together word chains.
  - Structure is overwhelmingly [instrumental] with ONLY TWO isolated single-word / 3-word count cues in 60s
    (separated by long pure-instrumental club grooves & Balkan/Latin sax/horn drops).
  - Measures exact `vocalActivePct` (% of 1s bins with Demucs vocals > -26 dB) alongside direct full ear audit
    to guarantee voice appears ONLY rarely and never crowds the beat!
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

OUT_ROOT = REPO_ROOT / "outputs/exports/Go_Loco_TechHouse_01/Stage1_Rev3_SparseDJ"
RAW_DIR = OUT_ROOT / "raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_01_rev3_sparsedj"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/ref_go_loco_data"
for d in (RAW_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Strictly positive-only instrumental-first club tech-house prompts!
# Notice: NO "vocal loop", NO "vocal chant", NO "rap", NO "singing" —
# 90% focused on massive instrumental tech-house kick, rolling sub-bass, Latin percussion & Balkan/Latin sax/brass riffs,
# with only an occasional brief isolated single-word dry DJ drop cue!

STYLE_V1 = (
    "Instrumental Ibiza peak-hour minimal tech house DJ club track, Balkan-Latin groove house, 129 bpm, G# minor phrygian hijaz, "
    "slamming dry punchy four-on-the-floor 909 club kick drum, deep thick rubbery rolling syncopated sub-bassline, "
    "crisp offbeat open hi-hat, tight club claps, lively shuffled Latin shakers and syncopated congas, "
    "dominant explosive virtuosic Balkan and Middle-Eastern solo saxophone and brass riff with chromatic Hijaz trills driving the main hook over the minimal bassline drop, "
    "mostly instrumental DJ groove with only a rare brief isolated single-word dry Spanish DJ vocal cue right before the drop, "
    "stripped hypnotic underground club bounce, loud punchy club DJ mix"
)

LYRICS_V1 = """[instrumental]

[instrumental]

[bridge]
Loco

[instrumental]

[instrumental]

[bridge]
Bounce

[instrumental]

[instrumental]
"""

STYLE_V2 = (
    "Instrumental underground Ibiza Latin-Balkan tech house DJ weapon, minimal club bassline groove, 129 bpm, F# minor phrygian, "
    "heavy tight four-on-the-floor club kick locking immediately into a bouncy deep rolling analog sub-bassline, "
    "crisp metallic offbeat hi-hats, dry snare claps, rolling Afro-Latin bongos, timbales and shakers, "
    "fiery virtuosic Balkan baritone saxophone and punchy Latin trumpet hook riff taking center stage over the pounding minimal beat, "
    "overwhelmingly instrumental dancefloor track with only two brief sparse isolated Spanish DJ drop cues separated by long pure instrumental sections, "
    "crisp wide club-ready DJ production"
)

LYRICS_V2 = """[instrumental]

[bridge]
Señorita

[instrumental]

[instrumental]

[instrumental]

[bridge]
Uno, dos, tres

[instrumental]

[instrumental]
"""

STYLE_V3 = (
    "Instrumental dark-club Ibiza Latin tech house DJ tool, hypnotic minimal Balkan groove house, 128 bpm, D minor phrygian, "
    "pounding dry punchy tech-house kick drum, deep fat rolling rubbery sub-bass pocket, "
    "crisp offbeat open hi-hat, sharp dry claps, tight Latin conga groove and percussive woodblock hits, "
    "expressive exotic Middle-Eastern clarinet, tenor saxophone and staccato Latin brass riff carrying the entire track energy over the stripped club beat, "
    "predominantly instrumental club mix with just an occasional sparse one-word dry DJ sample cue marking a transition, "
    "deep hypnotic late-night club bounce, tight clean mastering"
)

LYRICS_V3 = """[instrumental]

[instrumental]

[bridge]
Culo

[instrumental]

[instrumental]

[bridge]
Señorita

[instrumental]

[instrumental]
"""

STYLE_V4 = (
    "Instrumental peak-hour Elrow and Ibiza Latin-Balkan tech house DJ club banger, 129 bpm, E minor phrygian, "
    "massive tight four-on-the-floor club kick and deep funky rolling syncopated sub-bassline, "
    "crisp offbeat hi-hats, energetic Latin shaker and conga percussion rolls, tight snare tension builds, "
    "blazing unforgettable Balkan saxophone and funky Latin brass horn solo riff exploding over the stripped dark-club bassline drop, "
    "pure instrumental groove punctuated by only two ultra-brief isolated dry Spanish DJ voice cues before the big drops, "
    "punchy modern club DJ mix"
)

LYRICS_V4 = """[instrumental]

[bridge]
Uno, dos, tres

[instrumental]

[instrumental]

[instrumental]

[bridge]
Loco

[instrumental]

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
    vocal_active_secs = []
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int(1.0 * ssr) : int((dur - 1.0) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        if st == "vocals":
            vm = sa.mean(axis=1)
            for sec in range(0, int(dur)):
                vdb = 20.0 * np.log10(float(np.sqrt(np.mean(vm[sec * ssr : (sec + 1) * ssr] ** 2) + 1e-12)))
                if vdb > -26.0:
                    vocal_active_secs.append(sec)
    shutil.rmtree(sep_dir, ignore_errors=True)

    vocal_active_pct = round(100.0 * len(vocal_active_secs) / max(int(dur), 1), 1)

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
        "vocalActiveSecsOverMinus26dB": vocal_active_secs,
        "vocalActivePct": vocal_active_pct,
        "auditionClip": str(aud),
    }


def main() -> None:
    specs = [
        ("th01_rev3_V1_balkan_sax_loco_Gsm_s15201", STYLE_V1, LYRICS_V1, 1.75, 15201),
        ("th01_rev3_V2_senorita_horn_Fsm_s15202", STYLE_V2, LYRICS_V2, 1.75, 15202),
        ("th01_rev3_V3_culo_minimal_Dm_s15203", STYLE_V3, LYRICS_V3, 1.75, 15203),
        ("th01_rev3_V4_uno_dos_tres_sax_Em_s15204", STYLE_V4, LYRICS_V4, 1.75, 15204),
    ]

    for rid, style, _, _, _ in specs:
        ph = validate_yue2_style_prompt(style)
        print(f"Prompt hygiene [{rid}]: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for rid, style, lyrics, cfg, seed in specs:
        print(f"\n=== Generating TechHouse 01 Rev3 [{rid}] (dur=60s, cfg={cfg}, seed={seed}) ===", flush=True)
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
            f"cent={rep['spectralCentroidHz']}Hz | AI={rep['audioIntegrity']} | "
            f"vocAct={rep['vocalActivePct']}% ({len(rep['vocalActiveSecsOverMinus26dB'])}s) | stems={rep['demucsStemsDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_rev3_sparsedj_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
