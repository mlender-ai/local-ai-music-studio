"""Decoupled Multi-Engine Performance Renderers & Non-Destructive Dry/FX Separation (Phase 03).

The exact same `PerformancePlan` can be rendered across different backends:
- `real_sampled_session`: Real CC0/CC-BY multi-sampled recordings + separate studio FX chain
- `hybrid_pro_synth`: Pedalboard LadderFilter Pro Synth (for synth/texture/keys layers)
- `sf3_soundfont_baseline`: FluidSynth GM SF3 (retained strictly for objective A/B benchmarking!)

Crucially, Dry Performance Audio is ALWAYS rendered and stored immutably before FX processing,
so changing Amp/EQ/Compression/Reverb NEVER regenerates the instrument performance!
"""

from __future__ import annotations

from typing import Any

import numpy as np

from engine.daw_workspace.schema import MidiNote
from engine.fx.chain import default_fx_slot, process_fx_chain
from engine.instruments.pro_synth import render_pro_synth_sequence
from engine.instruments.soundfont_engine import render_soundfont_sequence

from .sample_bank import SR, render_real_sampled_plan
from .schema import PerformancePlan

DEFAULT_STUDIO_FX_BY_ROLE: dict[str, list[dict[str, Any]]] = {
    "drums": [
        default_fx_slot(
            "parametric_eq",
            "fx_lf_drm_eq",
            params_override={"bands": [{"freq": 72, "gainDb": 2.4, "q": 1.1}, {"freq": 320, "gainDb": -2.2, "q": 1.3}, {"freq": 4200, "gainDb": 2.0, "q": 1.0}]},
        ),
        default_fx_slot(
            "compressor",
            "fx_lf_drm_comp",
            params_override={"thresholdDb": -14.0, "ratio": 3.4, "attackMs": 12.0, "releaseMs": 95.0, "makeupDb": 2.2},
        ),
        default_fx_slot(
            "reverb",
            "fx_lf_drm_room",
            preset_id="studio_room",
            params_override={"roomType": "studio_room", "decaySec": 0.65, "preDelayMs": 10.0, "damping": 0.55, "lowCutHz": 180.0, "highCutHz": 7200.0, "wetDry": 0.14},
        ),
    ],
    "bass": [
        default_fx_slot(
            "saturation",
            "fx_lf_bas_sat",
            params_override={"drive": 0.34, "tone": 0.45, "mix": 0.38, "mode": "tube"},
        ),
        default_fx_slot(
            "parametric_eq",
            "fx_lf_bas_eq",
            params_override={"bands": [{"freq": 85, "gainDb": 2.5, "q": 1.0}, {"freq": 280, "gainDb": -1.8, "q": 1.2}, {"freq": 1150, "gainDb": 2.4, "q": 1.1}]},
        ),
        default_fx_slot(
            "compressor",
            "fx_lf_bas_comp",
            params_override={"thresholdDb": -16.0, "ratio": 4.2, "attackMs": 10.0, "releaseMs": 110.0, "makeupDb": 2.5},
        ),
    ],
    "rhythm_guitar": [
        default_fx_slot(
            "guitar_amp",
            "fx_lf_rgtr_amp",
            params_override={"ampModel": "crunch", "inputGainDb": 8.0, "drive": 0.72, "bassDb": -1.5, "midDb": 2.2, "trebleDb": 2.0, "presenceDb": 2.5, "cabinet": "2x12_british", "outputGainDb": 2.0, "wetDry": 1.0},
        ),
        default_fx_slot(
            "parametric_eq",
            "fx_lf_rgtr_eq",
            params_override={"bands": [{"freq": 110, "gainDb": -4.5, "q": 0.9}, {"freq": 2600, "gainDb": 1.8, "q": 1.2}]},
        ),
        default_fx_slot(
            "reverb",
            "fx_lf_rgtr_room",
            preset_id="studio_room",
            params_override={"roomType": "studio_room", "decaySec": 0.72, "preDelayMs": 12.0, "damping": 0.50, "lowCutHz": 220.0, "highCutHz": 5800.0, "wetDry": 0.14},
        ),
    ],
    "lead_guitar": [
        default_fx_slot(
            "guitar_amp",
            "fx_lf_lgtr_amp",
            params_override={"ampModel": "overdrive", "inputGainDb": 9.5, "drive": 0.78, "bassDb": -2.0, "midDb": 3.4, "trebleDb": 2.2, "presenceDb": 3.0, "cabinet": "4x12_modern", "outputGainDb": 2.5, "wetDry": 1.0},
        ),
        default_fx_slot(
            "delay",
            "fx_lf_lgtr_dly",
            params_override={"syncDivision": "1/8d", "feedback": 0.24, "lowCutHz": 320.0, "highCutHz": 4200.0, "wetDry": 0.18},
        ),
        default_fx_slot(
            "reverb",
            "fx_lf_lgtr_room",
            preset_id="studio_room",
            params_override={"roomType": "studio_room", "decaySec": 0.95, "preDelayMs": 16.0, "damping": 0.45, "lowCutHz": 240.0, "highCutHz": 6200.0, "wetDry": 0.16},
        ),
    ],
    "keys": [
        default_fx_slot(
            "parametric_eq",
            "fx_lf_keys_eq",
            params_override={"bands": [{"freq": 180, "gainDb": -3.5, "q": 0.9}, {"freq": 1600, "gainDb": 1.8, "q": 1.1}]},
        ),
        default_fx_slot(
            "reverb",
            "fx_lf_keys_room",
            preset_id="studio_room",
            params_override={"roomType": "studio_room", "decaySec": 1.15, "preDelayMs": 18.0, "damping": 0.48, "lowCutHz": 250.0, "highCutHz": 6800.0, "wetDry": 0.22},
        ),
    ],
    "synth": [
        default_fx_slot(
            "parametric_eq",
            "fx_lf_syn_eq",
            params_override={"bands": [{"freq": 200, "gainDb": -4.0, "q": 0.9}, {"freq": 3200, "gainDb": 1.6, "q": 1.0}]},
        ),
        default_fx_slot(
            "reverb",
            "fx_lf_syn_room",
            preset_id="studio_room",
            params_override={"roomType": "studio_room", "decaySec": 1.35, "preDelayMs": 20.0, "damping": 0.42, "lowCutHz": 260.0, "highCutHz": 7800.0, "wetDry": 0.28},
        ),
    ],
}


