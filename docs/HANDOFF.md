# HANDOFF.md — Multi-Agent Handoff

## Snapshot

- **Base Commit:** `a5085de` (`main`)
- **Integration Branch:** `develop/ai-native-daw`
- **Stacked Branches (all pushed, open & unmerged pending user review):**
  1–15. Phases 01–05.1 (`PR #15`–`PR #29`, latest native baseline `feat/daw-yue2-native-production` @ `a124b21`)
  16. `feat/daw-ai-session-loop-production` (`PR #30` @ `2999bdf`) — Phase 05.2 Session/Layer/Library infrastructure (SF3 audio output rejected on user listening; technical infrastructure retained)
  17. `experiment/yue2-native-performance-lab` (`PR #31` @ `6695c4a`) — Phase 05.3 Native Musical Performance Lab, Permanent Native Performance Mode Routing, Demucs+PANNs Vocal QA & 8 YuE2 Listening Experiments (A–H)
  18. `feat/daw-music-continuity` (`PR #32` @ `64e839b`) — Phase 05.4 Music Continuity & Iterative Production (`engine/continuity/`, Music DNA, Prompt Versioning & Diff Guard, Context-First Intent Routing, Semantic Token Assets, Verified `source_tokens` Continuation, Musical Version Tree, Continuity Gates A–F, 117 MCP Tools & `Music Continuity Validation 001`)
  19. **`feat/daw-deep-music-intelligence` (HEAD → `feat/daw-music-continuity`) — Phase 05.5–05.6 Deep Music Intelligence & Reference-Conditioned Production (`engine/intelligence/`, 8-State Ingestion Lifecycle, 19-Quality Sub-Bar Harmony, Multi-Meter Rhythm, Full-Length Instrument Performance, Genre-Agnostic Arrangement, Sound/FX/Vocal Foundation, PANNs 1024-d Embeddings, YuE2 Reference Compiler, 6-Axis Similarity Engine, 136 MCP Tools & `Reference Intelligence Validation 001`)**

## Phase 05.7 · Next agent

Use `feat/daw-persistent-production-engine` for persistent production work. In the isolated local fixture, reopen `proj_6d5623f584`, select the approved V1 and inspect the version tree and locked tracks before acting. V2 is a technical candidate, pending listening. Use `daw.continue_music` or the existing project continuation endpoint with an explicit parent. Preserve the historical exports and approved original. [Phase contract](phases/PHASE_057.md) · [Verification report](production-tests/PHASE_057_PRODUCTION_CONTINUITY_REPORT.md)

## Run Commands

```bash
# Single-command launch (starts http://127.0.0.1:8796)
./scripts/start_daw.sh

# Verification suites (43 backend + 14 frontend)
.venv/bin/python -m pytest -v tests/test_phase055_deep_music_intelligence.py tests/test_phase054_music_continuity.py tests/test_phase052_session_loop.py tests/test_phase051_native_production.py tests/test_phase04_arrangement.py tests/test_phase03_composition.py tests/test_agent_bridge.py tests/test_reference_intelligence.py
cd apps/daw && npm test && npm run build

# MCP STDIO server (exposes 9 music.* + 127 daw.* = 136 tools)
.venv/bin/python -m app.mcp_server
```

## Phase 05.5–05.6 Architecture & Validation Summary

- **Deep Music Intelligence Core (`engine/intelligence/`):**
  - `schema.py` & `registry.py`: `ReferenceDNA`, 8-state `IngestionState`, 6-state `EvidenceStatus`, 15 `REFERENCE_FEATURE_KEYS`, `ReferenceMappingItem`, and dynamic 14-model P0–P4 capability registry (`VERIFIED`/`READY`/`NOT_INSTALLED`/`RESEARCH_CANDIDATE`/`BLOCKED`).
  - `ingestion.py`: SSRF-safe URL classification, duplicate check, honest `METADATA_AVAILABLE`/`AUDIO_UNAVAILABLE` lifecycle (zero DRM/auth bypass), BS.1770-4 preprocessing health check, and Demucs `htdemucs` stem QA (bleed, HF >8 kHz, crest, stereo phase, honest `other` stem notice).
  - `rhythm_harmony.py` + `engine/transcription/chord_tracker.py`: Tempo Map, multi-meter autocorrelation (`4/4, 3/4, 6/8, 5/4, 7/8`), full-length drum performance (snare layback ms, kick–bass lock), and upgraded 19-quality sub-bar Viterbi chord tracker + Harmonic Character.
  - `melody_performance.py` & `arrangement_sound.py`: Basic Pitch ONNX melody + timestamped self-similarity motifs, Guitar/Piano/Bass performance analysis, genre-agnostic section/transition segmentation, master/stem BS.1770-4 sound/spatial/FX profiling (with non-reverse-engineering disclaimer), and Phase 05.5+ Vocal Analysis Foundation.
  - `semantic_dna.py`, `compiler_similarity.py`, `service.py`: Externalized 1024-d PANNs MobileNetV1 embeddings (`assets/embeddings/*.npz`), 10 musical relationships, evidence-driven YuE2 Style Prompt + validated resting-voice ABC compiler (fresh original motif), 15-feature honest `LOCKED → UNSUPPORTED` enforcement, multi-reference conflict detection, 6-Axis Reference Similarity Engine, and Phase 05.4 Continuity refinement bridge (`autoLoopBlocked: true`).
