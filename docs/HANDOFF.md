# HANDOFF.md — Multi-Agent Handoff

> **⚠️ DAW DEVELOPMENT ON HOLD (Phase 07 · 2026-12-08)**  
> **현재 DAW UI/타임라인, 독립 세션 확장, MCP 도구 추가, 신규 VST/모델 설치, 프로젝트 아키텍처 재설계는 전면 HOLD 상태입니다.**  
> Phase 07에서는 오직 공통 음악 제작 지능(`engine/production_intelligence/`)과 실제 음원 완성도 회복(Gates 1–7)에만 집중했습니다.

## Phase 07 Snapshot (`feat/music-production-intelligence-recovery`)

- **Base Branch / Commit:** `handoff/phase062-after-hours-gaps` @ `7ff7d704ea1beae9a5de4b8a60afaacc58d96cd3`
- **Active Working Branch:** `feat/music-production-intelligence-recovery`
- **New Genre-Agnostic Production Engine (`engine/production_intelligence/`):**
  - `time_alignment.py` · `crossfade_guard.py` · `rhythm_collision.py` · `instrument_tuning.py` · `harmonic_context.py` · `audio_integrity.py` · `reference_v2.py` · `composition_plan.py` · `continuation_engine.py` · `vocal_intelligence.py` · `revision_guard.py` · `quality_gate_v2.py`
- **Key Technical Discoveries Corrected vs Prior Handoff:**
  1. **YuE2 Long-Form Capacity (Refuted 16–44 Bar Myth):** Compiled `yue-synth` (`prompt.h`/`sampling.h`/`pipeline.h`) supports `YUE2_CONTEXT = 24,576`, `ABC <= 4,096` tokens, `semantic <= 9,000` frames (**`360.0s`**), and single-chunk NAR up to **`~451s`** using only **`~5.6–5.7 GB` RAM** on 24 GiB Apple Silicon.
  2. **YuE2 Audio Conditioning Honesty:** Only `YuE2-3B-Q8_0.gguf` and `YuE2-Vae-F32.gguf` are installed locally. External reference-WAV audio-prompt conditioning (`AudioTokenizer/MERT` GGUF) is **NOT** installed; native `source_tokens` continuation works strictly on YuE2-generated semantic tokens (such as `F2`).
  3. **YuE2 Negative-Prompt Trap:** Including negative timbre words (`"zero violin"`, `"zero strings"`) in `style` triggers those instruments in attention! Always use **positive-only timbre prompts**.
  4. **Sequential Continuation & YuE2 Autonomous CoT Songwriting > Stiff Hand-Typed ABC / Multi-Take Splicing:** Chaining approved parent tokens eliminated `v8`/`v9`/`v7` audio/rhythm defects while preserving `prefixExact=True`. Crucially, v4 proved that letting YuE2 compose its own `cot="full"` (`abc=""`) 2-voice score in Proof 1 (`V: Ins = Z4|` during vocals, soaring octave sustained `"Am7"A4b8g3g-` hook!) followed by pure semantic-token continuation (`cot="off"`, `abc=""`) unlocks genuine singing `'음율'`, natural rhythmic V2 variation, stripped gospel-soul bridges, and authentic `2:24`-style funk band sessions — eliminating both stiff hand-typed ABC flatness and frantic classical-arpeggio solos.
  5. **macOS Demucs CPU Guard:** Running `htdemucs_6s -d mps` on Apple Silicon can produce silent/corrupted `bass`/`drums` stems (`<-45 dB`); always use `-d cpu` for accurate stem analysis and packaging.
- **Reproducible Phase 07 Commands:**
  ```bash
  # Gate 1 failure reproduction + Phase 03-09 intelligence unit/Hypothesis tests (24 tests)
  .venv/bin/pytest -v tests/test_phase070_gate1_failure_detection.py tests/test_phase070_production_intelligence.py

  # Phase 07 v4 You & I reference deep analysis + Proof 1 -> Hop 1 -> Hop 2 -> Final Audit
  .venv/bin/python scripts/production/phase070_analyze_ref_you_and_i.py
  .venv/bin/python scripts/production/phase070_v4_you_and_i_proof1.py
  .venv/bin/python scripts/production/phase070_v4_hop1_vocal_body.py
  .venv/bin/python scripts/production/phase070_v4_hop2_224_funk_session.py
  .venv/bin/python scripts/production/phase070_v4_finalize_and_audit.py
  ```