def plan_to_midi_notes(plan: PerformancePlan) -> list[MidiNote]:
    """Convert PerformancePlan into standard DAW MidiNote list for SF3/ProSynth rendering & Piano Roll display."""
    beats_per_bar = float(int(plan.timeSignature.split("/")[0])) if "/" in plan.timeSignature else 4.0
    base_beat = (plan.startBar - 1) * beats_per_bar
    out: list[MidiNote] = []
    for evt in plan.events:
        pitch = evt.pitch
        if plan.instrumentRole == "drums":
            pitch = {
                "kick": 36, "snare": 38, "hat": 42, "openhat": 46,
                "htom": 48, "ltom": 43, "crash": 49,
            }.get(evt.voice, evt.pitch or 38)
        elif evt.articulation == "muted_chuck":
            pitch = max(40, evt.pitch or 45)
        start_b = max(0.0, evt.startBeat - base_beat)
        out.append(
            MidiNote(
                pitch=int(max(0, min(127, pitch))),
                velocity=int(max(1, min(127, evt.velocity))),
                startBeat=round(start_b, 4),
                durationBeats=round(max(0.05, evt.durationBeats), 4),
                pitchBendSemitones=round(evt.bendSemitones, 2) if abs(evt.bendSemitones) > 0.05 else None,
            )
        )
    return out


def render_dry_performance(
    plan: PerformancePlan,
    *,
    engine_id: str = "real_sampled_session",
    sr: int = SR,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Render clean DRY 48 kHz Stereo audio strictly from a PerformancePlan using the chosen engine."""
    beats_per_bar = float(int(plan.timeSignature.split("/")[0])) if "/" in plan.timeSignature else 4.0
    bars = max(1, plan.endBar - plan.startBar + 1)
    total_beats = bars * beats_per_bar
    exact_frames = int(round(total_beats * (60.0 / max(40.0, float(plan.bpm))) * sr))

    if engine_id == "real_sampled_session":
        dry = render_real_sampled_plan(plan, sr=sr)
        meta = {"engineId": "real_sampled_session", "sourceType": "real_sampled_session"}
    elif engine_id == "hybrid_pro_synth":
        notes = [n.model_dump() for n in plan_to_midi_notes(plan)]
        preset = "analog_pad_warm" if plan.instrumentRole in ("synth", "texture") else "analog_poly_keys"
        dry = render_pro_synth_sequence(
            notes,
            instrument_id="pro-synth-analog",
            preset_id=preset,
            bpm=float(plan.bpm),
            total_beats=total_beats,
            sr=sr,
        )
        meta = {"engineId": "hybrid_pro_synth", "sourceType": "pro_synth", "preset": preset}
    elif engine_id == "sf3_soundfont_baseline":
        notes = [n.model_dump() for n in plan_to_midi_notes(plan)]
        sf_ref = {
            "drums": "sf-drum-kit",
            "bass": "sf-bass-electric",
            "rhythm_guitar": "sf-guitar-clean",
            "lead_guitar": "sf-guitar-clean",
            "acoustic_guitar": "sf-guitar-acoustic",
            "piano": "sf-piano-grand",
            "keys": "sf-ep-rhodes",
        }.get(plan.instrumentRole, "sf-ep-rhodes")
        dry = render_soundfont_sequence(
            notes,
            instrument_id=sf_ref,
            bpm=float(plan.bpm),
            total_beats=total_beats,
            sr=sr,
        )
        meta = {"engineId": "sf3_soundfont_baseline", "sourceType": "soundfont_baseline", "instrumentRef": sf_ref}
    else:
        raise ValueError(f"Unknown Layer-First renderer engine '{engine_id}'")

    # Normalize length strictly to exact bar frames (zero drift across layers!)
    if len(dry) < exact_frames:
        pad = np.zeros((exact_frames - len(dry), 2), dtype=np.float32)
        dry = np.concatenate([dry, pad], axis=0)
    elif len(dry) > exact_frames:
        dry = dry[:exact_frames].copy()

    # Keep dry headroom clean (peak <= -3.0 dBFS so FX chain has generous studio headroom)
    pk = float(np.max(np.abs(dry))) if dry.size else 0.0
    if pk > 0.70:
        dry = dry * (0.70 / pk)
    return dry.astype(np.float32), meta


def process_session_fx(
    dry_stereo: np.ndarray,
    role: str,
    bpm: float,
    *,
    fx_chain: list[dict[str, Any]] | None = None,
    sr: int = SR,
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Apply non-destructive studio FX chain to immutable DRY performance audio."""
    chain = fx_chain if fx_chain is not None else [dict(s) for s in DEFAULT_STUDIO_FX_BY_ROLE.get(role, [])]
    if not chain:
        return dry_stereo.copy(), []
    wet, _ = process_fx_chain(dry_stereo, chain, sr=sr, bpm=bpm)
    # Gentle true-peak safety trim <= -1.2 dBFS (never hard-clips!)
    pk = float(np.max(np.abs(wet))) if wet.size else 0.0
    if pk > 0.87:
        wet = wet * (0.87 / pk)
    return wet.astype(np.float32), chain