- **REST, MCP, Routing & Minimal UI:**
  - 19 new Section 47 MCP tools (**136 total MCP tools**), 15 new REST endpoints, Section 46 conversational routing (`proposals.py` + `/producer/instruct`), and compact Reference DNA / Section Timeline / 6-Axis Similarity UI strip in `apps/daw/src/reference/ReferenceAnalysisPanel.tsx`.
- **Deliverables & Docs:**
  - Architecture & Policies: `docs/MUSIC_INTELLIGENCE_ARCHITECTURE.md`, `docs/REFERENCE_DNA_SCHEMA.md`, `docs/REFERENCE_MODEL_BENCHMARK.md`, `docs/REFERENCE_GENERATION_POLICY.md`.
  - Production Reports: `docs/production-tests/PHASE_055_DEEP_MUSIC_INTELLIGENCE.md`, `docs/production-tests/PHASE_056_REFERENCE_PRODUCTION.md`.
  - Saved DAW Project: **`Reference Intelligence Validation 001`** (`outputs/daw/projects/proj_239bf01edb/`, 4 tracks, 2 references, persisted `ReferenceDNA`, 6-Axis Similarity, `V1 → V2` Continuity lineage).
  - Exports: `outputs/exports/Reference_Intelligence_Validation_001/` (`01_Prompt_Only.wav`, `02_Reference_Conditioned.wav`, `03_Reference_Studio_Preview.wav`, `04_Reference_Refinement.wav`, `analysis/*.json`, `generation/*`).
  - Live Browser QA (`http://127.0.0.1:8796`, `1440×900`): **`0` console / page / HTTP 4xx–5xx errors**.

## Phase 05.4 Architecture Summary

- **Continuity Core (`engine/continuity/`):** `MusicDNA` (Planned/Observed/Approved + `VocalProfileDNA`), `PromptVersion` + Diff Guard, 8-intent Context-First routing, external `SemanticTokenAsset`/`AbcScoreAsset` files, verified `source_tokens` continuation (`--max-seq 16384`) + prefix PCM protection, Musical Version Tree, and Continuity Gates A–F (`Music Continuity Validation 001`, `proj_653314d183`).

## Local Environment Truth (Apple Silicon macOS 26.2, 24 GiB RAM)

- **Verified & Live:** YuE2 Metal (`YuE2-3B-Q8_0.gguf` + `YuE2-Vae-F32.gguf`), Demucs `htdemucs` 4-stem (`htdemucs_6s` `READY`), PANNs MobileNetV1 527-class + 1024-d embeddings, Basic Pitch `0.4.0` ONNX, `librosa 0.11.0`, Pedalboard `0.9.26`, FluidSynth `2.6.3` (explicit MIDI opt-in only), **136-tool MCP Server**, Studio Preview & 48 kHz 24-bit WAV Renderer.
- **Uninstalled / Blocked:** `yt-dlp`, `beat-this`, `all-in-one`, `sheetsage2` (Non-Commercial), `mert-v1-95m`, `laion-clap`, `yourmt3-plus` (`NOT_INSTALLED`); `music-flamingo` (`BLOCKED`, CUDA/14 GB VRAM).

## Deferred Phase 05.5–05.6 backlog

These items are paused while Phase 05.7 production controls are under development.

1. **Gate 11 — Unseen User YouTube Reference Test & Direct Listening Evaluation (`UNVERIFIED`):** User auditions `01_Prompt_Only.wav` … `04_Reference_Refinement.wav` and provides an unseen YouTube link (plus authorized audio file if platform-restricted) to validate real-world end-to-end reference intelligence.
2. **Phase 05.5+ Dedicated Vocal Intelligence & Synthesis Research:** Extend `vocalProfile` (`ReferenceDNA`) and `VocalProfileDNA` (`MusicDNA`) into dedicated vocal timbre/delivery research.
3. **Phase 06 (AI Mixing & Mastering):** Multi-track masking diagnosis, bus mastering chain, and level-matched reference A/B.
