# Phase 05.8 — Neural Instrument Generation R&D Benchmark Report

> **Subjective Listening Status:** **`FAILED_LISTENING_AUDIT` (User + Direct Audio Inspection Confirmed)**  
> **CRITICAL CORRECTION (2026-12-02):** Direct listening of `03_`–`10_` and `extract` confirmed severe audio quality breakdown in `acestep-v15-base` `lego`/`extract` guitar outputs (underwater warbling, metallic/kazoo distortion, garbled digital artifacts, and near-total high-frequency loss `HF > 8 kHz = 0.00–0.03%`). Objective `htdemucs_6s` bucket share (`80–97%`) and chroma cosine (`0.84–0.97`) failed to catch perceptual audio corruption. See **Section 9 (Root-Cause Audio Diagnostics)** below.

- **Repository:** `https://github.com/mlender-ai/local-ai-music-studio`
- **Branch:** `experiment/neural-instrument-generation`
- **Host:** Apple M5 · `24.0 GiB` Unified RAM · macOS · Python `3.12` + `torch 2.10.0` (MPS) + `mlx 0.32.4` (Apple Silicon GPU)
- **Disk Budget:** `22 GiB` free before install → `16 GiB` free after installing `ACE-Music/acestep-v15-base` (`4.788 GB`, MIT) separately from untouched `acestep-v15-turbo`

---

## 1. Candidate Engines Audit (Sections 02 & 10)

| Engine | Status | Model / Revision | License | Size / Peak RSS | Isolated Guitar Support | Honest Verdict |
|---|---|---|---|---|---|---|
| **Engine A: ACE-Step 1.5 Base** | **EXECUTED & VERIFIED** | `ACE-Music/acestep-v15-base` (`e432212f`) via MLX-DiT + MLX-VAE | MIT | `4.79 GB` disk / **`4.1–4.5 GB` RSS** | **Yes** (`lego` / `extract` / `complete`, 12 track classes) | **Top viable neural engine** for independent DAW stem generation |
| **Engine A-XL: ACE-Step 1.5 XL Base** | `NOT_EXECUTED` (Hardware Bound) | `ACE-Music/acestep-v15-xl-base` (`220c1166`) | MIT | `19.95 GB` (4 shards) | Yes | Exceeds remaining `16 GiB` free disk & unsafe in FP16/BF16 on `24 GiB` RAM. Viable future path via `acestep.cpp` GGUF (`Q4_K_M` 2.99 GB / `Q8_0` 5.31 GB) |
| **Engine B: `acestep.cpp`** | `AUDITED_NOT_BUILT` | `ServeurpersoCom/acestep.cpp` + `Serveurperso/ACE-Step-1.5-GGUF` (`666ac702`) | MIT / Apache-2.0 | `1.45–5.31 GB` GGUF | **Yes** (`src/task-types.h` confirms `lego`, `extract`, `complete` on Metal `MTL0`) | Python MLX-DiT already ran at `4.1–4.5 GB` RSS & ~45s diffusion with zero OOM/NaN; C++ runtime recommended if quantized XL-Base is adopted next |
| **Engine C: MusicGen-Stem** | `AUDITED_NOT_EXECUTED` | `facebook/musicgen-stem-6cb` (`eddaf053`) & `7cb` (`92dc2ee2`) | **`cc-by-nc-4.0` (Non-Commercial)** | `4.40 GB` | **No** (only 3 coarse stems: `drums`, `bass`, `other`) | Architectural mismatch (cannot isolate guitar from `other`) + non-commercial license. Never substituted with plain MusicGen |
| **Engine D: StemGen** | `ARCHITECTURE_REFERENCE` | ICASSP 2024 (`arXiv:2312.08723`) | Research Paper Only | N/A | N/A (no public weights) | No open weights/code released; retained as masked-token stem-conditioning design reference only |
| **Engine E: YuE2 + Neural Stem Separation** | **EXECUTED & VERIFIED** | `htdemucs` (4-stem) vs `htdemucs_6s` (6-stem) on CPU | MIT | `105–160 MB` | **Yes** (`htdemucs_6s` dedicated `guitar` stem: `22.34%` vs `other` `0.01%`) | **Essential hybrid backbone**: cleanly strips YuE2 guitar while preserving natural YuE2 drums+bass (`45.63%`) |

