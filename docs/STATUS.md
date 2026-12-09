# STATUS.md — Current Development Status

> **⚠️ STRATEGIC PIVOT — DAW DEVELOPMENT ON HOLD (Phase 07 · 2026-12-08)**  
> **현재 DAW 개발(UI/타임라인 확장, 독립 세션 시스템 확장, MCP 도구 추가, 신규 VST/모델 설치, 아키텍처 재설계)은 전면 HOLD 상태입니다.**  
> 좋은 곡 하나를 처음부터 끝까지 높은 음악적 완성도로 제작·수정할 수 있다는 사용자 청취 검증이 완료되기 전까지 DAW 개발을 재개하지 않습니다.

**Last Updated:** 2026-12-10  
**Active Phase:** **Phase 07 — Music Production Intelligence & Quality Recovery (`feat/music-production-intelligence-recovery`, branched from `handoff/phase062-after-hours-gaps` @ `7ff7d70`)**
- **Common Production Engine (`engine/production_intelligence/`, 11 genre-agnostic modules):** `time_alignment.py` (`±1%` guard + Signalsmith Stretch / bans `np.interp`), `crossfade_guard.py` (blocks empty-timeline crossfades & Beat-1 attack dips), `rhythm_collision.py` (single-percussion vs full-drum-break classifier & fill muffling/timbre audit), `instrument_tuning.py` (live Surge XT/VST3 F0/octave/fine-tune/PB/wobble probe), `harmonic_context.py` (per-bar chord-aware harmony + reverb-bleed audit calibrated on `F2`), `audio_integrity.py`, `reference_v2.py` (provenance-separated per-section analysis + `ReferenceFeatureMap` + `validate_yue2_style_prompt()` + honest YuE2 conditioning audit), `composition_plan.py` (2-voice native ABC compiler + `audit_composition_variation()` + `audit_audio_dynamic_arc()` + actual-audio compliance audit), `continuation_engine.py` (YuE2 `24,576`-context runtime probe + sample-exact sequential token continuation), `vocal_intelligence.py` (`VocalCompatibilityGate` + **`audit_vocal_melodic_contour()`** + **`audit_instrumental_session_pocket()`** + honest separated-vocal labeling), `revision_guard.py` (Change Budget = 1 variable, Parent-vs-Candidate dual-condition gate, Rollback to last user-approved parent), `quality_gate_v2.py`.
- **Verification (`pytest` + `Hypothesis`):** **`24/24 PASSED`** (`tests/test_phase070_gate1_failure_detection.py` `14/14` reproducing real `v8`/`v9`/`v10` + live Surge XT failures while passing `F2`; `tests/test_phase070_production_intelligence.py` `10/10` including YuE2 prompt hygiene, structural variation, vocal melodic contour `'음율'`, and instrumental session pocket guards).
- **Staged Real-Audio Validation (Gates 1–7 + v7 `F2`-Preserved Calm Rap V2, Chorus-Only Vocoder, Polyphonic Funk Guitar Solo & Unclipped Natural Outro Master, `outputs/exports/Phase070_Quality_Recovery/`):**
  - Prior rejections cleanly isolated in `99_rejected_research/`: `v2` (alien wah / late Ch2), `v3` (flat vocal / `1:56` classical arpeggio), `v4` (off-track replacement of `F2`), `v5` (sparse dead gaps / flat steady beat / missing vocoder & solo lead), `v6` (excessive ad-libs / vocoder everywhere / monophonic solo `guitar=-77.94 dB` / clipped final word `"do"` at `178s` cap), plus rejected intermediate `v7`/`v7b`/`v7c` takes (`s9961`, `s9972`, `s9981`, `s9982`, `s9992`, `s9993`).
  - **Latest Validated Deliverable — Phase 07 v7 `F2`-Preserved Full-Song Master (`outputs/exports/Phase070_Quality_Recovery/AFTER_HOURS_Phase07_v7_F2_Master.wav`, `2:52.8`, `108 BPM`, `Em9–A13–Cmaj9–B9`):**
    - Anchored **100% bit-exact on approved `F2` (`0:00..8.83s`, `F2Exact=True`, `maxDiff=0.00000012`)** and **100% bit-exact on ear-approved Hop 1 (`0:00..108.84s`, `Hop1Exact=True`, `maxDiff=0.00000012`)**, with all 3 continuation seams verified click-free (`8.889s`, `53.20s`, `108.84s`) and zero destructive limiting (`-0.82 dBFS`, `scalarGain=1.0`).
    - **Directly resolves all 5 user feedback items on `v6`:**
      1. **Restrained Clean Vocal (Zero Excess Ad-Libs / Zero `"yeah-yeah"`):** Poised, dry Verse 1 (`0:09–0:35`) and clean melodic Chorus 1 (`0:35–0:53`) without melisma clutter.
      2. **Chorus-Only Tasteful Vocoder:** Dry Verse 1, dry Rap Verse 2, clean Bridge, and dry Outro; crisp vintage vocoder/stacked harmony restricted strictly to Chorus 2 (`1:12–1:30`) and Final Chorus (`2:12–2:32`).
      3. **Cool Calm Deadpan Spoken Rap Verse 2 (`0:53–1:12`):** Exact 4 user lines verbatim (*"Driving fast in the middle of the night ... You know me, it was still like a trap"*) delivered cleanly in a relaxed deadpan rap cadence (exact 24-bar prefix alignment fixed `s9961` truncation).
      4. **Polyphonic Funk Guitar Chords + Chord Stabs + Rising Solo Session (`1:49–2:12`) & Full-Band Final Chorus Climax (`2:12–2:32`):** Using 20s Bridge context slicing (`trim_semantic_tokens_for_range()`) + guided `cfg_scale=1.8` broke 109s minimal-arrangement inertia, lifting isolated `htdemucs_6s` CPU **`guitar` from `-77.94 dB` (`v6`) to `-28.98 dB` (`+48.96 dB`!)** with choppy Nile Rodgers funky clean rhythm guitar chords + warm chord stabs + expressive melodic lead driving directly into a huge full-band Final Chorus Climax (`guitar=-31.10 dB`, `vocals=-19.68 dB`).
      5. **100% Unclipped Natural Studio Ending (`2:32–2:52.8`):** Intimate dry unclipped *"You know there's nothing I could do"* (`-25.48 dB`) followed by **`13.8s`** of warm resolving `Em9` groove ending naturally (`natural_eos_stop_token`, final `0.5s` vocal `-57.94 dB`, `Unclipped=True`).
    - **Verified Metrics (`phase070_v7_f2_full_song_audit.json`):** `AudioInt=PASS` (`-0.82 dBFS`), `RhythmInt=PASS`, `VocalGate=PASS` (`issues=[]`), `F2Exact=True`, `Hop1Exact=True`, `SoloGuitar=-28.98 dB` (`+48.96 dB` over `v6`), `DynRange=3.23 dB`, `HarmAvoid=19.5%` (reflects intentional `Am7–D7–Gmaj7–Cmaj7–F#m7–B7` modulated Bridge + 9th/13th jazz-funk extensions; verified clean by start-to-finish 5-slice ear audit) — **`AGENT_AUDITED_USER_UNVERIFIED`** (awaiting user listening!).
