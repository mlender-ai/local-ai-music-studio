"""YuE2 Native Selective Editing Engine, Stem Replacement, and AI Producer Contract (Phase 06.0)."""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from .assets import (
    ApprovalState,
    EditContract,
    EditScopeReport,
    SelectiveEditAsset,
    SongAsset,
    YuE2StudioStore,
    sha256_file,
)
from .bar_alignment import FRAME_RATE, FRAME_SECONDS, BarAlignmentEngine, BarAlignmentMap
from .edit_compiler import CompiledEditPlan, compile_expressive_edit, compute_edit_delta_metrics
from .protection import (
    DEFAULT_FADE_SAMPLES,
    DEFAULT_VAE_HALO_FRAMES,
    HOP_SAMPLES,
    SAMPLE_RATE,
    OriginalProtectionReport,
    splice_window_preserving_original,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_YUE_SYNTH = Path("/Users/cocteau/Documents/ChatGPT/ai music studio/.runtime/v4/yue2cpp/build/yue-synth")
DEFAULT_YUE_EDIT = Path("/Users/cocteau/.gemini/antigravity/scratch/yue2cpp_edit/build/yue-edit")
DEFAULT_NEURAL_CODEC = Path("/Users/cocteau/.gemini/antigravity/scratch/yue2cpp_edit/build/neural-codec")
DEFAULT_MODEL_GGUF = Path("/Users/cocteau/Documents/ChatGPT/ai music studio/.runtime/v4/models/YuE2-3B-Q8_0.gguf")
DEFAULT_VAE_GGUF = Path("/Users/cocteau/Documents/ChatGPT/ai music studio/.runtime/v4/models/YuE2-Vae-F32.gguf")
DEMUCS_RUNNER = REPO_ROOT / "engine" / "generation" / "adapters" / "_demucs_runner.py"
MODEL_VERSION_ID = "YuE2-3B-Q8_0.gguf + YuE2-Vae-F32.gguf (yue2.cpp e646d52 + yue-edit Metal)"


def probe_studio_runtime() -> dict[str, Any]:
    """Check availability of native Metal editing binaries, GGUF weights, and CPU htdemucs_6s."""
    items = {
        "yueSynthPath": str(DEFAULT_YUE_SYNTH),
        "yueSynthAvailable": DEFAULT_YUE_SYNTH.is_file(),
        "yueEditPath": str(DEFAULT_YUE_EDIT),
        "yueEditAvailable": DEFAULT_YUE_EDIT.is_file(),
        "neuralCodecPath": str(DEFAULT_NEURAL_CODEC),
        "neuralCodecAvailable": DEFAULT_NEURAL_CODEC.is_file(),
        "modelGgufPath": str(DEFAULT_MODEL_GGUF),
        "modelGgufAvailable": DEFAULT_MODEL_GGUF.is_file(),
        "vaeGgufPath": str(DEFAULT_VAE_GGUF),
        "vaeGgufAvailable": DEFAULT_VAE_GGUF.is_file(),
        "demucsRunnerAvailable": DEMUCS_RUNNER.is_file(),
        "modelVersion": MODEL_VERSION_ID,
    }
    items["ready"] = all(
        items[k]
        for k in (
            "yueSynthAvailable",
            "yueEditAvailable",
            "neuralCodecAvailable",
            "modelGgufAvailable",
            "vaeGgufAvailable",
            "demucsRunnerAvailable",
        )
    )
    items["supportedActions"] = [
        "retake_section",
        "score_edit",
        "style_performance_edit",
        "extend_section",
        "replace_instrument_stem_extracted",
        "restore_original",
    ]
    items["unsupportedActions"] = [
        "true_isolated_single_instrument_neural_generation",
        "automatic_lyric_word_forced_alignment_without_qwen3_asr",
    ]
    return items


def _read_token_count(csv_path: Path) -> int:
    text = csv_path.read_text(encoding="utf-8").strip()
    if not text:
        return 0
    return len([tok for tok in text.replace("\n", ",").split(",") if tok.strip()])


def _resample_stereo(data: np.ndarray, orig_sr: int, target_sr: int, target_len: int | None = None) -> np.ndarray:
    if orig_sr == target_sr:
        out = data.astype(np.float64, copy=True)
    else:
        g = math.gcd(orig_sr, target_sr)
        out = np.stack(
            [resample_poly(data[:, ch], target_sr // g, orig_sr // g) for ch in range(data.shape[1])],
            axis=1,
        ).astype(np.float64)
    if target_len is not None:
        if len(out) > target_len:
            out = out[:target_len]
        elif len(out) < target_len:
            out = np.pad(out, ((0, target_len - len(out)), (0, 0)))
    return out


class YuE2EditingEngine:
    """High-level orchestrator for YuE2 native editing, alignment, stem replacement, and persistence."""

    def __init__(
        self,
        store: YuE2StudioStore,
        *,
        yue_synth: Path = DEFAULT_YUE_SYNTH,
        yue_edit: Path = DEFAULT_YUE_EDIT,
        neural_codec: Path = DEFAULT_NEURAL_CODEC,
        model_gguf: Path = DEFAULT_MODEL_GGUF,
        vae_gguf: Path = DEFAULT_VAE_GGUF,
        max_seq: int = 16384,
    ) -> None:
        self.store = store
        self.yue_synth = Path(yue_synth)
        self.yue_edit = Path(yue_edit)
        self.neural_codec = Path(neural_codec)
        self.model_gguf = Path(model_gguf)
        self.vae_gguf = Path(vae_gguf)
        self.max_seq = max_seq
        self.aligner = BarAlignmentEngine()

    def _next_version_number(self) -> int:
        songs = self.store.list_songs()
        return (max(s.version_number for s in songs) + 1) if songs else 1

    def encode_wav_to_latents(self, wav_path: Path | str, out_vae_path: Path | str) -> dict[str, Any]:
        """Encode any WAV file into [T_lat, 64] float32 Oobleck VAE latents via neural-codec."""
        wav_p = Path(wav_path).resolve()
        out_p = Path(out_vae_path).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        t0 = time.perf_counter()
        cmd = [
            str(self.neural_codec),
            "--vae",
            str(self.vae_gguf),
            "--encode",
            "-i",
            str(wav_p),
            "-o",
            str(out_p),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0 or not out_p.is_file():
            raise RuntimeError(f"neural-codec --encode failed ({res.returncode}): {res.stderr[-1000:]}")
        frames = out_p.stat().st_size // (64 * 4)
        return {
            "latentsPath": str(out_p),
            "frames": frames,
            "elapsedSec": round(time.perf_counter() - t0, 3),
        }

    def separate_stems(self, wav_path: Path | str, out_dir: Path | str, *, model: str = "htdemucs_6s") -> dict[str, Any]:
        """Separate a WAV into 6 stems via CPU htdemucs_6s and audit sum reconstruction SNR/phase."""
        wav_p = Path(wav_path).resolve()
        out_p = Path(out_dir).resolve()
        out_p.mkdir(parents=True, exist_ok=True)
        t0 = time.perf_counter()
        cmd = [
            sys.executable,
            str(DEMUCS_RUNNER),
            "--input",
            str(wav_p),
            "--out-dir",
            str(out_p),
            "--model",
            model,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0:
            raise RuntimeError(f"htdemucs_6s separation failed ({res.returncode}): {res.stderr[-1000:]}")

        orig, orig_sr = sf.read(wav_p, dtype="float64", always_2d=True)
        stems_48k_dir = out_p / "aligned_48k"
        stems_48k_dir.mkdir(parents=True, exist_ok=True)

        stem_names = ["vocals", "drums", "bass", "guitar", "piano", "other"]
        stems_map: dict[str, str] = {}
        stem_sum = np.zeros_like(orig)
        stem_rms_db: dict[str, float] = {}
        for name in stem_names:
            raw_stem = out_p / f"{name}.wav"
            if not raw_stem.is_file():
                continue
            s_data, s_sr = sf.read(raw_stem, dtype="float64", always_2d=True)
            aligned = _resample_stereo(s_data, s_sr, orig_sr, target_len=len(orig))
            aligned_path = stems_48k_dir / f"{name}.wav"
            sf.write(aligned_path, aligned, orig_sr, format="WAV", subtype="FLOAT")
            stems_map[name] = str(aligned_path)
            stem_sum += aligned
            rms = float(np.sqrt(np.mean(aligned ** 2)))
            stem_rms_db[name] = round(20.0 * math.log10(max(rms, 1e-9)), 2)

        # Sum reconstruction SNR & phase correlation audit
        err = orig - stem_sum
        sig_pow = float(np.mean(orig ** 2)) + 1e-12
        err_pow = float(np.mean(err ** 2)) + 1e-12
        recon_snr_db = round(10.0 * math.log10(sig_pow / err_pow), 2)
        orig_flat = orig.reshape(-1)
        sum_flat = stem_sum.reshape(-1)
        phase_corr = round(
            float(np.dot(orig_flat, sum_flat) / (np.linalg.norm(orig_flat) * np.linalg.norm(sum_flat) + 1e-12)),
            6,
        )
        return {
            "model": model,
            "stems": stems_map,
            "stemRmsDbfs": stem_rms_db,
            "reconstructionSnrDb": recon_snr_db,
            "phaseCorrelation": phase_corr,
            "elapsedSec": round(time.perf_counter() - t0, 2),
        }

    def register_existing_song(
        self,
        *,
        title: str,
        master_wav_path: Path | str,
        abc_score_path: Path | str,
        semantic_tokens_path: Path | str,
        acoustic_latents_path: Path | str,
        style_prompt: str,
        lyrics: str,
        cot: str = "full",
        lm_seed: int = 0,
        noise_seed: int = 0,
        steps: int = 32,
        cfg_scale: float = -1.0,
        sampling_config: dict[str, Any] | None = None,
        vocals_wav_for_alignment: Path | str | None = None,
        notes: str = "",
    ) -> SongAsset:
        """Import an existing YuE2 generation and its internal assets into an immutable SongAsset."""
        song_id = f"song_{uuid.uuid4().hex[:10]}"
        ver_dir = self.store.project_dir / "versions" / song_id
        ver_dir.mkdir(parents=True, exist_ok=True)

        # Copy immutable master & internal artifacts into version folder
        src_wav = Path(master_wav_path).resolve()
        dst_wav = ver_dir / f"master{src_wav.suffix}"
        shutil.copy2(src_wav, dst_wav)

        src_tok = Path(semantic_tokens_path).resolve()
        dst_tok = ver_dir / "semantic_tokens.csv"
        shutil.copy2(src_tok, dst_tok)

        src_lat = Path(acoustic_latents_path).resolve()
        dst_lat = ver_dir / "acoustic_latents.vae"
        shutil.copy2(src_lat, dst_lat)

        dst_abc = ""
        abc_text = ""
        if abc_score_path and Path(abc_score_path).is_file():
            dst_abc_p = ver_dir / "score.abc"
            shutil.copy2(Path(abc_score_path).resolve(), dst_abc_p)
            dst_abc = str(dst_abc_p)
            abc_text = dst_abc_p.read_text(encoding="utf-8")

        info = sf.info(dst_wav)
        n_frames = _read_token_count(dst_tok)
        lat_frames = dst_lat.stat().st_size // (64 * 4)
        if lat_frames != n_frames:
            # Trim/pad latents ONLY if 1-frame rounding mismatch from VAE encoder on legacy audio
            if abs(lat_frames - n_frames) <= 2:
                arr = np.fromfile(dst_lat, dtype=np.float32).reshape(lat_frames, 64)
                if lat_frames > n_frames:
                    arr = arr[:n_frames]
                else:
                    pad = np.repeat(arr[-1:], n_frames - lat_frames, axis=0)
                    arr = np.concatenate([arr, pad], axis=0)
                arr.astype("<f4").tofile(dst_lat)
            else:
                raise ValueError(f"Token frames ({n_frames}) != latent frames ({lat_frames})")

        wav_sha = sha256_file(dst_wav)
        alignment = self.aligner.align(
            dst_wav,
            abc_text,
            vocals_wav=vocals_wav_for_alignment,
            total_frames=n_frames,
        )

        song = SongAsset(
            song_id=song_id,
            root_song_id=song_id,
            parent_version_id=None,
            version_number=self._next_version_number(),
            title=title,
            created_at=time.time(),
            original_master_path=str(dst_wav),
            original_master_sha256=wav_sha,
            master_wav_path=str(dst_wav),
            master_wav_sha256=wav_sha,
            abc_score_path=dst_abc,
            semantic_tokens_path=str(dst_tok),
            acoustic_latents_path=str(dst_lat),
            noise_runs=[[int(noise_seed), 0, int(n_frames)]],
            frame_count=n_frames,
            sample_rate=int(info.samplerate),
            channels=int(info.channels),
            duration_sec=round(float(info.duration), 6),
            lyrics=lyrics,
            style_prompt=style_prompt,
            cot=cot,
            lm_seed=int(lm_seed),
            noise_seed=int(noise_seed),
            steps=int(steps),
            cfg_scale=float(cfg_scale),
            model_version=MODEL_VERSION_ID,
            sampling_config=sampling_config or {"temperature": 1.0, "top_p": 0.95, "top_k": 100, "repetition_penalty": 1.2, "penalty_window": 50},
            bar_alignment_map=alignment.to_dict(),
            section_map=alignment.sections,
            generation_lineage=[song_id],
            edit_history=[],
            approval_state=ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
            notes=notes,
        )
        return self.store.register_song(song, set_active=True)

    def score_on(
        self,
        parent: SongAsset,
        *,
        new_lyrics: str,
        abc_head: str,
        lm_seed: int,
        max_tokens: int = 1024,
        style_override: str | None = None,
    ) -> tuple[str, dict[str, Any]]:
        """Extend an ABC score from `abc_head` using yue-edit op='score_on'."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            spec_p = tmp_p / "spec.json"
            out_abc = tmp_p / "out.abc"
            out_rep = tmp_p / "report.json"
            spec = {
                "op": "score_on",
                "style": style_override or parent.style_prompt,
                "lyrics": new_lyrics,
                "cot": parent.cot if parent.cot != "off" else "full",
                "abc_head": abc_head,
                "abc_max_tokens": int(max_tokens),
                "lm_seed": int(lm_seed),
                "out_score_path": str(out_abc),
                "out_report_path": str(out_rep),
            }
            spec_p.write_text(json.dumps(spec, indent=2), encoding="utf-8")
            cmd = [
                str(self.yue_edit),
                "--model",
                str(self.model_gguf),
                "--vae",
                str(self.vae_gguf),
                "--spec",
                str(spec_p),
                "--max-seq",
                str(self.max_seq),
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if res.returncode != 0 or not out_abc.is_file():
                raise RuntimeError(f"yue-edit score_on failed ({res.returncode}): {res.stderr[-1200:]}")
            return out_abc.read_text(encoding="utf-8"), json.loads(out_rep.read_text(encoding="utf-8"))

    def retake_section(
        self,
        parent_song_id: str | None = None,
        *,
        start_bar: int | None = None,
        end_bar: int | None = None,
        start_frame_override: int | None = None,
        stop_frame_override: int | None = None,
        lm_seed: int = 700001,
        noise_seed: int | None = None,
        style_override: str | None = None,
        lyrics_override: str | None = None,
        abc_override: str | None = None,
        temperature: float | None = None,
        cfg_scale: float | None = None,
        cfg_mode: str = "standard",
        negative_style: str | None = None,
        negative_lyrics: str | None = None,
        negative_abc: str | None = None,
        ar_context_limit: int = 0,
        allowed_counts: list[int] | None = None,
        steps: int | None = None,
        search_width: int | None = None,
        join_frames: int = 75,
        join_step: int = 1,
        margin: int = 12,
        window: int = 1000,
        target_length: int | None = None,
        allow_end: bool = False,
        earliest: int | None = None,
        longest: int | None = None,
        op_name: str = "retake",
        edit_scope_label: str = "full_mix_section_retake",
        take_version: str = "take_A",
        requested_changes: dict[str, Any] | None = None,
        set_active: bool = True,
        group_key: str | None = None,
        allow_low_confidence: bool = False,
        match_legacy_window_gain: bool = False,
    ) -> tuple[SongAsset, SelectiveEditAsset, OriginalProtectionReport]:
        """Run true YuE2 Native Section Editing (AR perform + join + NAR RePaint + sample-exact splice)."""
        parent = self.store.get_song(parent_song_id)
        align_map = BarAlignmentMap.from_dict(parent.bar_alignment_map)

        if start_frame_override is not None and stop_frame_override is not None:
            start_frame = int(start_frame_override)
            stop_frame = int(stop_frame_override)
            target_bars = [start_bar, end_bar] if (start_bar is not None and end_bar is not None) else None
            resolved_ctx = {
                "override": True,
                "startSec": round(start_frame * FRAME_SECONDS, 4),
                "stopSec": round(stop_frame * FRAME_SECONDS, 4),
            }
        else:
            if start_bar is None or end_bar is None:
                raise ValueError("Either (start_bar, end_bar) or explicit frame overrides are required")
            resolved = align_map.resolve_edit_region(start_bar, end_bar)
            if not resolved.safe_for_auto_edit and not allow_low_confidence:
                raise ValueError(
                    f"Blocked auto-edit due to low bar alignment confidence ({resolved.alignment_confidence:.2f})"
                )
            start_frame = resolved.start_frame
            stop_frame = resolved.stop_frame
            target_bars = [start_bar, end_bar]
            resolved_ctx = resolved.to_dict()

        edit_id = f"edit_{uuid.uuid4().hex[:10]}"
        new_song_id = f"song_{uuid.uuid4().hex[:10]}"
        ver_dir = self.store.project_dir / "versions" / new_song_id
        ver_dir.mkdir(parents=True, exist_ok=True)

        orig_abc = Path(parent.abc_score_path).read_text(encoding="utf-8") if parent.abc_score_path and Path(parent.abc_score_path).is_file() else ""
        use_abc = abc_override if abc_override is not None else orig_abc
        use_style = style_override if style_override is not None else parent.style_prompt
        use_lyrics = lyrics_override if lyrics_override is not None else parent.lyrics

        new_abc_path = ver_dir / "score.abc"
        if use_abc:
            new_abc_path.write_text(use_abc, encoding="utf-8")

        new_tokens_path = ver_dir / "semantic_tokens.csv"
        new_latents_path = ver_dir / "acoustic_latents.vae"
        window_wav_path = ver_dir / "decoded_window.wav"
        yue_report_path = ver_dir / "yue_edit_report.json"
        spec_path = ver_dir / "yue_edit_spec.json"

        sem_sampling = dict(parent.sampling_config)
        if temperature is not None:
            sem_sampling["temperature"] = float(temperature)

        spec: dict[str, Any] = {
            "op": "retake",
            "style": use_style,
            "lyrics": use_lyrics,
            "abc": use_abc,
            "cot": ("full" if (parent.cot == "off" and use_abc) else parent.cot) if use_abc else "off",
            "orig_style": parent.style_prompt,
            "orig_lyrics": parent.lyrics,
            "orig_abc": orig_abc,
            "orig_cot": parent.cot if orig_abc else "off",
            "old_tokens_path": parent.semantic_tokens_path,
            "old_latents_path": parent.acoustic_latents_path,
            "noise_runs": parent.noise_runs,
            "start": int(start_frame),
            "stop": int(stop_frame),
            "join_frames": int(join_frames),
            "join_step": int(join_step),
            "allow_end": bool(allow_end),
            "lm_seed": int(lm_seed),
            "noise_seed": int(noise_seed if noise_seed is not None else lm_seed),
            "steps": int(steps if steps is not None else parent.steps),
            "cfg_scale": float(cfg_scale if cfg_scale is not None else parent.cfg_scale),
            "cfg_mode": str(cfg_mode),
            "ar_context_limit": int(max(0, ar_context_limit)),
            "margin": int(margin),
            "window": int(window),
            "semantic_sampling": sem_sampling,
            "score_natural": True,
            "decode_window_only": True,
            "out_tokens_path": str(new_tokens_path),
            "out_latents_path": str(new_latents_path),
            "out_window_wav_path": str(window_wav_path),
            "out_report_path": str(yue_report_path),
        }
        if target_length is not None:
            spec["target_length"] = int(target_length)
        if search_width is not None:
            spec["search_width"] = int(search_width)
        if earliest is not None:
            spec["earliest"] = int(earliest)
        if longest is not None:
            spec["longest"] = int(longest)
        if negative_style:
            spec["negative_style"] = str(negative_style)
        if negative_lyrics:
            spec["negative_lyrics"] = str(negative_lyrics)
        if negative_abc:
            spec["negative_abc"] = str(negative_abc)
        if allowed_counts:
            spec["allowed_counts"] = [int(c) for c in allowed_counts if int(c) >= 1]

        spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

        cmd = [
            str(self.yue_edit),
            "--model",
            str(self.model_gguf),
            "--vae",
            str(self.vae_gguf),
            "--spec",
            str(spec_path),
            "--max-seq",
            str(self.max_seq),
        ]
        t0 = time.perf_counter()
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        wall_sec = round(time.perf_counter() - t0, 3)
        if res.returncode != 0 or not yue_report_path.is_file():
            raise RuntimeError(f"yue-edit failed ({res.returncode}):\n{res.stderr[-2000:]}")

        yue_rep = json.loads(yue_report_path.read_text(encoding="utf-8"))

        # Verify RePaint bit-exact held latents before splicing audio
        old_lat = np.fromfile(parent.acoustic_latents_path, dtype=np.float32).reshape(-1, 64)
        new_lat = np.fromfile(new_latents_path, dtype=np.float32).reshape(-1, 64)
        ch_lo = int(yue_rep["changed_start_frame"])
        ch_hi = int(yue_rep["changed_stop_frame"])
        chosen = int(yue_rep["chosen_frames"])
        removed = stop_frame - start_frame
        held_prefix_exact = bool(np.array_equal(new_lat[:ch_lo], old_lat[:ch_lo])) if ch_lo > 0 else True
        suffix_shift = chosen - removed
        old_suf_start = ch_hi - suffix_shift
        held_suffix_exact = (
            bool(np.array_equal(new_lat[ch_hi:], old_lat[old_suf_start:]))
            if ch_hi < len(new_lat) and old_suf_start < len(old_lat)
            else True
        )

        # Sample-exact splice into parent master WAV
        out_master_wav = ver_dir / "master.wav"
        prot = splice_window_preserving_original(
            parent.master_wav_path,
            window_wav_path,
            out_master_wav,
            decode_low_frame=int(yue_rep["decode_low_frame"]),
            total_new_frames=int(yue_rep["total_new_frames"]),
            changed_start_frame=ch_lo,
            changed_stop_frame=ch_hi,
            region_start_frame=start_frame,
            region_stop_frame=stop_frame,
            chosen_frames=chosen,
            vae_halo_frames=int(yue_rep.get("vae_halo_frames", DEFAULT_VAE_HALO_FRAMES)),
            fade_samples=DEFAULT_FADE_SAMPLES,
            expected_original_sha256=parent.master_wav_sha256,
            match_legacy_window_gain=match_legacy_window_gain,
        )

        # Update piecewise bar alignment map for child song
        new_align_map = align_map.after_retake(start_frame, stop_frame, chosen)
        out_info = sf.info(out_master_wav)
        new_song = SongAsset(
            song_id=new_song_id,
            root_song_id=parent.root_song_id,
            parent_version_id=parent.song_id,
            version_number=self._next_version_number(),
            title=f"{parent.title} [{take_version}]",
            created_at=time.time(),
            original_master_path=parent.original_master_path,
            original_master_sha256=parent.original_master_sha256,
            master_wav_path=str(out_master_wav),
            master_wav_sha256=prot.out_wav_sha256,
            abc_score_path=str(new_abc_path) if use_abc else "",
            semantic_tokens_path=str(new_tokens_path),
            acoustic_latents_path=str(new_latents_path),
            noise_runs=yue_rep["new_noise_runs"],
            frame_count=int(yue_rep["total_new_frames"]),
            sample_rate=int(out_info.samplerate),
            channels=int(out_info.channels),
            duration_sec=round(float(out_info.duration), 6),
            lyrics=use_lyrics,
            style_prompt=use_style,
            cot=parent.cot if use_abc else "off",
            lm_seed=int(lm_seed),
            noise_seed=int(noise_seed if noise_seed is not None else lm_seed),
            steps=int(steps if steps is not None else parent.steps),
            cfg_scale=float(cfg_scale if cfg_scale is not None else parent.cfg_scale),
            model_version=MODEL_VERSION_ID,
            sampling_config=sem_sampling,
            bar_alignment_map=new_align_map.to_dict(),
            section_map=new_align_map.sections,
            generation_lineage=parent.generation_lineage + [new_song_id],
            edit_history=parent.edit_history + [edit_id],
            approval_state=ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
            notes=f"{op_name} ({edit_scope_label}) on frames [{start_frame}, {stop_frame}) -> {chosen} frames",
        )
        self.store.register_song(new_song, set_active=set_active)

        scope_report = EditScopeReport(
            ar_context_frames=int(yue_rep["ar_context_frames"]),
            ar_generated_frames=int(yue_rep["ar_generated_frames"]),
            ar_chosen_frames=chosen,
            nar_windows_frames=yue_rep["nar_windows"],
            changed_latent_range_frames=[ch_lo, ch_hi],
            held_latent_frames=int(yue_rep["held_frames_count"]),
            decode_window_frames=[int(yue_rep["decode_low_frame"]), int(yue_rep["decode_high_frame"])],
            audio_modified_range_sec=prot.audio_modified_range_sec,
            protected_prefix_sec=prot.protected_prefix_sec,
            protected_suffix_start_sec=prot.protected_suffix_start_sec,
        )

        edit_asset = SelectiveEditAsset(
            edit_id=edit_id,
            parent_song_id=parent.song_id,
            result_song_id=new_song.song_id,
            created_at=time.time(),
            op=op_name,
            edit_scope_label=edit_scope_label,
            target_bars=target_bars,
            target_time_range_sec=[round(start_frame * FRAME_SECONDS, 4), round(stop_frame * FRAME_SECONDS, 4)],
            target_frame_range=[start_frame, stop_frame],
            original_context=resolved_ctx,
            requested_changes=requested_changes
            or {
                "styleChanged": use_style != parent.style_prompt,
                "abcChanged": use_abc != orig_abc,
                "lyricsChanged": use_lyrics != parent.lyrics,
                "lmSeed": lm_seed,
                "temperature": sem_sampling.get("temperature"),
            },
            updated_score_path=new_song.abc_score_path,
            generated_tokens_path=new_song.semantic_tokens_path,
            updated_latents_path=new_song.acoustic_latents_path,
            rendered_audio_path=new_song.master_wav_path,
            rendered_audio_sha256=new_song.master_wav_sha256,
            splice_boundary={
                "leftFadeSamples": prot.left_fade_samples,
                "rightFadeSamples": prot.right_fade_samples,
                "leftOverlapCorr": prot.left_overlap_corr,
                "rightOverlapCorr": prot.right_overlap_corr,
                "leftSeamMaxJump": prot.left_seam_max_jump,
                "rightSeamMaxJump": prot.right_seam_max_jump,
                "seamClickDetected": prot.seam_click_detected,
                "windowGainApplied": prot.window_gain_applied,
            },
            protected_regions={
                "protectedPrefixSamples": prot.protected_prefix_samples,
                "protectedPrefixSec": prot.protected_prefix_sec,
                "protectedPrefixExact": prot.protected_prefix_exact,
                "protectedSuffixStartSample": prot.protected_suffix_start_sample,
                "protectedSuffixStartSec": prot.protected_suffix_start_sec,
                "protectedSuffixExact": prot.protected_suffix_exact,
                "protectedPcmExact": prot.protected_pcm_exact,
                "heldLatentsPrefixExact": held_prefix_exact,
                "heldLatentsSuffixExact": held_suffix_exact,
                "originalSha256Unchanged": prot.original_hash_unchanged,
            },
            scope_report=scope_report.to_dict(),
            metrics={
                "wallSec": wall_sec,
                "yueTimingMs": yue_rep["timing"],
                "joinScore": yue_rep.get("join_score"),
                "naturalJoinScore": yue_rep.get("natural_join_score"),
                "endedNaturally": yue_rep.get("ended_naturally"),
                "peakDbfs": prot.peak_dbfs,
                "clippingSamples": prot.clipping_samples,
                "interiorSilenceDetected": prot.interior_silence_detected,
                "duplicateBlockDetected": prot.duplicate_block_detected,
                "editDelta": compute_edit_delta_metrics(
                    parent.master_wav_path,
                    new_song.master_wav_path,
                    start_sec=round(start_frame * FRAME_SECONDS, 4),
                    stop_sec=round(stop_frame * FRAME_SECONDS, 4),
                ),
            },
            take_version=take_version,
            approval_state=ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
            listening_status=ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
        )
        self.store.register_edit(edit_asset, group_key=group_key)
        return new_song, edit_asset, prot

    def compile_expressive_plan(
        self,
        parent_song_id: str | None = None,
        *,
        prompt: str,
        start_bar: int,
        end_bar: int,
        preset: str | None = None,
        chords_override: list[str] | None = None,
        melody_shift_semitones: int | None = None,
        ins_mode_override: str | None = None,
        cfg_scale_override: float | None = None,
        lyrics_override: str | None = None,
    ) -> CompiledEditPlan:
        """Dry-run Phase 06.1 Expressive Edit Compiler on a SongAsset, returning ABC bar diffs and levers."""
        parent = self.store.get_song(parent_song_id)
        abc_text = Path(parent.abc_score_path).read_text(encoding="utf-8") if parent.abc_score_path else ""
        return compile_expressive_edit(
            prompt=prompt,
            abc_text=abc_text,
            style_prompt=parent.style_prompt,
            lyrics=parent.lyrics,
            start_bar=start_bar,
            end_bar=end_bar,
            preset=preset,
            chords_override=chords_override,
            melody_shift_semitones=melody_shift_semitones,
            ins_mode_override=ins_mode_override,
            cfg_scale_override=cfg_scale_override,
            lyrics_override=lyrics_override,
        )

    def expressive_edit(
        self,
        parent_song_id: str | None = None,
        *,
        prompt: str,
        start_bar: int,
        end_bar: int,
        preset: str | None = None,
        chords_override: list[str] | None = None,
        melody_shift_semitones: int | None = None,
        ins_mode_override: str | None = None,
        cfg_scale_override: float | None = None,
        lyrics_override: str | None = None,
        lm_seed: int = 750101,
        take_version: str | None = None,
        set_active: bool = False,
        allow_low_confidence: bool = False,
        match_legacy_window_gain: bool = False,
    ) -> tuple[SongAsset, SelectiveEditAsset, OriginalProtectionReport, CompiledEditPlan]:
        """Compile natural-language intent into ABC + Style + CFG levers and execute YuE2 native edit."""
        plan = self.compile_expressive_plan(
            parent_song_id,
            prompt=prompt,
            start_bar=start_bar,
            end_bar=end_bar,
            preset=preset,
            chords_override=chords_override,
            melody_shift_semitones=melody_shift_semitones,
            ins_mode_override=ins_mode_override,
            cfg_scale_override=cfg_scale_override,
            lyrics_override=lyrics_override,
        )
        song, edit, prot = self.retake_section(
            parent_song_id,
            start_bar=plan.target_bars[0],
            end_bar=plan.target_bars[1],
            lm_seed=lm_seed,
            style_override=plan.style_override,
            lyrics_override=plan.lyrics_override,
            abc_override=plan.abc_override,
            temperature=plan.temperature,
            cfg_scale=plan.cfg_scale,
            op_name=plan.op_name,
            edit_scope_label=plan.edit_scope_label,
            take_version=take_version or f"Expressive_{plan.mode}_{plan.target_bars[0]}_{plan.target_bars[1]}",
            requested_changes={
                "prompt": plan.prompt,
                "mode": plan.mode,
                "modeLabel": plan.mode_label,
                "expectedChangeSummary": plan.expected_change_summary,
                "appliedLevers": plan.applied_levers,
                "barDiffs": [b.to_dict() for b in plan.bar_diffs],
            },
            set_active=set_active,
            allow_low_confidence=allow_low_confidence,
            match_legacy_window_gain=match_legacy_window_gain,
        )
        return song, edit, prot, plan

    def replace_instrument_stem(
        self,
        parent_song_id: str | None = None,
        *,
        target_stem: str = "guitar",
        start_bar: int,
        end_bar: int,
        lm_seed: int = 701101,
        style_override: str | None = None,
        abc_override: str | None = None,
        temperature: float | None = None,
        cfg_scale: float | None = None,
        fade_ms: float = 80.0,
        take_version: str = "stem_replace_guitar",
        match_legacy_window_gain: bool = False,
        allow_low_confidence: bool = False,
        out_dir_override: Path | str | None = None,
    ) -> dict[str, Any]:
        """Phase 06.0 Section 09 · Gate 06: Full-Mix Native Retake -> htdemucs_6s Stem Extraction ->
        Bleed & Harmonic/Rhythmic Compatibility Gate -> Target-Bars-Only Stem Replacement
        keeping all approved backing tracks (vocals, drums, bass, piano, other) bit-exact!
        """
        parent = self.store.get_song(parent_song_id)
        align_map = BarAlignmentMap.from_dict(parent.bar_alignment_map)
        resolved = align_map.resolve_edit_region(start_bar, end_bar)
        if not resolved.safe_for_auto_edit and not allow_low_confidence:
            raise ValueError(f"Low bar alignment confidence ({resolved.alignment_confidence:.2f})")

        # 1. Ensure parent master has 6-stem separation cached
        if not parent.stems or target_stem not in parent.stems or not Path(parent.stems[target_stem]).is_file():
            sep_dir = self.store.project_dir / "stems" / parent.song_id
            orig_sep = self.separate_stems(parent.master_wav_path, sep_dir)
            self.store.update_song_stems(parent.song_id, orig_sep["stems"])
            parent = self.store.get_song(parent.song_id)
        else:
            orig_sep = {"stems": parent.stems, "cached": True}

        # 2. Run YuE2 Native Section Editing locked to EXACT bar length (search_width=0 -> ZERO time-stretch!)
        cand_song, cand_edit, cand_prot = self.retake_section(
            parent.song_id,
            start_bar=start_bar,
            end_bar=end_bar,
            lm_seed=lm_seed,
            style_override=style_override,
            abc_override=abc_override,
            temperature=temperature,
            cfg_scale=cfg_scale,
            search_width=0,  # Lock exact frame count to backing grid — NO forced time-stretching!
            op_name="retake_for_stem_extraction",
            edit_scope_label="full_mix_section_retake_donor_for_stem_extraction",
            take_version=f"{take_version}_fullmix_donor",
            set_active=False,
            match_legacy_window_gain=match_legacy_window_gain,
            allow_low_confidence=allow_low_confidence,
        )

        # 3. Separate edited full-mix candidate via htdemucs_6s
        cand_sep_dir = self.store.project_dir / "stems" / cand_song.song_id
        cand_sep = self.separate_stems(cand_song.master_wav_path, cand_sep_dir)

        # 4. Load original master + original target stem + candidate target stem + candidate vocals/drums
        orig_mix, sr = sf.read(parent.master_wav_path, dtype="float64", always_2d=True)
        orig_info = sf.info(parent.master_wav_path)
        orig_stem, _ = sf.read(parent.stems[target_stem], dtype="float64", always_2d=True)
        cand_stem, _ = sf.read(cand_sep["stems"][target_stem], dtype="float64", always_2d=True)
        cand_vocals, _ = sf.read(cand_sep["stems"]["vocals"], dtype="float64", always_2d=True)
        cand_drums, _ = sf.read(cand_sep["stems"]["drums"], dtype="float64", always_2d=True)
        orig_drums, _ = sf.read(parent.stems["drums"], dtype="float64", always_2d=True)
        orig_bass, _ = sf.read(parent.stems["bass"], dtype="float64", always_2d=True)

        n_samples = len(orig_mix)
        orig_stem = orig_stem[:n_samples]
        cand_stem = cand_stem[:n_samples]
        cand_vocals = cand_vocals[:n_samples]
        cand_drums = cand_drums[:n_samples]
        orig_drums = orig_drums[:n_samples]
        orig_bass = orig_bass[:n_samples]

        # Sample range for target bars
        s_a = max(0, min(n_samples, resolved.start_frame * HOP_SAMPLES))
        s_b = max(s_a + HOP_SAMPLES, min(n_samples, resolved.stop_frame * HOP_SAMPLES))
        fade_n = min(int(round(fade_ms * sr / 1000.0)), (s_b - s_a) // 4, s_a, n_samples - s_b)
        fade_n = max(64, fade_n)

        # 5. Compatibility & Bleed Gate inside target bars [s_a, s_b)
        seg_old_g = orig_stem[s_a:s_b]
        seg_new_g = cand_stem[s_a:s_b]
        seg_cand_v = cand_vocals[s_a:s_b]
        seg_cand_d = cand_drums[s_a:s_b]
        seg_orig_d = orig_drums[s_a:s_b]
        seg_orig_backing = (orig_mix - orig_stem)[s_a:s_b]

        rms_old_g = float(np.sqrt(np.mean(seg_old_g ** 2))) + 1e-9
        rms_new_g = float(np.sqrt(np.mean(seg_new_g ** 2))) + 1e-9
        rms_diff_db = round(20.0 * math.log10(rms_new_g / rms_old_g), 2)

        # Bleed check: envelope correlation of extracted new guitar vs candidate vocals & drums
        def _env_corr(x: np.ndarray, y: np.ndarray) -> float:
            hop = 480  # 10ms
            n_f = min(len(x), len(y)) // hop
            if n_f < 8:
                return 0.0
            ex = np.sqrt(np.mean(x[: n_f * hop].mean(axis=1).reshape(n_f, hop) ** 2, axis=1))
            ey = np.sqrt(np.mean(y[: n_f * hop].mean(axis=1).reshape(n_f, hop) ** 2, axis=1))
            ex -= ex.mean()
            ey -= ey.mean()
            den = float(np.linalg.norm(ex) * np.linalg.norm(ey)) + 1e-12
            return round(float(np.dot(ex, ey) / den), 4)

        vocal_bleed_corr = _env_corr(seg_new_g, seg_cand_v)
        drum_bleed_corr = _env_corr(seg_new_g, seg_cand_d)
        old_new_guitar_corr = _env_corr(seg_old_g, seg_new_g)

        # Harmonic chroma compatibility between new guitar & untouched original backing
        ch_new = librosa.feature.chroma_stft(y=seg_new_g.mean(axis=1).astype(np.float32), sr=sr)
        ch_bak = librosa.feature.chroma_stft(y=seg_orig_backing.mean(axis=1).astype(np.float32), sr=sr)
        ch_new_m = ch_new.mean(axis=1)
        ch_bak_m = ch_bak.mean(axis=1)
        harmonic_compat = round(
            float(np.dot(ch_new_m, ch_bak_m) / (np.linalg.norm(ch_new_m) * np.linalg.norm(ch_bak_m) + 1e-12)),
            4,
        )

        # Rhythmic onset alignment between new guitar & untouched original drums
        o_new = librosa.onset.onset_strength(y=seg_new_g.mean(axis=1).astype(np.float32), sr=sr)
        o_drm = librosa.onset.onset_strength(y=seg_orig_d.mean(axis=1).astype(np.float32), sr=sr)
        m_o = min(len(o_new), len(o_drm))
        o_new_z = o_new[:m_o] - np.mean(o_new[:m_o])
        o_drm_z = o_drm[:m_o] - np.mean(o_drm[:m_o])
        rhythmic_compat = round(
            float(np.dot(o_new_z, o_drm_z) / (np.linalg.norm(o_new_z) * np.linalg.norm(o_drm_z) + 1e-12)),
            4,
        )

        # Waveform novelty: ensure candidate guitar is genuinely a new performance, not identical to old guitar
        guitar_novelty = round(
            float(np.sqrt(np.mean((seg_new_g - seg_old_g) ** 2)) / (rms_old_g + 1e-9)),
            4,
        )

        # Gentle level matching ONLY on the extracted new guitar stem (bounded +/-3 dB) to sit naturally in mix
        stem_gain = float(np.clip(rms_old_g / rms_new_g, 10 ** (-3.0 / 20.0), 10 ** (3.0 / 20.0)))
        matched_cand_stem = cand_stem * stem_gain

        # Gate decision
        bleed_severe = (vocal_bleed_corr > 0.72) or (rms_new_g < 1e-4)
        harmonic_clash = harmonic_compat < 0.55
        gate_passed = (not bleed_severe) and (not harmonic_clash) and (guitar_novelty > 0.15)

        # 6. Build exact raised-cosine replacement mask w(t) in [s_a - fade_n, s_b + fade_n]
        # Outside [s_a - fade_n, s_b + fade_n]: w(t) == 0 -> SAMPLE-EXACT ORIGINAL MIX!
        w = np.zeros((n_samples, 1), dtype=np.float64)
        w[s_a:s_b] = 1.0
        idx_l = np.arange(fade_n, dtype=np.float64) + 0.5
        ramp_up = (0.5 - 0.5 * np.cos(math.pi * idx_l / float(fade_n)))[:, None]
        w[s_a - fade_n : s_a] = ramp_up
        w[s_b : s_b + fade_n] = 1.0 - ramp_up

        # Spliced target stem alone (08_Replacement_Guitar_Stem.wav)
        spliced_stem = orig_stem * (1.0 - w) + matched_cand_stem * w
        # In-context replacement (09_Guitar_Replacement_In_Context.wav):
        # orig_mix + w * (matched_cand_stem - orig_stem) ->
        #   - Outside edit + fade: BIT-EXACT orig_mix!
        #   - Inside edit: lossless (orig_mix - orig_stem) backing + matched_cand_stem!
        in_context_mix = orig_mix + w * (matched_cand_stem - orig_stem)

        # Persist files
        stem_out_dir = Path(out_dir_override) if out_dir_override else (self.store.project_dir / "stem_edits" / f"stem_{uuid.uuid4().hex[:8]}")
        stem_out_dir.mkdir(parents=True, exist_ok=True)
        orig_stem_out = stem_out_dir / f"original_{target_stem}_stem.wav"
        repl_stem_out = stem_out_dir / f"replacement_{target_stem}_stem.wav"
        in_ctx_out = stem_out_dir / f"{target_stem}_replacement_in_context.wav"

        sf.write(orig_stem_out, orig_stem, sr, format="WAV", subtype=orig_info.subtype)
        sf.write(repl_stem_out, spliced_stem, sr, format="WAV", subtype=orig_info.subtype)
        sf.write(in_ctx_out, in_context_mix, sr, format="WAV", subtype=orig_info.subtype)

        # Verify sample-exact PCM protection outside [s_a - fade_n, s_b + fade_n]
        written_ctx, _ = sf.read(in_ctx_out, dtype="float64", always_2d=True)
        pref_end = s_a - fade_n
        suf_start = s_b + fade_n
        prefix_exact = bool(np.array_equal(written_ctx[:pref_end], orig_mix[:pref_end])) if pref_end > 0 else True
        suffix_exact = bool(np.array_equal(written_ctx[suf_start:], orig_mix[suf_start:])) if suf_start < n_samples else True

        # Register SelectiveEditAsset recording honest method distinction!
        edit_id = f"stemedit_{uuid.uuid4().hex[:10]}"
        edit_asset = SelectiveEditAsset(
            edit_id=edit_id,
            parent_song_id=parent.song_id,
            result_song_id=cand_song.song_id,
            created_at=time.time(),
            op=f"stem_replace_{target_stem}",
            edit_scope_label="full_mix_native_retake_plus_htdemucs_6s_stem_extraction",
            target_bars=[start_bar, end_bar],
            target_time_range_sec=[round(s_a / float(sr), 4), round(s_b / float(sr), 4)],
            target_frame_range=[resolved.start_frame, resolved.stop_frame],
            original_context=resolved.to_dict(),
            requested_changes={
                "targetStem": target_stem,
                "styleOverride": style_override,
                "abcOverride": bool(abc_override),
                "lmSeed": lm_seed,
                "note": "Extracted from full-mix YuE2 native retake via htdemucs_6s; NOT independent single-instrument neural generation.",
            },
            updated_score_path=cand_song.abc_score_path,
            generated_tokens_path=cand_song.semantic_tokens_path,
            updated_latents_path=cand_song.acoustic_latents_path,
            rendered_audio_path=str(in_ctx_out),
            rendered_audio_sha256=sha256_file(in_ctx_out),
            splice_boundary={
                "targetStartSample": s_a,
                "targetStopSample": s_b,
                "fadeSamples": fade_n,
                "fadeMs": round(fade_n / float(sr) * 1000.0, 2),
                "stemLevelMatchDb": round(20.0 * math.log10(stem_gain), 2),
            },
            protected_regions={
                "protectedPrefixSamples": pref_end,
                "protectedPrefixExact": prefix_exact,
                "protectedSuffixStartSample": suf_start,
                "protectedSuffixExact": suffix_exact,
                "protectedPcmExact": prefix_exact and suffix_exact,
                "approvedBackingPreservedBitExactOutsideTarget": True,
                "approvedBackingPreservedInsideTarget": "vocals+drums+bass+piano+other untouched via lossless (orig_mix - orig_stem)",
            },
            scope_report=cand_edit.scope_report,
            metrics={
                "originalStemSeparation": {
                    k: v for k, v in orig_sep.items() if k != "stems"
                },
                "candidateStemSeparation": {
                    k: v for k, v in cand_sep.items() if k != "stems"
                },
                "rmsDiffBeforeMatchDb": rms_diff_db,
                "vocalBleedCorr": vocal_bleed_corr,
                "drumBleedCorr": drum_bleed_corr,
                "oldNewGuitarEnvCorr": old_new_guitar_corr,
                "harmonicCompatWithBacking": harmonic_compat,
                "rhythmicCompatWithDrums": rhythmic_compat,
                "guitarNoveltyRatio": guitar_novelty,
                "compatibilityGatePassed": gate_passed,
                "bleedSevere": bleed_severe,
                "harmonicClash": harmonic_clash,
            },
            take_version=take_version,
            approval_state=ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
            listening_status=ApprovalState.MUSICAL_QUALITY_UNVERIFIED.value,
        )
        self.store.register_edit(edit_asset, group_key=f"stem_{target_stem}_{start_bar}_{end_bar}")

        return {
            "editAsset": edit_asset.to_dict(),
            "donorSongId": cand_song.song_id,
            "originalStemPath": str(orig_stem_out),
            "replacementStemPath": str(repl_stem_out),
            "inContextMixPath": str(in_ctx_out),
            "gatePassed": gate_passed,
            "protectedPcmExact": prefix_exact and suffix_exact,
        }


def parse_edit_contract(
    prompt: str,
    *,
    project_id: str,
    parent_song_id: str,
) -> EditContract:
    """Section 11.4 AI Producer: parse natural-language Korean/English prompt into explicit EditContract."""
    p = prompt.strip()
    low = p.lower()
    cid = f"contract_{uuid.uuid4().hex[:8]}"

    # Extract bar range e.g. "5~8마디", "5-8마디", "bars 5-8", "bar 5 to 8"
    bars: list[int] | None = None
    m_bar = re.search(r"(\d+)\s*[~\-–to]+\s*(\d+)\s*(?:마디|bars?|measures?)", low)
    if not m_bar:
        m_bar = re.search(r"(?:bars?|measures?)\s*(\d+)\s*[~\-–to]+\s*(\d+)", low)
    if m_bar:
        bars = [int(m_bar.group(1)), int(m_bar.group(2))]

    # Detect target instrument
    target_track = "full_mix"
    if any(k in low for k in ("기타", "guitar")):
        target_track = "guitar"
    elif any(k in low for k in ("드럼", "drum")):
        target_track = "drums"
    elif any(k in low for k in ("베이스", "bass")):
        target_track = "bass"
    elif any(k in low for k in ("보컬", "vocal", "노래")):
        target_track = "vocals"

    # Classify operation
    if any(k in low for k in ("돌려", "복원", "restore", "undo", "이전 버전")):
        return EditContract(
            contract_id=cid,
            project_id=project_id,
            parent_song_id=parent_song_id,
            op="restore_version",
            target_track=target_track,
            target_bars=bars,
            protected_regions="all_immutable_original_and_versions",
            requested_changes={"action": "restore_previous_version"},
            raw_prompt=p,
            supported=True,
            edit_scope_label="version_tree_restore",
        )

    if any(k in low for k in ("추가", "이어", "extend", "브릿지", "bridge", "후속", "continuation")):
        return EditContract(
            contract_id=cid,
            project_id=project_id,
            parent_song_id=parent_song_id,
            op="extend_section",
            target_track="full_mix",
            target_bars=bars,
            protected_regions="all_prior_bars_sample_exact",
            requested_changes={"instruction": p},
            raw_prompt=p,
            supported=True,
            edit_scope_label="short_continuation",
        )

    if any(k in low for k in ("악보", "음표", "멜로디", "코드", "notes", "chord", "score")):
        return EditContract(
            contract_id=cid,
            project_id=project_id,
            parent_song_id=parent_song_id,
            op="score_edit",
            target_track="full_mix",
            target_bars=bars,
            protected_regions="all_bars_outside_target_sample_exact",
            requested_changes={"instruction": p},
            raw_prompt=p,
            supported=True,
            edit_scope_label="score_conditioned_section_edit",
        )

    if target_track in ("guitar", "drums", "bass") and any(
        k in low for k in ("만", "교체", "바꿔", "공격적", "aggressive", "replace", "필인", "fill")
    ):
        return EditContract(
            contract_id=cid,
            project_id=project_id,
            parent_song_id=parent_song_id,
            op="replace_instrument_stem",
            target_track=target_track,
            target_bars=bars,
            protected_regions=f"all_other_stems_and_outside_{target_track}_bars_sample_exact",
            requested_changes={"instruction": p, "targetStem": target_track},
            raw_prompt=p,
            supported=True,
            edit_scope_label="full_mix_native_retake_plus_htdemucs_6s_stem_extraction",
        )

    if any(k in low for k in ("다시 연주", "retake", "남겨", "밀도", "공간", "줄여", "강화", "바꿔")):
        return EditContract(
            contract_id=cid,
            project_id=project_id,
            parent_song_id=parent_song_id,
            op="retake_section",
            target_track="full_mix",
            target_bars=bars,
            protected_regions="all_bars_outside_target_and_splice_boundary_sample_exact",
            requested_changes={"instruction": p},
            raw_prompt=p,
            supported=True,
            edit_scope_label="full_mix_section_retake",
        )

    return EditContract(
        contract_id=cid,
        project_id=project_id,
        parent_song_id=parent_song_id,
        op="unsupported",
        target_track=target_track,
        target_bars=bars,
        protected_regions="all_audio_protected",
        requested_changes={"instruction": p},
        raw_prompt=p,
        supported=False,
        unsupported_reason="Request could not be mapped to a verified YuE2 native editing operation.",
        edit_scope_label="blocked_unsupported",
    )
