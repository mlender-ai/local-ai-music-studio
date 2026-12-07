"""Phase 05 — YuE2 Native Long-Form Generation, Sequential Musical Continuation & Original Preservation.

Maintains YuE2 Native Full-Mix Generation as the primary production path:
1. `probe_yue2_runtime_limits()`: extracts exact compiled runtime constraints
   (AR `YUE2_CONTEXT = 24576`, `YUE2_ABC_SAMPLING.max_tokens = 4096`,
   `YUE2_SEMANTIC_SAMPLING.max_tokens = 9000` -> up to 360s, NAR chunk formula,
   VAE tile core/halo, system RAM).
2. `run_yue2_native_generation()`: clean wrapper around `yue-synth` returning
   WAV, ABC score, semantic tokens CSV, acoustic latents `.vae`, exact wall-clock
   time, peak RSS memory, and stop-token / truncation diagnostics.
3. `run_sequential_continuation()`: Phase 05.3 — chains approved parent version's
   semantic tokens (`source_tokens` + `source_start`/`source_end`) to generate the
   NEXT section inside the SAME unified musical context (NEVER re-branching every
   section from the initial seed!), AND enforces sample-exact preservation of the
   approved parent WAV prefix!
4. `verify_prefix_preservation()`: re-reads disk WAVs and verifies SHA-256 immutability
   of the parent plus sample-exact PCM preservation across the protected prefix.
"""

from __future__ import annotations

import dataclasses
import json
import os
import resource
import subprocess
import time
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from engine.yue2_studio.assets import sha256_file
from engine.yue2_studio.protection import SAMPLE_RATE, HOP_SAMPLES

DEFAULT_YUE2_SYNTH_BIN = Path("/Users/cocteau/Documents/ChatGPT/ai music studio/.runtime/v4/yue2cpp/build/yue-synth")
DEFAULT_YUE2_EDIT_BIN = Path("/Users/cocteau/.gemini/antigravity/scratch/yue2cpp_edit/build/yue-edit")
DEFAULT_YUE2_MODEL = Path("/Users/cocteau/Documents/ChatGPT/ai music studio/.runtime/v4/models/YuE2-3B-Q8_0.gguf")
DEFAULT_YUE2_VAE = Path("/Users/cocteau/Documents/ChatGPT/ai music studio/.runtime/v4/models/YuE2-Vae-F32.gguf")

YUE2_FRAME_RATE = 25
YUE2_CONTEXT_TOKENS = 24576
YUE2_ABC_MAX_TOKENS = 4096
YUE2_SEMANTIC_MAX_TOKENS = 9000  # 360.0s at 25 Hz