---

## 2. YuE2 Golden Reference & 4-Stem vs 6-Stem Demucs Benchmark (Sections 04 & 07)

- **Golden Reference (`00_YuE2_Golden_Reference.wav`):** Exact 8-bar window (`5.163s – 26.496s`, `21.333s`, 48 kHz Stereo PCM_24) from `04_Just_RefDNA_v2_VocalRock_Verse1.wav`: Bars 1–4 Intro Riff (`5.163s–15.861s`) + Bars 5–8 Verse 1 (`15.861s–26.496s`), tempo `89.29 BPM` half-time (`178.58 BPM` double-time rock), key `G major / E minor` rock tonality, RMS `-16.58 dBFS`.
- **Previous DAW Baseline (`01_Previous_DAW_Baseline.wav`):** Bit-exact copy of `Layer_First_AltRock_Validation_001/Final_8Bar_Core_Mix_After_Rollback.wav` (`127.84 BPM`, `E minor`, `15.0s`, RMS `-18.39 dBFS`).

| Separator (CPU, Spike-Free) | Runtime | Sum Recon SNR | Phase Corr | `drums` | `bass` | `guitar` | `vocals` | `piano` | `other` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `htdemucs` (4-stem) | `8.27s` | `32.98 dB` | `0.99979` | `21.86%` | `23.01%` | *(merged in `other`)* | `20.5%` | *(merged)* | `22.57%` |
| **`htdemucs_6s` (6-stem)** | `14.34s` | `27.4 dB` | `0.99921` | `21.7%` | `23.93%` | **`22.34%`** | `19.95%` | `0.0%` | **`0.01%`** |

- **`02_Fixed_Backing_Track.wav` Verification:** Composed strictly from `htdemucs_6s` `drums + bass` (`45.63%` energy retained; `22.34%` guitar and `19.95%` vocals completely removed). Waveform correlation with removed YuE2 guitar = **`0.0872`**, with removed vocals = **`0.021`**.

---

## 3. Gate 1 — ACE-Step 1.5 Base `lego` Source Conditioning Proof (Section 05.2)

Identical prompt + identical seed (`seed=2026058`, `steps=50`, `cfg=7.0`, `shift=3.0`, `thinking=False`) run on two completely different backing tracks:
- **Backing A:** `02_Fixed_Backing_Track.wav` (YuE2 drums+bass, `21.333s`, ~89.3/178.6 BPM, G rock) → Generated **`21.320s`**, `guitar 80.50%`, `drums+bass bleed 0.49%`, `max_xcorr_with_backing = 0.0163`.
- **Backing B:** `backing_B_eminor_128bpm.wav` (128 BPM E minor drums+bass, `15.000s`) → Generated **`15.000s`**, `guitar 97.47%`, `drums+bass bleed 0.00%`, `onset_corr = 0.4512`.
- **Cross-Comparison (`gen_A` vs `gen_B`):**
  - Zero-lag corr = **`0.0083`**, Max windowed xcorr (`±50ms`) = **`0.028`**
  - Harmonic diagonal margin = **`+0.0152`** (`chroma(genA, backingA) = 0.9017`, `chroma(genB, backingB) = 0.8638`)
  - **`src_audio_conditioning_proven = True`** (Issues `#809` & `#1375` verified resolved on local vendor commit `ca1e85f`).

---

## 4. Section 11 Stem Integrity, Isolation & Context Validation Across All Neural Runs

All runs used `acestep-v15-base` (`is_turbo_model=False`, `thinking=False`, `steps=50`, `cfg=7.0`, `shift=3.0`, `ode/euler`, `enable_normalization=False`, Native MLX-DiT + MLX-VAE, peak RSS `4.1–4.5 GB`).

