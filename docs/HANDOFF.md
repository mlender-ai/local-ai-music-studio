# HANDOFF.md — Multi-Agent Handoff

> **⚠️ DAW DEVELOPMENT ON HOLD (Phase 07 · 2026-12-08)**  
> **현재 DAW UI/타임라인, 독립 세션 확장, MCP 도구 추가, 신규 VST/모델 설치, 프로젝트 아키텍처 재설계는 전면 HOLD 상태입니다.**  
> Phase 07에서는 오직 공통 음악 제작 지능(`engine/production_intelligence/`)과 실제 음원 완성도 회복(Gates 1–7)에만 집중했습니다.

## December Table · 2026-12-13

[제작 회고](production-tests/DECEMBER_TABLE_PRODUCTION_REVIEW.md)와 [파일 검증표](production-tests/DECEMBER_TABLE_EXPORTS.md)를 함께 확인한다. 사용자가 지정한 반주는 18번 Live Groove Instrumental, 현재 가창 믹스는 24번이다. 후속 편곡인 Afterglow와 혼동하지 않는다. 마지막 후렴의 발음과 호흡은 사용자 청취 확인이 남아 있다.

## Phase 07 Snapshot (`feat/music-production-intelligence-recovery`)

- **Base Branch / Commit:** `handoff/phase062-after-hours-gaps` @ `7ff7d704ea1beae9a5de4b8a60afaacc58d96cd3`
- **Active Working Branch:** `feat/music-production-intelligence-recovery`
- **New Genre-Agnostic Production Engine (`engine/production_intelligence/`):**
  - `time_alignment.py` · `crossfade_guard.py` · `rhythm_collision.py` · `instrument_tuning.py` · `harmonic_context.py` · `audio_integrity.py` · `reference_v2.py` · `composition_plan.py` · `continuation_engine.py` · `vocal_intelligence.py` · `revision_guard.py` · `quality_gate_v2.py`
- **Key Technical Discoveries Corrected vs Prior Handoff:**
  1. **YuE2 Long-Form Capacity (Refuted 16–44 Bar Myth):** Compiled `yue-synth` (`prompt.h`/`sampling.h`/`pipeline.h`) supports `YUE2_CONTEXT = 24,576`, `ABC <= 4,096` tokens, `semantic <= 9,000` frames (**`360.0s`**), and single-chunk NAR up to **`~451s`** using only **`~5.6–5.7 GB` RAM** on 24 GiB Apple Silicon.
  2. **YuE2 Audio Conditioning Honesty:** Only `YuE2-3B-Q8_0.gguf` and `YuE2-Vae-F32.gguf` are installed locally. External reference-WAV audio-prompt conditioning (`AudioTokenizer/MERT` GGUF) is **NOT** installed; native `source_tokens` continuation works strictly on YuE2-generated semantic tokens (such as `F2`).
  3. **YuE2 Negative-Prompt Trap:** Including negative timbre words (`"zero violin"`, `"zero strings"`) in `style` triggers those instruments in attention! Always use **positive-only timbre prompts**.
  4. **Exact Bar-Aligned 2-Hop Continuation + Short-Context Guided CFG Breakthrough (`v7`/`v7b`/`v7c`):**
     - Matching ABC prefix bars strictly to anchor time (`24 bars = 53.33s` for `53.20s`) eliminated Verse 2 lyric truncation and yielded a clean calm deadpan spoken-rap Verse 2 (`v7b_hop1_s9971`, all 4 user lines verbatim) with Chorus-only Vocoder and zero excessive ad-libs.
     - Removing `[E2G2B2]` bracket chords from `V: Ins` (keeping clean single-line `V: Ins`) plus slicing Hop 2 semantic context to ONLY the final 20s Bridge+Launch (`trim_semantic_tokens_for_range()`, `88.88..108.84s`) with guided `cfg_scale=1.8` broke 109s minimal-arrangement inertia: lifting isolated solo `guitar` from `-77.94 dB` (`v6`) to **`-28.98 dB` (`+48.96 dB`!)** while preserving `0:00..108.84s` (including `F2` `0:00..8.83s`) **100% bit-exact** (`maxDiff=0.00000012`, all 3 seams click-free) and ending with an unclipped `"You know there's nothing I could do"` + `13.8s` resolving `Em9` groove (`natural_eos_stop_token`).
  5. **macOS Demucs CPU & 48 kHz Alignment Guard:** Running `htdemucs_6s -d mps` on Apple Silicon can produce silent/corrupted `bass`/`drums` stems (`<-45 dB`); always use `-d cpu` and resample `44.1 kHz` Demucs outputs cleanly to `48 kHz` before writing stems or indexing timestamps.
  6. **Open-Source SVC Apple Silicon MPS Bug & CPU Bit-Accurate Fix:** Both `Seed-VC` and `YingMusic-SVC` produce `-35..-46 dBFS` noise corruption when run on `mps` (`torch 2.15`); forcing `--cuda cpu --fp16 False` (3 parallel `OMP_NUM_THREADS=4` workers) with `.float()` F0 tensors and `semi_tone_shift=0` yields crystal-clear `-10 dBFS` studio-grade True-Dry human vocals while preserving 100% exact Japanese pronunciation and melody. In 38s Chorus 2 A/B benchmarking (`ACE-Step 1.5 Base` vs `Seed-VC` vs `YingMusic-SVC`), `ACE-Step 1.5 Base` failed Japanese lyric/melody preservation whereas 50-step CPU `YingMusic-SVC` (`syz.wav` ref, `01_PureHuman`) won user selection.