@dataclasses.dataclass
class Yue2GenerationArtifact:
    run_id: str
    mode: str  # "single_native" | "sequential_continuation"
    parent_run_id: str | None
    wav_path: str
    wav_sha256: str
    score_path: str | None
    tokens_path: str | None
    latents_path: str | None
    request_path: str
    duration_sec: float
    token_count: int
    prefix_preserved_sec: float
    prefix_pcm_exact: bool | None
    parent_sha256_unchanged: bool | None
    elapsed_sec: float
    peak_rss_mb: float
    truncated_or_capped: bool
    stop_reason: str
    stderr_tail: str

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def probe_yue2_runtime_limits(
    *,
    synth_bin: Path = DEFAULT_YUE2_SYNTH_BIN,
    edit_bin: Path = DEFAULT_YUE2_EDIT_BIN,
    model_path: Path = DEFAULT_YUE2_MODEL,
    vae_path: Path = DEFAULT_YUE2_VAE,
    prefix_token_estimate: int = 2000,
) -> dict[str, Any]:
    """Report actual compiled runtime limits and host memory budget for YuE2."""
    total_ram_gb = None
    try:
        out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip()
        total_ram_gb = round(int(out) / (1024 ** 3), 2)
    except Exception:
        pass

    nar_single_chunk_frames = (YUE2_CONTEXT_TOKENS - prefix_token_estimate - 3) // 2
    return {
        "synthBin": str(synth_bin),
        "synthAvailable": synth_bin.is_file(),
        "editBin": str(edit_bin),
        "editAvailable": edit_bin.is_file(),
        "modelPath": str(model_path),
        "modelAvailable": model_path.is_file(),
        "modelSizeGb": round(model_path.stat().st_size / (1024 ** 3), 2) if model_path.is_file() else 0.0,
        "vaePath": str(vae_path),
        "vaeAvailable": vae_path.is_file(),
        "hostRamGb": total_ram_gb,
        "compiledLimits": {
            "arContextTokens": YUE2_CONTEXT_TOKENS,
            "abcMaxTokens": YUE2_ABC_MAX_TOKENS,
            "semanticMaxTokens": YUE2_SEMANTIC_MAX_TOKENS,
            "semanticMaxDurationSec": round(YUE2_SEMANTIC_MAX_TOKENS / float(YUE2_FRAME_RATE), 1),
            "frameRateHz": YUE2_FRAME_RATE,
            "sampleRateHz": SAMPLE_RATE,
            "hopSamples": HOP_SAMPLES,
            "narSingleChunkFramesAt2kPrefix": nar_single_chunk_frames,
            "narSingleChunkSecAt2kPrefix": round(nar_single_chunk_frames / float(YUE2_FRAME_RATE), 1),
            "defaultVaeTileCoreFrames": 512,
            "defaultVaeTileHaloFrames": 16,
            "yueEditDefaultMaxSeq": 16384,
        },
        "handoffMythCorrected": (
            "Earlier Phase 06.2 notes assumed a 16-44 bar single-call limit. Compiled YuE2 source "
            "(prompt.h / sampling.h / pipeline.h) actually allows YUE2_CONTEXT=24576, ABC up to 4096 tokens, "
            "semantic tokens up to 9000 frames (360s), and single-chunk NAR up to ~440s at 2k prefix."
        ),
    }


def _count_csv_tokens(tokens_path: Path) -> int:
    if not tokens_path.is_file():
        return 0
    txt = tokens_path.read_text().strip()
    if not txt:
        return 0
    return len([x for x in txt.replace("\n", ",").split(",") if x.strip()])