| Experiment / Output | Target | Time | RMS | Target Share (`htdemucs_6s`) | Drums+Bass Bleed | Max XCorr w/ Backing | Chroma Cosine | Objective Verdict & Honest Flags |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `Gate1_Cond_A` | guitar | 85.5s | -17.57 dBFS | **80.5%** | 0.49% | 0.0163 | 0.9017 | `PASS_OBJECTIVE_CHECKS` (None) |
| `Gate1_Cond_B` | guitar | 83.4s | -19.01 dBFS | **97.47%** | 0.0% | 0.0164 | 0.8638 | `PASS_OBJECTIVE_CHECKS` (None) |
| `03_ACE_Base_Guitar_A (Raw Alt-Rock)` | guitar | 73.3s | -16.17 dBFS | **85.31%** | 4.44% | 0.0611 | 0.8393 | `PASS_OBJECTIVE_CHECKS` (None) |
| `04_ACE_Base_Guitar_B (Expressive)` | guitar | 101.5s | -13.0 dBFS | **82.46%** | 0.02% | 0.0334 | 0.9694 | `WARN` (UNWANTED_VOCAL_BLEED(13.4%)) |
| `05_ACE_Base_Guitar_C (Minimal)` | guitar | 94.3s | -17.04 dBFS | **59.95%** | 39.85% | 0.0759 | 0.961 | `WARN` (DRUMS_BASS_BLEED(39.85%)) |
| `Extract_YuE2_Guitar (task=extract)` | guitar | 88.5s | -22.0 dBFS | **84.73%** | 0.12% | 0.1755 | 0.9734 | `PASS_OBJECTIVE_CHECKS` (None) |
| `Layer_Step2_Neural_Bass (on drums)` | bass | 99.5s | -9.53 dBFS | **99.98%** | 99.98% | 0.0216 | 0.9411 | `PASS_OBJECTIVE_CHECKS` (None) |
| `Layer_Step3_Neural_Guitar1 (on drums+bass)` | guitar | 83.9s | -17.99 dBFS | **71.78%** | 0.36% | 0.0503 | 0.9017 | `PASS_OBJECTIVE_CHECKS` (None) |
| `Complete_Bass_Guitar (task=complete)` | guitar | 103.0s | -13.77 dBFS | **9.28%** | 90.64% | 0.1051 | 0.8683 | `WARN` (LOW_TARGET_ISOLATION(9.28%), DRUMS_BASS_BLEED(90.64%)) |
| `Edit1_Guitar_More_Aggressive` | guitar | 87.7s | -15.0 dBFS | **95.78%** | 3.16% | 0.0106 | 0.9187 | `PASS_OBJECTIVE_CHECKS` (None) |
| `Edit2_Guitar_Sparser_Syncopated` | guitar | 100.5s | -15.08 dBFS | **96.61%** | 3.27% | 0.0238 | 0.9584 | `PASS_OBJECTIVE_CHECKS` (None) |
| `Edit3_Bars5to8_Spliced_Stem` | guitar | 106.1s | -16.17 dBFS | **91.77%** | 4.39% | 0.0345 | 0.9159 | `PASS_OBJECTIVE_CHECKS` (None) |

*(Note: For `Layer_Step2_Neural_Bass`, `target_energy_share_pct = 99.98%` is `bass`, and actual non-target `drums` bleed is `0.00%`; Batch 1 JSON reported `drums+bass` sum before the validator filter excluded the target stem itself — fixed immediately in `validator.py` for Batch 2 onward.)*

---

## 5. Gate 4 — Selective Guitar Recomposition & Non-Destructive Rollback Proof (Section 09)

- **Take History (`selective_recomposition_ledger.json`):**
  1. `take_00_guitar_A_initial` → `03_ACE_Base_Guitar_A.wav`
  2. `take_01_more_aggressive` → `edit1_guitar_more_aggressive.wav` (`guitar 95.78%`)
  3. `take_02_sparser_syncopated` → `edit2_guitar_sparser_syncopated.wav` (`guitar 96.61%`)
  4. `take_03_bars5to8_bends_harmonics` → `edit3_guitar_bars5to8_spliced_stem.wav` (Bars 1–4 `0.000s–10.698s` preserved bit-exact from Take 0; Bars 5–8 `10.698s–21.333s` replaced via full-context `lego` + 15ms equal-power crossfade → `guitar 91.77%`, `untouched_prefix_max_abs_diff = 0.0`, `edited_region_rms_delta = 0.229439`).
