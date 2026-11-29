# Phase 05.4 · Music Continuity & Iterative Production — Verification Report

**Date:** 2026-11-30  
**Branch:** `feat/daw-music-continuity` (stacked on `experiment/yue2-native-performance-lab` @ `6695c4a`, PR #31)  
**DAW Project:** `Music Continuity Validation 001` (`outputs/daw/projects/proj_653314d183/`)  
**Listening WAV Export Dir:** `outputs/exports/Music_Continuity_Validation_001/`  
**Subjective Musical Continuity Status:** **`UNVERIFIED`** (awaiting direct user listening evaluation — technical & DSP continuity checks do NOT substitute for human listening)

---

## 1. Gate 0 — Root-Cause & Local Project Audit (Read-Only)

Read-only inspection of existing local DAW projects (`outputs/daw/projects/`) and export sessions (`outputs/exports/`) confirmed every root cause identified in Section 4:

| Audited Local Project / Session | Recorded History & Observed Continuity Failure |
|---|---|
| `Radiohead_Experimental_Daug_Suite_82bpm` (`proj_821caf1d4f`) | Original WAVs, `semantic_tokens.csv` (744 / 4,475 frames), `intro_piano.abc`, `full_suite.abc`, and `request.json` existed in `outputs/exports/.../work/`, but `project.json` had `plans=0, takes=0, tokFiles=0, abcFiles=0` (complete lineage gap inside DAW). |
| `Radiohead_TheBends_Emotional_Suite_74bpm` (`proj_37e186f77e`) | Full stage1/stage2 tokens & ABC existed in export `work/`, not tracked inside DAW project. |
| `Pale_Blue_Dot_FakePlastic_Audition` / `Pale_Blue_Dot_GainedAcoustic_4Piece_76bpm` (`proj_b733171f76`, `proj_a010684379`) | Iterative user edits suffered genre/mood drift toward pop/country-rock when prompts/chords reset, plus negative-prompt token poisoning (`no violin` activating string tokens). |
| `Radiohead_FakePlastic_AndrogynousVocal_74bpm` (`proj_2469cd1632`) | Real vocal project (75 BPM, G major); used read-only for TEST 07 vocal compatibility regression. |
| `Native_Performance_Lab_001` (`proj_bdb68c87bd`) | 15 takes with tokens/ABC in `takes/`, but no unified Music DNA or Version Tree linking iterative revisions. |

**Code-level root causes eliminated in Phase 05.4:**
1. **Stateless Genre Detection (`director.py`):** `_detect_genre()` previously ran on only the latest sentence and fell back to `rnb_neosoul` on follow-up edits. Now inherits active `MusicDNA` (`genre`, `bpm`, `key`, `scale`, `chordProgression`, `motif`, `mood`, `vocalProfile`, `seed`) whenever `intent != NEW_MUSIC`.
2. **Native Performance Template Overwrite (`proposals.py`, `yue2_adapter.py`):** Hardcoded `neosoul_piano_rhodes` / `funk_guitar_riff` templates previously overwrote existing rock/alternative project identity. Now blocked whenever `continuity.inheritedFromMusicDna == True`.
3. **Missing Generation Lineage & Token Asset Management (`daw_jobs.py`, `schema.py`):** YuE2 `--tokens` and `plan.abc` are now persisted as immutable local project assets (`assets/tokens/*.tokens.csv`, `assets/scores/*.abc`) with SHA-256 verification and model compatibility checks — never bloating `project.json`.
4. **Unused `source_tokens` Continuation (`daw_jobs.py`, `yue2_adapter.py`):** Real `source_tokens` + `source_start`/`source_end` + `--max-seq 16384` + original-prefix-preserving splicing (`splice_continuation_preserving_original`) is now wired directly into DAW generation jobs.

---

## 2. Gate 0 / TEST 02 — YuE2 Runtime Capability Audit (`yue2.cpp e646d52`)

Installed on local Apple Silicon host: `yue-plan`, `yue-synth`, `YuE2-3B-Q8_0.gguf` (3.63 GB), `YuE2-Vae-F32.gguf` (505.9 MB). Optional `yue-tokenize` / `MERT-v2-FullSong-F32.gguf` / `realaudio-tokenizer` are **NOT installed**.

| Capability | Verified Status | Empirical Evidence / Honest Limitation |
|---|---|---|
| 1. Fresh Generation | `SUPPORTED_VERIFIED` | AR LM + NAR Flow Matching + Oobleck VAE 48 kHz Stereo. |
| 2. Prompt-conditioned Generation | `SUPPORTED_VERIFIED` | `style` + `lyrics` conditioning verified. |
| 3. ABC-conditioned Generation | `SUPPORTED_VERIFIED` | `abc` + `cot: full\|melody` + `check_resting_voice()`. |
| 4a. Semantic Token Resynthesis — **Replay** | `SUPPORTED_VERIFIED` | **TEST 02 (10.00s, 250 tokens, same style & seed=1997):** Skipped AR LM (`15.3s` NAR+VAE). **`chroma_cos = 0.9975`**, **`env_corr = 0.9455`**, centroid delta `-6.8 Hz` (`289.5 -> 282.7 Hz`), `max_pcm_diff = 0.1431` (high musical fidelity, NOT bit-exact PCM). |
| 4b. Semantic Token Resynthesis — **Reinterpretation** | `PARTIALLY_SUPPORTED` | **TEST 02 (10.00s, 250 tokens, changed style + seed=2026 + cfg=3.0):** Skipped AR LM (`13.4s`). Melody/harmony strongly locked (**`chroma_cos = 0.9730`**, **`env_corr = 0.8635`**) while acoustic rendering shifted (`centroid delta = -38.7 Hz`, `max_pcm_diff = 0.3493`). **Cannot** replace or remove isolated instruments. |
| 5. Source Token Continuation | `SUPPORTED_VERIFIED` | Verified in V4 below (`0.0s..23.4s`, 585 tokens, `--max-seq 16384`). Must preserve original WAV verbatim before join point. |
| 6. Audio-conditioned Generation | `UNSUPPORTED_LOCAL` | `yue-tokenize`, `MERT-v2`, and `realaudio-tokenizer` are not installed on this host. |
| 7. Selective Audio Inpainting | `UNSUPPORTED` | Not supported by `yue2.cpp` / YuE2. Blocked honestly without silent full regeneration. |
| 8. Instrument Replacement / Isolated Removal | `UNSUPPORTED` | YuE2 outputs unified stereo mixes; Demucs 4-stem groups guitar/piano/keys/synth into `other`. Blocked honestly with alternatives. |

---

## 3. Gate 8 / TEST 03 — `Music Continuity Validation 001` (`proj_653314d183`)

**Base Original V1 (NOT regenerated):** Reused verbatim from existing Radiohead-family experimental art-rock take `Radiohead_Experimental_Daug_Suite_82bpm/work/stage1_solo_piano/solo_piano_intro.wav` (`82 BPM`, `G minor` with `Daug`, `seed=1997`, strictly instrumental, `Vocal QA: PASS`).

### A. Version Tree

```text
Music Continuity Validation 001 (proj_653314d183)
  V1 Original (Reused Radiohead Art-Rock Prelude · 29.76s · Approved Baseline)
    └── V2 Musical Refinement (Developed Piano Phrasing · 29.64s · score_conditioned_variation)
          ├── V3 Sound Design (DAW EQ + Tape + Convolution Hall · 29.64s · ZERO YuE2 Regen)
          │     └── V4 Continuation Bridge (source_tokens 0..23.4s + 6-bar Bridge · 41.48s · native_continuation)
          └── [TEST 05 Verified Branch Point -> V3-B ready without touching V3/V4]
```

### B. Listening WAV Deliverables (`outputs/exports/Music_Continuity_Validation_001/`)

All 4 WAVs are **48 kHz Stereo PCM 24-bit**, headroom-safe (`truePeak <= -1.19 dBTP`), **`0` clipped samples**, level-matched without aggressive limiting:

| Version | Listening WAV | Duration | Integrated LUFS | True Peak | Clipping | Edit Method | YuE2 Regen? | Vocal QA | User Listening |
|---|---|---:|---:|---:|---:|---|---|---|---|
| **V1** | `00_Original_V1.wav` | `29.759s` | `-17.52 LUFS` | `-1.95 dBTP` | `0` | `fresh_generation` (Reused verbatim) | **No** | `PASS` | `APPROVED` (base) |
| **V2** | `01_Refined_V2.wav` | `29.639s` | `-19.23 LUFS` | `-1.19 dBTP` | `0` | `score_conditioned_variation` | Yes (DNA + ABC + seed=1997) | `PASS` | **`UNVERIFIED`** |
| **V3** | `02_Sound_Design_V3.wav` | `29.639s` | `-18.73 LUFS` | `-1.19 dBTP` | `0` | `studio_sound_design` (DAW FX) | **No (0 calls)** | N/A (V2 preserved) | **`UNVERIFIED`** |
| **V4** | `03_Continuation_V4.wav` | `41.479s` | `-19.80 LUFS` | `-1.19 dBTP` | `0` | `native_continuation` (`source_tokens`) | Yes (Bridge only, `--max-seq 16384`) | `PASS` | **`UNVERIFIED`** |

### C. Music DNA, Prompt History & Generation Parameters

| Version | User Request | Preserved DNA Fields | Changed Fields | Seed / CoT / CFG | Token & ABC Assets |
|---|---|---|---|---|---|
| **V1** | Radiohead 계열의 실험적이고 어두운 `G minor / Daug` 아트록 피아노 전주 | Root DNA (`alternative_rock`, `82 BPM`, `G minor`, `Gm-Daug-Ebmaj7-Daug-Cm7-F#dim-Gm-Daug`, `instrumental_strict`) | `initial_creation` | `seed=1997`, `cot=full`, `cfg=1.85` | `744` tokens (`29.76s`), `intro_piano.abc` |
| **V2** | `"기존 음악의 분위기와 정체성은 유지하면서 중심 악기의 연주를 조금 더 발전시켜줘."` | `genre`, `bpm`, `key`, `chords`, `motif`, `mood`, `vocalProfile` | `instrument:piano` (richer inner voicing & dynamic phrasing) | `seed=1997`, `cot=full`, `cfg=2.0` | `741` tokens (`29.64s`), `continuity_developed_from_v1_abc` |
| **V3** | `"지금 음악은 유지하고 공간감과 음색을 조금 더 세련되게 만들어줘."` | All composition/performance fields (`HARD_LOCK` original audio) | `soundProfile` (`parametric_eq`, `saturation` tape 28%, `reverb` hall 18%) | Inherited (ZERO regen) | Inherits V2 `SemanticTokenAsset` & `AbcScoreAsset` |
| **V4** | `"지금 음악에서 자연스럽게 이어지는 짧은 브릿지를 만들어줘."` | `genre`, `bpm`, `key`, `chords`, `motif`, `mood`, `vocalProfile`, `[0..23.36s]` prefix audio (`HARD_LOCK`) | `arrangement:bridge` (`% interlude` 6-bar bridge `Ebmaj7-Cm7-Daug-Gm-F#dim-Gm`) | `seed=1997`, `cot=full`, `cfg=2.0`, `max_seq=16384` | `source_tokens` `[0.0s..23.4s]` (585 tokens) -> `1037` output tokens (`41.48s`) |

### D. Continuity Quality Gate (Gates A–F) Summary

| Transition | Gate A (Intent) | Gate B (Prompt) | Gate C (Structure) | Gate D (Actual Audio) | Gate E (Asset Integrity) | Style Drift | Gate F (Subjective) |
|---|---|---|---|---|---|---|---|
| **V1 → V2** | `PASS` (`REFINE_EXISTING`) | `PASS` (0 drift) | `PASS` | `chroma=0.6991`, `pannsCos=0.968`, `clip=0` | `PASS` (`origHashOk=True`) | `PASS` | **`UNVERIFIED`** |
| **V2 → V3** | `PASS` (`SOUND_DESIGN`) | `PASS` (0 drift) | `PASS` | `chroma=0.9987`, `env=0.9983`, `pannsCos=0.998`, `widthDelta=+0.0059`, `clip=0` | `PASS` (`origHashOk=True`) | `PASS` | **`UNVERIFIED`** |
| **V3 → V4** | `PASS` (`EXTEND_MUSIC`) | `PASS` (0 drift) | `PASS` | **`prefixPcmExact=True`** (`23.355s` untouched), `newBridge=18.079s`, **`click=False`**, `tailChroma=0.7832`, `pannsCos=1.0`, `clip=0` | `PASS` (`origHashOk=True`) | `PASS` | **`UNVERIFIED`** |

---

## 4. Verification Matrix — Tests 01 through 07 & Live DAW QA

| Test | Scenario | Result | Evidence |
|---|---|---|---|
| **TEST 01** | 5 sequential natural-language edits (`기타 줄여 -> 피아노 추가 -> 드럼 실험적 -> 몽환적 -> 브릿지`) with zero audio regen | **PASS** | `tests/test_phase054_music_continuity.py::test_01_context_regression_five_sequential_edits_preserve_dna` — cumulative DNA intact, `alternative_rock` / `82 BPM` / `G minor` / `Gm-Daug` preserved across all 5 steps, 6-node prompt chain. |
| **TEST 02** | Minimal 10s Semantic Token Resynthesis (Replay vs Reinterpretation) | **PASS** | Empirically verified on `yue-synth`: Replay (`chroma=0.9975`, `env=0.9455`, non-bit-exact PCM), Reinterpretation (`chroma=0.9730`, `centroid -38.7Hz`, cannot swap single instruments). |
| **TEST 03** | Iterative Development V1 → V2 → V3 → V4 on ONE existing Radiohead take | **PASS** (Tech) / **`UNVERIFIED`** (Listening) | 4 real 48 kHz 24-bit WAVs exported; V1 untouched, V2 DNA-refined, V3 pure DAW FX (0 YuE2 regen), V4 real `source_tokens` continuation (`23.36s` exact prefix + `18.08s` seamless bridge, `click=False`). |
| **TEST 04** | Unsupported Selective Edit (`"이 음악에서 기타만 빼고 나머지는 전부 유지해줘."`) | **PASS** | Blocked cleanly across UI, REST, and MCP (`action="unsupported_selective_edit"`, `silentFallbackBlocked=True`, `silentRegenerationBlocked=True`, honest alternatives presented, original WAV hash untouched). |
| **TEST 05** | Branch & Revert (`V4 -> V2` + branch `V3-B`) | **PASS** | Verified on both unit tests and `proj_653314d183`; V2 DNA/prompt/tokens activated while V1, V2, V3, V4 all remain completely preserved. |
| **TEST 06** | Persistent Continuity after DAW server restart (`http://127.0.0.1:8796`) | **PASS** | Restarted `app.daw_server`; verified via live REST & MCP that `V4` active, `V1` approved, 4 versions, 4 prompt versions, feedback memory, follow-up `alternative_rock` routing, and TEST 04 block all survive restart identically. |
| **TEST 07** | Vocal vs Instrumental Compatibility Regression | **PASS** | Verified read-only on real vocal project `proj_2469cd1632` (preserves `hasVocals=True`, `instrumentalOnly=False` on follow-up drum edit) + unit lyrics check + instrumental project `proj_653314d183` (preserves `instrumentalOnly=True`). |
| **Automated Tests** | Backend `pytest` + Frontend `vitest` & `vite build` | **PASS** | Backend **`35 passed`** (`9` new Phase 05.4 + `26` existing Phase 03–05.3 regressions), Frontend **`14 passed`**, TypeScript build clean, **117 MCP tools** registered (`+13` continuity tools). |
| **Live Browser QA** | `http://127.0.0.1:8796` @ `1440×900` | **PASS** | Opened `Music Continuity Validation 001` (`proj_653314d183`), verified all 4 tracks/waveforms/markers, minimal `DNA · V4 (← V3)` bar inside AI Producer, live `V2 <-> V4` switch, live TEST 04 blocked response card, **`0` console/page/HTTP 4xx–5xx errors**. |

---

## 5. Honest Limitations & Open Items

1. **Subjective Musical Continuity (`Gate F = UNVERIFIED`):** User listening is required on `00_Original_V1.wav` through `03_Continuation_V4.wav` before declaring subjective continuity approved.
2. **Stereo Mix Instrument Isolation:** YuE2 produces unified stereo audio; removing or replacing a single instrument inside the Demucs `other` stem (guitar/piano/keys/synth) remains `UNSUPPORTED` and is explicitly blocked with honest alternatives.
3. **Audio-Conditioned Tokenization:** `yue-tokenize` / `MERT-v2` / `realaudio-tokenizer` are not installed locally (`UNSUPPORTED_LOCAL`), so native continuation requires semantic tokens saved at generation time (`SemanticTokenAsset`).
4. **Phase 05.5 Readiness:** `VocalProfileDNA.vocalDnaExtension` provides a clean non-breaking hook for Phase 05.5 Vocal Intelligence once Phase 05.4 listening verification is approved.