- **Local Audio Deliverables (`outputs/exports/Phase070_Quality_Recovery/` — gitignored WAVs):**
  - **Latest Validated v4 Full-Song Masters (`10_v4_you_and_i_full_song_224_session/`):**
    - Primary Master (`2:57.8`, 100% verbatim lyrics + funk session + mic-drop outro): `YOU_AND_I_Phase07_v4_Master_FullLyrics_FunkSession.wav` (`AGENT_AUDITED_USER_UNVERIFIED`) + `_Instrumental_Bed.wav` + `_Separated_Vocal_NOT_TRUE_DRY.wav`
    - Extended `2:24`-Style Instrumental Session Edition (`3:11.1`, 16s pure analog synth/slap-bass/guitar session): `YOU_AND_I_Phase07_v4_ExtendedSession_224Style.wav` (`AGENT_AUDITED_USER_UNVERIFIED`) + `_Instrumental_Bed.wav` + `_Separated_Vocal_NOT_TRUE_DRY.wav`
  - v4 Proof 1 & Hop 1 parent anchors: `08_v4_you_and_i_proof1/v4_proof1_B_yue2_cot_112_s9102.wav`, `09_v4_you_and_i_hop1_vocal_body/v4_hop1_B_pure_tokens_s9202.wav`
  - Staged Gate 2–6 artifacts: `00_approved_baselines/` … `07_v3_revision_proof1_vocoder_rapv2/`
  - Isolated rejected research takes (including rejected `Gate 7 v2` and rejected `v3` `rejected_v3_user_critique_no_melody_bad_156_solo.wav`): `99_rejected_research/`
- **Full Audit & Evidence Report:** `docs/production-tests/PHASE_070_MUSIC_QUALITY_RECOVERY.md`

---

## Previous DAW Snapshot (On Hold)

- **Base Commit:** `a5085de` (`main`)
- **Integration Branch:** `develop/ai-native-daw`
- **Stacked Branches (all pushed, open & unmerged pending user review):**
  1–15. Phases 01–05.1 (`PR #15`–`PR #29`, latest native baseline `feat/daw-yue2-native-production` @ `a124b21`)
  16. `feat/daw-ai-session-loop-production` (`PR #30` @ `2999bdf`) — Phase 05.2 Session/Layer/Library infrastructure (SF3 audio output rejected on user listening; technical infrastructure retained)
  17. `experiment/yue2-native-performance-lab` (`PR #31` @ `6695c4a`) — Phase 05.3 Native Musical Performance Lab, Permanent Native Performance Mode Routing, Demucs+PANNs Vocal QA & 8 YuE2 Listening Experiments (A–H)
  18. `feat/daw-music-continuity` (`PR #32` @ `64e839b`) — Phase 05.4 Music Continuity & Iterative Production (`engine/continuity/`, Music DNA, Prompt Versioning & Diff Guard, Context-First Intent Routing, Semantic Token Assets, Verified `source_tokens` Continuation, Musical Version Tree, Continuity Gates A–F, 117 MCP Tools & `Music Continuity Validation 001`)
  19. `feat/daw-deep-music-intelligence` (`PR #33` @ `96e784e`) — Phase 05.5–05.6 Deep Music Intelligence & Reference-Conditioned Production (`engine/intelligence/`, 136 MCP Tools)
  20. `feat/daw-layer-first-production-engine` (`439123d` → `feat/daw-deep-music-intelligence`) — AI-Native DAW Layer-First Architecture (148 MCP Tools, Gates 01–10 Validated on `proj_6230472e91`)
  21. `experiment/neural-instrument-generation` → `feat/daw-layer-first-production-engine` — Phase 05.8, 05.8.1 & 05.9 Neural & High-Fidelity Performance Reconstruction R&D (`engine/performance_reconstruction/`, `MusicGen-Stem`, `6505+` `.nam` WaveNet, Real Audio Phrase Assembly)
  22. **`experiment/yue2-native-studio-editing` (HEAD → `experiment/neural-instrument-generation`) — Phase 06.0–06.1 YuE2 Native Studio, Expressive Natural-Language-to-ABC Edit Compiler & Synchronized A/B Loop DAW Workflow (`engine/yue2_studio/` [`assets.py`, `protection.py`, `bar_alignment.py`, `edit_compiler.py`, `editing_engine.py`, `native/yue-edit.cpp`, `native/yue2cpp_headers.patch`], isolated Metal `yue-edit`/`neural-codec` preserving `.runtime/v4/yue2cpp`, 10 REST endpoints + 8 MCP tools [`156` total] + dual-buffer WebAudio A/B looper in `audioEngine.ts` + `YuE2NativeEditPanel.tsx`, `scripts/research/{phase060_experiments.py,phase061_expressive_proof.py}`, `tests/test_phase060_yue2_studio.py`, 4 docs, and `outputs/exports/{Phase060_YuE2_Native_Studio,Phase061_Expressive_Studio}/`; Gates 01–08 Technical Pass, Gate 09 User Approval `MUSICAL_QUALITY_UNVERIFIED`)**