- **Protected Tracks Immutability:** `yue2_drums`, `yue2_bass`, and `02_Fixed_Backing_Track.wav` SHA-256 hashes verified **100% unchanged** (`all_unchanged = True`).
- **Rollback Verification:** Verified exact SHA-256 restoration `take_03 -> take_00 -> take_03` (`rollback_verified = True`).

---

## 6. Honest Technical Limitations & Engineering Discoveries

1. **Upstream Partial-Range `lego` Splice Bug (`generate_music.py:481–494`):** Passing partial `[repainting_start, repainting_end]` to ACE-Step 1.5 `lego` invokes `apply_repaint_waveform_splice` using `src_wavs` (the backing track!) outside the edited range, contaminating the isolated guitar stem with drums+bass. **Mitigation implemented in `NeuralPerformanceEngine`:** always run full-context `lego` (`0.0 .. -1.0`) and perform stem-only equal-power splicing onto the existing target stem.
2. **Sparse-Prompt Bleed Sensitivity (`05_ACE_Base_Guitar_C`):** Extremely sparse prompts ("generous rests and silence") can cause `acestep-v15-base` `lego` to synthesize ghost bass/drum bleed during silent gaps (`39.85%` in `05_Guitar_C`, vs only `3.27%` in `Edit2_Sparser_Syncopated` with tighter syncopated stab phrasing). Automatic Section 11 Demucs bleed auditing is therefore mandatory before accepting any take into a DAW lane.
3. **Expressive Lead Formant / Vocal-Band Flag (`04_ACE_Base_Guitar_B`):** `htdemucs_6s` flagged `13.4%` energy in the `vocals` bin on `04_Guitar_B` (0.02% drums+bass bleed, 0.9694 chroma cosine). Human listening is required to confirm whether this is vocal-like overdriven bend/vibrato formant bleed or a faint vocal artifact.
4. **`complete` vs `lego` Semantics:** `task_type="complete"` outputs a full mixed band (drums+bass+guitar combined: `90.64%` drums+bass, `9.28%` guitar), confirming `lego` — NOT `complete` — must power DAW independent track generation.
5. **`extract` vs `htdemucs_6s`:** ACE-Step `extract` yields clean guitar (`84.73%`, `0.12%` drums+bass bleed), but because it is generative latent extraction (`corr = 0.3025` vs `htdemucs_6s` waveform), `htdemucs_6s` remains superior when phase-exact subtraction from a YuE2 mix is needed.
6. **Hardware Boundary for XL-Base:** `acestep-v15-xl-base` (`19.95 GB` FP16/BF16) could not be tested locally on `24 GiB` RAM / `16 GiB` remaining disk. Quantized `acestep.cpp` GGUF (`Q6_K` 4.10 GB / `Q8_0` 5.31 GB) is the concrete next step if XL quality comparison is desired.
7. **Auto-Download Guard Required:** `AceStepHandler.initialize_service` attempts to download `acestep-5Hz-lm-1.7B` (`3.71 GB`) even when `thinking=False`; `_acestep_base_worker.py` installs a strict offline local-artifact precheck to prevent wasted disk/network traffic.

---

## 7. Benchmark Matrix (Section 10 — Objective & Unverified Subjective Columns Separated)

