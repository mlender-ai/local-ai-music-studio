"""ACE-Step 1.5 Base (`acestep-v15-base`) Neural Performance Adapter.

Wraps the isolated `_acestep_base_worker.py` subprocess so DAW services and
R&D scripts can run `lego`, `extract`, `complete`, and `repaint` on
`acestep-v15-base` without polluting the main DAW Python environment or
leaving multi-gigabyte tensors resident in unified memory.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

VALID_BASE_TASKS = frozenset({"lego", "extract", "complete", "repaint"})
VALID_TRACK_NAMES = frozenset(
    {
        "woodwinds",
        "brass",
        "fx",
        "synth",
        "strings",
        "percussion",
        "keyboard",
        "guitar",
        "bass",
        "drums",
        "backing_vocals",
        "vocals",
    }
)

DEFAULT_ACESTEP_PYTHON = Path(
    os.environ.get(
        "ACESTEP_PYTHON_BIN",
        "/Users/cocteau/Documents/ChatGPT/ai music studio/.venv/bin/python",
    )
)
DEFAULT_ACESTEP_VENDOR = Path(
    os.environ.get(
        "ACESTEP_VENDOR_ROOT",
        "/Users/cocteau/Documents/ChatGPT/ai music studio/vendor/ACE-Step-1.5",
    )
)
DEFAULT_ACESTEP_MODELS_ROOT = Path(
    os.environ.get(
        "ACESTEP_MODELS_ROOT",
        "/Users/cocteau/Documents/ChatGPT/ai music studio/.runtime/models",
    )
)
WORKER_SCRIPT = Path(__file__).resolve().parent / "_acestep_base_worker.py"


@dataclass
class AceStepBaseJob:
    job_id: str
    task_type: str  # "lego" | "extract" | "complete" | "repaint"
    output_wav: str
    src_audio: Optional[str] = None
    reference_audio: Optional[str] = None
    track_name: Optional[str] = None
    complete_track_classes: Optional[List[str]] = None
    caption: str = ""
    lyrics: str = "[Instrumental]"
    instrumental: bool = True
    bpm: Optional[int] = None
    keyscale: str = ""
    timesignature: str = "4"
    inference_steps: int = 50
    guidance_scale: float = 7.0
    shift: float = 3.0
    infer_method: str = "ode"
    sampler_mode: str = "euler"
    seed: int = 42
    repainting_start: float = 0.0
    repainting_end: float = -1.0
    chunk_mask_mode: str = "explicit"
    enable_normalization: bool = False
    instruction: Optional[str] = None

    def validate(self) -> None:
        if self.task_type not in VALID_BASE_TASKS:
            raise ValueError(f"Unsupported task_type '{self.task_type}'. Must be one of {sorted(VALID_BASE_TASKS)}")
        if self.task_type in {"lego", "extract"}:
            if not self.src_audio:
                raise ValueError(f"task_type='{self.task_type}' requires src_audio")
            if self.track_name and self.track_name not in VALID_TRACK_NAMES:
                raise ValueError(
                    f"Unsupported track_name '{self.track_name}'. Must be one of {sorted(VALID_TRACK_NAMES)}"
                )
        if self.task_type in {"complete", "repaint"} and not self.src_audio:
            raise ValueError(f"task_type='{self.task_type}' requires src_audio")


@dataclass
class AceStepBaseBatchResult:
    engine: str
    config_path: str
    device: str
    mlx_dit_active: bool
    is_turbo_model: bool
    model_load_sec: float
    peak_rss_mb: float
    jobs: List[Dict[str, Any]] = field(default_factory=list)


class AceStepBaseAdapter:
    """Subprocess adapter for ACE-Step 1.5 Base (`acestep-v15-base`)."""

    def __init__(
        self,
        *,
        python_bin: Optional[Path] = None,
        vendor_root: Optional[Path] = None,
        models_root: Optional[Path] = None,
        config_path: str = "acestep-v15-base",
        device: str = "auto",
        use_mlx_dit: bool = True,
    ) -> None:
        if "turbo" in config_path.lower():
            raise ValueError(f"AceStepBaseAdapter forbids Turbo checkpoint: {config_path}")
        self.python_bin = Path(python_bin or DEFAULT_ACESTEP_PYTHON)
        self.vendor_root = Path(vendor_root or DEFAULT_ACESTEP_VENDOR)
        self.models_root = Path(models_root or DEFAULT_ACESTEP_MODELS_ROOT)
        self.config_path = config_path
        self.device = device
        self.use_mlx_dit = use_mlx_dit

    def is_available(self) -> tuple[bool, str]:
        if not self.python_bin.exists():
            return False, f"ACE-Step Python runtime missing: {self.python_bin}"
        if not self.vendor_root.exists():
            return False, f"ACE-Step vendor repo missing: {self.vendor_root}"
        ckpt = self.models_root / "checkpoints" / self.config_path
        if not ckpt.exists():
            return False, f"ACE-Step Base checkpoint missing: {ckpt}"
        if not (ckpt / "model.safetensors").exists():
            return False, f"ACE-Step Base model.safetensors missing in {ckpt}"
        return True, f"Ready ({ckpt})"

    def run_batch(
        self,
        jobs: List[AceStepBaseJob],
        *,
        timeout_sec: int = 1800,
    ) -> AceStepBaseBatchResult:
        ok, reason = self.is_available()
        if not ok:
            raise RuntimeError(reason)
        if not jobs:
            raise ValueError("jobs list cannot be empty")
        for job in jobs:
            job.validate()

        with tempfile.TemporaryDirectory(prefix="acestep_base_") as td:
            spec_path = Path(td) / "spec.json"
            out_path = Path(td) / "result.json"
            payload = {
                "vendor_root": str(self.vendor_root),
                "project_root": str(self.models_root),
                "config_path": self.config_path,
                "device": self.device,
                "use_mlx_dit": self.use_mlx_dit,
                "jobs": [asdict(j) for j in jobs],
            }
            spec_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

            cmd = [
                str(self.python_bin),
                str(WORKER_SCRIPT),
                "--spec-json",
                str(spec_path),
                "--out-json",
                str(out_path),
            ]
            proc = subprocess.run(
                cmd,
                capture_output=False,
                text=True,
                timeout=timeout_sec,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"ACE-Step Base worker exited with code {proc.returncode}")
            if not out_path.exists():
                raise RuntimeError("ACE-Step Base worker exited 0 but wrote no result JSON")
            raw = json.loads(out_path.read_text(encoding="utf-8"))

        return AceStepBaseBatchResult(
            engine=raw["engine"],
            config_path=raw["config_path"],
            device=raw["device"],
            mlx_dit_active=bool(raw["mlx_dit_active"]),
            is_turbo_model=bool(raw["is_turbo_model"]),
            model_load_sec=float(raw["model_load_sec"]),
            peak_rss_mb=float(raw["peak_rss_mb"]),
            jobs=list(raw.get("jobs", [])),
        )

    def run_single(self, job: AceStepBaseJob, *, timeout_sec: int = 900) -> Dict[str, Any]:
        batch = self.run_batch([job], timeout_sec=timeout_sec)
        if not batch.jobs:
            raise RuntimeError("Empty job result returned")
        res = dict(batch.jobs[0])
        res["engine"] = batch.engine
        res["device"] = batch.device
        res["mlx_dit_active"] = batch.mlx_dit_active
        res["model_load_sec"] = batch.model_load_sec
        return res