## Run Commands

```bash
# Single-command launch (starts http://127.0.0.1:8796)
./scripts/start_daw.sh

# Layer-First live Gates 01-10 + Phase 03 Multi-Engine Benchmark
.venv/bin/python -u scripts/run_layer_first_validation.py

# Verification suites (46 backend + 14 frontend)
.venv/bin/python -m pytest -v tests/test_layer_first_architecture.py tests/test_phase055_deep_music_intelligence.py tests/test_phase054_music_continuity.py tests/test_phase052_session_loop.py tests/test_phase051_native_production.py tests/test_phase04_arrangement.py tests/test_phase03_composition.py tests/test_agent_bridge.py tests/test_reference_intelligence.py
cd apps/daw && npm test && npm run build

# MCP STDIO server (exposes 9 music.* + 139 daw.* = 148 tools)
.venv/bin/python -m app.mcp_server
```

## Layer-First Architecture Summary (`feat/daw-layer-first-production-engine`)

- **Core Package (`engine/layer_first/`):** `schema.py`, `session_store.py`, `capability_registry.py`, `sample_bank.py`, `sample_banks_manifest.json`, `renderers.py`, `performers.py`, `context_v2.py`, `conflict.py`, `audio_gate.py`, `orchestrator.py`, `arrangement_v2.py`.
- **Docs & Evidence:** `docs/LAYER_FIRST_ARCHITECTURE.md`, `docs/INSTRUMENT_GENERATION_BENCHMARK.md`, `docs/HARMONIC_LAYERING_ENGINE_V2.md`, `docs/production-tests/LAYER_FIRST_VALIDATION_REPORT.md`, `docs/screenshots/layer-first-workspace-1440.png`, `outputs/exports/Layer_First_AltRock_Validation_001/`.
- **Honest Limits:** `acestep-v15-base` (`Extract/Lego/Complete`) is `UNAVAILABLE` locally (only `acestep-v15-turbo` checkpoint installed); `guitar.pinch_harmonics`, `guitar.natural_harmonics`, `bass.slap_pop`, `splice_sample_api`, and `isolated_vocal_engine` (P4) are explicitly marked `UNSUPPORTED`/`UNAVAILABLE` and never faked. Subjective musical listening across all 10 Gates remains **`MUSICAL_QUALITY_UNVERIFIED`** until direct user audition.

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

## Next Priorities

1. **Gate 11 — Unseen User YouTube Reference Test & Direct Listening Evaluation (`UNVERIFIED`):** User auditions `01_Prompt_Only.wav` … `04_Reference_Refinement.wav` and provides an unseen YouTube link (plus authorized audio file if platform-restricted) to validate real-world end-to-end reference intelligence.
2. **Phase 05.5+ Dedicated Vocal Intelligence & Synthesis Research:** Extend `vocalProfile` (`ReferenceDNA`) and `VocalProfileDNA` (`MusicDNA`) into dedicated vocal timbre/delivery research.
3. **Phase 06 (AI Mixing & Mastering):** Multi-track masking diagnosis, bus mastering chain, and level-matched reference A/B.
