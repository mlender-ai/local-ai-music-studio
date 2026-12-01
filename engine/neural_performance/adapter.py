"""Phase 05.8 Section 12 — DAW Neural Performance Adapter Interface.

Provides a unified, model-agnostic DAW contract (`NeuralPerformanceRequest` ->
`NeuralPerformanceResult`) backed by verified neural engines (`acestep-v15-base`),
enforcing:
  - Strict separation from legacy SF3/MIDI engines.
  - Full-context `lego` inference + stem-only bar-range splicing (avoiding
    ACE-Step's partial-range backing-waveform overwrite bug).
  - Non-destructive protection of all unrelated tracks via SHA-256 verification.
  - Objective Section 11 Stem Integrity & Bleed Validation on every generated take
    while explicitly preserving `subjectiveMusicalQuality = "MUSICAL_QUALITY_UNVERIFIED"`.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from engine.generation.adapters.acestep_base_adapter import (
    VALID_BASE_TASKS,
    VALID_TRACK_NAMES,
    AceStepBaseAdapter,
    AceStepBaseJob,
)
from engine.neural_performance.hybrid_pipeline import sha256_file, splice_bar_range_stem
from engine.neural_performance.validator import validate_generated_stem


@dataclass
class MusicalContext:
    bpm: Optional[int] = None
    key_scale: str = ""
    time_signature: str = "4"
    genre: str = ""
    chords: List[str] = field(default_factory=list)
    section: str = ""


@dataclass
class TargetRange:
    start_sec: float = 0.0
    end_sec: float = -1.0  # -1.0 means full duration
    start_bar: Optional[int] = None
    end_bar: Optional[int] = None

    @property
    def is_partial(self) -> bool:
        return self.start_sec > 0.0 or self.end_sec > 0.0


@dataclass
class ModelConfig:
    engine: str = "acestep-1.5-base"
    config_path: str = "acestep-v15-base"
    task_type: str = "lego"  # "lego" | "extract" | "complete"
    inference_steps: int = 50
    guidance_scale: float = 7.0
    shift: float = 3.0
    infer_method: str = "ode"
    sampler_mode: str = "euler"
    use_mlx_dit: bool = True
    enable_normalization: bool = False


@dataclass
class NeuralPerformanceRequest:
    projectId: str
    targetInstrument: str
    sourceAudio: str
    outputWav: str
    musicalContext: MusicalContext = field(default_factory=MusicalContext)
    targetRange: TargetRange = field(default_factory=TargetRange)
    performanceInstruction: str = ""
    seed: int = 42
    modelConfig: ModelConfig = field(default_factory=ModelConfig)
    existingTargetStemAudio: Optional[str] = None
    protectedTrackPaths: Dict[str, str] = field(default_factory=dict)
    runBleedAudit: bool = True

    def validate(self) -> None:
        if not self.projectId.strip():
            raise ValueError("projectId must be non-empty")
        if self.targetInstrument not in VALID_TRACK_NAMES:
            raise ValueError(
                f"targetInstrument '{self.targetInstrument}' not supported. "
                f"Valid: {sorted(VALID_TRACK_NAMES)}"
            )
        if not Path(self.sourceAudio).exists():
            raise FileNotFoundError(f"sourceAudio not found: {self.sourceAudio}")
        if self.modelConfig.task_type not in VALID_BASE_TASKS:
            raise ValueError(f"Unsupported task_type: {self.modelConfig.task_type}")
        if "turbo" in self.modelConfig.config_path.lower():
            raise ValueError("Turbo checkpoint is forbidden for Base neural performance tasks")
        if self.targetRange.is_partial and self.modelConfig.task_type == "lego":
            if not self.existingTargetStemAudio or not Path(self.existingTargetStemAudio).exists():
                raise ValueError(
                    "Partial targetRange recomposition requires existingTargetStemAudio "
                    "so untouched bars stay isolated and bit-exact."
                )


@dataclass
class NeuralPerformanceResult:
    projectId: str
    targetInstrument: str
    engine: str
    modelConfigPath: str
    taskType: str
    outputWav: str
    outputSha256: str
    elapsedSec: float
    peakRssMb: float
    mlxDitActive: bool
    protectedTracksUnchanged: bool
    spliceAudit: Optional[Dict[str, Any]] = None
    validation: Optional[Dict[str, Any]] = None
    subjectiveMusicalQuality: str = "MUSICAL_QUALITY_UNVERIFIED"
    rawJobTelemetry: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class NeuralPerformanceEngine:
    """High-level DAW adapter orchestrating verified neural stem generation & selective edits."""

    def __init__(self, adapter: Optional[AceStepBaseAdapter] = None) -> None:
        self._adapter = adapter

    def _get_adapter(self, cfg: ModelConfig) -> AceStepBaseAdapter:
        if self._adapter is not None:
            return self._adapter
        return AceStepBaseAdapter(
            config_path=cfg.config_path,
            device="auto",
            use_mlx_dit=cfg.use_mlx_dit,
        )

    def build_caption(self, req: NeuralPerformanceRequest) -> str:
        parts = [f"isolated solo {req.targetInstrument} track only"]
        if req.musicalContext.genre:
            parts.append(req.musicalContext.genre)
        if req.performanceInstruction.strip():
            parts.append(req.performanceInstruction.strip())
        if req.musicalContext.chords:
            parts.append(f"harmony following chords {' - '.join(req.musicalContext.chords)}")
        excluded = [inst for inst in ("drums", "bass", "guitar", "vocals") if inst != req.targetInstrument]
        parts.append(", ".join(f"no {inst}" for inst in excluded))
        return ", ".join(parts)

    def generate(self, req: NeuralPerformanceRequest, *, timeout_sec: int = 900) -> NeuralPerformanceResult:
        req.validate()

        # Snapshot hashes of all protected tracks before generation
        protected_before = {
            name: sha256_file(Path(path))
            for name, path in req.protectedTrackPaths.items()
            if Path(path).exists()
        }

        out_path = Path(req.outputWav).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        is_partial_lego = req.targetRange.is_partial and req.modelConfig.task_type == "lego"
        gen_target_path = (
            out_path.with_name(f".full_context_{out_path.name}") if is_partial_lego else out_path
        )

        # Always run full-context lego (`0.0 .. -1.0`) to bypass ACE-Step's partial-range
        # backing-waveform splice quirk, then splice ONLY onto the target instrument stem.
        job = AceStepBaseJob(
            job_id=f"{req.projectId}_{req.targetInstrument}_{req.seed}",
            task_type=req.modelConfig.task_type,
            track_name=req.targetInstrument,
            src_audio=str(Path(req.sourceAudio).resolve()),
            output_wav=str(gen_target_path),
            caption=self.build_caption(req),
            lyrics="[Instrumental]",
            instrumental=(req.targetInstrument not in {"vocals", "backing_vocals"}),
            bpm=req.musicalContext.bpm,
            keyscale=req.musicalContext.key_scale,
            timesignature=req.musicalContext.time_signature or "4",
            inference_steps=req.modelConfig.inference_steps,
            guidance_scale=req.modelConfig.guidance_scale,
            shift=req.modelConfig.shift,
            infer_method=req.modelConfig.infer_method,
            sampler_mode=req.modelConfig.sampler_mode,
            seed=req.seed,
            repainting_start=0.0,
            repainting_end=-1.0,
            chunk_mask_mode="explicit",
            enable_normalization=req.modelConfig.enable_normalization,
        )

        adapter = self._get_adapter(req.modelConfig)
        raw = adapter.run_single(job, timeout_sec=timeout_sec)
        if not raw.get("success"):
            raise RuntimeError(f"Neural generation failed: {raw.get('error')}")

        splice_audit = None
        if is_partial_lego:
            assert req.existingTargetStemAudio is not None
            splice_audit = splice_bar_range_stem(
                existing_stem_wav=Path(req.existingTargetStemAudio),
                replacement_full_stem_wav=gen_target_path,
                output_wav=out_path,
                start_sec=req.targetRange.start_sec,
                end_sec=req.targetRange.end_sec,
                crossfade_ms=15.0,
                match_replacement_rms=True,
            )
            try:
                gen_target_path.unlink()
            except OSError:
                pass

        # Verify zero mutation of protected tracks
        protected_unchanged = all(
            sha256_file(Path(req.protectedTrackPaths[name])) == digest
            for name, digest in protected_before.items()
        )
        if not protected_unchanged:
            raise RuntimeError("Protected track hash changed unexpectedly after neural generation!")

        validation = validate_generated_stem(
            out_path,
            target_instrument=req.targetInstrument,
            backing_wav=Path(req.sourceAudio),
            run_demucs_bleed_audit=req.runBleedAudit,
        )

        return NeuralPerformanceResult(
            projectId=req.projectId,
            targetInstrument=req.targetInstrument,
            engine=str(raw.get("engine", req.modelConfig.engine)),
            modelConfigPath=req.modelConfig.config_path,
            taskType=req.modelConfig.task_type,
            outputWav=str(out_path),
            outputSha256=sha256_file(out_path),
            elapsedSec=float(raw.get("elapsed_sec", 0.0)),
            peakRssMb=float(raw.get("peak_rss_mb", 0.0)),
            mlxDitActive=bool(raw.get("mlx_dit_active", False)),
            protectedTracksUnchanged=protected_unchanged,
            spliceAudit=splice_audit,
            validation=validation,
            subjectiveMusicalQuality="MUSICAL_QUALITY_UNVERIFIED",
            rawJobTelemetry=raw,
        )
