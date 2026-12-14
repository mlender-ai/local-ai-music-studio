# Phase 08 — Controllable Music Production Engine Architecture

> **Agent-free, reproducible, controllable music creation & surgical editing — zero external LLM APIs.**

## 1. Strategic Architecture

Phase 08 moves music creation and editing out of ad-hoc per-song agent scripts into a unified, standalone Python + C++/Metal engine (`engine/music_control/`, `engine/yue2_studio/native/yue-edit.cpp`, `engine/dsp/vocal_elastic.cpp`) with **zero calls to Gemini, GPT, or Claude APIs**.

```mermaid
flowchart TD
    CLI["Standalone CLI: python -m engine.music_control (Zero External LLM APIs)"] --> PJ["MusicProject + CoordinateMapper (project_time <-> source_time <-> bar.beat <-> 25Hz token)"]
    PJ --> MC["MusicControlEngine (operations.py)"]
    PJ --> VC["VocalControlEngine (vocal_engine.py + libvocal_elastic.dylib)"]
    MC --> YE["Upgraded Metal yue-edit (score_guided / score_contrastive CFG, ar_context_limit, beat-aligned allowed_counts)"]
    MC --> DSP["Deterministic Audio Ops (phrase breath, beat-locked fill, energy contour, sample-exact protection)"]
    VC --> EL["C++17 Formant-Preserving Elastic DSP (pitch curve, vowel-weighted prosody, timing, formant timbre)"]
    VC --> SVC["Decoupled CPU Bit-Accurate SVC Adapter + Rights-Gated Trainable Dataset (vocal_dataset.py)"]
    MC --> EV["3-Tier Evaluation Engine (TechnicalQuality | MusicalQuality | Empirical UserPreference Ranker)"]
    VC --> EV
    EV --> FD["Failure Diagnosis (7-Class Taxonomy + Hard Max-6 Retry Cap + Strategy Escalation)"]
```

## 2. Core Subsystems

| Subsystem | Module(s) | Purpose |
|---|---|---|
| **Reverse-Engineering Audit** | `engine/music_control/reverse_engineering.py`, `docs/research/PHASE_080_PRODUCTION_REVERSE_ENGINEERING.md` | Forensically audits 26 real local takes across AFTER HOURS, December Table, Kieru Yume, and Cut The Cord, extracting generalized causal rules. |
| **YuE2 Internal Control Upgrades** | `engine/yue2_studio/native/yue-edit.cpp`, `engine/yue2_studio/editing_engine.py`, `engine/music_control/yue2_control_audit.py` | Fixes stock `prompt.h:113` ABC CFG cancellation (`score_guided`, `score_contrastive`), adds `ar_context_limit` sliding window to break arrangement inertia, and filters `score_joins` to beat-aligned `allowed_counts`. Classifies all 9 musical parameters honestly (`EXACT` / `CONDITIONAL` / `STOCHASTIC` / `UNSUPPORTED`). |
| **Music Control Engine** | `engine/music_control/project.py`, `engine/music_control/operations.py` | Structured persistent `MusicProject` (12 data models + `CoordinateMapper`) and generic executable ops (`import`, `generate`, `recompose_region`, `rearrange_preserving_melody`, `edit_phrase_duration`, `edit_transition_and_fill`, `edit_section_energy`, `continue_naturally`, `protect_and_verify`, `rollback_version`). |
| **Vocal Control Engine** | `engine/music_control/vocal_engine.py`, `engine/dsp/vocal_elastic.cpp`, `engine/music_control/vocal_dataset.py` | Independent `VocalScore` (melody, timing, duration, mora/phoneme, pitch curve, breath, vibrato, dynamics, timbre) + all 5 decoupled vocal operations over an identical backing via lossless differential remix (`M_out = M_orig + w*(V_new - V_orig)`), plus rights-gated proprietary vocal dataset extraction. |
| **3-Tier Evaluation & Ranker** | `engine/music_control/evaluation.py`, `config/production/candidate_ranker_v1.json` | Separates `TechnicalQuality`, `MusicalQuality`, and `UserPreference`. Trains empirical L2 logistic ranker on real labeled takes with LOO/LOSO CV and explicit small-sample honesty gate (`INSUFFICIENT_DATA_OR_LOCAL_EDIT_BLIND_SPOT`). Never auto-certifies subjective approval. |
| **Failure Diagnosis & Retry** | `engine/music_control/failure_diagnosis.py` | Enforces `MAX_CANDIDATES_PER_TASK = 6`, classifies failures into the 7-class taxonomy, and forces architectural strategy switches instead of blind seed loops. |
| **Standalone CLI & Job Runner** | `engine/music_control/cli.py`, `engine/music_control/__main__.py` | Executes declarative JSON jobs identically regardless of caller (Codex, Gemini, or shell), explicitly separating `deterministic_edit` (bit-reproducible) from `stochastic_generation`. |

## 3. Standalone CLI Quick Reference

```bash
# Audit historical productions & YuE2 internal controls
.venv/bin/python -m engine.music_control audit-history
.venv/bin/python -m engine.music_control audit-yue2
.venv/bin/python -m engine.music_control train-ranker

# Execute any declarative JSON production / edit job (zero LLM APIs)
.venv/bin/python -m engine.music_control run-job <job_spec.json>

# Evaluate, compare, verify protection, or roll back a project
.venv/bin/python -m engine.music_control evaluate <audio.wav> --bpm 102
.venv/bin/python -m engine.music_control compare cand1.wav cand2.wav --bpm 102
.venv/bin/python -m engine.music_control verify <project_dir>
.venv/bin/python -m engine.music_control rollback <project_dir> --target v000_root
```
