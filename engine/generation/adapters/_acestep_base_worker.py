"""Isolated subprocess worker for ACE-Step 1.5 Base (`acestep-v15-base`) neural performance inference.

Executed using the ACE-Step Python runtime (`.venv` with `acestep`, `torch`, `mlx`) so that:
  1. The main DAW `.venv` remains dependency-isolated.
  2. Unified memory on Apple Silicon (24 GiB host) is strictly bounded to one process
     and released completely on exit.
  3. Multiple sequential jobs can share one model load (`--spec-json`) to avoid
     redundant 4.8 GB weight reloads during R&D benchmarks.

Supports `lego`, `extract`, `complete`, and `repaint` on `acestep-v15-base` ONLY
(never silently falling back to `acestep-v15-turbo`).
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import os
import resource
import sys
import time
import traceback
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import soundfile as sf


def _peak_rss_mb() -> float:
    # macOS ru_maxrss is in bytes; Linux is in KiB
    val = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        return round(val / (1024 * 1024), 1)
    return round(val / 1024, 1)


def _audio_quick_stats(wav_path: Path) -> Dict[str, Any]:
    y, sr = sf.read(str(wav_path), dtype="float32", always_2d=True)
    rms = float(np.sqrt(np.mean(np.square(y, dtype=np.float64)))) if y.size else 0.0
    pk = float(np.max(np.abs(y))) if y.size else 0.0
    return {
        "sample_rate": int(sr),
        "channels": int(y.shape[1]),
        "duration_sec": round(len(y) / max(sr, 1), 3),
        "rms_dbfs": round(20.0 * math.log10(max(rms, 1e-12)), 2),
        "peak_dbfs": round(20.0 * math.log10(max(pk, 1e-12)), 2),
        "clipped_samples": int(np.sum(np.abs(y) >= 0.999)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ACE-Step 1.5 Base inference jobs.")
    parser.add_argument("--spec-json", required=True, help="Path to JSON batch specification.")
    parser.add_argument("--out-json", required=True, help="Path to write JSON telemetry results.")
    args = parser.parse_args()

    spec = json.loads(Path(args.spec_json).read_text(encoding="utf-8"))
    vendor_root = spec.get("vendor_root", "/Users/cocteau/Documents/ChatGPT/ai music studio/vendor/ACE-Step-1.5")
    project_root = spec.get("project_root", "/Users/cocteau/Documents/ChatGPT/ai music studio/.runtime/models")
    config_path = spec.get("config_path", "acestep-v15-base")
    device = spec.get("device", "auto")
    use_mlx_dit = bool(spec.get("use_mlx_dit", True))
    jobs: List[Dict[str, Any]] = spec.get("jobs", [])

    # Enforce Base model guard: never silently substitute Turbo for Base Lego/Extract R&D
    if "turbo" in config_path.lower():
        raise ValueError(f"Refusing to run Base R&D worker with Turbo checkpoint: {config_path}")

    if vendor_root not in sys.path:
        sys.path.insert(0, vendor_root)

    # Ensure checkpoints directory points cleanly to project_root/checkpoints
    ckpt_dir = Path(project_root) / "checkpoints"
    base_ckpt_dir = ckpt_dir / config_path
    if not base_ckpt_dir.exists():
        raise FileNotFoundError(f"Requested checkpoint not found: {base_ckpt_dir}")
    os.environ["ACESTEP_CHECKPOINTS_DIR"] = str(ckpt_dir)

    import torch
    from acestep.handler import AceStepHandler
    from acestep.inference import GenerationConfig, GenerationParams, generate_music

    t_load0 = time.perf_counter()
    handler = AceStepHandler()

    # Prevent `initialize_service` from auto-downloading the unused 3.7 GB `acestep-5Hz-lm-1.7B`
    # when running DiT-only Base tasks (`thinking=False`), while strictly verifying local Base/VAE/TextEncoder files.
    def _local_only_precheck(checkpoint_path, config_path, prefer_source=None, vae_variant="official"):
        vae_dir = "vae" if vae_variant in (None, "", "official", "vae") else vae_variant
        required = [
            checkpoint_path / config_path / "model.safetensors",
            checkpoint_path / vae_dir,
            checkpoint_path / "Qwen3-Embedding-0.6B",
        ]
        missing = [str(p) for p in required if not p.exists()]
        if missing:
            return f"ERROR: Missing local ACE-Step Base artifacts (offline precheck): {missing}", False
        return None

    handler._ensure_models_present = _local_only_precheck  # type: ignore[method-assign]

    status_msg, ok = handler.initialize_service(
        project_root=project_root,
        config_path=config_path,
        device=device,
        use_flash_attention=False,
        compile_model=False,
        offload_to_cpu=False,
        offload_dit_to_cpu=False,
        use_mlx_dit=use_mlx_dit,
    )
    load_sec = round(time.perf_counter() - t_load0, 2)
    if not ok:
        raise RuntimeError(f"AceStepHandler.initialize_service failed: {status_msg}")

    # Verify model config is genuinely Base (not Turbo)
    is_turbo = bool(handler.is_turbo_model())
    mlx_active = bool(
        getattr(handler, "mlx_decoder", None) is not None
        or getattr(handler, "mlx_dit_model", None) is not None
        or getattr(handler, "use_mlx_dit", False)
    )
    print(
        f"[acestep-base-worker] Loaded {config_path} in {load_sec}s "
        f"(device={handler.device}, mlx_dit={mlx_active}, is_turbo={is_turbo}, rss={_peak_rss_mb()} MB)",
        flush=True,
    )

    results: List[Dict[str, Any]] = []
    for idx, job in enumerate(jobs):
        job_id = str(job.get("job_id", f"job_{idx:02d}"))
        task_type = str(job.get("task_type", "lego"))
        track_name = job.get("track_name")
        complete_track_classes = job.get("complete_track_classes")
        out_wav = Path(job["output_wav"]).resolve()
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        tmp_save_dir = out_wav.parent / f".tmp_{job_id}"
        tmp_save_dir.mkdir(parents=True, exist_ok=True)

        instruction = job.get("instruction") or handler.generate_instruction(
            task_type=task_type,
            track_name=track_name,
            complete_track_classes=complete_track_classes,
        )

        # Build GenerationParams — explicitly disable LM thinking and disable normalization
        # so raw neural output quality can be evaluated honestly.
        params = GenerationParams(
            task_type=task_type,
            instruction=instruction,
            src_audio=job.get("src_audio"),
            reference_audio=job.get("reference_audio"),
            caption=str(job.get("caption", "")),
            lyrics=str(job.get("lyrics", "[Instrumental]")),
            instrumental=bool(job.get("instrumental", True)),
            bpm=job.get("bpm"),
            keyscale=str(job.get("keyscale", "")),
            timesignature=str(job.get("timesignature", "4")),
            vocal_language=str(job.get("vocal_language", "unknown")),
            inference_steps=int(job.get("inference_steps", 50)),
            seed=int(job.get("seed", 42)),
            guidance_scale=float(job.get("guidance_scale", 7.0)),
            use_adg=bool(job.get("use_adg", False)),
            cfg_interval_start=float(job.get("cfg_interval_start", 0.0)),
            cfg_interval_end=float(job.get("cfg_interval_end", 1.0)),
            shift=float(job.get("shift", 3.0)),
            infer_method=str(job.get("infer_method", "ode")),
            sampler_mode=str(job.get("sampler_mode", "euler")),
            repainting_start=float(job.get("repainting_start", 0.0)),
            repainting_end=float(job.get("repainting_end", -1)),
            chunk_mask_mode=str(job.get("chunk_mask_mode", "explicit")),
            enable_normalization=bool(job.get("enable_normalization", False)),
            thinking=False,
            use_cot_metas=False,
            use_cot_caption=False,
            use_cot_language=False,
        )
        config = GenerationConfig(
            batch_size=1,
            use_random_seed=False,
            seeds=[int(job.get("seed", 42))],
            audio_format="wav",
        )

        print(
            f"[acestep-base-worker] ({idx+1}/{len(jobs)}) {job_id}: "
            f"task={task_type}, track={track_name}, steps={params.inference_steps}, "
            f"cfg={params.guidance_scale}, shift={params.shift}, seed={params.seed}, "
            f"range=[{params.repainting_start}, {params.repainting_end}]",
            flush=True,
        )
        t0 = time.perf_counter()
        try:
            gen_res = generate_music(
                dit_handler=handler,
                llm_handler=None,
                params=params,
                config=config,
                save_dir=str(tmp_save_dir),
            )
            elapsed = round(time.perf_counter() - t0, 2)
            if not gen_res.success or not gen_res.audios:
                raise RuntimeError(f"generate_music failed: {gen_res.error or gen_res.status_message}")

            audio_item = gen_res.audios[0]
            saved_path = Path(audio_item["path"]) if audio_item.get("path") else None
            if saved_path and saved_path.exists():
                # Re-save as clean 48kHz PCM_24 WAV at exact target path
                y_out, sr_out = sf.read(str(saved_path), dtype="float32", always_2d=True)
                sf.write(str(out_wav), y_out, sr_out, subtype="PCM_24")
            elif audio_item.get("tensor") is not None:
                tensor = audio_item["tensor"]
                sr_out = int(audio_item.get("sample_rate", 48000))
                arr = tensor.detach().cpu().float().numpy()
                if arr.ndim == 2 and arr.shape[0] <= 2:
                    arr = arr.T
                sf.write(str(out_wav), np.clip(arr, -1.0, 1.0), sr_out, subtype="PCM_24")
            else:
                raise RuntimeError("No audio path or tensor returned by generate_music")

            stats = _audio_quick_stats(out_wav)
            print(
                f"  -> OK in {elapsed}s | dur={stats['duration_sec']}s | "
                f"rms={stats['rms_dbfs']} dBFS | peak={stats['peak_dbfs']} dBFS | rss={_peak_rss_mb()} MB",
                flush=True,
            )
            results.append(
                {
                    "job_id": job_id,
                    "success": True,
                    "output_wav": str(out_wav),
                    "elapsed_sec": elapsed,
                    "peak_rss_mb": _peak_rss_mb(),
                    "task_type": task_type,
                    "track_name": track_name,
                    "instruction": instruction,
                    "params": {
                        "caption": params.caption,
                        "lyrics": params.lyrics,
                        "bpm": params.bpm,
                        "keyscale": params.keyscale,
                        "timesignature": params.timesignature,
                        "inference_steps": params.inference_steps,
                        "guidance_scale": params.guidance_scale,
                        "shift": params.shift,
                        "infer_method": params.infer_method,
                        "sampler_mode": params.sampler_mode,
                        "seed": params.seed,
                        "repainting_start": params.repainting_start,
                        "repainting_end": params.repainting_end,
                        "chunk_mask_mode": params.chunk_mask_mode,
                        "enable_normalization": params.enable_normalization,
                        "thinking": False,
                    },
                    "audio_stats": stats,
                    "time_costs": gen_res.extra_outputs.get("time_costs", {}),
                }
            )
        except Exception as exc:
            elapsed = round(time.perf_counter() - t0, 2)
            print(f"  -> FAILED in {elapsed}s: {exc}", flush=True)
            results.append(
                {
                    "job_id": job_id,
                    "success": False,
                    "output_wav": str(out_wav),
                    "elapsed_sec": elapsed,
                    "peak_rss_mb": _peak_rss_mb(),
                    "error": str(exc),
                    "traceback": traceback.format_exc()[-1500:],
                }
            )
        finally:
            # Clean temporary folder
            for p in tmp_save_dir.glob("*"):
                try:
                    p.unlink()
                except OSError:
                    pass
            try:
                tmp_save_dir.rmdir()
            except OSError:
                pass
            gc.collect()
            if torch.backends.mps.is_available():
                torch.mps.empty_cache()

    out_payload = {
        "engine": "acestep-1.5-base",
        "config_path": config_path,
        "checkpoint_dir": str(base_ckpt_dir),
        "device": str(handler.device),
        "mlx_dit_active": mlx_active,
        "is_turbo_model": is_turbo,
        "model_load_sec": load_sec,
        "peak_rss_mb": _peak_rss_mb(),
        "jobs": results,
    }
    Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_json).write_text(json.dumps(out_payload, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