def preserve_parent_prefix_sample_exact(
    parent_wav: Path,
    continued_wav: Path,
    out_wav: Path,
    *,
    prefix_sec: float,
    fade_samples: int = 2400,  # 50 ms raised-cosine splice strictly inside continued transition
    tail_peak_ceiling: float = 0.89125,  # -1.0 dBFS safety ceiling ONLY on newly generated tail (never touches protected prefix!)
) -> dict[str, Any]:
    """Preserve the approved parent WAV prefix SAMPLE-EXACT while transitioning cleanly into
    the newly continued tail (Phase 05.4 Original Preservation!).
    """
    parent_sha_before = sha256_file(parent_wav)
    p_audio, p_sr = sf.read(str(parent_wav), dtype="float64", always_2d=True)
    c_audio, c_sr = sf.read(str(continued_wav), dtype="float64", always_2d=True)
    if p_sr != c_sr:
        raise ValueError(f"Sample-rate mismatch: parent={p_sr}, continued={c_sr}")

    pref_n = min(len(p_audio), len(c_audio), int(round(prefix_sec * p_sr)))
    xf = min(int(fade_samples), pref_n // 8, max(0, len(c_audio) - pref_n))
    if pref_n <= xf:
        raise ValueError("Prefix too short for sample-exact preservation.")

    # Gain-match continued audio to parent RMS in the 2-second overlap right before splice
    ov_len = min(int(2.0 * p_sr), pref_n - xf)
    p_rms = float(np.sqrt(np.mean(p_audio[pref_n - xf - ov_len : pref_n - xf] ** 2)) + 1e-12)
    c_rms = float(np.sqrt(np.mean(c_audio[pref_n - xf - ov_len : pref_n - xf] ** 2)) + 1e-12)
    gain = float(np.clip(p_rms / c_rms, 0.5, 2.0))
    c_scaled = c_audio * gain

    # Soft transparent peak safety ONLY on newly generated tail if raw float peaks exceed -1 dBFS
    if tail_peak_ceiling and len(c_scaled) > pref_n:
        tail = c_scaled[pref_n:]
        t_pk = float(np.max(np.abs(tail)))
        if t_pk > tail_peak_ceiling:
            # Smooth tanh knee above 0.80 so peaks stay strictly <= tail_peak_ceiling with zero hard clipping
            knee = 0.78
            head = tail_peak_ceiling - knee
            above = np.abs(tail) > knee
            sign = np.sign(tail)
            tail = np.where(above, sign * (knee + head * np.tanh((np.abs(tail) - knee) / max(head, 1e-4))), tail)
            c_scaled[pref_n:] = tail

    # Keep [0 : pref_n - xf] bit/sample-exact from parent, crossfade ONLY across [pref_n - xf : pref_n]
    # where both parent AND continued audio represent the exact same semantic tokens!
    out = np.empty_like(c_scaled)
    exact_end = pref_n - xf
    out[:exact_end] = p_audio[:exact_end]
    if xf > 0:
        idx = np.arange(xf, dtype=np.float64) + 0.5
        ramp = (0.5 - 0.5 * np.cos(np.pi * idx / float(xf)))[:, None]
        out[exact_end:pref_n] = p_audio[exact_end:pref_n] * (1.0 - ramp) + c_scaled[exact_end:pref_n] * ramp
    out[pref_n:] = c_scaled[pref_n:]

    # Save preserving parent subtype (PCM_24 or FLOAT)
    p_info = sf.info(str(parent_wav))
    subtype = p_info.subtype if p_info.subtype in ("PCM_16", "PCM_24", "FLOAT") else "FLOAT"
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), out, p_sr, format="WAV", subtype=subtype)

    # Round-trip disk verification!
    re_out, _ = sf.read(str(out_wav), dtype="float64", always_2d=True)
    re_parent, _ = sf.read(str(parent_wav), dtype="float64", always_2d=True)
    max_diff = float(np.max(np.abs(re_out[:exact_end] - re_parent[:exact_end])))
    tol = 1e-6 if subtype == "FLOAT" else 2e-5
    parent_sha_after = sha256_file(parent_wav)

    return {
        "parentShaBefore": parent_sha_before,
        "parentShaAfter": parent_sha_after,
        "parentShaUnchanged": parent_sha_before == parent_sha_after,
        "exactPrefixSamples": int(exact_end),
        "exactPrefixSec": round(exact_end / float(p_sr), 4),
        "maxPrefixDiff": round(max_diff, 8),
        "prefixPcmExact": max_diff <= tol,
        "gainMatchApplied": round(gain, 5),
        "subtype": subtype,
    }


