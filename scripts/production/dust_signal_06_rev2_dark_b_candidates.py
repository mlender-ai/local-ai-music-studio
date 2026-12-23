#!/usr/bin/env python3
"""DUST SIGNAL OST 06 — Rev2 Dark B-Element Stage 1 Candidates (Fixing Bright Major-Key Drift in T4).

User Feedback on Round 1-2 Candidates:
  > "b 요소를 가지고 다시 3개를 뽑아야겠는데 b는 너무 밝은 느낌이야."

Root-Cause Diagnosis:
  - Candidate B (`T4`) had an awesome dark industrial 0:00-0:29 opening (sub-bass drop + eerie alien synth siren +
    heavy power chords + snarling 16th-note dark Moog sequencer), BUT at 0:30 its harmonized workstation lead shifted
    into `D# major (0.748)` (bright uplifting 80s synthwave / arcade major feel!).

Rev2 Engineering Solution (4 Dark Takes <= Policy 07 Max 6, keeping 100% of B's industrial/sequencer/synth-rock DNA
while strictly locking into bleak, grim, dark minor/Phrygian sci-fi industrial atmosphere with ZERO major-key lift):
  - D1 (`yue-edit` `score_contrastive` anchored BIT-EXACT on `T4` @ `28.24s` `START_FRAME=706`, before 0:30 bright shift):
    Preserves `T4`'s dark 0:00-0:28.24 opening bit-exact and recomposes 0:28.24-1:00.24 into grim dark D Phrygian
    minor industrial synth-rock & heavy guitar while negatively contrasting `bright major key, happy synthwave`.
  - D2 (Fresh 60s `yue-synth`, `122 BPM`, `D phrygian minor`): Dark industrial sub-bass drop + alien synth whine ->
    snarling 16th-note Moog sequencer, gritty industrial rock drums, cold sinister minor FM lead & heavy guitar chugs.
  - D3 (Fresh 60s `yue-synth`, `120 BPM`, `C phrygian minor`): Ominous low synth growl & eerie alien pitch-bent cry ->
    pounding dark 16th-note analog sequencer, heavy distorted industrial prog-metal riffs & brooding dark low brass.
  - D4 (Fresh 60s `yue-synth`, `124 BPM`, `F minor / phrygian`): Cold metallic industrial hits & dark alien feedback ->
    ferocious dark 16th-note analog synth-bassline, sharp syncopated industrial drums & sinister 90s workstation riffs.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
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
from engine.yue2_studio.assets import sha256_file
from engine.yue2_studio.editing_engine import (
    DEFAULT_MODEL_GGUF,
    DEFAULT_VAE_GGUF,
    DEFAULT_YUE_EDIT,
)
from engine.yue2_studio.protection import (
    DEFAULT_FADE_SAMPLES,
    DEFAULT_VAE_HALO_FRAMES,
    splice_window_preserving_original,
)

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_06_Theme06"
RAW_V1_DIR = OUT_ROOT / "Stage1_Candidates/raw_takes"
RAW_DIR = OUT_ROOT / "Stage1_Rev2_DarkB/raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_06_rev2_dark_b"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_06_data"
for d in (RAW_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

T4_STEM = "ost06_s1_T4_valkyrie_fusion_dark_prog_synth_Dm_cfg165_s14004"
T4_WAV = RAW_V1_DIR / f"{T4_STEM}.wav"
T4_TOK = RAW_V1_DIR / f"{T4_STEM}_tokens.csv"
T4_LAT = RAW_V1_DIR / f"{T4_STEM}_latents.vae"
T4_REQ = json.loads((RAW_V1_DIR / f"{T4_STEM}_request.json").read_text(encoding="utf-8"))

LYRICS_STRICT_INST = "[instrumental]\n\n[instrumental]\n"

NEGATIVE_STYLE_DARK = (
    "bright major key, major chord progression, uplifting melody, happy 80s synthwave, cheerful retro arcade, "
    "pop synth, upbeat disco, triumphant major fanfare, sunny pop rock, "
    "vocals, singing, singer, humming, vocalizing, choir, choral, male voice, female voice, lyrics, spoken word, rap"
)
NEGATIVE_LYRICS_DARK = "[verse]\nHappy bright major synthwave pop song with vocals singing choir lyrics\n"

STYLE_D1_REWORK = (
    "Pure instrumental grim dark ominous 1990s sci-fi industrial progressive rock soundtrack, 123 bpm, D phrygian minor, "
    "continuing the snarling dark 16th-note analog Moog bass sequencer directly into crushing syncopated heavy industrial rock drums, "
    "bleak low-tuned distorted electric guitar power-chugs, cold dissonant brooding dark minor 1990s digital workstation synth lead "
    "with sinister tritone tension, and menacing subterranean low orchestral brass stabs, "
    "hostile desolate deep-space warfare dread, gritty dark industrial studio mix, strictly instrumental"
)

STYLE_D2 = (
    "Pure instrumental bleak dark 1990s sci-fi military industrial synthesizer rock soundtrack, 122 bpm, D phrygian minor, "
    "opening with a cavernous dark industrial sub-bass impact, eerie weeping alien pitch-bent synth cry, and heavy low distorted guitar chord, "
    "locking into a relentless snarling 16th-note dark analog Moog bass sequencer, heavy gritty syncopated industrial rock drums, "
    "cold sinister minor 1990s digital FM synth lead lines with brooding dissonant intervals, and menacing low-tuned distorted electric guitar riffs, "
    "grim hostile deep-space combat atmosphere, dark industrial punch, strictly instrumental"
)

STYLE_D3 = (
    "Pure instrumental sinister dark 1990s sci-fi strategy industrial progressive metal and analog synthesizer soundtrack, 120 bpm, C phrygian minor, "
    "opening with ominous distorted low synth-bass growls, metallic space-hull strikes, and haunting eerie sci-fi siren swells over cavernous sub-rumble, "
    "erupting into a ferocious dark 16th-note analog synth sequencer pulse, pounding heavy rock drum kit, "
    "grim crunchy palm-muted distorted electric guitar chugs, cold menacing dark minor workstation synth counterpoint, "
    "and brooding dark low orchestral brass hits, oppressive deep-space siege tension, strictly instrumental"
)

STYLE_D4 = (
    "Pure instrumental cold desolate 1990s cyberpunk sci-fi industrial synth-rock soundtrack, 124 bpm, F minor, "
    "stark echoing metallic industrial percussion and eerie alien analog synth feedback swoops locking into a snarling dark 16th-note analog bassline sequencer, "
    "razor-sharp heavy syncopated industrial drums, somber dissonant minor 1990s digital workstation keyboard riffs with dark modal tension, "
    "gritty low overdriven electric guitar stabs, and shadowed deep-space sub-drones, "
    "grim abandoned orbital fortress combat mood, strictly instrumental"
)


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
        "isMinorDominant": bool(best_min[1] >= best_maj[1]),
    }


def audit_take(wav_path: Path, rid: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22_all = librosa.resample(arr_n[int(4 * sr) : int((dur - 2) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    y22_2nd = librosa.resample(arr_n[int(29 * sr) : int((dur - 1) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22_all, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)
    key_all = estimate_top_key(y22_all, 22050)
    key_2nd = estimate_top_key(y22_2nd, 22050)
    cent_2nd = round(float(np.mean(librosa.feature.spectral_centroid(y=y22_2nd, sr=22050))), 1)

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
    vocal_first_sec = None
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = sa[int(1.0 * ssr) : int((dur - 1.0) * ssr)]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
        if st == "vocals":
            vm = sa.mean(axis=1)
            for sec in range(0, int(dur)):
                vdb = 20.0 * np.log10(float(np.sqrt(np.mean(vm[sec * ssr : (sec + 1) * ssr] ** 2) + 1e-12)))
                if vdb > -34.0:
                    vocal_first_sec = sec
                    break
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
        "keyGlobal": key_all,
        "keySecondHalf30_59s": key_2nd,
        "spectralCentroid30_59sHz": cent_2nd,
        "audioIntegrity": ai["verdict"],
        "rmsArcDb": arc,
        "demucsStemsDb": stems,
        "vocalFirstOverMinus34dBSec": vocal_first_sec,
        "zeroVocalClean": bool(stems["vocals"] < -38.0 and vocal_first_sec is None),
        "auditionClip": str(aud),
    }


def run_d1_t4_dark_rework() -> dict:
    """Bit-exact dark rework of T4 @ 28.24s (START_FRAME=706) using Metal yue-edit score_contrastive."""
    cid = "ost06_rev2_D1_dark_valkyrie_rework_s14101"
    cdir = RAW_DIR / cid
    cdir.mkdir(parents=True, exist_ok=True)
    out_tok = cdir / f"{cid}_tokens.csv"
    out_lat = cdir / f"{cid}_latents.vae"
    win_wav = cdir / f"{cid}_window.wav"
    out_rep = cdir / f"{cid}_yue_edit_report.json"
    spec_p = cdir / f"{cid}_spec.json"
    out_wav = RAW_DIR / f"{cid}.wav"

    total_parent_frames = len([x for x in T4_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
    start_frame = 706  # 28.24s — exact beat 28.243s inside T4's snarling dark Moog sequencer, pre-bright-shift!
    stop_frame = total_parent_frames
    target_len = 800   # +32.0s -> 60.24s total!
    lm_seed = 14101
    noise_runs = [[int(T4_REQ["seed"]), 0, total_parent_frames]]

    spec = {
        "op": "retake",
        "style": STYLE_D1_REWORK,
        "lyrics": LYRICS_STRICT_INST,
        "abc": "",
        "cot": "full",
        "orig_style": T4_REQ["style"],
        "orig_lyrics": T4_REQ["lyrics"],
        "orig_abc": "",
        "orig_cot": "off",
        "old_tokens_path": str(T4_TOK),
        "old_latents_path": str(T4_LAT),
        "noise_runs": noise_runs,
        "start": start_frame,
        "stop": stop_frame,
        "target_length": target_len,
        "earliest": 760,
        "longest": 840,
        "allow_end": False,
        "join_frames": 0,
        "lm_seed": lm_seed,
        "noise_seed": lm_seed + 1000,
        "steps": 32,
        "cfg_scale": 2.25,
        "cfg_mode": "score_contrastive",
        "negative_style": NEGATIVE_STYLE_DARK,
        "negative_lyrics": NEGATIVE_LYRICS_DARK,
        "ar_context_limit": 220,  # 8.8s -> 19.44..28.24s (pure dark power-chord drop + Moog sequencer!)
        "margin": 12,
        "window": 1000,
        "semantic_sampling": {
            "temperature": 0.88,
            "top_p": 0.92,
            "top_k": 40,
            "repetition_penalty": 1.05,
            "penalty_window": 128,
        },
        "score_natural": False,
        "decode_window_only": True,
        "out_tokens_path": str(out_tok),
        "out_latents_path": str(out_lat),
        "out_window_wav_path": str(win_wav),
        "out_report_path": str(out_rep),
    }
    spec_p.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n=== Generating OST 06 Rev2 [{cid}] (Metal yue-edit score_contrastive @ 28.24s of T4) ===", flush=True)
    t0 = time.perf_counter()
    res = subprocess.run(
        [str(DEFAULT_YUE_EDIT), "--model", str(DEFAULT_MODEL_GGUF), "--vae", str(DEFAULT_VAE_GGUF), "--spec", str(spec_p), "--max-seq", "16384"],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0 or not out_rep.is_file():
        raise RuntimeError(f"[{cid}] failed ({res.returncode}):\n{res.stderr[-2000:]}")
    yue_rep = json.loads(out_rep.read_text(encoding="utf-8"))
    print(f"  Done in {time.perf_counter()-t0:.1f}s | total={yue_rep['total_new_frames']*0.04:.2f}s", flush=True)

    prot = splice_window_preserving_original(
        str(T4_WAV),
        str(win_wav),
        str(out_wav),
        decode_low_frame=int(yue_rep["decode_low_frame"]),
        total_new_frames=int(yue_rep["total_new_frames"]),
        changed_start_frame=int(yue_rep["changed_start_frame"]),
        changed_stop_frame=int(yue_rep["changed_stop_frame"]),
        region_start_frame=start_frame,
        region_stop_frame=stop_frame,
        chosen_frames=int(yue_rep["chosen_frames"]),
        vae_halo_frames=int(yue_rep.get("vae_halo_frames", DEFAULT_VAE_HALO_FRAMES)),
        fade_samples=DEFAULT_FADE_SAMPLES,
        expected_original_sha256=sha256_file(T4_WAV),
        match_legacy_window_gain=False,
    )

    # Copy tokens/latents & save chained request.json in RAW_DIR so D1 can be chained seamlessly into full 5-6 min OST!
    shutil.copy2(out_tok, RAW_DIR / f"{cid}_tokens.csv")
    shutil.copy2(out_lat, RAW_DIR / f"{cid}_latents.vae")
    chained_noise = [[int(T4_REQ["seed"]), 0, start_frame], [lm_seed + 1000, start_frame, int(yue_rep["total_new_frames"])]]
    (RAW_DIR / f"{cid}_request.json").write_text(
        json.dumps(
            {
                "style": STYLE_D1_REWORK,
                "lyrics": LYRICS_STRICT_INST,
                "seed": lm_seed + 1000,
                "lm_seed": lm_seed,
                "start_frame": start_frame,
                "total_frames": int(yue_rep["total_new_frames"]),
                "noise_runs": chained_noise,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    rep = audit_take(out_wav, cid)
    rep["method"] = "yue_edit_score_contrastive_t4_rework_28p24s"
    rep["protectionPassed"] = bool(prot.protected_pcm_exact)
    rep["cfgScale"] = 2.25
    rep["seed"] = lm_seed
    return rep


def main() -> None:
    for nm, s in [("D1", STYLE_D1_REWORK), ("D2", STYLE_D2), ("D3", STYLE_D3), ("D4", STYLE_D4)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []

    # 1. D1: Bit-exact dark rework of T4 from 28.24s via Metal yue-edit score_contrastive
    r1 = run_d1_t4_dark_rework()
    results.append(r1)
    print(
        f"  RESULT [{r1['runId']}]: dur={r1['durationSec']}s | BPM={r1['bpm']} | keyAll={r1['keyGlobal']['topKey']} | "
        f"key30_59={r1['keySecondHalf30_59s']['topKey']} (minorDom={r1['keySecondHalf30_59s']['isMinorDominant']}) | "
        f"cent2nd={r1['spectralCentroid30_59sHz']}Hz | AI={r1['audioIntegrity']} | stems={r1['demucsStemsDb']} | zeroVoc={r1['zeroVocalClean']}",
        flush=True,
    )

    # 2. D2-D4: 3 fresh dark B-element 60s takes via Metal yue-synth
    for rid, style, cfg, seed in [
        ("ost06_rev2_D2_iron_pulse_dark_seq_Dm_s14102", STYLE_D2, 1.70, 14102),
        ("ost06_rev2_D3_abyssal_reactor_dark_prog_Cm_s14103", STYLE_D3, 1.70, 14103),
        ("ost06_rev2_D4_void_protocol_cold_workstation_Fm_s14104", STYLE_D4, 1.70, 14104),
    ]:
        print(f"\n=== Generating OST 06 Rev2 [{rid}] (dur=60s, cfg={cfg}, seed={seed}) ===", flush=True)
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
        rep["method"] = "yue_synth_fresh_60s"
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s | BPM={rep['bpm']} | keyAll={rep['keyGlobal']['topKey']} | "
            f"key30_59={rep['keySecondHalf30_59s']['topKey']} (minorDom={rep['keySecondHalf30_59s']['isMinorDominant']}) | "
            f"cent2nd={rep['spectralCentroid30_59sHz']}Hz | AI={rep['audioIntegrity']} | stems={rep['demucsStemsDb']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "stage1_rev2_dark_b_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
