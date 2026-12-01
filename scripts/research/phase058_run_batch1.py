"""Phase 05.8 Batch 1 — Gate 2 (3 Guitar Variations A/B/C), Extract Benchmark, Layering Step 2 (Bass), and Selective Edit 1.

Runs all 6 ACE-Step 1.5 Base (`acestep-v15-base`) inference jobs in a SINGLE model load (~4.1 GB RSS),
then builds level-matched context mixes (`06_`..`09_`, ZERO EQ/comp/reverb/limiter) and runs
Section 11 stem integrity & bleed audits on every output.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.generation.adapters.acestep_base_adapter import AceStepBaseAdapter, AceStepBaseJob
from engine.neural_performance.validator import validate_generated_stem

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Neural_Instrument_Generation_RD"
TARGET_SR = 48000


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float64)))) if x.size else 0.0


def _rms_dbfs(x: np.ndarray) -> float:
    return round(20.0 * math.log10(max(_rms(x), 1e-12)), 2)


def _peak_dbfs(x: np.ndarray) -> float:
    pk = float(np.max(np.abs(x))) if x.size else 0.0
    return round(20.0 * math.log10(max(pk, 1e-12)), 2)


def _match_length(arr: np.ndarray, target_len: int) -> np.ndarray:
    if len(arr) > target_len:
        return arr[:target_len]
    if len(arr) < target_len:
        return np.pad(arr, ((0, target_len - len(arr)), (0, 0)))
    return arr


def build_clean_mix(
    layers: list[tuple[str, Path, float]],
    out_wav: Path,
    *,
    target_peak_dbfs: float = -1.0,
) -> dict:
    """Gentle level-matched linear sum ONLY (no EQ, no compressor, no reverb, no limiter)."""
    loaded = []
    min_len = None
    for name, path, target_rms_db in layers:
        y, sr = sf.read(str(path), dtype="float32", always_2d=True)
        assert sr == TARGET_SR, f"Expected {TARGET_SR} Hz for {path}, got {sr}"
        if min_len is None:
            min_len = len(y)
        else:
            min_len = min(min_len, len(y))
        loaded.append((name, y, target_rms_db))

    assert min_len is not None and min_len > 0
    mix = np.zeros((min_len, 2), dtype=np.float64)
    gains_db = {}
    for name, y, target_rms_db in loaded:
        seg = y[:min_len].astype(np.float64)
        cur_rms = _rms(seg)
        if cur_rms > 1e-9:
            desired_rms = 10.0 ** (target_rms_db / 20.0)
            gain = desired_rms / cur_rms
            # Bound gain so we never boost silence wildly
            gain = min(gain, 4.0)
            seg = seg * gain
            gains_db[name] = round(20.0 * math.log10(gain), 2)
        else:
            gains_db[name] = 0.0
        mix += seg

    peak = float(np.max(np.abs(mix)))
    ceiling = 10.0 ** (target_peak_dbfs / 20.0)
    trim_db = 0.0
    if peak > ceiling:
        scale = ceiling / peak
        mix *= scale
        trim_db = round(20.0 * math.log10(scale), 2)

    mix_f32 = mix.astype(np.float32)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), mix_f32, TARGET_SR, subtype="PCM_24")
    return {
        "file": str(out_wav.relative_to(REPO_ROOT)),
        "layer_gains_db": gains_db,
        "headroom_trim_db": trim_db,
        "rms_dbfs": _rms_dbfs(mix_f32),
        "peak_dbfs": _peak_dbfs(mix_f32),
    }


def main() -> None:
    ref_wav = OUT_DIR / "00_YuE2_Golden_Reference.wav"
    backing_wav = OUT_DIR / "02_Fixed_Backing_Track.wav"
    yue2_drums = OUT_DIR / "yue2_aligned_48k" / "drums.wav"
    yue2_bass = OUT_DIR / "yue2_aligned_48k" / "bass.wav"
    yue2_vocals = OUT_DIR / "yue2_aligned_48k" / "vocals.wav"
    yue2_guitar = OUT_DIR / "yue2_aligned_48k" / "guitar.wav"

    for p in (ref_wav, backing_wav, yue2_drums, yue2_bass, yue2_vocals, yue2_guitar):
        assert p.exists(), f"Missing required input: {p}"

    guitar_a_wav = OUT_DIR / "03_ACE_Base_Guitar_A.wav"
    guitar_b_wav = OUT_DIR / "04_ACE_Base_Guitar_B.wav"
    guitar_c_wav = OUT_DIR / "05_ACE_Base_Guitar_C.wav"
    extract_guitar_wav = OUT_DIR / "experiment_extract" / "ace_base_extracted_guitar.wav"
    layer_bass_wav = OUT_DIR / "experiment_layering" / "step2_ace_lego_bass_on_yue2_drums.wav"
    edit1_aggressive_wav = OUT_DIR / "experiment_selective_edit" / "edit1_guitar_more_aggressive.wav"

    jobs = [
        # Gate 2A: Raw Alternative Rock
        AceStepBaseJob(
            job_id="03_guitar_A_raw_altrock",
            task_type="lego",
            track_name="guitar",
            src_audio=str(backing_wav),
            output_wav=str(guitar_a_wav),
            caption=(
                "isolated solo electric guitar track only, raw 1990s British alternative rock crunchy tube amp, "
                "gritty Marshall overdrive, driving syncopated rhythm riff and tight palm-muted power chords "
                "locked tightly to the drums and bass pocket, organic pick attack, human room feel, "
                "no drums, no bass, no vocals"
            ),
            lyrics="[Instrumental]",
            instrumental=True,
            bpm=90,
            keyscale="G major",
            timesignature="4",
            inference_steps=50,
            guidance_scale=7.0,
            shift=3.0,
            infer_method="ode",
            sampler_mode="euler",
            seed=58001,
            repainting_start=0.0,
            repainting_end=-1.0,
            chunk_mask_mode="explicit",
            enable_normalization=False,
        ),
        # Gate 2B: Expressive Performance (bends, vibrato, double-stops, pinch harmonics, concise phrases)
        AceStepBaseJob(
            job_id="04_guitar_B_expressive",
            task_type="lego",
            track_name="guitar",
            src_audio=str(backing_wav),
            output_wav=str(guitar_b_wav),
            caption=(
                "isolated solo lead electric guitar track only, warm vintage overdriven tube amp, "
                "expressive human guitarist performance with emotional string bending, wide vibrato, "
                "gritty double-stop riffs, subtle pinch harmonics, rake picking, deliberate rests and breathing space, "
                "memorable melodic phrasing locked to the backing groove, no mindless fast shredding, "
                "no drums, no bass, no vocals"
            ),
            lyrics="[Instrumental]",
            instrumental=True,
            bpm=90,
            keyscale="G major",
            timesignature="4",
            inference_steps=50,
            guidance_scale=7.0,
            shift=3.0,
            infer_method="ode",
            sampler_mode="euler",
            seed=58002,
            repainting_start=0.0,
            repainting_end=-1.0,
            chunk_mask_mode="explicit",
            enable_normalization=False,
        ),
        # Gate 2C: Minimal Groove (sparse notes, rests, bass-locked)
        AceStepBaseJob(
            job_id="05_guitar_C_minimal_groove",
            task_type="lego",
            track_name="guitar",
            src_audio=str(backing_wav),
            output_wav=str(guitar_c_wav),
            caption=(
                "isolated solo electric guitar track only, clean-to-edge-of-breakup crunchy indie rock guitar, "
                "minimalist groove with sparse syncopated stabs, stop-time rhythmic accents, generous rests and silence, "
                "tightly locked to the bassline and snare backbeat, leaving open space in the arrangement, "
                "no dense strumming, no drums, no bass, no vocals"
            ),
            lyrics="[Instrumental]",
            instrumental=True,
            bpm=90,
            keyscale="G major",
            timesignature="4",
            inference_steps=50,
            guidance_scale=7.0,
            shift=3.0,
            infer_method="ode",
            sampler_mode="euler",
            seed=58003,
            repainting_start=0.0,
            repainting_end=-1.0,
            chunk_mask_mode="explicit",
            enable_normalization=False,
        ),
        # Extract Benchmark: ACE-Step Base Extract Guitar from 00_YuE2_Golden_Reference.wav
        AceStepBaseJob(
            job_id="extract_yue2_guitar",
            task_type="extract",
            track_name="guitar",
            src_audio=str(ref_wav),
            output_wav=str(extract_guitar_wav),
            caption="electric guitar track extracted from alternative rock mix",
            lyrics="[Instrumental]",
            instrumental=True,
            bpm=90,
            keyscale="G major",
            timesignature="4",
            inference_steps=50,
            guidance_scale=7.0,
            shift=3.0,
            infer_method="ode",
            sampler_mode="euler",
            seed=58010,
            repainting_start=0.0,
            repainting_end=-1.0,
            chunk_mask_mode="explicit",
            enable_normalization=False,
        ),
        # Experiment 02 Step 2: Neural Bass over YuE2 isolated drums ONLY
        AceStepBaseJob(
            job_id="layer_step2_neural_bass",
            task_type="lego",
            track_name="bass",
            src_audio=str(yue2_drums),
            output_wav=str(layer_bass_wav),
            caption=(
                "isolated solo electric bass guitar track only, warm punchy fingerstyle and picked rock bass, "
                "driving root-note and melodic chromatic rock bassline in G major / E minor locked tightly to the kick and snare, "
                "natural woody low-end tube growl, no drums, no guitar, no vocals"
            ),
            lyrics="[Instrumental]",
            instrumental=True,
            bpm=90,
            keyscale="G major",
            timesignature="4",
            inference_steps=50,
            guidance_scale=7.0,
            shift=3.0,
            infer_method="ode",
            sampler_mode="euler",
            seed=58020,
            repainting_start=0.0,
            repainting_end=-1.0,
            chunk_mask_mode="explicit",
            enable_normalization=False,
        ),
        # Experiment 05 Edit 1: Selective Guitar Recomposition — More Aggressive
        AceStepBaseJob(
            job_id="edit1_guitar_more_aggressive",
            task_type="lego",
            track_name="guitar",
            src_audio=str(backing_wav),
            output_wav=str(edit1_aggressive_wav),
            caption=(
                "isolated solo electric guitar track only, aggressive high-gain British alternative rock fuzz and tube overdrive, "
                "fierce driving palm-muted chugs, sharp pick attack, raw abrasive crunch riff locked to drums and bass, "
                "intense dynamic energy, no drums, no bass, no vocals"
            ),
            lyrics="[Instrumental]",
            instrumental=True,
            bpm=90,
            keyscale="G major",
            timesignature="4",
            inference_steps=50,
            guidance_scale=7.0,
            shift=3.0,
            infer_method="ode",
            sampler_mode="euler",
            seed=58031,
            repainting_start=0.0,
            repainting_end=-1.0,
            chunk_mask_mode="explicit",
            enable_normalization=False,
        ),
    ]

    adapter = AceStepBaseAdapter(config_path="acestep-v15-base", device="auto", use_mlx_dit=True)
    print(f"[Batch 1] Launching {len(jobs)} ACE-Step 1.5 Base jobs in one model load ...", flush=True)
    batch = adapter.run_batch(jobs, timeout_sec=1800)

    if not all(j.get("success") for j in batch.jobs):
        print(json.dumps(batch.jobs, indent=2))
        raise RuntimeError("One or more Batch 1 jobs failed!")

    # Build clean level-matched mixes (06_, 07_, 08_) — minimal processing: gentle RMS balance ONLY
    # Reference RMS levels in YuE2 stems: backing (drums+bass) ~ -19.5 dBFS, original YuE2 guitar ~ -22.5 dBFS
    mix_audits = {}
    for label, g_wav, m_name in (
        ("Guitar_A", guitar_a_wav, "06_Guitar_A_In_Context.wav"),
        ("Guitar_B", guitar_b_wav, "07_Guitar_B_In_Context.wav"),
        ("Guitar_C", guitar_c_wav, "08_Guitar_C_In_Context.wav"),
    ):
        mix_audits[m_name] = build_clean_mix(
            [
                ("backing_drums_bass", backing_wav, -19.5),
                (label, g_wav, -20.5),
            ],
            OUT_DIR / m_name,
        )

    # Run Section 11 Stem Integrity & Bleed Validation on all 6 outputs
    print("[Batch 1] Running Section 11 validation on all 6 outputs ...", flush=True)
    validations = {
        "03_ACE_Base_Guitar_A": validate_generated_stem(guitar_a_wav, target_instrument="guitar", backing_wav=backing_wav),
        "04_ACE_Base_Guitar_B": validate_generated_stem(guitar_b_wav, target_instrument="guitar", backing_wav=backing_wav),
        "05_ACE_Base_Guitar_C": validate_generated_stem(guitar_c_wav, target_instrument="guitar", backing_wav=backing_wav),
        "extract_yue2_guitar": validate_generated_stem(extract_guitar_wav, target_instrument="guitar", backing_wav=ref_wav),
        "layer_step2_neural_bass": validate_generated_stem(layer_bass_wav, target_instrument="bass", backing_wav=yue2_drums),
        "edit1_guitar_more_aggressive": validate_generated_stem(edit1_aggressive_wav, target_instrument="guitar", backing_wav=backing_wav),
    }

    # Direct comparison: ACE-Step Base `extract` guitar vs `htdemucs_6s` guitar stem
    ext_y, _ = sf.read(str(extract_guitar_wav), dtype="float32", always_2d=True)
    dem_y, _ = sf.read(str(yue2_guitar), dtype="float32", always_2d=True)
    n_c = min(len(ext_y), len(dem_y))
    ext_vs_dem_corr = round(float(np.corrcoef(ext_y[:n_c].mean(axis=1), dem_y[:n_c].mean(axis=1))[0, 1]), 4)

    # Select best Guitar variation objectively (highest guitar share + lowest bleed + highest chroma alignment) for 09_YuE2_Hybrid_Mix.wav
    def _score_guitar(v: dict) -> float:
        share = v.get("demucs_6s_bleed_audit", {}).get("target_energy_share_pct", 0.0)
        bleed = v.get("demucs_6s_bleed_audit", {}).get("backing_drums_plus_bass_bleed_pct", 100.0)
        chroma = v.get("context_alignment", {}).get("chroma_cosine_with_backing", 0.0)
        return share - 2.0 * bleed + 20.0 * chroma

    guitar_candidates = [
        ("03_ACE_Base_Guitar_A", guitar_a_wav, _score_guitar(validations["03_ACE_Base_Guitar_A"])),
        ("04_ACE_Base_Guitar_B", guitar_b_wav, _score_guitar(validations["04_ACE_Base_Guitar_B"])),
        ("05_ACE_Base_Guitar_C", guitar_c_wav, _score_guitar(validations["05_ACE_Base_Guitar_C"])),
    ]
    guitar_candidates.sort(key=lambda x: x[2], reverse=True)
    best_name, best_guitar_wav, best_score = guitar_candidates[0]

    # 09_YuE2_Hybrid_Mix.wav: YuE2 separated drums + bass + vocals + best ACE-Step Base Lego guitar (YuE2 guitar replaced!)
    hybrid_full = build_clean_mix(
        [
            ("yue2_drums", yue2_drums, -22.5),
            ("yue2_bass", yue2_bass, -22.0),
            ("yue2_vocals", yue2_vocals, -22.5),
            (f"ace_base_{best_name}", best_guitar_wav, -21.0),
        ],
        OUT_DIR / "09_YuE2_Hybrid_Mix.wav",
    )
    hybrid_inst = build_clean_mix(
        [
            ("yue2_drums", yue2_drums, -22.5),
            ("yue2_bass", yue2_bass, -22.0),
            (f"ace_base_{best_name}", best_guitar_wav, -20.5),
        ],
        OUT_DIR / "experiment_hybrid" / "09b_YuE2_Hybrid_Instrumental_NoVocals.wav",
    )

    report = {
        "batch": "Batch 1 — Gate 2 (Guitar A/B/C), Extract Benchmark, Layering Step 2 (Bass), Edit 1",
        "runtime": {
            "engine": batch.engine,
            "config_path": batch.config_path,
            "device": batch.device,
            "mlx_dit_active": batch.mlx_dit_active,
            "is_turbo_model": batch.is_turbo_model,
            "model_load_sec": batch.model_load_sec,
            "peak_rss_mb": batch.peak_rss_mb,
        },
        "jobs": batch.jobs,
        "mix_audits": mix_audits,
        "hybrid_selection": {
            "selected_guitar": best_name,
            "selection_score": round(best_score, 2),
            "all_scores": {name: round(sc, 2) for name, _, sc in guitar_candidates},
            "09_YuE2_Hybrid_Mix": hybrid_full,
            "09b_YuE2_Hybrid_Instrumental": hybrid_inst,
        },
        "extract_vs_htdemucs6s_guitar_corr": ext_vs_dem_corr,
        "validations": validations,
    }
    report_path = OUT_DIR / "batch1_gates2_3_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[Batch 1] Saved report -> {report_path}")
    summary = {
        "mlx_dit_active": batch.mlx_dit_active,
        "peak_rss_mb": batch.peak_rss_mb,
        "timings_sec": {j["job_id"]: j["elapsed_sec"] for j in batch.jobs},
        "selected_for_hybrid": best_name,
        "extract_vs_htdemucs6s_corr": ext_vs_dem_corr,
        "verdicts": {
            k: {
                "verdict": v["objective_verdict"],
                "flags": v["flags"],
                "target_share_pct": v.get("demucs_6s_bleed_audit", {}).get("target_energy_share_pct"),
                "drums_bass_bleed_pct": v.get("demucs_6s_bleed_audit", {}).get("backing_drums_plus_bass_bleed_pct"),
                "max_xcorr_backing": v.get("context_alignment", {}).get("max_xcorr_with_backing_50ms"),
                "chroma_cos": v.get("context_alignment", {}).get("chroma_cosine_with_backing"),
            }
            for k, v in validations.items()
        },
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