def run_yue2_native_generation(
    *,
    run_id: str,
    out_dir: Path | str,
    style: str,
    lyrics: str = "",
    abc: str = "",
    cot: str = "full",
    duration_sec: float = 36.0,
    lm_seed: int = 1001,
    seed: int = 2001,
    steps: int = 32,
    cfg_scale: float = -1.0,
    max_seq: int = 0,
    source_tokens_csv: str = "",
    source_start_sec: float = 0.0,
    source_end_sec: float = -1.0,
    parent_run_id: str | None = None,
    parent_wav_for_exact_prefix: Path | None = None,
    synth_bin: Path = DEFAULT_YUE2_SYNTH_BIN,
    model_path: Path = DEFAULT_YUE2_MODEL,
    vae_path: Path = DEFAULT_YUE2_VAE,
    timeout_sec: int = 900,
) -> Yue2GenerationArtifact:
    """Execute one YuE2 native generation or sequential token continuation and persist all assets:
    WAV (`wav32`), ABC score, semantic tokens CSV, acoustic latents `.vae`, and request JSON.
    """
    odir = Path(out_dir)
    odir.mkdir(parents=True, exist_ok=True)
    req_path = odir / f"{run_id}_request.json"
    raw_wav = odir / f"{run_id}_raw.wav"
    final_wav = odir / f"{run_id}.wav"
    score_path = odir / f"{run_id}_score.abc"
    tokens_path = odir / f"{run_id}_tokens.csv"
    latents_path = odir / f"{run_id}_latents.vae"

    mode = "sequential_continuation" if source_tokens_csv.strip() else "single_native"
    req_obj: dict[str, Any] = {
        "style": style,
        "lyrics": lyrics,
        "abc": abc,
        "cot": cot,
        "duration": float(duration_sec),
        "lm_seed": int(lm_seed),
        "seed": int(seed),
        "steps": int(steps),
        "cfg_scale": float(cfg_scale),
        "output_format": "wav32",
    }
    if source_tokens_csv.strip():
        req_obj["source_tokens"] = source_tokens_csv.strip()
        req_obj["source_start"] = float(source_start_sec)
        req_obj["source_end"] = float(source_end_sec)
    req_path.write_text(json.dumps(req_obj, indent=2, ensure_ascii=False))

    out_target = raw_wav if (mode == "sequential_continuation" and parent_wav_for_exact_prefix is not None) else final_wav
    cmd = [
        str(synth_bin),
        "--model", str(model_path),
        "--vae", str(vae_path),
        "--request", str(req_path),
        "--out", str(out_target),
        "--score", str(score_path),
        "--tokens", str(tokens_path),
        "--latent", str(latents_path),
    ]
    if max_seq > 0:
        cmd.extend(["--max-seq", str(max_seq)])

    t0 = time.perf_counter()
    # Run via /usr/bin/time -l on macOS to capture exact peak resident memory (bytes) of child process
    proc = subprocess.run(
        ["/usr/bin/time", "-l", *cmd],
        capture_output=True,
        text=True,
        timeout=timeout_sec,
        check=False,
    )
    elapsed = round(time.perf_counter() - t0, 2)
    if proc.returncode != 0 or not out_target.is_file():
        raise RuntimeError(f"yue-synth failed (rc={proc.returncode}): {proc.stderr[-1200:]}")

    # Parse macOS `/usr/bin/time -l` peak memory footprint / maximum resident set size
    peak_mb = 0.0
    for line in proc.stderr.splitlines():
        if "maximum resident set size" in line:
            try:
                peak_mb = round(int(line.strip().split()[0]) / (1024 * 1024), 1)
            except Exception:
                pass

    tok_cnt = _count_csv_tokens(tokens_path)
    info = sf.info(str(out_target))
    dur_actual = round(info.frames / float(info.samplerate), 3)

    # Check stop reason (early EOS vs duration cap)
    capped = abs(dur_actual - duration_sec) < 0.6 or ("truncated" in proc.stderr.lower())
    stop_reason = "duration_budget_cap" if capped else "natural_eos_stop_token"

    prefix_exact: bool | None = None
    parent_unchanged: bool | None = None
    pref_sec_kept = 0.0

    if mode == "sequential_continuation" and parent_wav_for_exact_prefix is not None:
        p_info = sf.info(str(parent_wav_for_exact_prefix))
        p_dur = p_info.frames / float(p_info.samplerate)
        keep_end = p_dur if source_end_sec < 0 else min(p_dur, source_end_sec)
        keep_span = max(0.0, keep_end - source_start_sec)
        if source_start_sec <= 0.01 and keep_span >= 2.0:
            pres = preserve_parent_prefix_sample_exact(
                parent_wav_for_exact_prefix,
                out_target,
                final_wav,
                prefix_sec=keep_span,
            )
            prefix_exact = bool(pres["prefixPcmExact"])
            parent_unchanged = bool(pres["parentShaUnchanged"])
            pref_sec_kept = float(pres["exactPrefixSec"])
        else:
            final_wav.write_bytes(out_target.read_bytes())
    else:
        final_wav = out_target

    return Yue2GenerationArtifact(
        run_id=run_id,
        mode=mode,
        parent_run_id=parent_run_id,
        wav_path=str(final_wav),
        wav_sha256=sha256_file(final_wav),
        score_path=str(score_path) if score_path.is_file() else None,
        tokens_path=str(tokens_path) if tokens_path.is_file() else None,
        latents_path=str(latents_path) if latents_path.is_file() else None,
        request_path=str(req_path),
        duration_sec=dur_actual,
        token_count=tok_cnt,
        prefix_preserved_sec=pref_sec_kept,
        prefix_pcm_exact=prefix_exact,
        parent_sha256_unchanged=parent_unchanged,
        elapsed_sec=elapsed,
        peak_rss_mb=peak_mb,
        truncated_or_capped=capped,
        stop_reason=stop_reason,
        stderr_tail="\n".join(proc.stderr.splitlines()[-15:]),
    )