- **Reproducible Phase 07 Commands:**
  ```bash
  # Gate 1 failure reproduction + Phase 03-09 intelligence unit/Hypothesis tests (24 tests)
  .venv/bin/pytest -v tests/test_phase070_gate1_failure_detection.py tests/test_phase070_production_intelligence.py

  # Phase 07 v7 F2-Preserved Calm Rap V2 + Chorus-Only Vocoder + Polyphonic Guitar/Chord Solo + Unclipped Outro pipeline
  .venv/bin/python scripts/production/phase070_v7_f2_clean_rapv2_proof1.py
  .venv/bin/python scripts/production/phase070_v7b_hop1_rapv2_ch2_bridge.py
  .venv/bin/python scripts/production/phase070_v7c_hop2_guided_polyphonic_solo.py
  .venv/bin/python scripts/production/phase070_v7_f2_finalize_and_audit.py
  ```
- **Local Audio Deliverables (`outputs/exports/Phase070_Quality_Recovery/` — gitignored WAVs):**
  - **Latest Validated v7 `F2`-Preserved Full-Song Master:**
    - **`AFTER_HOURS_Phase07_v7_F2_Master.wav`** (`2:52.8`, `108 BPM`, `48 kHz / 24-bit PCM`, `F2Exact=True`, `Hop1Exact=True`, `AudioInt=PASS`, `RhythmInt=PASS`, `VocalGate=PASS`, Restrained V1 + Calm Deadpan Rap V2 + Chorus-Only Vocoder + Polyphonic Funk Guitar Solo `-28.98 dB` + Full-Band Climax + Unclipped `"You know there's nothing I could do"` & `13.8s` `Em9` Resolving Outro, `AGENT_AUDITED_USER_UNVERIFIED`)
    - `AFTER_HOURS_Phase07_v7_F2_Master_Instrumental_Bed.wav` (48 kHz 5-stem sum)
    - `AFTER_HOURS_Phase07_v7_F2_Master_Separated_Vocal_NOT_TRUE_DRY.wav` (48 kHz CPU `htdemucs_6s`, honestly labeled NOT True Dry)
  - Lineage anchors: `16_v7_f2_clean_rapv2_proof1/v7_f2_clean_rapv2_proof1_s9951.wav` (`0..53.20s`), `18_v7b_hop1_rapv2_ch2_bridge/v7b_hop1_s9971.wav` (`0..108.84s`), `20_v7c_hop2_guided_polyphonic_solo/v7c_hop2_cfg18_s9991_full.wav` (`0..172.80s`)
  - Isolated rejected research takes (`v2`–`v6` + rejected `v7`/`v7b`/`v7c` seeds): `99_rejected_research/`
