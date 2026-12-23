#!/usr/bin/env python3
"""Go_Loco_TechHouse_01 — Stage 1 Candidates (4 Original 60s Club Tech-House Takes via Metal yue-synth).

Inspired by measured + directly ear-audited musical DNA of `lfrUYORJ9tE` (Rafael & N.O.Y — Go Loco,
129.2 BPM, G# minor / Phrygian-Hijaz, Balkan/Latin horn earworm + hip-house MC rap + vocal-chop minimal tech house).
100% original compositions, hooks, horn motifs, and club lyrics — ZERO lyrics/melodies/samples copied.

Four distinct takes (<= Policy 07 max 6) to ear-audit and select the strongest 3 distinct Stage 1 candidates:
  - T1 (Midnight Souk): 129 BPM G# Phrygian-Hijaz minimal tech house + hypnotic vocal-chop groove +
        explosive Balkan/Middle-Eastern solo sax & brass riff hook + swaggering club MC drop.
  - T2 (Fuego Floor): 128 BPM A minor Afro-Latin tech house + confident female hip-house club-MC rap cadence +
        syncopated congas, timbales, shuffled shakers, rolling sub-bass & punchy Latin brass stabs.
  - T3 (Velvet Bassline): 130 BPM F# minor sleek late-night underground minimal tech house +
        hypnotic stuttered vocal-chop loop + deep rubbery rolling sub-bass + sultry clarinet & muted trumpet riff.
  - T4 (Bazaar Bounce): 129 BPM D Phrygian peak-hour Ibiza Latin-Balkan tech house + tight rhythmic vocal chant +
        rolling bouncy bassline + fiery Balkan brass & tenor sax hook break.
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

OUT_ROOT = REPO_ROOT / "outputs/exports/Go_Loco_TechHouse_01"
RAW_DIR = OUT_ROOT / "Stage1_Candidates/raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_01_stage1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/ref_go_loco_data"
for d in (RAW_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Strictly positive-only style prompts verified via validate_yue2_style_prompt
STYLE_T1 = (
    "Modern Ibiza underground tech house, minimal Latin-Balkan groove house, 129 bpm, G# minor phrygian hijaz, "
    "tight dry punchy four-on-the-floor club kick drum, deep rubbery rolling syncopated sub-bassline, "
    "crisp offbeat open hi-hat, tight club claps, shuffled Latin shakers and congas, "
    "hypnotic rhythmic stuttered club vocal chop hook and confident dry female hip-house club MC rap delivery, "
    "explosive virtuosic Balkan and Middle-Eastern solo saxophone and brass riff with exotic chromatic trills slicing over the minimal bass groove, "
    "stripped bouncy club drop, clean crisp club-ready analog mix"
)

LYRICS_T1 = """[intro]
Turn it up, feel the floor shake
Midnight pulse, keep the room awake

[chorus]
Move that body, feel the bassline drop
Hands up high, let the rhythm rock
Slide to the left, bounce right back
Spin that groove on the midnight track

[instrumental]

[rap]
Lights down low, got the speakers on lock
Bassline rolling round the whole city block
Step to the beat when the brass kicks in
Whole dance floor bout to lose it again

[chorus]
Move that body, feel the bassline drop
Hands up high, let the rhythm rock
"""

STYLE_T2 = (
    "High-energy Latin tech house and hip-house club groove, 128 bpm, A minor, "
    "punchy dry 909 four-on-the-floor tech-house kick, bouncy funky rolling analog sub-bassline, "
    "syncopated live Latin conga drums, timbales, woodblock and crisp shuffled shakers, "
    "confident swaggering rhythmic female hip-house club MC rap verse with tight percussive cadence and catchy call-and-response vocal chants, "
    "fiery staccato Latin brass section stabs and funky solo trumpet hook fills, "
    "tight stripped minimal club groove pocket, crisp modern Ibiza club mix"
)

LYRICS_T2 = """[intro]
Step in the club, feel the heat right now
Bassline heavy, show em all how

[rap]
DJ spinning till the roof comes down
Congas hitting every corner of town
Feet on the floor, got the crowd in a trance
One drum roll and everybody gotta dance

[chorus]
Feel that fire, bounce to the beat
Drop it down low, bring the summer heat
Feel that fire, bounce to the beat
Hands in the air from the club to the street

[instrumental]

[chorus]
Feel that fire, bounce to the beat
Drop it down low, bring the summer heat
"""

STYLE_T3 = (
    "Sleek underground minimal tech house, late-night club groove house, 130 bpm, F# minor, "
    "tight punchy dry four-on-the-floor club kick, deep hypnotic rubbery rolling sub-bassline pocket, "
    "crisp metallic 909 offbeat hi-hats, dry snare claps and subtle Afro-Latin bongo percussion, "
    "hypnotic pitched and stuttered rhythmic male club vocal chop chant acting like a percussion loop, "
    "sultry quirky Balkan clarinet and muted jazz-Latin trumpet hook riff dancing over the minimal groove, "
    "stripped dark-club tension and infectious dancefloor bounce, crisp polished underground club production"
)

LYRICS_T3 = """[intro]
Deep in the groove, keep it moving slow
Low-end rolling everywhere we go

[chorus]
Bounce, bounce, feel that bassline hit
Don't stop moving, keep the night lit
Bounce, bounce, feel that bassline hit
Lock in the pocket, never gonna quit

[instrumental]

[chorus]
Bounce, bounce, feel that bassline hit
Don't stop moving, keep the night lit

[instrumental]
"""

STYLE_T4 = (
    "Peak-hour Ibiza Balkan-Latin tech house, infectious minimal club groove, 129 bpm, D minor phrygian, "
    "pounding dry punchy tech-house kick drum, fat syncopated rolling sub-bassline, "
    "crisp offbeat open hi-hat, tight claps, lively Latin shakers and bongos, "
    "catchy rhythmic deadpan club vocal chop chant and energetic female hip-house club MC hype lines, "
    "blazing exotic Middle-Eastern and Balkan brass horn and tenor sax solo hook with agile trills over the minimal bassline drop, "
    "stripped bouncy club energy, crisp punchy club mastering"
)

LYRICS_T4 = """[intro]
Yeah, feel the pocket lock in tight
Whole room bouncing through the neon night

[chorus]
Drop that bass, make the whole club spin
Horn section hits when the beat kicks in
Drop that bass, make the whole club spin
Turn it back up, let the party begin

[instrumental]

[rap]
Kick on the four, sub shaking the ground
Hottest little groove that you ever found
Clap on the two, yeah the rhythm stays clean
Best club energy you ever seen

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
        ("th01_s1_T1_midnight_souk_balkan_sax_Gsm_s15001", STYLE_T1, LYRICS_T1, 1.70, 15001),
        ("th01_s1_T2_fuego_floor_latin_hiphouse_Am_s15002", STYLE_T2, LYRICS_T2, 1.70, 15002),
        ("th01_s1_T3_velvet_bassline_minimal_chop_Fsm_s15003", STYLE_T3, LYRICS_T3, 1.70, 15003),
        ("th01_s1_T4_bazaar_bounce_ibiza_brass_Dm_s15004", STYLE_T4, LYRICS_T4, 1.70, 15004),
    ]

    for rid, style, _, _, _ in specs:
        ph = validate_yue2_style_prompt(style)
        print(f"Prompt hygiene [{rid}]: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for rid, style, lyrics, cfg, seed in specs:
        print(f"\n=== Generating TechHouse 01 [{rid}] (dur=60s, cfg={cfg}, seed={seed}) ===", flush=True)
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

    out_json = DATA_DIR / "stage1_tech_house_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
