"""Phase 05.8 Step 2 — YuE2 Golden Reference, Baseline, and 4-Stem vs 6-Stem Demucs Benchmark.

Produces:
  - outputs/exports/Neural_Instrument_Generation_RD/00_YuE2_Golden_Reference.wav
  - outputs/exports/Neural_Instrument_Generation_RD/01_Previous_DAW_Baseline.wav
  - outputs/exports/Neural_Instrument_Generation_RD/02_Fixed_Backing_Track.wav  (YuE2 isolated drums + bass, ZERO guitar/vocals)
  - outputs/exports/Neural_Instrument_Generation_RD/stems_htdemucs/
  - outputs/exports/Neural_Instrument_Generation_RD/stems_htdemucs_6s/
  - outputs/exports/Neural_Instrument_Generation_RD/conditioning_proof/backing_B_eminor_128bpm.wav
  - outputs/exports/Neural_Instrument_Generation_RD/reference_and_separation_audit.json
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Neural_Instrument_Generation_RD"
YUE2_SRC = REPO_ROOT / "outputs" / "exports" / "Gate11_Radiohead_Just_Verse1" / "04_Just_RefDNA_v2_VocalRock_Verse1.wav"
BASELINE_SRC = REPO_ROOT / "outputs" / "exports" / "Layer_First_AltRock_Validation_001" / "Final_8Bar_Core_Mix_After_Rollback.wav"
DEMUCS_RUNNER = REPO_ROOT / "engine" / "generation" / "adapters" / "_demucs_runner.py"

# Exact 8-bar downbeat window verified from beat grid:
# Beat 8 = 5.163s (Bar 1 beat 1: full band + iconic riff enters)
# Beat 40 = 26.496s (End of Bar 8: 4 bars Intro Riff + 4 bars Verse 1 = 21.333s @ ~90/180 BPM)
REF_START_SEC = 5.163
REF_END_SEC = 26.496
TARGET_SR = 48000


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def rms_dbfs(x: np.ndarray) -> float:
    rms = float(np.sqrt(np.mean(np.square(x, dtype=np.float64)))) if x.size else 0.0
    return round(20.0 * math.log10(max(rms, 1e-12)), 2)


def peak_dbfs(x: np.ndarray) -> float:
    pk = float(np.max(np.abs(x))) if x.size else 0.0
    return round(20.0 * math.log10(max(pk, 1e-12)), 2)


def resample_stereo(data: np.ndarray, src_sr: int, dst_sr: int) -> np.ndarray:
    if src_sr == dst_sr:
        return data.astype(np.float32)
    g = math.gcd(int(src_sr), int(dst_sr))
    up, down = dst_sr // g, src_sr // g
    return np.stack(
        [resample_poly(data[:, ch], up, down) for ch in range(data.shape[1])],
        axis=1,
    ).astype(np.float32)


def analyze_musical_profile(wav_path: Path) -> dict:
    y, sr = sf.read(str(wav_path), dtype="float32", always_2d=True)
    mono = y.mean(axis=1)
    dur = len(mono) / sr
    tempo, beats = librosa.beat.beat_track(y=mono, sr=sr, units="time")
    tempo_val = float(np.atleast_1d(tempo)[0])
    chroma = librosa.feature.chroma_cqt(y=mono, sr=sr)
    mean_chroma = chroma.mean(axis=1)
    notes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

    # Estimate key via Krumhansl-Schmuckler major/minor templates
    maj_tmpl = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    min_tmpl = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    best_key, best_corr = "unknown", -1.0
    for shift in range(12):
        for mode, tmpl in (("major", maj_tmpl), ("minor", min_tmpl)):
            rolled = np.roll(tmpl, shift)
            corr = float(np.corrcoef(mean_chroma, rolled)[0, 1])
            if corr > best_corr:
                best_corr = corr
                best_key = f"{notes[shift]} {mode}"

    centroid = float(np.mean(librosa.feature.spectral_centroid(y=mono, sr=sr)))
    flatness = float(np.mean(librosa.feature.spectral_flatness(y=mono)))
    onset_env = librosa.onset.onset_strength(y=mono, sr=sr)
    onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr, units="time")
    onset_density = len(onsets) / max(dur, 1e-6)
    rms_frames = librosa.feature.rms(y=mono)[0]
    crest_db = peak_dbfs(mono) - rms_dbfs(mono)

    # Frequency band energy shares
    S = np.abs(librosa.stft(mono, n_fft=2048, hop_length=512)) ** 2
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
    total_e = float(np.sum(S)) + 1e-12
    bands = {
        "sub_bass_20_120hz_pct": round(100.0 * float(np.sum(S[(freqs >= 20) & (freqs < 120)])) / total_e, 2),
        "low_mid_120_400hz_pct": round(100.0 * float(np.sum(S[(freqs >= 120) & (freqs < 400)])) / total_e, 2),
        "mid_guitar_400_2500hz_pct": round(100.0 * float(np.sum(S[(freqs >= 400) & (freqs < 2500)])) / total_e, 2),
        "presence_2500_6000hz_pct": round(100.0 * float(np.sum(S[(freqs >= 2500) & (freqs < 6000)])) / total_e, 2),
        "air_6000_20000hz_pct": round(100.0 * float(np.sum(S[(freqs >= 6000) & (freqs <= 20000)])) / total_e, 2),
    }

    # Stereo correlation
    stereo_corr = float(np.corrcoef(y[:, 0], y[:, 1])[0, 1]) if y.shape[1] >= 2 else 1.0

    return {
        "file": str(wav_path.relative_to(REPO_ROOT)),
        "sha256": sha256_file(wav_path),
        "sample_rate": sr,
        "channels": y.shape[1],
        "duration_sec": round(dur, 3),
        "rms_dbfs": rms_dbfs(y),
        "peak_dbfs": peak_dbfs(y),
        "crest_factor_db": round(crest_db, 2),
        "stereo_correlation": round(stereo_corr, 4),
        "librosa_tempo_bpm": round(tempo_val, 2),
        "double_time_bpm": round(tempo_val * 2.0, 2) if tempo_val < 110 else round(tempo_val, 2),
        "detected_beats": len(beats),
        "estimated_key": best_key,
        "key_correlation": round(best_corr, 4),
        "spectral_centroid_hz": round(centroid, 1),
        "spectral_flatness": round(flatness, 5),
        "onset_density_per_sec": round(onset_density, 2),
        "rms_dynamic_range_db": round(
            20.0 * math.log10(max(float(np.percentile(rms_frames, 95)), 1e-9) / max(float(np.percentile(rms_frames, 10)), 1e-9)),
            2,
        ),
        "band_energy_pct": bands,
        "mean_chroma": {notes[i]: round(float(mean_chroma[i]), 3) for i in range(12)},
    }


def run_demucs(input_wav: Path, out_dir: Path, model_name: str) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    cmd = [
        sys.executable,
        str(DEMUCS_RUNNER),
        "--input",
        str(input_wav),
        "--out-dir",
        str(out_dir),
        "--model",
        model_name,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    elapsed = round(time.perf_counter() - t0, 2)
    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))

    # Load original at Demucs SR and evaluate sum reconstruction SNR + stem shares + cross-correlation
    orig, orig_sr = sf.read(str(input_wav), dtype="float32", always_2d=True)
    target_sr = int(manifest["sampleRate"])
    orig_rs = resample_stereo(orig, orig_sr, target_sr)

    stems_audio: dict[str, np.ndarray] = {}
    min_len = len(orig_rs)
    for role in manifest["sources"]:
        a, _ = sf.read(str(out_dir / f"{role}.wav"), dtype="float32", always_2d=True)
        stems_audio[role] = a
        min_len = min(min_len, len(a))

    orig_trim = orig_rs[:min_len]
    sum_stems = np.zeros_like(orig_trim)
    stem_metrics = {}
    total_energy = float(np.sum(orig_trim.astype(np.float64) ** 2)) + 1e-12
    for role, a in stems_audio.items():
        at = a[:min_len]
        sum_stems += at
        e = float(np.sum(at.astype(np.float64) ** 2))
        stem_metrics[role] = {
            "rms_dbfs": rms_dbfs(at),
            "peak_dbfs": peak_dbfs(at),
            "energy_share_pct": round(100.0 * e / total_energy, 2),
        }

    residual = orig_trim - sum_stems
    res_energy = float(np.sum(residual.astype(np.float64) ** 2)) + 1e-12
    recon_snr_db = round(10.0 * math.log10(total_energy / res_energy), 2)
    phase_corr = round(float(np.corrcoef(orig_trim.mean(axis=1), sum_stems.mean(axis=1))[0, 1]), 5)

    # Pairwise mono correlation matrix to inspect bleed
    pairwise_corr = {}
    roles = list(stems_audio.keys())
    for i in range(len(roles)):
        for j in range(i + 1, len(roles)):
            r1, r2 = roles[i], roles[j]
            m1 = stems_audio[r1][:min_len].mean(axis=1)
            m2 = stems_audio[r2][:min_len].mean(axis=1)
            if np.std(m1) > 1e-7 and np.std(m2) > 1e-7:
                c = float(np.corrcoef(m1, m2)[0, 1])
            else:
                c = 0.0
            pairwise_corr[f"{r1}_vs_{r2}"] = round(c, 4)

    return {
        "model": model_name,
        "device": manifest["device"],
        "elapsed_sec": elapsed,
        "sample_rate": target_sr,
        "sources": manifest["sources"],
        "sum_reconstruction_snr_db": recon_snr_db,
        "sum_phase_correlation": phase_corr,
        "stem_metrics": stem_metrics,
        "pairwise_correlation": pairwise_corr,
        "stderr_tail": res.stderr.strip()[-400:] if res.stderr else "",
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    assert YUE2_SRC.exists(), f"Missing YuE2 reference: {YUE2_SRC}"
    assert BASELINE_SRC.exists(), f"Missing DAW baseline: {BASELINE_SRC}"

    # 1. Export 00_YuE2_Golden_Reference.wav (exact 8 bars: 5.163s -> 26.496s, 48kHz PCM_24, minimal 5ms edge anti-click fade)
    y_full, sr = sf.read(str(YUE2_SRC), dtype="float32", always_2d=True)
    s0 = int(round(REF_START_SEC * sr))
    s1 = int(round(REF_END_SEC * sr))
    seg = y_full[s0:s1].copy()
    fade = min(int(0.005 * sr), len(seg) // 20)
    if fade > 0:
        seg[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]
        seg[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    if sr != TARGET_SR:
        seg = resample_stereo(seg, sr, TARGET_SR)
    ref_out = OUT_DIR / "00_YuE2_Golden_Reference.wav"
    sf.write(str(ref_out), seg, TARGET_SR, subtype="PCM_24")

    # 2. Export 01_Previous_DAW_Baseline.wav (bit-exact copy of previous DAW mix)
    baseline_out = OUT_DIR / "01_Previous_DAW_Baseline.wav"
    shutil.copy2(BASELINE_SRC, baseline_out)

    # 3. Run Demucs 4-stem (htdemucs) AND 6-stem (htdemucs_6s) on 00_YuE2_Golden_Reference.wav
    print("[1/4] Running htdemucs (4-stem) on 00_YuE2_Golden_Reference.wav ...")
    audit_4s = run_demucs(ref_out, OUT_DIR / "stems_htdemucs", "htdemucs")
    print(f"  -> htdemucs done in {audit_4s['elapsed_sec']}s, SNR={audit_4s['sum_reconstruction_snr_db']} dB")

    print("[2/4] Running htdemucs_6s (6-stem) on 00_YuE2_Golden_Reference.wav ...")
    audit_6s = run_demucs(ref_out, OUT_DIR / "stems_htdemucs_6s", "htdemucs_6s")
    print(f"  -> htdemucs_6s done in {audit_6s['elapsed_sec']}s, SNR={audit_6s['sum_reconstruction_snr_db']} dB")

    # 4. Build 02_Fixed_Backing_Track.wav = clean YuE2 htdemucs_6s drums + bass ONLY (ZERO guitar, ZERO vocals, ZERO piano/other)
    print("[3/4] Building 02_Fixed_Backing_Track.wav (YuE2 drums + bass ONLY) ...")
    d_wav, d_sr = sf.read(str(OUT_DIR / "stems_htdemucs_6s" / "drums.wav"), dtype="float32", always_2d=True)
    b_wav, b_sr = sf.read(str(OUT_DIR / "stems_htdemucs_6s" / "bass.wav"), dtype="float32", always_2d=True)
    g_wav, _ = sf.read(str(OUT_DIR / "stems_htdemucs_6s" / "guitar.wav"), dtype="float32", always_2d=True)
    v_wav, _ = sf.read(str(OUT_DIR / "stems_htdemucs_6s" / "vocals.wav"), dtype="float32", always_2d=True)
    n = min(len(d_wav), len(b_wav), len(g_wav), len(v_wav))
    backing = d_wav[:n] + b_wav[:n]
    peak = float(np.max(np.abs(backing)))
    if peak > 0.98:
        backing = backing * (0.98 / peak)
    backing_48k = resample_stereo(backing, d_sr, TARGET_SR)
    # Match exact sample count of 00_YuE2_Golden_Reference.wav
    if len(backing_48k) > len(seg):
        backing_48k = backing_48k[:len(seg)]
    elif len(backing_48k) < len(seg):
        backing_48k = np.pad(backing_48k, ((0, len(seg) - len(backing_48k)), (0, 0)))

    backing_out = OUT_DIR / "02_Fixed_Backing_Track.wav"
    sf.write(str(backing_out), backing_48k, TARGET_SR, subtype="PCM_24")

    # Also save 48kHz aligned isolated YuE2 drums, bass, guitar, vocals for hybrid & layering experiments
    aligned_dir = OUT_DIR / "yue2_aligned_48k"
    aligned_dir.mkdir(parents=True, exist_ok=True)
    for role in ("drums", "bass", "guitar", "piano", "vocals", "other"):
        w, w_sr = sf.read(str(OUT_DIR / "stems_htdemucs_6s" / f"{role}.wav"), dtype="float32", always_2d=True)
        w48 = resample_stereo(w, w_sr, TARGET_SR)
        if len(w48) > len(seg):
            w48 = w48[:len(seg)]
        elif len(w48) < len(seg):
            w48 = np.pad(w48, ((0, len(seg) - len(w48)), (0, 0)))
        sf.write(str(aligned_dir / f"{role}.wav"), w48, TARGET_SR, subtype="PCM_24")

    # 5. Build distinct Backing B for Section 5.2 Conditioning Proof (from 01_Previous_DAW_Baseline isolated drums+bass, E minor 128 BPM!)
    print("[4/4] Building distinct Backing B (128 BPM E minor drums+bass) for Conditioning Proof ...")
    cond_dir = OUT_DIR / "conditioning_proof"
    audit_b = run_demucs(baseline_out, cond_dir / "stems_baseline_6s", "htdemucs_6s")
    bd, bd_sr = sf.read(str(cond_dir / "stems_baseline_6s" / "drums.wav"), dtype="float32", always_2d=True)
    bb, _ = sf.read(str(cond_dir / "stems_baseline_6s" / "bass.wav"), dtype="float32", always_2d=True)
    nb = min(len(bd), len(bb))
    backing_b = bd[:nb] + bb[:nb]
    pk_b = float(np.max(np.abs(backing_b)))
    if pk_b > 0.98:
        backing_b = backing_b * (0.98 / pk_b)
    backing_b_48k = resample_stereo(backing_b, bd_sr, TARGET_SR)
    backing_b_out = cond_dir / "backing_B_eminor_128bpm.wav"
    sf.write(str(backing_b_out), backing_b_48k, TARGET_SR, subtype="PCM_24")

    # Verify backing track guitar & vocal removal via correlation
    b_mono = backing[:n].mean(axis=1)
    g_mono = g_wav[:n].mean(axis=1)
    v_mono = v_wav[:n].mean(axis=1)
    backing_audit = {
        "backing_vs_yue2_guitar_corr": round(float(np.corrcoef(b_mono, g_mono)[0, 1]), 4),
        "backing_vs_yue2_vocals_corr": round(float(np.corrcoef(b_mono, v_mono)[0, 1]), 4),
        "guitar_removed_energy_pct": audit_6s["stem_metrics"]["guitar"]["energy_share_pct"],
        "vocals_removed_energy_pct": audit_6s["stem_metrics"]["vocals"]["energy_share_pct"],
        "backing_retained_energy_pct": round(
            audit_6s["stem_metrics"]["drums"]["energy_share_pct"]
            + audit_6s["stem_metrics"]["bass"]["energy_share_pct"],
            2,
        ),
    }

    report = {
        "golden_reference_window": {
            "source_wav": str(YUE2_SRC.relative_to(REPO_ROOT)),
            "start_sec": REF_START_SEC,
            "end_sec": REF_END_SEC,
            "bars": 8,
            "structure": "Bars 1-4 Intro Riff (5.163-15.861s) + Bars 5-8 Verse 1 (15.861-26.496s)",
        },
        "profiles": {
            "00_YuE2_Golden_Reference": analyze_musical_profile(ref_out),
            "01_Previous_DAW_Baseline": analyze_musical_profile(baseline_out),
            "02_Fixed_Backing_Track": analyze_musical_profile(backing_out),
            "backing_B_eminor_128bpm": analyze_musical_profile(backing_b_out),
        },
        "separation_benchmark": {
            "htdemucs_4stem": audit_4s,
            "htdemucs_6stem": audit_6s,
        },
        "fixed_backing_verification": backing_audit,
        "conditioning_backing_B_demucs_6s": {
            "elapsed_sec": audit_b["elapsed_sec"],
            "sum_reconstruction_snr_db": audit_b["sum_reconstruction_snr_db"],
            "stem_metrics": audit_b["stem_metrics"],
        },
    }
    audit_path = OUT_DIR / "reference_and_separation_audit.json"
    audit_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved audit -> {audit_path}")
    print(json.dumps({
        "ref_rms": report["profiles"]["00_YuE2_Golden_Reference"]["rms_dbfs"],
        "ref_key": report["profiles"]["00_YuE2_Golden_Reference"]["estimated_key"],
        "ref_bpm": report["profiles"]["00_YuE2_Golden_Reference"]["librosa_tempo_bpm"],
        "baseline_key": report["profiles"]["01_Previous_DAW_Baseline"]["estimated_key"],
        "baseline_bpm": report["profiles"]["01_Previous_DAW_Baseline"]["librosa_tempo_bpm"],
        "htdemucs_snr_db": audit_4s["sum_reconstruction_snr_db"],
        "htdemucs_6s_snr_db": audit_6s["sum_reconstruction_snr_db"],
        "htdemucs_6s_shares": {k: v["energy_share_pct"] for k, v in audit_6s["stem_metrics"].items()},
        "backing_audit": backing_audit,
    }, indent=2))


if __name__ == "__main__":
    main()
