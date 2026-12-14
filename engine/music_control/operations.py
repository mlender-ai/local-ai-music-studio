"""Phase 08 Section 04 — Common Executable Music Control Operations.

Genre-agnostic, zero-hardcoding executable functions operating on `MusicProject`:
  - `import_audio_project`         : Build editable MusicProject from any audio + optional YuE2 artifacts
  - `generate_new_project`         : Native YuE2 full-mix generation into a structured MusicProject
  - `recompose_region`             : Selective region recomposition via upgraded Metal yue-edit
  - `rearrange_preserving_melody`  : Backing rearrangement holding vocals/melody (honestly labeled CONDITIONAL)
  - `edit_phrase_duration`         : Exact phrase breath/rest insertion or beat-locked micro-alignment
  - `continue_naturally`           : Sequential token continuation with sliding context & exact prefix lock
  - `edit_transition_and_fill`     : Beat-locked transition/ensemble entry/drum fill edit (native or original-source)
  - `edit_section_energy`          : Section energy lift/reduction (deterministic stem/mix or guided native retake)
  - `protect_and_verify`           : Root SHA-256 + sample-exact protected-span verification + integrity audit
  - `rollback_version`             : Atomic rollback to any prior approved version

Reuses `engine/yue2_studio/`, `engine/production_intelligence/`, and `engine/dsp/signalsmith_stretch.py`
without duplicating underlying implementations.
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

from engine.production_intelligence.audio_integrity import scan_audio_integrity
from engine.production_intelligence.continuation_engine import (
    DEFAULT_YUE2_EDIT_BIN,
    DEFAULT_YUE2_MODEL,
    DEFAULT_YUE2_SYNTH_BIN,
    DEFAULT_YUE2_VAE,
    preserve_parent_prefix_sample_exact,
    run_yue2_native_generation,
)
from engine.production_intelligence.crossfade_guard import audit_splice_boundaries
from engine.production_intelligence.reference_v2 import validate_yue2_style_prompt
from engine.production_intelligence.rhythm_collision import audit_drum_fill_transition
from engine.production_intelligence.time_alignment import align_segment_pitch_preserving
from engine.yue2_studio.assets import sha256_file
from engine.yue2_studio.protection import (
    DEFAULT_FADE_SAMPLES,
    DEFAULT_VAE_HALO_FRAMES,
    splice_window_preserving_original,
)
from engine.music_control.project import (
    AcousticLatentMap,
    ArrangementSection,
    BeatMap,
    ChordEvent,
    DynamicsPoint,
    InstrumentActivityWindow,
    MelodyEvent,
    MotifSpec,
    MusicProject,
    PhraseSpec,
    ProjectVersionNode,
    SemanticTokenMap,
    SourceAudioMapping,
    SourceAudioSpan,
    TempoMap,
    TempoSegment,
    TokenSpanLink,
    UnsupportedControlError,
    YUE2_FRAME_RATE,
    make_version_id,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMUCS_RUNNER = REPO_ROOT / "engine" / "generation" / "adapters" / "_demucs_runner.py"
DEFAULT_NEURAL_CODEC = Path("/Users/cocteau/.gemini/antigravity/scratch/yue2cpp_edit/build/neural-codec")


def _cosine_ramp(n: int) -> np.ndarray:
    if n <= 0:
        return np.zeros((0,), dtype=np.float64)
    idx = np.arange(n, dtype=np.float64) + 0.5
    return 0.5 - 0.5 * np.cos(np.pi * idx / float(n))


def _analyze_beats_and_dynamics(
    wav_path: Path,
    *,
    bpm_hint: float | None = None,
    beats_per_bar: int = 4,
    bar_chords: list[str] | None = None,
) -> tuple[TempoMap, BeatMap, list[DynamicsPoint], list[ChordEvent], float, int, int]:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    mono = arr.mean(axis=1).astype(np.float32)

    # Beat tracking on downsampled 22.05 kHz for speed & stability
    sr_a = 22050
    y_a = librosa.resample(mono, orig_sr=sr, target_sr=sr_a) if sr != sr_a else mono
    tempo_raw, beat_frames = librosa.beat.beat_track(
        y=y_a, sr=sr_a, start_bpm=float(bpm_hint or 100.0), tightness=100.0
    )
    tempo_est = float(np.asarray(tempo_raw).reshape(-1)[0]) if np.size(tempo_raw) else float(bpm_hint or 100.0)
    if bpm_hint and bpm_hint > 0:
        # Resolve half/double-time ambiguity cleanly toward hint
        cands = [tempo_est * 0.5, tempo_est, tempo_est * 2.0]
        tempo_est = min(cands, key=lambda c: abs(c - bpm_hint))
    bpm = round(float(bpm_hint if (bpm_hint and abs(tempo_est - bpm_hint) > bpm_hint * 0.12) else tempo_est), 3)

    beats_sec = [round(float(t), 5) for t in librosa.frames_to_time(beat_frames, sr=sr_a)]
    if len(beats_sec) < 4:
        beat_sec = 60.0 / max(40.0, bpm)
        beats_sec = [round(i * beat_sec, 5) for i in range(int(dur / beat_sec) + 1)]
        conf = 0.55
    else:
        diffs = np.diff(beats_sec)
        cv = float(np.std(diffs) / (np.mean(diffs) + 1e-6))
        conf = round(max(0.25, min(0.98, 1.0 - cv * 2.5)), 4)

    downbeats_sec = beats_sec[:: max(1, beats_per_bar)]
    if not downbeats_sec:
        downbeats_sec = [0.0]

    # Piecewise TempoMap (check if tempo drifts >1.5% across song)
    segments: list[TempoSegment] = []
    if len(downbeats_sec) >= 4:
        chunk_bars = 8
        for i in range(0, len(downbeats_sec) - 1, chunk_bars):
            j = min(len(downbeats_sec) - 1, i + chunk_bars)
            span_bars = max(1, j - i)
            span_sec = max(downbeats_sec[j] - downbeats_sec[i], 0.25)
            seg_bpm = round((span_bars * beats_per_bar * 60.0) / span_sec, 2)
            segments.append(TempoSegment(downbeats_sec[i], downbeats_sec[j], seg_bpm, f"{beats_per_bar}/4"))
    else:
        segments.append(TempoSegment(0.0, round(dur, 4), bpm, f"{beats_per_bar}/4"))
    bpms = [s.bpm for s in segments]
    is_var = (max(bpms) - min(bpms)) > max(1.5, bpm * 0.015) if len(bpms) >= 2 else False
    tempo_map = TempoMap(nominal_bpm=bpm, segments=segments, is_variable=is_var)
    beat_map = BeatMap(beats_sec=beats_sec, downbeats_sec=downbeats_sec, beats_per_bar=beats_per_bar, confidence=conf)

    # Per-bar dynamics & chord timeline
    dynamics: list[DynamicsPoint] = []
    chords: list[ChordEvent] = []
    chord_cycle = bar_chords or ["N"]
    for idx in range(len(downbeats_sec)):
        t0 = downbeats_sec[idx]
        t1 = downbeats_sec[idx + 1] if idx + 1 < len(downbeats_sec) else dur
        s0 = max(0, min(len(arr), int(round(t0 * sr))))
        s1 = max(s0 + 1, min(len(arr), int(round(t1 * sr))))
        seg = arr[s0:s1]
        rms_db = round(20.0 * math.log10(float(np.sqrt(np.mean(seg ** 2)) + 1e-12)), 2)
        pk_db = round(20.0 * math.log10(float(np.max(np.abs(seg)) + 1e-12)), 2)
        dynamics.append(DynamicsPoint(bar_index=idx + 1, time_sec=round(t0, 4), rms_db=rms_db, peak_db=pk_db))
        chords.append(
            ChordEvent(
                bar_index=idx + 1,
                start_sec=round(t0, 4),
                end_sec=round(t1, 4),
                symbol=chord_cycle[idx % len(chord_cycle)],
                confidence=0.9 if bar_chords else 0.0,
            )
        )
    return tempo_map, beat_map, dynamics, chords, dur, sr, arr.shape[1]


def _extract_melody_events_quick(wav_path: Path, max_sec: float = 90.0) -> list[MelodyEvent]:
    """Fast deterministic pitch-event contour extraction (zero external APIs)."""
    arr, sr = sf.read(str(wav_path), dtype="float32", always_2d=True)
    n = min(len(arr), int(max_sec * sr))
    mono = arr[:n].mean(axis=1)
    hop = 1024
    f0 = librosa.yin(mono, fmin=90.0, fmax=800.0, sr=sr, frame_length=4096, hop_length=hop)
    rms = librosa.feature.rms(y=mono, frame_length=2048, hop_length=hop)[0]
    m = min(len(f0), len(rms))
    f0, rms = f0[:m], rms[:m]
    thr = max(float(np.percentile(rms, 60)) * 0.7, 0.005)
    times = librosa.frames_to_time(np.arange(m), sr=sr, hop_length=hop)
    events: list[MelodyEvent] = []
    in_note = False
    start_t = 0.0
    pitches: list[float] = []
    for t, hz, rv in zip(times, f0, rms):
        voiced = bool(rv > thr and np.isfinite(hz) and 95.0 < hz < 780.0)
        if voiced:
            midi = 69.0 + 12.0 * math.log2(float(hz) / 440.0)
            if not in_note:
                in_note = True
                start_t = float(t)
                pitches = [midi]
            elif abs(midi - float(np.median(pitches))) > 1.25:
                if float(t) - start_t >= 0.08:
                    events.append(MelodyEvent(round(start_t, 4), round(float(t) - start_t, 4), round(float(np.median(pitches)), 2)))
                start_t = float(t)
                pitches = [midi]
            else:
                pitches.append(midi)
        elif in_note:
            if float(t) - start_t >= 0.08 and pitches:
                events.append(MelodyEvent(round(start_t, 4), round(float(t) - start_t, 4), round(float(np.median(pitches)), 2)))
            in_note = False
            pitches = []
    return events[:256]


def _count_csv_tokens(tokens_path: Path | None) -> int:
    if not tokens_path or not tokens_path.is_file():
        return 0
    txt = tokens_path.read_text(encoding="utf-8").strip()
    if not txt:
        return 0
    return len([x for x in txt.replace("\n", ",").split(",") if x.strip()])


def _count_latent_frames(latents_path: Path | None) -> int:
    if not latents_path or not latents_path.is_file():
        return 0
    return latents_path.stat().st_size // (64 * 4)


def import_audio_project(
    *,
    project_dir: Path | str,
    title: str,
    master_wav: Path | str,
    key: str = "C major",
    bpm_hint: float | None = None,
    beats_per_bar: int = 4,
    bar_chords: list[str] | None = None,
    style_prompt: str = "",
    lyrics: str = "",
    abc_path: Path | str | None = None,
    tokens_path: Path | str | None = None,
    latents_path: Path | str | None = None,
    noise_runs: list[list[int]] | None = None,
    stems: dict[str, str] | None = None,
    arrangement_sections: list[dict[str, Any]] | None = None,
    phrases: list[dict[str, Any]] | None = None,
    approval_state: str = "USER_APPROVED",
) -> MusicProject:
    """Import any existing song audio (+ optional YuE2 tokens/latents/stems) into a persistent MusicProject."""
    pdir = Path(project_dir).resolve()
    pdir.mkdir(parents=True, exist_ok=True)
    src_wav = Path(master_wav).resolve()
    if not src_wav.is_file():
        raise FileNotFoundError(f"Master WAV not found: {src_wav}")

    # Preserve immutable copy of root master inside project dir
    root_dir = pdir / "versions" / "v000_root"
    root_dir.mkdir(parents=True, exist_ok=True)
    root_wav = root_dir / "master.wav"
    if not root_wav.is_file() or sha256_file(root_wav) != sha256_file(src_wav):
        shutil.copy2(src_wav, root_wav)
    root_sha = sha256_file(root_wav)

    tok_dst = ""
    n_tok = 0
    if tokens_path and Path(tokens_path).is_file():
        td = root_dir / "semantic_tokens.csv"
        shutil.copy2(tokens_path, td)
        tok_dst = str(td)
        n_tok = _count_csv_tokens(td)

    lat_dst = ""
    n_lat = 0
    if latents_path and Path(latents_path).is_file():
        ld = root_dir / "acoustic_latents.vae"
        shutil.copy2(latents_path, ld)
        lat_dst = str(ld)
        n_lat = _count_latent_frames(ld)

    abc_dst = ""
    if abc_path and Path(abc_path).is_file():
        ad = root_dir / "score.abc"
        shutil.copy2(abc_path, ad)
        abc_dst = str(ad)

    tempo_map, beat_map, dynamics, chords, dur, sr, ch = _analyze_beats_and_dynamics(
        root_wav, bpm_hint=bpm_hint, beats_per_bar=beats_per_bar, bar_chords=bar_chords
    )
    melody_events = _extract_melody_events_quick(root_wav)

    arr_objs: list[ArrangementSection] = []
    if arrangement_sections:
        for i, s in enumerate(arrangement_sections):
            arr_objs.append(
                ArrangementSection(
                    section_id=s.get("section_id", f"sec_{i+1}"),
                    name=s.get("name", f"Section {i+1}"),
                    role=s.get("role", "body"),
                    start_bar=int(s.get("start_bar", 1)),
                    end_bar=int(s.get("end_bar", max(1, len(beat_map.downbeats_sec)))),
                    start_sec=float(s.get("start_sec", 0.0)),
                    end_sec=float(s.get("end_sec", dur)),
                    energy_level=str(s.get("energy_level", "medium")),
                    active_instruments=list(s.get("active_instruments", [])),
                )
            )
    else:
        arr_objs.append(
            ArrangementSection(
                section_id="sec_1",
                name="Full Track",
                role="full_song",
                start_bar=1,
                end_bar=max(1, len(beat_map.downbeats_sec)),
                start_sec=0.0,
                end_sec=round(dur, 4),
                energy_level="medium",
                active_instruments=["full_mix"],
            )
        )

    phr_objs: list[PhraseSpec] = []
    if phrases:
        for i, p in enumerate(phrases):
            phr_objs.append(
                PhraseSpec(
                    phrase_id=p.get("phrase_id", f"phr_{i+1}"),
                    section_id=p.get("section_id", arr_objs[0].section_id),
                    start_sec=float(p["start_sec"]),
                    end_sec=float(p["end_sec"]),
                    start_bar=int(p.get("start_bar", 1)),
                    end_bar=int(p.get("end_bar", 1)),
                    lyric_text=str(p.get("lyric_text", "")),
                    has_vocal=bool(p.get("has_vocal", True)),
                    breathing_tail_sec=float(p.get("breathing_tail_sec", 0.0)),
                )
            )

    # Measure instrument activity if stems are supplied
    inst_act: list[InstrumentActivityWindow] = []
    if stems:
        stem_rms: dict[str, float] = {}
        for name, spath in stems.items():
            if Path(spath).is_file():
                sa, _ = sf.read(str(spath), dtype="float64", always_2d=True)
                stem_rms[name] = round(20.0 * math.log10(float(np.sqrt(np.mean(sa ** 2)) + 1e-12)), 2)
        inst_act.append(InstrumentActivityWindow(0.0, round(dur, 4), stem_rms))

    n_runs = noise_runs if noise_runs is not None else ([[0, 0, n_lat]] if n_lat > 0 else [])
    sem_links = [TokenSpanLink(0.0, round(dur, 6), 0, n_tok, "v000_root")] if n_tok > 0 else []
    src_spans = [SourceAudioSpan(0.0, round(dur, 6), str(root_wav), 0.0, round(dur, 6), protected=True)]

    ver0 = ProjectVersionNode(
        version_id="v000_root",
        parent_version_id=None,
        created_at=time.time(),
        operation="import",
        execution_mode="import",
        master_wav_path=str(root_wav),
        master_wav_sha256=root_sha,
        tokens_path=tok_dst,
        latents_path=lat_dst,
        abc_path=abc_dst,
        noise_runs=n_runs,
        approval_state=approval_state,
        protected_spans_sec=[[0.0, round(dur, 6)]],
        parameters={"sourceOriginalPath": str(src_wav)},
    )

    proj = MusicProject(
        project_id=f"mproj_{uuid.uuid4().hex[:10]}",
        title=title,
        project_dir=str(pdir),
        created_at=time.time(),
        key=key,
        style_prompt=style_prompt,
        lyrics=lyrics,
        abc_path=abc_dst,
        tempo_map=tempo_map,
        beat_map=beat_map,
        chord_timeline=chords,
        melody_events=melody_events,
        motifs=[MotifSpec("motif_main", "primary", 1, min(8, max(1, len(beat_map.downbeats_sec))))],
        phrases=phr_objs,
        instrument_activity=inst_act,
        arrangement=arr_objs,
        dynamics=dynamics,
        semantic_tokens=SemanticTokenMap(tok_dst, YUE2_FRAME_RATE, n_tok, sem_links),
        acoustic_latents=AcousticLatentMap(lat_dst, 64, n_lat, n_runs),
        source_audio=SourceAudioMapping(
            root_master_path=str(root_wav),
            root_master_sha256=root_sha,
            active_master_path=str(root_wav),
            active_master_sha256=root_sha,
            sample_rate=sr,
            channels=ch,
            duration_sec=round(dur, 6),
            stems=dict(stems or {}),
            spans=src_spans,
        ),
        active_version_id="v000_root",
        versions=[ver0],
    )
    proj.save()
    return proj


def generate_new_project(
    *,
    project_dir: Path | str,
    title: str,
    key: str,
    bpm: float,
    style_prompt: str,
    lyrics: str = "",
    abc: str = "",
    cot: str = "full",
    duration_sec: float = 36.0,
    lm_seed: int = 41001,
    noise_seed: int = 42001,
    steps: int = 32,
    cfg_scale: float = 1.35,
    bar_chords: list[str] | None = None,
    synth_bin: Path = DEFAULT_YUE2_SYNTH_BIN,
    model_path: Path = DEFAULT_YUE2_MODEL,
    vae_path: Path = DEFAULT_YUE2_VAE,
) -> MusicProject:
    """Generate a new song via YuE2 Native Full-Mix Generation and wrap into an editable MusicProject."""
    prompt_check = validate_yue2_style_prompt(style_prompt)
    if not prompt_check["safeForYue2"]:
        raise ValueError(f"Unsafe YuE2 style prompt (negative timbre trap): {prompt_check['issues']}")
    # Guard against the silent ABC drop bug discovered in Phase 08 Section 02!
    eff_cot = "full" if (abc.strip() and cot == "off") else cot

    pdir = Path(project_dir).resolve()
    gen_dir = pdir / "generation_root"
    gen_dir.mkdir(parents=True, exist_ok=True)
    art = run_yue2_native_generation(
        run_id=f"gen_{lm_seed}",
        out_dir=gen_dir,
        style=style_prompt,
        lyrics=lyrics,
        abc=abc,
        cot=eff_cot,
        duration_sec=duration_sec,
        lm_seed=lm_seed,
        seed=noise_seed,
        steps=steps,
        cfg_scale=cfg_scale,
        synth_bin=synth_bin,
        model_path=model_path,
        vae_path=vae_path,
    )
    # Apply pure linear headroom safety trim if raw float32 YuE2 output exceeds -1.0 dBFS (0.89125)
    # (prevents UNINTENTIONAL_CLIPPING caught during Phase 08 TEST D while keeping zero nonlinear distortion!)
    root_wav_in = Path(art.wav_path)
    raw_arr, raw_sr = sf.read(str(root_wav_in), dtype="float64", always_2d=True)
    raw_pk = float(np.max(np.abs(raw_arr)))
    lin_gain = 1.0
    if raw_pk > 0.89125:
        lin_gain = round(0.89125 / raw_pk, 6)
        trimmed_wav = gen_dir / f"gen_{lm_seed}_headroom.wav"
        sf.write(str(trimmed_wav), raw_arr * lin_gain, raw_sr, format="WAV", subtype="FLOAT")
        root_wav_in = trimmed_wav

    proj = import_audio_project(
        project_dir=pdir,
        title=title,
        master_wav=root_wav_in,
        key=key,
        bpm_hint=bpm,
        bar_chords=bar_chords,
        style_prompt=style_prompt,
        lyrics=lyrics,
        abc_path=art.score_path,
        tokens_path=art.tokens_path,
        latents_path=art.latents_path,
        noise_runs=[[int(noise_seed), 0, int(art.token_count)]],
        approval_state="MUSICAL_QUALITY_UNVERIFIED",
    )
    proj.metadata["rootLinearHeadroomGain"] = lin_gain
    proj.versions[0].operation = "generate_new_project"
    proj.versions[0].execution_mode = "stochastic_generation"
    proj.versions[0].parameters.update(
        {"lm_seed": lm_seed, "noise_seed": noise_seed, "cfg_scale": cfg_scale, "cot": eff_cot, "steps": steps, "rootLinearHeadroomGain": lin_gain}
    )
    proj.versions[0].audit_summary = {"generationElapsedSec": art.elapsed_sec, "stopReason": art.stop_reason, "rawPeakBeforeHeadroomTrim": round(raw_pk, 4)}
    proj.save()
    return proj


def _ensure_latents(project: MusicProject, neural_codec: Path = DEFAULT_NEURAL_CODEC, vae_path: Path = DEFAULT_YUE2_VAE) -> tuple[str, list[list[int]]]:
    if project.acoustic_latents.available():
        return project.acoustic_latents.latents_path, project.acoustic_latents.noise_runs
    if not neural_codec.is_file() or not vae_path.is_file():
        raise UnsupportedControlError("Acoustic latents missing and neural-codec encoder unavailable.")
    out_lat = Path(project.project_dir) / "encoded_root_latents.vae"
    res = subprocess.run(
        [str(neural_codec), "--vae", str(vae_path), "--encode", "-i", project.source_audio.active_master_path, "-o", str(out_lat)],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0 or not out_lat.is_file():
        raise RuntimeError(f"neural-codec encode failed: {res.stderr[-800:]}")
    n_lat = _count_latent_frames(out_lat)
    project.acoustic_latents = AcousticLatentMap(str(out_lat), 64, n_lat, [[0, 0, n_lat]])
    return str(out_lat), [[0, 0, n_lat]]


def recompose_region(
    project: MusicProject,
    *,
    start_sec: float | None = None,
    end_sec: float | None = None,
    start_bar: int | None = None,
    end_bar: int | None = None,
    style_override: str | None = None,
    lyrics_override: str | None = None,
    abc_override: str | None = None,
    cfg_mode: str = "score_contrastive",
    cfg_scale: float = 1.45,
    ar_context_limit: int = 375,  # 15s default inertia-breaking context window
    beat_align_join: bool = True,
    max_join_delta_beats: float = 1.0,
    join_step_beats: float = 0.5,
    lock_exact_duration: bool = False,
    lm_seed: int = 700101,
    noise_seed: int | None = None,
    steps: int = 28,
    margin: int = 12,
    window: int = 750,
    yue_edit_bin: Path = DEFAULT_YUE2_EDIT_BIN,
    model_path: Path = DEFAULT_YUE2_MODEL,
    vae_path: Path = DEFAULT_YUE2_VAE,
) -> dict[str, Any]:
    """Selective region recomposition using upgraded Metal yue-edit (CFG score modes + sliding context + beat-locked joins)."""
    if not project.semantic_tokens.available():
        raise UnsupportedControlError(
            "recompose_region requires YuE2 semantic tokens for the project; none are attached."
        )
    if not yue_edit_bin.is_file():
        raise UnsupportedControlError(f"yue-edit Metal binary not found at {yue_edit_bin}")

    mapper = project.mapper
    if start_sec is None and start_bar is not None:
        c0 = mapper.bar_beat_to_coords(start_bar, 1.0)
        c1 = mapper.bar_beat_to_coords((end_bar or start_bar) + 1, 1.0)
    elif start_sec is not None and end_sec is not None:
        c0 = mapper.project_sec_to_coords(start_sec)
        c1 = mapper.project_sec_to_coords(end_sec)
    else:
        raise ValueError("Provide either (start_sec, end_sec) or (start_bar, end_bar).")

    start_f = c0.token_frame
    stop_f = max(start_f + 4, c1.token_frame)
    orig_dur_frames = stop_f - start_f

    lat_path, noise_runs = _ensure_latents(project, vae_path=vae_path)
    # Trim or reconcile token vs latent length if off by 1 frame
    n_tok = project.semantic_tokens.total_frames
    n_lat = _count_latent_frames(Path(lat_path))
    n_common = min(n_tok, n_lat)
    stop_f = min(stop_f, n_common)
    if stop_f <= start_f:
        raise ValueError(f"Invalid frame span [{start_f}, {stop_f}) for n_common={n_common}")

    use_style = style_override if style_override is not None else project.style_prompt
    if use_style:
        pc = validate_yue2_style_prompt(use_style)
        if not pc["safeForYue2"]:
            raise ValueError(f"Unsafe style_override: {pc['issues']}")
    use_lyrics = lyrics_override if lyrics_override is not None else project.lyrics
    orig_abc = Path(project.abc_path).read_text(encoding="utf-8") if (project.abc_path and Path(project.abc_path).is_file()) else ""
    use_abc = abc_override if abc_override is not None else orig_abc

    ver_id = make_version_id("recomp")
    ver_dir = Path(project.project_dir) / "versions" / ver_id
    ver_dir.mkdir(parents=True, exist_ok=True)
    new_abc_path = ver_dir / "score.abc"
    if use_abc:
        new_abc_path.write_text(use_abc, encoding="utf-8")

    # Normalize noise_runs to n_common
    eff_runs = noise_runs if sum(r[2] for r in noise_runs) == n_common else [[0, 0, n_common]]
    # Ensure tokens CSV & latents file have exact equal frame count n_common
    tok_src = Path(project.semantic_tokens.tokens_path)
    lat_src = Path(lat_path)
    if n_tok != n_lat:
        toks = [x.strip() for x in tok_src.read_text(encoding="utf-8").strip().replace("\n", ",").split(",") if x.strip()][:n_common]
        tok_src = ver_dir / "aligned_old_tokens.csv"
        tok_src.write_text(",".join(toks) + "\n", encoding="utf-8")
        lat_arr = np.fromfile(lat_src, dtype=np.float32).reshape(-1, 64)[:n_common]
        lat_src = ver_dir / "aligned_old_latents.vae"
        lat_arr.tofile(lat_src)

    new_tokens_path = ver_dir / "semantic_tokens.csv"
    new_latents_path = ver_dir / "acoustic_latents.vae"
    window_wav_path = ver_dir / "decoded_window.wav"
    yue_report_path = ver_dir / "yue_edit_report.json"
    spec_path = ver_dir / "yue_edit_spec.json"

    allowed_counts: list[int] = []
    if lock_exact_duration:
        search_width = 0
    elif beat_align_join:
        allowed_counts = mapper.beat_aligned_frame_counts(
            orig_dur_frames, at_sec=c0.project_sec, max_delta_beats=max_join_delta_beats, step_beats=join_step_beats
        )
        search_width = max(1, max(abs(c - orig_dur_frames) for c in allowed_counts)) if allowed_counts else 0
    else:
        search_width = min(50, max(1, orig_dur_frames // 3))

    spec: dict[str, Any] = {
        "op": "retake",
        "style": use_style,
        "lyrics": use_lyrics,
        "abc": use_abc,
        "cot": "full" if use_abc else "off",
        "cfg_mode": cfg_mode,
        "orig_style": project.style_prompt,
        "orig_lyrics": project.lyrics,
        "orig_abc": orig_abc,
        "orig_cot": "full" if orig_abc else "off",
        "ar_context_limit": int(max(0, ar_context_limit)),
        "old_tokens_path": str(tok_src),
        "old_latents_path": str(lat_src),
        "noise_runs": eff_runs,
        "start": int(start_f),
        "stop": int(stop_f),
        "target_length": int(orig_dur_frames),
        "search_width": int(search_width),
        "join_frames": 75,
        "join_step": 1,
        "lm_seed": int(lm_seed),
        "noise_seed": int(noise_seed if noise_seed is not None else lm_seed),
        "steps": int(steps),
        "cfg_scale": float(cfg_scale),
        "margin": int(margin),
        "window": int(window),
        "score_natural": True,
        "decode_window_only": True,
        "out_tokens_path": str(new_tokens_path),
        "out_latents_path": str(new_latents_path),
        "out_window_wav_path": str(window_wav_path),
        "out_report_path": str(yue_report_path),
    }
    if allowed_counts and not lock_exact_duration:
        spec["allowed_counts"] = allowed_counts
    spec_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    t0 = time.perf_counter()
    res = subprocess.run(
        [str(yue_edit_bin), "--model", str(model_path), "--vae", str(vae_path), "--spec", str(spec_path), "--max-seq", "16384"],
        capture_output=True, text=True, check=False,
    )
    elapsed = round(time.perf_counter() - t0, 3)
    if res.returncode != 0 or not yue_report_path.is_file():
        raise RuntimeError(f"yue-edit failed ({res.returncode}): {res.stderr[-1500:]}")
    yue_rep = json.loads(yue_report_path.read_text(encoding="utf-8"))

    parent_ver = project.active_version()
    out_wav = ver_dir / "master.wav"
    needs_gain_match = abs(float(project.metadata.get("rootLinearHeadroomGain", 1.0)) - 1.0) > 1e-4
    prot = splice_window_preserving_original(
        parent_ver.master_wav_path,
        window_wav_path,
        out_wav,
        decode_low_frame=int(yue_rep["decode_low_frame"]),
        total_new_frames=int(yue_rep["total_new_frames"]),
        changed_start_frame=int(yue_rep["changed_start_frame"]),
        changed_stop_frame=int(yue_rep["changed_stop_frame"]),
        region_start_frame=start_f,
        region_stop_frame=stop_f,
        chosen_frames=int(yue_rep["chosen_frames"]),
        vae_halo_frames=int(yue_rep.get("vae_halo_frames", DEFAULT_VAE_HALO_FRAMES)),
        fade_samples=DEFAULT_FADE_SAMPLES,
        expected_original_sha256=parent_ver.master_wav_sha256,
        match_legacy_window_gain=needs_gain_match,
    )

    chosen = int(yue_rep["chosen_frames"])
    delta_sec = (chosen - orig_dur_frames) / float(YUE2_FRAME_RATE)
    mapper.shift_coordinates_after_delta(c1.project_sec, delta_sec)
    out_info = sf.info(str(out_wav))
    project.source_audio.active_master_path = str(out_wav)
    project.source_audio.active_master_sha256 = prot.out_wav_sha256
    project.source_audio.duration_sec = round(out_info.duration, 6)
    project.semantic_tokens.tokens_path = str(new_tokens_path)
    project.semantic_tokens.total_frames = int(yue_rep["total_new_frames"])
    project.acoustic_latents.latents_path = str(new_latents_path)
    project.acoustic_latents.total_frames = int(yue_rep["total_new_frames"])
    project.acoustic_latents.noise_runs = yue_rep["new_noise_runs"]
    if use_abc:
        project.abc_path = str(new_abc_path)

    ver_node = ProjectVersionNode(
        version_id=ver_id,
        parent_version_id=parent_ver.version_id,
        created_at=time.time(),
        operation="recompose_region",
        execution_mode="stochastic_generation",
        master_wav_path=str(out_wav),
        master_wav_sha256=prot.out_wav_sha256,
        tokens_path=str(new_tokens_path),
        latents_path=str(new_latents_path),
        abc_path=str(new_abc_path) if use_abc else project.abc_path,
        noise_runs=yue_rep["new_noise_runs"],
        approval_state="MUSICAL_QUALITY_UNVERIFIED",
        protected_spans_sec=[[0.0, prot.protected_prefix_sec], [prot.protected_suffix_start_sec, round(out_info.duration, 6)]],
        parameters={
            "startFrame": start_f,
            "stopFrame": stop_f,
            "chosenFrames": chosen,
            "cfgMode": yue_rep.get("cfg_mode", cfg_mode),
            "cfgScale": cfg_scale,
            "arContextLimit": ar_context_limit,
            "beatAlignedJoin": bool(allowed_counts),
            "lmSeed": lm_seed,
        },
        audit_summary={
            "elapsedSec": elapsed,
            "yueEditReport": yue_rep,
            "protectionReport": prot.to_dict(),
        },
    )
    project.versions.append(ver_node)
    project.active_version_id = ver_id
    project.save()
    return {
        "versionId": ver_id,
        "masterWav": str(out_wav),
        "controlCapability": "CONDITIONAL",
        "executionMode": "stochastic_generation",
        "elapsedSec": elapsed,
        "yueEditReport": yue_rep,
        "protection": prot.to_dict(),
    }


def edit_phrase_duration(
    project: MusicProject,
    *,
    insert_at_sec: float | None = None,
    insert_at_bar: int | None = None,
    insert_at_beat: float = 1.0,
    rest_duration_sec: float = 0.0,
    rest_beats: float | None = None,
    ambience_donor_sec: float | None = None,
    ambience_gain: float = 0.50,
    highpass_hz: float = 140.0,
    crossfade_ms: float = 45.0,
    post_lowend_swell_ms: float = 160.0,
) -> dict[str, Any]:
    """Deterministic, zero-click phrase rest/breathing insertion preserving 100% original audio on both sides.

    Uses natural clean room/instrument shimmer from the SAME song (never synthetic reverb or dead-zero chop)
    and guarantees sample-exact preservation outside `[insert_at_sec - fade, insert_at_sec + rest + fade]`.
    """
    mapper = project.mapper
    if insert_at_sec is None and insert_at_bar is not None:
        c = mapper.bar_beat_to_coords(insert_at_bar, insert_at_beat)
        pivot_sec = c.project_sec
    elif insert_at_sec is not None:
        pivot_sec = float(insert_at_sec)
    else:
        raise ValueError("Provide either insert_at_sec or insert_at_bar.")

    bpm = max(40.0, project.tempo_map.bpm_at(pivot_sec))
    if rest_beats is not None and rest_beats > 0:
        rest_sec = float(rest_beats) * (60.0 / bpm)
    else:
        rest_sec = float(rest_duration_sec)
    if rest_sec <= 0.02:
        raise ValueError("rest_duration_sec / rest_beats must be > 0.02s.")

    parent_ver = project.active_version()
    arr, sr = sf.read(parent_ver.master_wav_path, dtype="float64", always_2d=True)
    p_info = sf.info(parent_ver.master_wav_path)
    subtype = p_info.subtype if p_info.subtype in ("PCM_16", "PCM_24", "FLOAT") else "PCM_24"

    split_idx = max(int(0.2 * sr), min(len(arr) - int(0.2 * sr), int(round(pivot_sec * sr))))
    rest_n = int(round(rest_sec * sr))
    xf = max(256, min(int(round(crossfade_ms * 1e-3 * sr)), rest_n // 3, split_idx // 4))

    # Build natural same-song quiet ambience bed (high-passed so no low-end kick/bass boom intrudes)
    bed = np.zeros((rest_n + 2 * xf, arr.shape[1]), dtype=np.float64)
    if ambience_donor_sec is not None:
        d0 = max(0, min(len(arr) - len(bed), int(round(ambience_donor_sec * sr))))
        raw_bed = arr[d0 : d0 + len(bed)].copy()
    else:
        # Use quietest local 250ms grain immediately preceding split, symmetrically crossfaded
        pre_len = min(len(bed), max(int(0.25 * sr), split_idx))
        raw_slice = arr[split_idx - pre_len : split_idx].copy()
        if len(raw_slice) < len(bed):
            reps = int(math.ceil(len(bed) / max(1, len(raw_slice))))
            mirror = np.concatenate([raw_slice, raw_slice[::-1]], axis=0)
            raw_bed = np.tile(mirror, (reps, 1))[: len(bed)]
        else:
            raw_bed = raw_slice[: len(bed)]

    if highpass_hz > 20.0:
        sos = signal.butter(2, highpass_hz, btype="highpass", fs=sr, output="sos")
        raw_bed = signal.sosfiltfilt(sos, raw_bed, axis=0)
    decay = np.linspace(1.0, 0.55, len(raw_bed), dtype=np.float64)[:, None]
    bed = raw_bed * float(ambience_gain) * decay

    prefix = arr[:split_idx]
    suffix = arr[split_idx:].copy()
    if post_lowend_swell_ms > 10.0 and len(suffix) > int(0.25 * sr):
        sw_n = min(len(suffix), int(round(post_lowend_swell_ms * 1e-3 * sr)))
        sos_lp = signal.butter(2, 220.0, btype="lowpass", fs=sr, output="sos")
        low_s = signal.sosfiltfilt(sos_lp, suffix[:sw_n], axis=0)
        hi_s = suffix[:sw_n] - low_s
        sw = (0.35 + 0.65 * _cosine_ramp(sw_n))[:, None]
        suffix[:sw_n] = hi_s + low_s * sw

    # Assemble: [prefix[:-xf]] + [xf blend prefix->bed] + [bed middle] + [xf blend bed->suffix] + [suffix[xf:]]
    r_up = _cosine_ramp(xf)[:, None]
    r_dn = 1.0 - r_up
    out_len = len(prefix) + rest_n + len(suffix)
    out = np.zeros((out_len, arr.shape[1]), dtype=np.float64)
    p_exact_end = split_idx - xf
    out[:p_exact_end] = prefix[:p_exact_end]
    out[p_exact_end:split_idx] = prefix[p_exact_end:] * r_dn + bed[:xf] * r_up
    out[split_idx : split_idx + rest_n] = bed[xf : xf + rest_n]
    s_blend_start = split_idx + rest_n
    out[s_blend_start : s_blend_start + xf] = bed[xf + rest_n : 2 * xf + rest_n] * r_dn + suffix[:xf] * r_up
    out[s_blend_start + xf :] = suffix[xf:]

    ver_id = make_version_id("phr")
    ver_dir = Path(project.project_dir) / "versions" / ver_id
    ver_dir.mkdir(parents=True, exist_ok=True)
    out_wav = ver_dir / "master.wav"
    sf.write(str(out_wav), out, sr, format="WAV", subtype=subtype)

    # Disk round-trip sample-exact verification on untouched prefix & untouched tail!
    re_out, _ = sf.read(str(out_wav), dtype="float64", always_2d=True)
    re_par, _ = sf.read(parent_ver.master_wav_path, dtype="float64", always_2d=True)
    tol = 1e-6 if subtype == "FLOAT" else 2e-5
    pref_diff = float(np.max(np.abs(re_out[:p_exact_end] - re_par[:p_exact_end])))
    suf_orig_start = split_idx + max(xf, int(round(post_lowend_swell_ms * 1e-3 * sr)))
    suf_new_start = suf_orig_start + rest_n
    suf_diff = float(np.max(np.abs(re_out[suf_new_start:] - re_par[suf_orig_start:]))) if suf_orig_start < len(re_par) else 0.0

    splice_audit = audit_splice_boundaries(re_out, sr, [p_exact_end, split_idx, s_blend_start])
    integ = scan_audio_integrity(re_out, sr)
    out_sha = sha256_file(out_wav)

    mapper.shift_coordinates_after_delta(pivot_sec, rest_sec)
    project.source_audio.active_master_path = str(out_wav)
    project.source_audio.active_master_sha256 = out_sha
    project.source_audio.duration_sec = round(len(re_out) / float(sr), 6)

    ver_node = ProjectVersionNode(
        version_id=ver_id,
        parent_version_id=parent_ver.version_id,
        created_at=time.time(),
        operation="edit_phrase_duration",
        execution_mode="deterministic_edit",
        master_wav_path=str(out_wav),
        master_wav_sha256=out_sha,
        tokens_path=parent_ver.tokens_path,
        latents_path=parent_ver.latents_path,
        abc_path=parent_ver.abc_path,
        noise_runs=parent_ver.noise_runs,
        approval_state="MUSICAL_QUALITY_UNVERIFIED",
        protected_spans_sec=[[0.0, round(p_exact_end / float(sr), 6)], [round(suf_new_start / float(sr), 6), round(len(re_out) / float(sr), 6)]],
        parameters={"pivotSec": round(pivot_sec, 4), "restSec": round(rest_sec, 4), "ambienceGain": ambience_gain},
        audit_summary={
            "prefixExact": pref_diff <= tol,
            "suffixExact": suf_diff <= tol,
            "prefixMaxDiff": round(pref_diff, 8),
            "suffixMaxDiff": round(suf_diff, 8),
            "audioIntegrity": integ["verdict"],
            "spliceVerdict": splice_audit["verdict"],
        },
    )
    project.versions.append(ver_node)
    project.active_version_id = ver_id
    project.save()
    return {
        "versionId": ver_id,
        "masterWav": str(out_wav),
        "controlCapability": "EXACT",
        "executionMode": "deterministic_edit",
        "insertedRestSec": round(rest_sec, 4),
        "prefixExact": pref_diff <= tol,
        "suffixExact": suf_diff <= tol,
        "spliceAudit": splice_audit,
        "audioIntegrity": integ,
    }


def edit_transition_and_fill(
    project: MusicProject,
    *,
    transition_sec: float | None = None,
    transition_bar: int | None = None,
    mode: str = "original_fill_insert",  # "original_fill_insert" | "native_retake_fill"
    rest_before_fill_beats: float = 2.0,
    donor_fill_wav: Path | str | None = None,
    donor_fill_start_sec: float = 0.0,
    donor_fill_end_sec: float = 0.0,
    ambience_donor_sec: float | None = None,
    ambience_gain: float = 0.48,
    crossfade_ms: float = 40.0,
    # For native_retake_fill mode:
    retake_bars: int = 2,
    style_override: str | None = None,
    lm_seed: int = 710101,
) -> dict[str, Any]:
    """Modify section transition, breathing rest, ensemble entry, and drum fill cleanly."""
    mapper = project.mapper
    if transition_sec is None and transition_bar is not None:
        t_sec = mapper.bar_beat_to_coords(transition_bar, 1.0).project_sec
    elif transition_sec is not None:
        t_sec = float(transition_sec)
    else:
        raise ValueError("Provide transition_sec or transition_bar.")

    if mode == "native_retake_fill":
        c0 = mapper.project_sec_to_coords(t_sec)
        b_start = max(1, c0.bar_index)
        return recompose_region(
            project,
            start_bar=b_start,
            end_bar=b_start + max(1, retake_bars) - 1,
            style_override=style_override or (project.style_prompt + " Crisp expressive live drum fill launching into full ensemble crash."),
            cfg_mode="score_guided",
            cfg_scale=1.5,
            ar_context_limit=300,
            beat_align_join=True,
            lm_seed=lm_seed,
        )

    if mode != "original_fill_insert":
        raise ValueError(f"Unknown transition mode: {mode}")

    parent_ver = project.active_version()
    arr, sr = sf.read(parent_ver.master_wav_path, dtype="float64", always_2d=True)
    p_info = sf.info(parent_ver.master_wav_path)
    subtype = p_info.subtype if p_info.subtype in ("PCM_16", "PCM_24", "FLOAT") else "PCM_24"
    bpm = max(40.0, project.tempo_map.bpm_at(t_sec))
    rest_sec = max(0.0, float(rest_before_fill_beats) * (60.0 / bpm))

    # Extract donor fill audio (from same song or supplied donor WAV)
    fill_src_path = Path(donor_fill_wav) if donor_fill_wav else Path(parent_ver.master_wav_path)
    fill_src, fill_sr = sf.read(str(fill_src_path), dtype="float64", always_2d=True)
    if fill_sr != sr:
        g = math.gcd(fill_sr, sr)
        fill_src = np.stack([signal.resample_poly(fill_src[:, c], sr // g, fill_sr // g) for c in range(fill_src.shape[1])], axis=1)
    if donor_fill_end_sec > donor_fill_start_sec:
        f0 = max(0, int(round(donor_fill_start_sec * sr)))
        f1 = min(len(fill_src), int(round(donor_fill_end_sec * sr)))
        fill_clip = fill_src[f0:f1].copy()
    else:
        fill_clip = np.zeros((0, arr.shape[1]), dtype=np.float64)

    split_idx = max(int(0.2 * sr), min(len(arr) - int(0.2 * sr), int(round(t_sec * sr))))
    rest_n = int(round(rest_sec * sr))
    xf = max(256, min(int(round(crossfade_ms * 1e-3 * sr)), split_idx // 4))
    r_up = _cosine_ramp(xf)[:, None]
    r_dn = 1.0 - r_up

    # Build optional quiet breath segment
    pieces: list[np.ndarray] = []
    p_exact_end = split_idx - xf
    prefix = arr[:split_idx]
    suffix = arr[split_idx:]

    # Smooth ambience bed for breath
    inserted_n = rest_n + len(fill_clip)
    if rest_n > 0:
        bed_len = rest_n + 2 * xf
        if ambience_donor_sec is not None:
            d0 = max(0, min(len(arr) - bed_len, int(round(ambience_donor_sec * sr))))
            raw_bed = arr[d0 : d0 + bed_len].copy()
        else:
            pre_len = min(bed_len, max(int(0.25 * sr), split_idx))
            raw_slice = arr[split_idx - pre_len : split_idx].copy()
            mirror = np.concatenate([raw_slice, raw_slice[::-1]], axis=0)
            raw_bed = np.tile(mirror, (int(math.ceil(bed_len / max(1, len(mirror)))), 1))[:bed_len]
        sos = signal.butter(2, 140.0, btype="highpass", fs=sr, output="sos")
        raw_bed = signal.sosfiltfilt(sos, raw_bed, axis=0) * float(ambience_gain)
        raw_bed *= np.linspace(1.0, 0.52, bed_len, dtype=np.float64)[:, None]

        mid_block = np.zeros((rest_n + len(fill_clip) + 2 * xf, arr.shape[1]), dtype=np.float64)
        mid_block[: xf + rest_n] = raw_bed[: xf + rest_n]
        if len(fill_clip) > 0:
            # Blend breath tail into fill onset smoothly
            fb = min(xf, len(fill_clip) // 2)
            fr_up = _cosine_ramp(fb)[:, None]
            fr_dn = 1.0 - fr_up
            fill_pos = xf + rest_n
            mid_block[fill_pos : fill_pos + fb] = raw_bed[xf + rest_n : xf + rest_n + fb] * fr_dn + fill_clip[:fb] * fr_up
            mid_block[fill_pos + fb : fill_pos + len(fill_clip)] = fill_clip[fb:]
            # Keep last xf samples of fill for outgoing blend into suffix
            tail_pad = fill_clip[-xf:] if len(fill_clip) >= xf else np.pad(fill_clip, ((0, xf - len(fill_clip)), (0, 0)))
            mid_block[fill_pos + len(fill_clip) : fill_pos + len(fill_clip) + xf] = tail_pad
        else:
            mid_block[xf + rest_n : 2 * xf + rest_n] = raw_bed[xf + rest_n : 2 * xf + rest_n]
    else:
        if len(fill_clip) < 2 * xf:
            raise ValueError("Provide either rest_before_fill_beats > 0 or donor_fill longer than 2*crossfade.")
        mid_block = np.pad(fill_clip, ((xf, xf), (0, 0)), mode="edge")

    out_len = len(prefix) + inserted_n + len(suffix)
    out = np.zeros((out_len, arr.shape[1]), dtype=np.float64)
    out[:p_exact_end] = prefix[:p_exact_end]
    out[p_exact_end:split_idx] = prefix[p_exact_end:] * r_dn + mid_block[:xf] * r_up
    out[split_idx : split_idx + inserted_n] = mid_block[xf : xf + inserted_n]
    s_start = split_idx + inserted_n
    out[s_start : s_start + xf] = mid_block[xf + inserted_n : 2 * xf + inserted_n] * r_dn + suffix[:xf] * r_up
    out[s_start + xf :] = suffix[xf:]

    ver_id = make_version_id("trans")
    ver_dir = Path(project.project_dir) / "versions" / ver_id
    ver_dir.mkdir(parents=True, exist_ok=True)
    out_wav = ver_dir / "master.wav"
    sf.write(str(out_wav), out, sr, format="WAV", subtype=subtype)

    re_out, _ = sf.read(str(out_wav), dtype="float64", always_2d=True)
    re_par, _ = sf.read(parent_ver.master_wav_path, dtype="float64", always_2d=True)
    tol = 1e-6 if subtype == "FLOAT" else 2e-5
    pref_diff = float(np.max(np.abs(re_out[:p_exact_end] - re_par[:p_exact_end])))
    suf_diff = float(np.max(np.abs(re_out[s_start + xf :] - re_par[split_idx + xf :])))

    fill_audit = None
    f_start_i = split_idx + rest_n
    f_end_i = s_start
    f_dur = f_end_i - f_start_i
    if f_dur > int(0.4 * sr) and f_start_i >= f_dur and (f_end_i + f_dur) <= len(re_out):
        fill_audit = audit_drum_fill_transition(
            re_out, sr, fill_start_sample=f_start_i, fill_end_sample=f_end_i
        )
    integ = scan_audio_integrity(re_out, sr)
    splice_audit = audit_splice_boundaries(re_out, sr, [p_exact_end, split_idx + rest_n, s_start])
    out_sha = sha256_file(out_wav)

    delta_sec = inserted_n / float(sr)
    mapper.shift_coordinates_after_delta(t_sec, delta_sec)
    project.source_audio.active_master_path = str(out_wav)
    project.source_audio.active_master_sha256 = out_sha
    project.source_audio.duration_sec = round(len(re_out) / float(sr), 6)

    ver_node = ProjectVersionNode(
        version_id=ver_id,
        parent_version_id=parent_ver.version_id,
        created_at=time.time(),
        operation="edit_transition_and_fill",
        execution_mode="deterministic_edit",
        master_wav_path=str(out_wav),
        master_wav_sha256=out_sha,
        tokens_path=parent_ver.tokens_path,
        latents_path=parent_ver.latents_path,
        abc_path=parent_ver.abc_path,
        noise_runs=parent_ver.noise_runs,
        approval_state="MUSICAL_QUALITY_UNVERIFIED",
        protected_spans_sec=[[0.0, round(p_exact_end / float(sr), 6)], [round((s_start + xf) / float(sr), 6), round(len(re_out) / float(sr), 6)]],
        parameters={
            "mode": mode,
            "transitionSec": round(t_sec, 4),
            "restBeforeFillSec": round(rest_sec, 4),
            "fillDurationSec": round(len(fill_clip) / float(sr), 4),
        },
        audit_summary={
            "prefixExact": pref_diff <= tol,
            "suffixExact": suf_diff <= tol,
            "fillAudit": fill_audit,
            "audioIntegrity": integ["verdict"],
            "spliceVerdict": splice_audit["verdict"],
        },
    )
    project.versions.append(ver_node)
    project.active_version_id = ver_id
    project.save()
    return {
        "versionId": ver_id,
        "masterWav": str(out_wav),
        "controlCapability": "EXACT",
        "executionMode": "deterministic_edit",
        "insertedTotalSec": round(delta_sec, 4),
        "prefixExact": pref_diff <= tol,
        "suffixExact": suf_diff <= tol,
        "fillAudit": fill_audit,
        "spliceAudit": splice_audit,
        "audioIntegrity": integ,
    }


def continue_naturally(
    project: MusicProject,
    *,
    anchor_end_sec: float | None = None,
    context_window_sec: float | None = None,
    target_total_duration_sec: float = 48.0,
    style_override: str | None = None,
    lyrics_override: str | None = None,
    abc_override: str | None = None,
    cot: str = "full",
    lm_seed: int = 81001,
    noise_seed: int = 82001,
    steps: int = 32,
    cfg_scale: float = 1.45,
    synth_bin: Path = DEFAULT_YUE2_SYNTH_BIN,
    model_path: Path = DEFAULT_YUE2_MODEL,
    vae_path: Path = DEFAULT_YUE2_VAE,
) -> dict[str, Any]:
    """Sequential musical continuation preserving the approved parent prefix sample-exact."""
    if not project.semantic_tokens.available():
        raise UnsupportedControlError("continue_naturally requires YuE2 semantic tokens on the active project.")

    parent_ver = project.active_version()
    tok_csv = Path(project.semantic_tokens.tokens_path).read_text(encoding="utf-8").strip()
    end_s = float(anchor_end_sec if anchor_end_sec is not None else project.source_audio.duration_sec)
    end_s = min(end_s, project.semantic_tokens.total_frames / float(YUE2_FRAME_RATE))
    start_s = max(0.0, end_s - float(context_window_sec)) if (context_window_sec and context_window_sec > 0) else 0.0

    use_style = style_override if style_override is not None else project.style_prompt
    if use_style:
        pc = validate_yue2_style_prompt(use_style)
        if not pc["safeForYue2"]:
            raise ValueError(f"Unsafe style prompt: {pc['issues']}")
    use_lyrics = lyrics_override if lyrics_override is not None else project.lyrics
    use_abc = abc_override if abc_override is not None else ""
    eff_cot = "full" if (use_abc.strip() and cot == "off") else cot

    ver_id = make_version_id("cont")
    ver_dir = Path(project.project_dir) / "versions" / ver_id
    ver_dir.mkdir(parents=True, exist_ok=True)

    # Duration of generated clip covers [start_s .. target_total_duration_sec]
    gen_dur = max(12.0, float(target_total_duration_sec) - start_s)
    art = run_yue2_native_generation(
        run_id=ver_id,
        out_dir=ver_dir,
        style=use_style,
        lyrics=use_lyrics,
        abc=use_abc,
        cot=eff_cot,
        duration_sec=gen_dur,
        lm_seed=lm_seed,
        seed=noise_seed,
        steps=steps,
        cfg_scale=cfg_scale,
        source_tokens_csv=tok_csv,
        source_start_sec=start_s,
        source_end_sec=end_s,
        parent_run_id=parent_ver.version_id,
        parent_wav_for_exact_prefix=Path(parent_ver.master_wav_path) if start_s <= 1e-4 else None,
        synth_bin=synth_bin,
        model_path=model_path,
        vae_path=vae_path,
    )

    out_wav = ver_dir / "master.wav"
    if start_s <= 1e-4:
        pres = preserve_parent_prefix_sample_exact(
            Path(parent_ver.master_wav_path), Path(art.wav_path), out_wav, prefix_sec=end_s
        )
        prefix_exact = bool(pres["prefixPcmExact"])
        exact_pref_sec = float(pres["exactPrefixSec"])
    else:
        # Sliding context continuation: stitch [0..end_s] from parent sample-exact + newly generated tail after (end_s - start_s)!
        p_arr, sr = sf.read(parent_ver.master_wav_path, dtype="float64", always_2d=True)
        c_arr, _ = sf.read(art.wav_path, dtype="float64", always_2d=True)
        p_end_n = min(len(p_arr), int(round(end_s * sr)))
        c_ctx_n = min(len(c_arr), int(round((end_s - start_s) * sr)))
        xf = min(2400, p_end_n // 8, c_ctx_n // 4, max(0, len(c_arr) - c_ctx_n))
        # Gain match over 2s overlap
        ov = min(int(2.0 * sr), p_end_n - xf, c_ctx_n - xf)
        p_rms = float(np.sqrt(np.mean(p_arr[p_end_n - xf - ov : p_end_n - xf] ** 2)) + 1e-12)
        c_rms = float(np.sqrt(np.mean(c_arr[c_ctx_n - xf - ov : c_ctx_n - xf] ** 2)) + 1e-12)
        gain = float(np.clip(p_rms / c_rms, 0.5, 2.0))
        c_sc = c_arr * gain
        tail = c_sc[c_ctx_n:]
        t_pk = float(np.max(np.abs(tail))) if len(tail) else 0.0
        if t_pk > 0.89:
            tail = tail * (0.89 / t_pk)
        r_up = _cosine_ramp(xf)[:, None]
        exact_end = p_end_n - xf
        out = np.concatenate(
            [
                p_arr[:exact_end],
                p_arr[exact_end:p_end_n] * (1.0 - r_up) + c_sc[c_ctx_n - xf : c_ctx_n] * r_up,
                tail,
            ],
            axis=0,
        )
        p_info = sf.info(parent_ver.master_wav_path)
        subtype = p_info.subtype if p_info.subtype in ("PCM_16", "PCM_24", "FLOAT") else "PCM_24"
        sf.write(str(out_wav), out, sr, format="WAV", subtype=subtype)
        re_out, _ = sf.read(str(out_wav), dtype="float64", always_2d=True)
        re_par, _ = sf.read(parent_ver.master_wav_path, dtype="float64", always_2d=True)
        tol = 1e-6 if subtype == "FLOAT" else 2e-5
        max_d = float(np.max(np.abs(re_out[:exact_end] - re_par[:exact_end])))
        prefix_exact = max_d <= tol
        exact_pref_sec = round(exact_end / float(sr), 4)
        pres = {"prefixPcmExact": prefix_exact, "maxPrefixDiff": round(max_d, 8), "exactPrefixSec": exact_pref_sec, "gainMatchApplied": round(gain, 4)}

    # Combine full tokens CSV (parent [0..end_f] + new tokens after context)
    old_toks = [x.strip() for x in tok_csv.replace("\n", ",").split(",") if x.strip()]
    new_toks_raw = Path(art.tokens_path).read_text(encoding="utf-8").strip().replace("\n", ",").split(",") if art.tokens_path else []
    new_toks = [x.strip() for x in new_toks_raw if x.strip()]
    end_f = int(round(end_s * YUE2_FRAME_RATE))
    ctx_f = int(round((end_s - start_s) * YUE2_FRAME_RATE))
    merged_toks = old_toks[:end_f] + new_toks[ctx_f:]
    merged_tok_path = ver_dir / "merged_semantic_tokens.csv"
    merged_tok_path.write_text(",".join(merged_toks) + "\n", encoding="utf-8")

    out_info = sf.info(str(out_wav))
    out_sha = sha256_file(out_wav)
    integ = scan_audio_integrity(audio_path=out_wav)

    project.source_audio.active_master_path = str(out_wav)
    project.source_audio.active_master_sha256 = out_sha
    project.source_audio.duration_sec = round(out_info.duration, 6)
    project.semantic_tokens.tokens_path = str(merged_tok_path)
    project.semantic_tokens.total_frames = len(merged_toks)
    if art.latents_path and start_s <= 1e-4:
        project.acoustic_latents.latents_path = art.latents_path
        project.acoustic_latents.total_frames = _count_latent_frames(Path(art.latents_path))
        project.acoustic_latents.noise_runs = [[int(noise_seed), 0, project.acoustic_latents.total_frames]]

    ver_node = ProjectVersionNode(
        version_id=ver_id,
        parent_version_id=parent_ver.version_id,
        created_at=time.time(),
        operation="continue_naturally",
        execution_mode="stochastic_generation",
        master_wav_path=str(out_wav),
        master_wav_sha256=out_sha,
        tokens_path=str(merged_tok_path),
        latents_path=project.acoustic_latents.latents_path,
        abc_path=art.score_path or project.abc_path,
        noise_runs=project.acoustic_latents.noise_runs,
        approval_state="MUSICAL_QUALITY_UNVERIFIED",
        protected_spans_sec=[[0.0, exact_pref_sec]],
        parameters={
            "anchorEndSec": end_s,
            "contextWindowSec": context_window_sec,
            "targetTotalDurationSec": target_total_duration_sec,
            "cfgScale": cfg_scale,
            "lmSeed": lm_seed,
        },
        audit_summary={"prefixPreservation": pres, "audioIntegrity": integ["verdict"], "stopReason": art.stop_reason},
    )
    project.versions.append(ver_node)
    project.active_version_id = ver_id
    project.save()
    return {
        "versionId": ver_id,
        "masterWav": str(out_wav),
        "controlCapability": "CONDITIONAL",
        "executionMode": "stochastic_generation",
        "durationSec": round(out_info.duration, 4),
        "prefixExact": prefix_exact,
        "prefixPreservation": pres,
        "audioIntegrity": integ,
    }


def edit_section_energy(
    project: MusicProject,
    *,
    start_sec: float | None = None,
    end_sec: float | None = None,
    start_bar: int | None = None,
    end_bar: int | None = None,
    energy_delta_db: float = 2.0,
    presence_shelf_db: float = 0.0,
    mode: str = "stem_dynamic_shape",  # "stem_dynamic_shape" | "native_guided_retake"
    ramp_ms: float = 120.0,
    style_override: str | None = None,
    lm_seed: int = 720101,
) -> dict[str, Any]:
    """Adjust section energy either via deterministic non-destructive dynamic/presence contour or guided YuE2 retake."""
    mapper = project.mapper
    if start_sec is None and start_bar is not None:
        t0 = mapper.bar_beat_to_coords(start_bar, 1.0).project_sec
        t1 = mapper.bar_beat_to_coords((end_bar or start_bar) + 1, 1.0).project_sec
    elif start_sec is not None and end_sec is not None:
        t0, t1 = float(start_sec), float(end_sec)
    else:
        raise ValueError("Provide (start_sec, end_sec) or (start_bar, end_bar).")

    if mode == "native_guided_retake":
        c0 = mapper.project_sec_to_coords(t0)
        c1 = mapper.project_sec_to_coords(t1)
        ener_hint = "High-energy full band climax, punchy drums, rich chords." if energy_delta_db > 0 else "Intimate stripped-back dynamics, gentle touch, airy space."
        return recompose_region(
            project,
            start_sec=c0.project_sec,
            end_sec=c1.project_sec,
            style_override=style_override or f"{project.style_prompt} {ener_hint}",
            cfg_mode="score_guided",
            cfg_scale=1.55,
            ar_context_limit=300,
            beat_align_join=True,
            lm_seed=lm_seed,
        )

    if abs(energy_delta_db) > 4.5:
        raise ValueError(f"energy_delta_db={energy_delta_db} exceeds safe +/-4.5 dB limit.")

    parent_ver = project.active_version()
    arr, sr = sf.read(parent_ver.master_wav_path, dtype="float64", always_2d=True)
    p_info = sf.info(parent_ver.master_wav_path)
    subtype = p_info.subtype if p_info.subtype in ("PCM_16", "PCM_24", "FLOAT") else "PCM_24"

    s0 = max(0, min(len(arr) - 1, int(round(t0 * sr))))
    s1 = max(s0 + 1, min(len(arr), int(round(t1 * sr))))
    rn = max(64, min(int(round(ramp_ms * 1e-3 * sr)), (s1 - s0) // 3))

    env = np.zeros(s1 - s0, dtype=np.float64)
    env[:rn] = _cosine_ramp(rn)
    env[rn : (s1 - s0) - rn] = 1.0
    env[(s1 - s0) - rn :] = 1.0 - _cosine_ramp(rn)

    seg = arr[s0:s1].copy()
    gain_lin = 10.0 ** ((energy_delta_db * env) / 20.0)
    mod = seg * gain_lin[:, None]
    if abs(presence_shelf_db) > 0.05:
        sos_hp = signal.butter(2, 2200.0, btype="highpass", fs=sr, output="sos")
        hi = signal.sosfiltfilt(sos_hp, mod, axis=0)
        hi_gain = (10.0 ** ((presence_shelf_db * env) / 20.0) - 1.0)[:, None]
        mod = mod + hi * hi_gain

    # Soft peak guard strictly inside modified region (never touch protected prefix/suffix!)
    pk = float(np.max(np.abs(mod)))
    ceiling = 0.89125  # -1.0 dBFS
    if pk > ceiling:
        knee = 0.78
        head = ceiling - knee
        above = np.abs(mod) > knee
        mod = np.where(above, np.sign(mod) * (knee + head * np.tanh((np.abs(mod) - knee) / max(head, 1e-4))), mod)

    out = arr.copy()
    out[s0:s1] = mod

    ver_id = make_version_id("ener")
    ver_dir = Path(project.project_dir) / "versions" / ver_id
    ver_dir.mkdir(parents=True, exist_ok=True)
    out_wav = ver_dir / "master.wav"
    sf.write(str(out_wav), out, sr, format="WAV", subtype=subtype)

    re_out, _ = sf.read(str(out_wav), dtype="float64", always_2d=True)
    re_par, _ = sf.read(parent_ver.master_wav_path, dtype="float64", always_2d=True)
    tol = 1e-6 if subtype == "FLOAT" else 2e-5
    pref_diff = float(np.max(np.abs(re_out[:s0] - re_par[:s0]))) if s0 > 0 else 0.0
    suf_diff = float(np.max(np.abs(re_out[s1:] - re_par[s1:]))) if s1 < len(re_par) else 0.0
    orig_rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(re_par[s0:s1] ** 2)) + 1e-12))
    new_rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(re_out[s0:s1] ** 2)) + 1e-12))
    integ = scan_audio_integrity(re_out, sr)
    out_sha = sha256_file(out_wav)

    project.source_audio.active_master_path = str(out_wav)
    project.source_audio.active_master_sha256 = out_sha
    ver_node = ProjectVersionNode(
        version_id=ver_id,
        parent_version_id=parent_ver.version_id,
        created_at=time.time(),
        operation="edit_section_energy",
        execution_mode="deterministic_edit",
        master_wav_path=str(out_wav),
        master_wav_sha256=out_sha,
        tokens_path=parent_ver.tokens_path,
        latents_path=parent_ver.latents_path,
        abc_path=parent_ver.abc_path,
        noise_runs=parent_ver.noise_runs,
        approval_state="MUSICAL_QUALITY_UNVERIFIED",
        protected_spans_sec=[[0.0, round(s0 / float(sr), 6)], [round(s1 / float(sr), 6), round(len(re_out) / float(sr), 6)]],
        parameters={"startSec": round(t0, 4), "endSec": round(t1, 4), "energyDeltaDb": energy_delta_db, "presenceShelfDb": presence_shelf_db},
        audit_summary={
            "measuredRmsDeltaDb": round(new_rms_db - orig_rms_db, 2),
            "prefixExact": pref_diff <= tol,
            "suffixExact": suf_diff <= tol,
            "audioIntegrity": integ["verdict"],
        },
    )
    project.versions.append(ver_node)
    project.active_version_id = ver_id
    project.save()
    return {
        "versionId": ver_id,
        "masterWav": str(out_wav),
        "controlCapability": "EXACT",
        "executionMode": "deterministic_edit",
        "measuredRmsDeltaDb": round(new_rms_db - orig_rms_db, 2),
        "prefixExact": pref_diff <= tol,
        "suffixExact": suf_diff <= tol,
        "audioIntegrity": integ,
    }


def rearrange_preserving_melody(
    project: MusicProject,
    *,
    start_sec: float,
    end_sec: float,
    style_override: str,
    lm_seed: int = 730101,
    cfg_scale: float = 1.5,
) -> dict[str, Any]:
    """Rearrange backing in [start_sec, end_sec] while preserving original melody/vocals via differential stem splice.

    Honest boundary: YuE2's internal representation entangles vocals & backing; therefore this operation
    performs an exact-duration native retake (`search_width=0`), extracts CPU `htdemucs_6s` backing vs vocals,
    and splices ONLY the new backing delta under the untouched original vocal (CONDITIONAL capability).
    """
    if not project.semantic_tokens.available():
        raise UnsupportedControlError("rearrange_preserving_melody requires YuE2 semantic tokens on the project.")
    parent_ver = project.active_version()
    parent_wav = Path(parent_ver.master_wav_path)
    # 1. Run exact-duration native retake on target region (preserving exact frame count!)
    retake = recompose_region(
        project,
        start_sec=start_sec,
        end_sec=end_sec,
        style_override=style_override,
        cfg_mode="score_guided",
        cfg_scale=cfg_scale,
        ar_context_limit=300,
        lock_exact_duration=True,
        lm_seed=lm_seed,
    )
    cand_wav = Path(retake["masterWav"])
    # 2. Separate vocal stems of parent & candidate via CPU htdemucs_6s and keep parent vocal + candidate backing inside window
    work_dir = Path(project.project_dir) / "versions" / make_version_id("rearr")
    work_dir.mkdir(parents=True, exist_ok=True)
    for tag, src in [("parent", parent_wav), ("cand", cand_wav)]:
        sub_out = work_dir / f"stems_{tag}"
        res = subprocess.run(
            [sys.executable, str(DEMUCS_RUNNER), "--input", str(src), "--out-dir", str(sub_out), "--model", "htdemucs_6s"],
            capture_output=True, text=True, check=False,
        )
        if res.returncode != 0:
            raise RuntimeError(f"htdemucs_6s failed on {tag}: {res.stderr[-800:]}")

    p_arr, sr = sf.read(str(parent_wav), dtype="float64", always_2d=True)
    c_arr, _ = sf.read(str(cand_wav), dtype="float64", always_2d=True)
    n = min(len(p_arr), len(c_arr))
    p_arr, c_arr = p_arr[:n], c_arr[:n]

    def _load_voc(stem_dir: Path) -> np.ndarray:
        va, vsr = sf.read(str(stem_dir / "vocals.wav"), dtype="float64", always_2d=True)
        if vsr != sr:
            g = math.gcd(vsr, sr)
            va = np.stack([signal.resample_poly(va[:, ch], sr // g, vsr // g) for ch in range(va.shape[1])], axis=1)
        if len(va) >= n:
            return va[:n]
        return np.pad(va, ((0, n - len(va)), (0, 0)))

    p_voc = _load_voc(work_dir / "stems_parent")
    c_voc = _load_voc(work_dir / "stems_cand")
    # Candidate backing + untouched parent vocal inside [start_sec, end_sec]
    rearr_mix = (c_arr - c_voc) + p_voc
    s0 = max(0, min(n - 1, int(round(start_sec * sr))))
    s1 = max(s0 + 1, min(n, int(round(end_sec * sr))))
    xf = min(4800, (s1 - s0) // 4)
    w = np.zeros(n, dtype=np.float64)
    w[s0 + xf : s1 - xf] = 1.0
    if xf > 0:
        r = _cosine_ramp(xf)
        w[s0 : s0 + xf] = r
        w[s1 - xf : s1] = 1.0 - r
    out = p_arr * (1.0 - w[:, None]) + rearr_mix * w[:, None]

    out_wav = work_dir / "master.wav"
    p_info = sf.info(str(parent_wav))
    subtype = p_info.subtype if p_info.subtype in ("PCM_16", "PCM_24", "FLOAT") else "PCM_24"
    sf.write(str(out_wav), out, sr, format="WAV", subtype=subtype)
    out_sha = sha256_file(out_wav)
    integ = scan_audio_integrity(audio_path=out_wav)

    ver_id = work_dir.name
    project.source_audio.active_master_path = str(out_wav)
    project.source_audio.active_master_sha256 = out_sha
    ver_node = ProjectVersionNode(
        version_id=ver_id,
        parent_version_id=parent_ver.version_id,
        created_at=time.time(),
        operation="rearrange_preserving_melody",
        execution_mode="stochastic_generation",
        master_wav_path=str(out_wav),
        master_wav_sha256=out_sha,
        tokens_path=parent_ver.tokens_path,
        latents_path=parent_ver.latents_path,
        abc_path=parent_ver.abc_path,
        noise_runs=parent_ver.noise_runs,
        approval_state="MUSICAL_QUALITY_UNVERIFIED",
        protected_spans_sec=[[0.0, round(s0 / float(sr), 6)], [round(s1 / float(sr), 6), round(n / float(sr), 6)]],
        parameters={"startSec": start_sec, "endSec": end_sec, "styleOverride": style_override, "lmSeed": lm_seed},
        audit_summary={"audioIntegrity": integ["verdict"], "honestScope": "full_mix_retake_plus_stem_differential"},
    )
    project.versions.append(ver_node)
    project.active_version_id = ver_id
    project.save()
    return {
        "versionId": ver_id,
        "masterWav": str(out_wav),
        "controlCapability": "CONDITIONAL",
        "executionMode": "stochastic_generation",
        "honestNote": "YuE2 entangles full mix; backing rearranged via exact-duration retake + CPU htdemucs_6s vocal preservation.",
        "audioIntegrity": integ,
    }


def protect_and_verify(project: MusicProject, *, version_id: str | None = None) -> dict[str, Any]:
    """Verify root master immutability, active file SHA-256, audio integrity, and protected-span consistency."""
    root_sha_now = sha256_file(project.source_audio.root_master_path)
    root_intact = root_sha_now == project.source_audio.root_master_sha256
    ver = project.get_version(version_id) if version_id else project.active_version()
    ver_sha_now = sha256_file(ver.master_wav_path)
    ver_intact = ver_sha_now == ver.master_wav_sha256
    integ = scan_audio_integrity(audio_path=ver.master_wav_path)

    parent_exact_checks: list[dict[str, Any]] = []
    if ver.parent_version_id and ver.protected_spans_sec:
        parent = project.get_version(ver.parent_version_id)
        va, sr = sf.read(ver.master_wav_path, dtype="float64", always_2d=True)
        pa, psr = sf.read(parent.master_wav_path, dtype="float64", always_2d=True)
        info = sf.info(ver.master_wav_path)
        tol = 1e-6 if info.subtype == "FLOAT" else 2e-5
        if sr == psr and len(va) == len(pa):
            for lo_s, hi_s in ver.protected_spans_sec:
                i0 = max(0, int(round(lo_s * sr)))
                i1 = min(len(va), int(round(hi_s * sr)))
                if i1 > i0:
                    md = float(np.max(np.abs(va[i0:i1] - pa[i0:i1])))
                    parent_exact_checks.append({"spanSec": [lo_s, hi_s], "maxAbsDiff": round(md, 8), "exact": md <= tol})
        elif sr == psr and ver.protected_spans_sec:
            # Duration changed: verify untouched prefix [0..first_span_end] against parent
            lo_s, hi_s = ver.protected_spans_sec[0]
            if lo_s <= 1e-6 and hi_s > 0:
                i1 = min(len(va), len(pa), int(round(hi_s * sr)))
                if i1 > 0:
                    md = float(np.max(np.abs(va[:i1] - pa[:i1])))
                    parent_exact_checks.append({"spanSec": [0.0, hi_s], "maxAbsDiff": round(md, 8), "exact": md <= tol})

    all_exact = all(c["exact"] for c in parent_exact_checks) if parent_exact_checks else True
    ok = root_intact and ver_intact and all_exact and (integ["verdict"] != "FAIL")
    return {
        "verdict": "PASS" if ok else "FAIL",
        "versionId": ver.version_id,
        "rootMasterIntact": root_intact,
        "versionFileIntact": ver_intact,
        "protectedSpansExact": all_exact,
        "protectedSpanChecks": parent_exact_checks,
        "audioIntegrity": integ,
    }


def rollback_version(project: MusicProject, *, target_version_id: str | None = None, mark_current_rejected: bool = True, reason: str = "") -> dict[str, Any]:
    """Atomically roll back active project version to target_version_id or last USER_APPROVED version."""
    current = project.active_version()
    if mark_current_rejected and current.version_id != "v000_root" and current.approval_state != "USER_APPROVED":
        current.approval_state = "USER_REJECTED"
        if reason:
            current.audit_summary["rejectionReason"] = reason

    target = project.get_version(target_version_id) if target_version_id else project.last_approved_version()
    if target.approval_state == "USER_REJECTED":
        raise ValueError(f"Refusing to roll back to USER_REJECTED version '{target.version_id}'.")

    info = sf.info(target.master_wav_path)
    project.active_version_id = target.version_id
    project.source_audio.active_master_path = target.master_wav_path
    project.source_audio.active_master_sha256 = target.master_wav_sha256
    project.source_audio.duration_sec = round(info.duration, 6)
    if target.tokens_path:
        project.semantic_tokens.tokens_path = target.tokens_path
        project.semantic_tokens.total_frames = _count_csv_tokens(Path(target.tokens_path))
    if target.latents_path:
        project.acoustic_latents.latents_path = target.latents_path
        project.acoustic_latents.total_frames = _count_latent_frames(Path(target.latents_path))
        project.acoustic_latents.noise_runs = target.noise_runs
    if target.abc_path:
        project.abc_path = target.abc_path
    project.save()
    return {
        "rolledBackFrom": current.version_id,
        "activeVersionId": target.version_id,
        "activeMasterWav": target.master_wav_path,
        "activeSha256": target.master_wav_sha256,
        "executionMode": "deterministic_edit",
    }