| Evaluation Group | Execution Status | Independent Stem Isolation | Harmonic/Rhythmic Conditioning | Selective Bar Edit + Rollback | Inference Speed (21s clip) | Peak RAM | Subjective Musical Quality |
|---|---|---:|---:|---|---:|---:|---|
| **A. YuE2 Golden Reference** | Executed (Reference) | N/A (Full Mix; 6s-separable `27.4 dB` SNR) | Native Full-Song Cohesion | No (without stem separation) | Pre-generated | N/A | Reference Baseline |
| **B. Previous DAW Baseline (SF3/Rules)** | Executed (Baseline) | 100% (Discrete tracks) | Rule-based MIDI lock | Yes | `< 3s` | `< 0.5 GB` | Rejected by user prior to Phase 05.8 |
| **C. ACE-Step 1.5 Base (`lego`)** | **Executed & Verified** | **`80.5–97.5%`** (watch sparse-gap bleed) | **Proven (`src_audio` + chroma `0.84–0.97`)** | **Yes** (via full-context + stem splice) | `73–106s` (50 steps MLX) | **`4.1–4.5 GB`** | `MUSICAL_QUALITY_UNVERIFIED` |
| **D. YuE2 Stem Hybrid (`htdemucs_6s` + ACE Base)** | **Executed & Verified** | **High** (YuE2 drums/bass + ACE Base guitar) | **Proven** (`09_YuE2_Hybrid_Mix.wav`) | **Yes** (guitar-only edits, YuE2 drums/bass SHA-256 locked) | `14s` sep + `~90s` lego | **`4.5 GB`** | `MUSICAL_QUALITY_UNVERIFIED` |
| **E. Real Multi-Sampled Session Engine** | `NOT_EXECUTED_IN_PHASE_058` | N/A | N/A | N/A | N/A | N/A | `NOT_EXECUTED` |
| **F. MusicGen-Stem / StemGen / XL-Base / `acestep.cpp`** | Audited Only | MusicGen-Stem: 3-stem only (`cc-by-nc`); StemGen: no weights; `acestep.cpp`: 12-stem GGUF | Audited | Audited | N/A | N/A | `NOT_EXECUTED` |

---

## 8. Exported Listening Bundle (`outputs/exports/Neural_Instrument_Generation_RD/`)

All 11 required comparison files are exported as 48 kHz Stereo PCM_24 WAVs (except bit-exact baseline copy) with **zero EQ, compressor, reverb, or limiter** applied:

| File | Description | Duration | SHA-256 (prefix) | Status |
|---|---|---:|---|---|
| `00_YuE2_Golden_Reference.wav` | YuE2 Golden Reference (8 bars: Intro Riff + Verse 1, 5.163–26.496s) | 21.333s | `6df956a7908b` | `MUSICAL_QUALITY_UNVERIFIED` |
| `01_Previous_DAW_Baseline.wav` | Previous DAW Layer-First Baseline Mix (bit-exact copy) | 15.0s | `d4115db8a92e` | `MUSICAL_QUALITY_UNVERIFIED` |
| `02_Fixed_Backing_Track.wav` | YuE2 isolated `drums + bass` ONLY (`htdemucs_6s`, guitar & vocals removed) | 21.333s | `88e8b2df6238` | `MUSICAL_QUALITY_UNVERIFIED` |
| `03_ACE_Base_Guitar_A.wav` | ACE-Step 1.5 Base `lego` Guitar A — Raw Alternative Rock (solo stem) | 21.32s | `6f19b9f92024` | `MUSICAL_QUALITY_UNVERIFIED` |
| `04_ACE_Base_Guitar_B.wav` | ACE-Step 1.5 Base `lego` Guitar B — Expressive Performance (solo stem) | 21.32s | `5aa1392dfd74` | `MUSICAL_QUALITY_UNVERIFIED` |
| `05_ACE_Base_Guitar_C.wav` | ACE-Step 1.5 Base `lego` Guitar C — Minimal Groove (solo stem; note bleed flag) | 21.32s | `5a9064c1c8f7` | `MUSICAL_QUALITY_UNVERIFIED` |
| `06_Guitar_A_In_Context.wav` | Clean level-matched mix: `02_Fixed_Backing_Track` + `03_Guitar_A` | 21.32s | `1416d44493b2` | `MUSICAL_QUALITY_UNVERIFIED` |
| `07_Guitar_B_In_Context.wav` | Clean level-matched mix: `02_Fixed_Backing_Track` + `04_Guitar_B` | 21.32s | `e4d95a576148` | `MUSICAL_QUALITY_UNVERIFIED` |
| `08_Guitar_C_In_Context.wav` | Clean level-matched mix: `02_Fixed_Backing_Track` + `05_Guitar_C` | 21.32s | `987d63db801f` | `MUSICAL_QUALITY_UNVERIFIED` |
| `09_YuE2_Hybrid_Mix.wav` | YuE2 `drums + bass + vocals` + ACE-Step Base Lego Guitar (YuE2 guitar replaced) | 21.32s | `1f92a402d7a2` | `MUSICAL_QUALITY_UNVERIFIED` |
| `10_Selective_Guitar_Edit.wav` | Fixed Backing + Bars 1–4 Guitar A (bit-exact) + Bars 5–8 Bends/Harmonics Edit | 21.32s | `90616ab451e7` | `MUSICAL_QUALITY_UNVERIFIED` |

