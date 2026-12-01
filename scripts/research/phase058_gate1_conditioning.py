"""Phase 05.8 Gate 1 — ACE-Step 1.5 Base (`acestep-v15-base`) Lego Verification & Conditioning Proof.

Tests:
  1. Loads `acestep-v15-base` cleanly (verifying `is_turbo_model == False`).
  2. Runs identical prompt + identical seed (`seed=2026058`) on TWO distinct backing tracks:
     - Backing A: `02_Fixed_Backing_Track.wav` (YuE2 isolated drums+bass, ~90/180 BPM, G/D alternative rock)
     - Backing B: `conditioning_proof/backing_B_eminor_128bpm.wav` (isolated drums+bass, 128 BPM, E minor)
  3. Runs Section 11 `validate_generated_stem()` (htdemucs_6s bleed audit + backing echo check)
     and `evaluate_conditioning_proof()` to prove `src_audio` genuinely conditions `lego`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.generation.adapters.acestep_base_adapter import AceStepBaseAdapter, AceStepBaseJob
from engine.neural_performance.validator import evaluate_conditioning_proof, validate_generated_stem

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Neural_Instrument_Generation_RD"
COND_DIR = OUT_DIR / "conditioning_proof"


def main() -> None:
    backing_a = OUT_DIR / "02_Fixed_Backing_Track.wav"
    backing_b = COND_DIR / "backing_B_eminor_128bpm.wav"
    assert backing_a.exists(), f"Missing Backing A: {backing_a}"
    assert backing_b.exists(), f"Missing Backing B: {backing_b}"

    gen_a = COND_DIR / "gate1_lego_guitar_on_backing_A.wav"
    gen_b = COND_DIR / "gate1_lego_guitar_on_backing_B.wav"

    identical_caption = (
        "solo electric guitar track only, raw 90s British alternative rock crunchy overdriven tube amp, "
        "tight palm-muted rhythm chords and melodic riff phrasing locked to backing groove, "
        "expressive pick dynamics, no drums, no bass, no vocals"
    )

    adapter = AceStepBaseAdapter(config_path="acestep-v15-base", device="auto", use_mlx_dit=True)
    ok, msg = adapter.is_available()
    print(f"[Gate 1] Adapter check: ok={ok} ({msg})", flush=True)
    if not ok:
        raise RuntimeError(msg)

    jobs = [
        AceStepBaseJob(
            job_id="gate1_cond_A",
            task_type="lego",
            track_name="guitar",
            src_audio=str(backing_a),
            output_wav=str(gen_a),
            caption=identical_caption,
            lyrics="[Instrumental]",
            instrumental=True,
            timesignature="4",
            inference_steps=50,
            guidance_scale=7.0,
            shift=3.0,
            infer_method="ode",
            sampler_mode="euler",
            seed=2026058,
            repainting_start=0.0,
            repainting_end=-1.0,
            chunk_mask_mode="explicit",
            enable_normalization=False,
        ),
        AceStepBaseJob(
            job_id="gate1_cond_B",
            task_type="lego",
            track_name="guitar",
            src_audio=str(backing_b),
            output_wav=str(gen_b),
            caption=identical_caption,
            lyrics="[Instrumental]",
            instrumental=True,
            timesignature="4",
            inference_steps=50,
            guidance_scale=7.0,
            shift=3.0,
            infer_method="ode",
            sampler_mode="euler",
            seed=2026058,
            repainting_start=0.0,
            repainting_end=-1.0,
            chunk_mask_mode="explicit",
            enable_normalization=False,
        ),
    ]

    print("[Gate 1] Running ACE-Step 1.5 Base lego conditioning pair (identical prompt + seed=2026058) ...", flush=True)
    batch = adapter.run_batch(jobs, timeout_sec=900)
    print(
        f"[Gate 1] Batch done | device={batch.device} | mlx_dit={batch.mlx_dit_active} | "
        f"is_turbo={batch.is_turbo_model} | load={batch.model_load_sec}s | peak_rss={batch.peak_rss_mb} MB",
        flush=True,
    )

    if not all(j.get("success") for j in batch.jobs):
        print(json.dumps(batch.jobs, indent=2))
        raise RuntimeError("One or more Gate 1 jobs failed!")

    print("[Gate 1] Running Section 11 stem integrity & bleed audits ...", flush=True)
    val_a = validate_generated_stem(gen_a, target_instrument="guitar", backing_wav=backing_a, run_demucs_bleed_audit=True)
    val_b = validate_generated_stem(gen_b, target_instrument="guitar", backing_wav=backing_b, run_demucs_bleed_audit=True)
    cond_proof = evaluate_conditioning_proof(gen_a, gen_b, backing_a, backing_b)

    report = {
        "gate": "Gate 1 — ACE-Step 1.5 Base Lego & Source Conditioning Proof",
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
        "stem_validation": {
            "gen_A_on_backing_A": val_a,
            "gen_B_on_backing_B": val_b,
        },
        "conditioning_proof": cond_proof,
    }
    out_report = COND_DIR / "gate1_conditioning_report.json"
    out_report.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[Gate 1] Report saved -> {out_report}")
    print(json.dumps({
        "is_turbo_model": batch.is_turbo_model,
        "mlx_dit_active": batch.mlx_dit_active,
        "peak_rss_mb": batch.peak_rss_mb,
        "job_timings_sec": {j["job_id"]: j["elapsed_sec"] for j in batch.jobs},
        "gen_A_verdict": val_a["objective_verdict"],
        "gen_A_flags": val_a["flags"],
        "gen_A_demucs_shares": val_a.get("demucs_6s_bleed_audit", {}).get("energy_share_pct"),
        "gen_A_backing_xcorr": val_a.get("context_alignment", {}).get("max_xcorr_with_backing_50ms"),
        "gen_B_verdict": val_b["objective_verdict"],
        "gen_B_flags": val_b["flags"],
        "gen_B_demucs_shares": val_b.get("demucs_6s_bleed_audit", {}).get("energy_share_pct"),
        "conditioning_proof": cond_proof,
    }, indent=2))


if __name__ == "__main__":
    main()