- **Cross-Genre Original Master v1-Rev5 (`outputs/exports/Phase070_Kieru_Yume_v1Rev5/` — 100% Uncut Electric Guitar Solo + 14s Pure Studio Fade-Out, `Bb major: Ebmaj7–Dm7–Cm7–Bbmaj7`):**
  - **`Kieru_Yume_wo_Daite_Phase07_v1Rev5_Master.wav`** (`5:05.6` [`-71.3s` vs original v1 `6:16.9`, `-31.8s` vs *Hwal Hwal* `5:37.4`], `48 kHz / 24-bit PCM`, zero `tanh` linear headroom `-1.20 dBFS`, `linGain=0.8677`):
    - Preserves 100% of the relaxed `0:00..4:13` song (1-bar V2→Pre2 breath + uniform `1.036×` `Signalsmith Stretch` relaxation, `phaseCorr=0.9453`).
    - Removes ALL extra outro tracks (`s7701` piano, `s7802` clean guitar), ALL mid-solo splices (`ONLY 5 seams`, all `< 0.87`), and ALL artificial FX — keeps `s7604`'s entire 51-second explosive electric guitar solo 100% UNCUT from `4:13.0` and fades out smoothly over its final `14.0s` (`4:50.4–5:04.4`) via a pure studio console fader decrescendo into `1.2s` clean silence.
    - **Verified Metrics (`phase070_kieru_yume_v1rev5_full_song_audit.json`):** `AudioInt=PASS`, `RhythmInt=PASS`, `VocalGate=PASS` (`81.4%`), `DynRange=11.74 dB PASS` (`Ch1=-15.29 dBFS` / `Ch2=-15.37 dBFS`), `Uncut Solo` (`guitar=-19.47 dB`, `vocals=-53.04 dB`), `Solo Fadeout` (`guitar=-24.39 dB`, `piano=-86.52 dB`, `vocals=-52.83 dB`), all 5 seams `clickFree=True`, direct ear-audited (**`AGENT_AUDITED_USER_UNVERIFIED`**) + 48 kHz aligned `_Instrumental_Bed.wav` & `_Separated_Vocal_NOT_TRUE_DRY.wav`.
  - **Latest Final Commercial Release Master & Compact Delivery Pack (`outputs/exports/Phase070_Kieru_Yume_FINAL_RELEASE/`, `v1-Rev6.11` Zero-`1:45`-Stutter Exact-4/4 2-Bar Mirror Spot 1 + Zero-`1:41`-`"なあああ〜"` + Exact-4/4 Bridge-to-Solo — ZERO Demucs/SVC, strict Phase 08 Change Budget = 1 surgical variable over `v1-Rev6.10`: replaced off-grid `22.85->25.147s` join with `D2_quietvalley_70ms_preB1` [`s9522 22.530s -> FXA 22.359s`, `70ms` pre-kick xfade inside `-38.8 dB` quiet valley, `cc=0.5368`, `g=0.9870`, `deltaRatio=0.521` @ `1:44.9`] -> 4 UNCUT native `FXA` beats matching 2절's 2-bar `7.08s` clean guitar break straight into `壊れてしまってもいいよ` [`1:48.2`, zero splice near vocal] + `-54.7 dB` drumless whisper `このままで` -> ORIGINAL `s7402` Chorus 1 [`1:54.6`, `deltaRatio=0.640`]; Spot 2 `h2b_tight_s8605` -> ZERO-COLLISION ORIGINAL `s7501` Chorus 2 [`3:23.6`, `deltaRatio=1.280`]; Spot 3 `OPT_A2` exact-4/4 Beat-4 live drum fill [`4:25.2`, `deltaRatio=0.592`] -> 100% UNCUT ORIGINAL 51s solo & 14s fade-out; `5:18.6`, `I=-11.0 LUFS`, `LRA=5.1 LU`, ALL 9 seams `clickFree=True <= 1.280`, `AudioInt=PASS`, `invertedPhaseBlocks=0`, `44.1 kHz / 16-bit` TPDF dither):** `Kieru_Yume_wo_Daite_FINAL_MASTER.mp3` (`12.16 MB`, 320k CBR, `TP=-1.6 dBTP`), `.m4a` (`9.92 MB`, 256k AAC, `TP=-1.7 dBTP`), `.flac` (`31.00 MB`, lossless, `TP=-1.6 dBTP`), `_CD_16bit.wav` (`53.60 MB`) — full-bandwidth `44.1 kHz / 192 kbps` spotlight ear audit completed (`phase070_kieru_yume_final_release_master_audit.json`, script `scripts/production/phase070_kieru_yume_v1rev611_final_release_master.py`, `AGENT_AUDITED_USER_UNVERIFIED`).
  - **Prior Baselines & Archived Rejected Research (`99_rejected_research/`):** `v1-Rev7`/`v1-Rev7.1` (archived SVC vocal conversion research), `v1-Rev6.10` (`5:16.1`), `v1-Rev6.9` (`5:19.7`), `v1-Rev6.8` (`5:24.0`, rejected for slow-blues genre drift), `v1-Rev6.7` (`5:18.6`), `v1-Rev6.6` (`5:15.0`), `v1-Rev6.5` (`4:25.9`, rejected for altering original Chorus 1/2 & Solo), `v1-Rev6.4` (`5:15.6`), `v1-Rev5` (`5:05.6`), `v1-Rev4` (`4:59.6`), `v1-Rev3` (`5:35.0`), `v1-Rev2` (`5:34.3`), and `v1-Rev` (`5:23.6`, `s7101[0:00..36.12s]` bit-exact).
  - Scripts & Audits: `scripts/production/phase070_kieru_yume_v1rev_{stage1_from_s7101,stage2_ch2_bridge,stage3_solo_and_bookend_outro,stage3a_puresolo,finalize_and_audit}.py`, `scripts/production/phase070_kieru_yume_v1rev2_relaxed_breath_seamless_outro.py`, `scripts/production/phase070_kieru_yume_v1rev3_{native_guitar_outro,build_and_audit}.py`, `scripts/production/phase070_kieru_yume_v1rev4_zero_stop_guitar_outro.py`, `scripts/production/phase070_kieru_yume_v1rev5_uncut_solo_pure_fadeout.py`, `scripts/production/phase070_kieru_yume_v1rev6_clean_3seam_master.py`, `scripts/production/phase070_kieru_yume_v1rev63_{spot3_bridge,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev64_{hopA_breaks_and_spot3,hop1b_and_hop2b_tight,spot1_hira,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev65_{unified_arcs,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev66_final_release_master.py`, `scripts/production/phase070_kieru_yume_v1rev67_{spot1_2nd_twin,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev68_{spot1_hop1a_from_v1,spot1_hop1b_whisper,s9411_extend,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev69_{spot1_hop1a_exact97p68,spot1_hop1a_highcfg,spot1_hop1b_2nd_mirror,spot1_drumstop_whisper,short_ctx_drumless,posonly_whisper,posonly_tight_twin,exact_lyrics_posonly,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev610_{spot1_hop1a_zero_naaa,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev611_final_release_master.py`, `scripts/production/phase070_kieru_yume_v1rev7_full_human_vocal.py` (archived SVC research), `docs/production-tests/phase070_data/phase070_kieru_yume_v1rev{,2,3,4,5}_full_song_audit.json`, `phase070_kieru_yume_final_release_master_audit.json`, `phase070_kieru_yume_v1rev7_human_vocal_final_audit.json`.
- **Full Audit & Evidence Reports:** `docs/production-tests/PHASE_070_MUSIC_QUALITY_RECOVERY.md` (`AFTER HOURS`) · `docs/production-tests/PHASE_071_KIERU_YUME_WO_DAITE_PRODUCTION_REPORT.md` (〈消えゆく夢を抱いて〉 full `v1`→`v1-Rev6.11` Zero-`1:45`-Stutter Exact-4/4 2-Bar Mirror Spot 1 + Exact-4/4 Bridge→Solo Final Master & SVC R&D rollback).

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