---

## 9. Root-Cause Audio Quality Diagnostics (`FAILED_LISTENING_AUDIT`)

Following user feedback that every non-original output sounded severely broken/distorted, direct audio listening and a 6-way diagnostic ablation (`outputs/exports/Neural_Instrument_Generation_RD/diagnostics/`) were executed:

| Diagnostic Test | Backend / Settings | Direct Listening Result | Objective Proof |
|---|---|---|---|
| `02_Fixed_Backing_Track.wav` (`htdemucs_6s` drums+bass) | CPU Demucs 6s | **CLEAN** — natural rock drums + bass | `HF > 8 kHz = 3.50%`, `peak = -4.25 dBFS` |
| `vae_roundtrip_pytorch.wav` & `vae_roundtrip_mlx_decode_only.wav` | PyTorch VAE & MLX VAE | **CLEAN** — studio-grade transparent roundtrip | MLX vs PyTorch decode `50.86 dB` SNR; encode `40.2 dB` SNR |
| `F_base_text2music_8s.wav` (`acestep-v15-base` `text2music`) | MLX-DiT, `shift=3.0`, `cfg=7.0` | **CLEAN** — coherent studio rock band guitar+drums+bass | Proves Base weights + MLX-DiT + MLX-VAE are healthy for full-mix `text2music` |
| `step2_ace_lego_bass_on_yue2_drums.wav` (`lego` `track=bass`) | MLX-DiT | **USABLE / CLEAN** — recognizable groovy bassline (mild band-limit) | `bass 99.98%` |
| `A/B/C` (`lego` `track=guitar`, MLX-DiT, `shift=1.0`, `cfg=7.0/1.0/3.0`, `auto/explicit`) | MLX-DiT | **FAILED** — severe digital static, beeping/garbled distortion | Not caused by `shift=3.0`, `cfg=7.0`, or `chunk_mask_mode` |
| `D/E` (`lego` `track=guitar`, **PyTorch MPS DiT**, `shift=1.0`, `cfg=7.0/3.0`) | **PyTorch MPS (`use_mlx_dit=False`)** | **FAILED** — identical garbled electronic/static corruption | Not caused by MLX-DiT backend |
| `ace_base_extracted_guitar.wav` (`extract` `track=guitar` from clean YuE2) | MLX-DiT | **FAILED** — underwater metallic accordion/warble | Even with real guitar in `src_audio`, `acestep-v15-base` degrades guitar texture severely |

### Honest Conclusion & Revised Recommendation
- **DO NOT integrate `acestep-v15-base` `lego`/`extract` for electric guitar into production DAW.** While `acestep-v15-base` works cleanly for `text2music` (and passably for `lego` `bass`), its 2B base checkpoint **fails severely** on solo electric guitar `lego`/`extract` across both MLX and PyTorch MPS backends and across `shift=1.0/3.0`, `cfg=1.0/3.0/7.0`, and `auto/explicit` masks.
- **Validation Blind Spot Caught:** `htdemucs_6s` bucket share (`guitar 80–97%`) + chroma cosine (`0.84–0.97`) gave false confidence because Demucs still labels garbled mid-band noise as "guitar". Perceptual listening and spectral fidelity checks are mandatory.
- **Concrete Next Options:**
  1. Benchmark **`acestep-v15-xl-base` (4B XL Base, GGUF Q6_K/Q8_0 via `acestep.cpp`)** on a single 8-second test first and listen immediately before running any batch.
  2. Explore **YuE2 continuation/inpainting + `htdemucs_6s` stem surgical workflow** (keeping YuE2's proven natural full-band acoustic fidelity).
  3. Investigate dedicated commercial-grade **neural guitar/amp-modeled multi-sampled or diffusion stem models** (never committing to an engine before direct listening passes).