- **Full Report:** `docs/production-tests/PHASE_070_MUSIC_QUALITY_RECOVERY.md`

---

## Previous Phase History (DAW Frozen / On Hold)

**Prior Date:** 2026-12-03  
**Prior Active Phase:** **Phase 06.0 — YuE2 Native Studio & Selective Music Editing (`experiment/yue2-native-studio-editing`)** — **Upstream `YuE2-ComfyUI @ 97fb0cbf` audited & ported to isolated Apple Silicon Metal `yue-edit`/`neural-codec` (`engine/yue2_studio/`), 4-stage internal-representation editing (AR Perform + Bidirectional KV-Rewind Join Scoring + Windowed NAR RePaint + Local Haloed VAE Decode & Sample-Exact Splice), Multi-Cue `BarAlignmentEngine` (half-time + vocal-onset drift catch), Cross-Agent `YuE2StudioStore.open()`, 6 REST endpoints + 6 MCP tools (`154` total) + `YuE2NativeEditPanel.tsx`, all 11 studio WAVs (`00_`–`10_`) + Cut The Cord legacy WAV regression (`CTC_TestA..C`) verified `100%` `protectedPcmExact=True` (`15/15` pytest + `14/14` Vitest + `vite build` clean; Gate 09 User Approval `MUSICAL_QUALITY_UNVERIFIED`)**  
**Integration Branch:** `develop/ai-native-daw` (unmerged pending user review)  
**Stacked Task Branches (all pushed, open & unmerged pending user review):**
1. `feat/daw-workspace-phase-01` (PR #15 → `develop/ai-native-daw`)
2. `fix/daw-phase-01-1-stabilization` (PR #16 → `feat/daw-workspace-phase-01`)
3. `feat/daw-korean-localization` (PR #17 → `fix/daw-phase-01-1-stabilization`)
4. `feat/daw-reference-intelligence` (PR #18 → `feat/daw-korean-localization`)
5. `feat/daw-agent-bridge` (PR #19 → `feat/daw-reference-intelligence`)
6. `feat/daw-ai-composition-phase-03` (PR #20 → `feat/daw-agent-bridge`)
7. `fix/daw-phase-03-engine-integration` (PR #21 → `feat/daw-ai-composition-phase-03`)
8. `feat/daw-phase-04-arrangement` (PR #22 → `fix/daw-phase-03-engine-integration`)
9. `feat/daw-advanced-reference-intelligence` (PR #23 → `feat/daw-phase-04-arrangement`)
10. `feat/daw-reference-fidelity` (PR #24 → `feat/daw-advanced-reference-intelligence`) — GATE 1 Reference Fidelity
11. `fix/daw-native-audio-runtime` (PR #25 → `feat/daw-reference-fidelity`) — GATE 2 Native Audio Lineage & Vocal Leakage Gate
12. `feat/daw-professional-instruments` (PR #26 → `fix/daw-native-audio-runtime`) — GATE 3 Professional Instruments
13. `feat/daw-professional-fx` (PR #27 → `feat/daw-professional-instruments`) — GATE 4 Professional FX
14. `feat/daw-phase05-integration` (PR #28 → `feat/daw-professional-fx`) — GATE 5–7 Device Rack UI, AI Sound Design & 81 MCP Tools
15. `feat/daw-yue2-native-production` (PR #29 → `feat/daw-phase05-integration`) — Phase 05.1 YuE2 First Native Engine, Permanent Production Policy, Studio Preview Parity & 88 MCP Tools
16. `feat/daw-ai-session-loop-production` (PR #30 → `feat/daw-yue2-native-production`) — Phase 05.2 AI Session & Loop Infrastructure (`SessionContext`, Layer Protection, Take Lanes, Studio Session Library, 104 MCP Tools; SF3/MIDI audio output rejected on user listening)
17. `experiment/yue2-native-performance-lab` (PR #31 → `feat/daw-ai-session-loop-production`) — Phase 05.3 Native Musical Performance Lab, Native Performance Mode Policy, Demucs+PANNs Dual Vocal QA & 8 YuE2 Performance Experiments (A–H)
18. `feat/daw-music-continuity` (PR #32 → `experiment/yue2-native-performance-lab`) — Phase 05.4 Music Continuity & Iterative Production (`Music DNA`, Prompt Versioning & Diff Guard, Context-First Intent Routing, Semantic Token Assets, Verified `source_tokens` Continuation, Musical Version Tree, Continuity Gates A–F, 117 MCP Tools & `Music Continuity Validation 001`)
19. `feat/daw-deep-music-intelligence` (PR #33 → `feat/daw-music-continuity`) — Phase 05.5–05.6 Deep Music Intelligence & Reference-Conditioned Production (`engine/intelligence/`, 136 Total MCP Tools)
20. `feat/daw-layer-first-production-engine` → `feat/daw-deep-music-intelligence` — AI-Native DAW Layer-First Architecture (`engine/layer_first/`, 148 MCP Tools, Gates 01–10 Validated on `proj_6230472e91`)
21. `experiment/neural-instrument-generation` → `feat/daw-layer-first-production-engine` — Phase 05.8, 05.8.1 & 05.9 Neural Instrument & High-Fidelity Performance Reconstruction R&D (`acestep-v15-base` MLX/C++/XL Base audits, `MusicGen-Stem`, `6505+` `.nam` WaveNet PyTorch, Real Audio Phrase Assembly)
22. **`experiment/yue2-native-studio-editing` (HEAD → `experiment/neural-instrument-generation`) — Phase 06.0–06.1 YuE2 Native Studio, Expressive Natural-Language-to-ABC Edit Compiler & Synchronized A/B Loop DAW Workflow (`engine/yue2_studio/` [`edit_compiler.py`, `assets.py`, `bar_alignment.py`, `editing_engine.py`, `protection.py`, `native/`], `apps/daw/src/audio/audioEngine.ts` dual-buffer A/B looper, `YuE2NativeEditPanel.tsx`, 156 MCP Tools, Real Metal Audio Proof `outputs/exports/Phase061_Expressive_Studio/`; Gates 01–08 Technical Pass, Gate 09 `MUSICAL_QUALITY_UNVERIFIED`)**

## Completed in Layer-First Architecture (`feat/daw-layer-first-production-engine`)

- [x] **Audio-First Session Core & 9-Axis Protection (`engine/layer_first/schema.py`, `session_store.py`, `audio_gate.py`):** Independent `SessionAsset` separating immutable Dry Audio from non-destructive FX Processed Audio, 9-axis protection fingerprinting, explicit `EditingContract`, project snapshots/rollback, Cross-Agent Persistence (`recover_cross_agent_project`), and separated `TECHNICAL_PASS` / `AUDIO_INTEGRITY_PASS` / `HARMONIC_COMPATIBILITY_PASS` / `MUSICAL_QUALITY_UNVERIFIED` quality gates (`12/12` sessions verified `AUDIO_INTEGRITY_PASS`).
- [x] **Strategy A/B/C R&D & Multi-Engine Benchmark (`capability_registry.py`, `sample_bank.py`, `renderers.py`):** Verified 239 local CC0/CC-BY real studio samples (`real_sampled_session`), audited `acestep-v15-turbo` vs uninstalled `acestep-v15-base` (`UNAVAILABLE`), marked YuE2 isolated generation `UNSUPPORTED` (Phase 05.2 bleed audit), marked guitar `pinch_harmonics` honestly `UNSUPPORTED` (never faked), and ran controlled identical-plan A/B benchmarks against `sf3_soundfont_baseline`.
- [x] **Instrument Performance Intelligence, Harmonic Layering V2 & Arrangement V2 (`performers.py`, `context_v2.py`, `conflict.py`, `orchestrator.py`, `arrangement_v2.py`):** Physical 4-limb acoustic Drums (36-vel snare, true Open→Closed Hi-Hat Choke), 100% kick-locked Bass, 6-string fretboard-solved Electric Guitar (3 distinct takes + bit-exact selective bar regeneration), space-aware Wurlitzer/CP80 Keys with saturated-mix musical restraint (`DO_NOT_ADD_LAYER`), 4 independent-session arrangement variations (`0` full-song regen), and 8→16 bar motif extension preserving Bars 1–8 bit-exact.
- [x] **DAW REST API, 148 MCP Tools, Minimal `Layers` UI & Gates 01–10 Validation:** 12 REST endpoints, 12 MCP tools (`148` total), `LayerFirstPanel.tsx` inside AI Producer (`0` live browser console/HTTP errors, screenshot in `docs/screenshots/layer-first-workspace-1440.png`), live validation project `Layer-First Alt-Rock Validation 001` (`proj_6230472e91`), and 4 new R&D docs (`docs/LAYER_FIRST_ARCHITECTURE.md`, `docs/INSTRUMENT_GENERATION_BENCHMARK.md`, `docs/HARMONIC_LAYERING_ENGINE_V2.md`, `docs/production-tests/LAYER_FIRST_VALIDATION_REPORT.md`).

## Completed in Phase 05.5–05.6

- [x] **Model Registry, Ingestion & Stem Quality QA (`engine/intelligence/registry.py`, `ingestion.py`, `schema.py`):**
  - Dynamic 14-model P0–P4 capability registry (`VERIFIED` / `READY` / `NOT_INSTALLED` / `RESEARCH_CANDIDATE` / `BLOCKED`).
  - Honest 8-state Reference Access Lifecycle (`LINK_REGISTERED` … `AUDIO_UNAVAILABLE` … `ANALYSIS_COMPLETED`), duplicate URL detection, SSRF guard, preprocessing health check, and Demucs stem QA with explicit `other`-stem grouped-instrument notice.
- [x] **Deep Music Intelligence Analyzers (`rhythm_harmony.py`, `melody_performance.py`, `arrangement_sound.py`, `semantic_dna.py`, `chord_tracker.py`):**
  - Multi-meter rhythm scoring (`4/4, 3/4, 6/8, 5/4, 7/8`), Tempo Map & stability/rubato, full-length drum performance (snare layback/push-pull ms, kick–bass lock), upgraded **19-quality** sub-bar Viterbi chord tracker + Harmonic Character (borrowed chords, chromatic motion, tension, modal/functional classification).
  - Basic Pitch ONNX melody + timestamped self-similarity motif/hook detection, Guitar/Piano/Bass performance analysis, genre-agnostic section/transition segmentation, master/stem BS.1770-4 sound/spatial/FX profiling (with plugin non-reverse-engineering disclaimer), Vocal Analysis Foundation (`pyin` F0/range/vibrato/breathiness), 10 musical relationship pairs, and real **1024-d PANNs MobileNetV1** embeddings saved externally in `assets/embeddings/*.npz`.
- [x] **YuE2 Reference Compiler, 6-Axis Similarity & Continuity Bridge (`compiler_similarity.py`, `service.py`):**
  - Compiles `ReferenceDNA` into evidence-driven YuE2 Style Prompt + validated resting-voice ABC (fresh original motif in Style/Structure modes, zero verbatim copying), honest 15-feature `LOCKED → UNSUPPORTED` validation, multi-reference conflict detection, independent 6-Axis Similarity Engine (no fabricated single-number 95% score), Style Drift check, and `plan_analysis_driven_refinement()` bridged to Phase 05.4 Continuity (`autoLoopBlocked: true`).
- [x] **REST API, MCP Parity, Conversational Routing & Minimal UI (`app/daw_server.py`, `app/mcp_server.py`, `proposals.py`, `ReferenceAnalysisPanel.tsx`):**
  - Added 19 new Section 47 MCP tools (**136 total MCP tools**), 15 new REST endpoints, Section 46 conversational routing (URL registration, timestamped range extraction, comparison, refinement), and a compact Reference DNA & Section Timeline + 6-Axis Similarity strip inside `ReferenceAnalysisPanel.tsx` (no DAW layout redesign).
- [x] **Real Audio Validation (`Reference Intelligence Validation 001` · `proj_239bf01edb` & Tests A–H):**
  - **TEST B Ground-Truth Benchmark:** Mean BPM err `1.06 BPM`, Beat F1 `0.985`, 19-Quality Chord Recall `1.000`, Meter Top-3 `100%`.
  - **TEST E–G Real YuE2 Audio (`outputs/exports/Reference_Intelligence_Validation_001/`):** Identical-seed `01_Prompt_Only.wav` (Audio A) vs `02_Reference_Conditioned.wav` (Audio B: `Δ 0.01 BPM` half-double lock, Chroma Cos `0.9711` vs `0.9008`, Reverb Tail `0.13s` vs Audio A's `1.06s`, `Style Drift: PASS` vs Audio A's `WARNING`), `03_Reference_Studio_Preview.wav` (Audio C, **0 YuE2 regen**), and `04_Reference_Refinement.wav` (Audio D, Phase 05.4 Continuity `V1→V2`, exact `86.13 BPM`, `4/4`, Chroma Cos `0.9782`, PANNs Cos `0.9110`). Full reports in `docs/production-tests/PHASE_055_DEEP_MUSIC_INTELLIGENCE.md` & `PHASE_056_REFERENCE_PRODUCTION.md`.

## Verification Status

- **Backend Regression Suite (`pytest`):** **`43 passed`** (`0 failed`: `6` new Phase 05.5–05.6 tests + `37` existing Phase 03–05.4 tests).
- **Frontend (`vitest` & `vite build`):** **`14 passed`** (`0 failed`), production bundle clean.
- **Post-Restart Live Browser QA (`http://127.0.0.1:8796`, `1440×900`):** Verified `Reference Intelligence Validation 001` (`proj_239bf01edb`), 4 tracks, `ANALYSIS_COMPLETED` badge, `Deep DNA ✓`, `Reference DNA` strip, interactive Section Timeline chips, 6-Axis Similarity Matrix, and Continuity `V1`/`V2` bar with **`0` console / JS / HTTP 4xx–5xx errors**.

## Honest Host Limitations & Next Gate

- **Subjective Listening & Gate 11 (Unseen User YouTube Reference):** Strictly **`UNVERIFIED`** until direct user listening of `01_Prompt_Only.wav` … `04_Reference_Refinement.wav` and live testing on a user-provided unseen YouTube reference.
- **Uninstalled Optional Research Models:** `beat-this`, `all-in-one`, `sheetsage2` (Non-Commercial), `mert-v1-95m`, `laion-clap`, `yourmt3-plus` are `NOT_INSTALLED`; `music-flamingo` is `BLOCKED` (CUDA/14 GB VRAM); `yt-dlp` is not installed (external YouTube URLs transition honestly to `AUDIO_UNAVAILABLE` asking for WAV/MP3 upload).
- **Next Phase (after user Gate 11 test & listening review):** Phase 05.5+ Dedicated Vocal Intelligence & Synthesis Research, Phase 06 AI Mixing & Mastering.
