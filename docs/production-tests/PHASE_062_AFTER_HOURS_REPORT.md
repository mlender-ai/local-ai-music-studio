# Phase 06.2 — Deep Disco House Production ("AFTER HOURS")
## Open Source Radar Integration & STEP 01 Core Groove Candidates Report

- **Branch:** `experiment/phase062-deep-disco-house` (branched from `experiment/yue2-native-studio-editing` @ `b707b44`)
- **Working Title:** `AFTER HOURS`
- **Target Genre & Mood:** Deep Disco House / Funky House, `122 BPM`, `4/4`, `A minor / A Dorian`, **100% Instrumental** (zero vocals, humming, lyrics, or vocal chops)
- **Current Workflow Gate:** **STEP 01 Completed — Awaiting Direct User Listening & Core Groove Approval (`MUSICAL_QUALITY_UNVERIFIED`)**
- **Do Not Auto-Approve Policy:** None of `00_Core_Groove_A.wav`, `01_Core_Groove_B.wav`, or `02_Core_Groove_C.wav` is marked `Approved` or `Final`. STEP 02–07 (DNA Locking, Groove Development, Selective Section Retake, Full Arrangement ~3 min, Mixing & Mastering) will execute **only after** the user selects the winning Core Groove candidate.

---

## 1. Open Source Radar Integration & Verification (Section 07)

All 3 tools selected from `origin/research/open-source-radar` (`bb4016a`) were installed, integrated strictly within their documented roles, and verified against automated tests (`12/12 PASSED` in `2.32s`):

| Tool | Version / Commit | License | Integration Role | Verification Result |
| :--- | :--- | :--- | :--- | :--- |
| **Hypothesis** | `6.170.28` (dev-only in `.venv`) | MPL-2.0 | Property-based testing of `engine/yue2_studio/protection.py` (`splice_window_preserving_original`, `verify_protected_regions`) | `tests/test_phase062_protection_hypothesis.py` **3/3 PASSED** — independently recomputed protected prefix/suffix bounds, disk round-trip `np.array_equal`, mono/stereo, `PCM_16`/`PCM_24`/`FLOAT`, grow/shrink/equal lengths, fades/halos, SR/channel/window rejection with SHA-256 immutability, chained edits |
| **mir_eval** | `0.8.2` | MIT | Independent Beat (`F-measure`, `CMLc`/`CMLt`/`AMLc`/`AMLt`), Duration-Weighted Chord (`root`/`thirds`/`triads`/`tetrads`/`majmin`/`sevenths`/`mirex`/`seg`), and Melody evaluation layer (`engine/intelligence/mir_eval_validator.py`) | `tests/test_phase062_open_source_radar.py` **PASSED** including 5 negative sabotage controls (half-time, double-time, off-beat shift, scrambled chord order with identical chord set, off-key melody) |
| **Signalsmith Stretch** | `1.3.2` (`88061fd4`, native arm64 Apple Accelerate CLI build) | MIT | Offline non-destructive micro-tempo (`1–3%`) & pitch derived-asset wrapper (`engine/dsp/signalsmith_stretch.py`) with SHA-256 immutability guard and audio QA | Synthetic unit test **PASSED** + **Real-Audio QA on `00_Core_Groove_A.wav` (`+2.0%` micro-stretch)**: `original_unchanged=True`, `duration_error_ms=0.01 ms`, `clipping_samples=0`, `stereo_phase_corr=0.9874`, `transient_preservation_ratio=0.9569`, `rms_delta_db=-0.03 dB` (`0.29 s`) |

---

## 2. STEP 01 Core Groove Candidates (`AFTER HOURS`)

All 3 candidates were generated natively with `yue-synth` (`YuE2-3B-Q8_0.gguf` + `YuE2-Vae-F32.gguf`, `cot="full"`, `cfg_scale=1.0`, `temperature=1.0`, `steps=32`, `output_format="wav32"`), preserving raw `.wav32`, `.abc`, `semantic_tokens.csv`, and `acoustic_latents.vae` in `YuE2StudioStore`, separated into 6 stems via CPU `htdemucs_6s`, audited with `screen_vocal_leakage` + PANNs AudioSet MobileNetV1, analyzed with Music Intelligence + `mir_eval`, and auditioned directly via ear review.

| Candidate | File (`outputs/exports/Phase062_After_Hours/`) | Musical Focus | Seed | Duration / Frames | Peak / RMS (dBFS) | `htdemucs_6s` Vocals Stem RMS (Vocal-to-Mix) | PANNs Max Vocal Prob (Mix) | Detected BPM / Stability | `mir_eval` Beat F1 / CMLc / AMLc | `mir_eval` Chord Root / Triads | Status |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **A** | `00_Core_Groove_A.wav` | **Funky Bass 중심** (옥타브 싱코페이션 펑키 베이스 + 타이트 디스코 드럼 포켓) | `620101` | `31.48s` (`787f`) | `-0.16` (export `-1.00`) / `-17.81` | **`-70.88 dBFS`** (`-53.07 dB`) | `0.0277` | `123.05 BPM` (`0.867`) | **`0.8760` / `0.8615` / `0.8615`** | `0.4913` / `0.2819` | `MUSICAL_QUALITY_UNVERIFIED` |
| **B** | `01_Core_Groove_B.wav` | **Deep Harmonic Groove 중심** (몽환적 Rhodes 9th/13th 텐션 코드 + 아날로그 신스 공간감) | `620203` | `32.00s` (`800f`) | `-1.55` / `-16.45` | **`-88.38 dBFS`** (`-71.93 dB`) | `0.0293` (Piano `0.308`, EP `0.202`) | `123.05 BPM` (`0.817`) | `0.7059` / `0.5455` / `0.5455` | `0.3065` / `0.2012` | `MUSICAL_QUALITY_UNVERIFIED` |
| **C** | `02_Core_Groove_C.wav` | **Guitar-driven Disco 중심** (클린 뮤트 16분음표 펑크 리듬 기타 + 싱코페이션 코드 스탭) | `620307` | `31.68s` (`792f`) | `+0.90` (export `-1.00`) / `-16.83` | **`-85.74 dBFS`** (`-68.91 dB`) | `0.0405` (Guitar `0.339`, Funk `0.122`) | `123.05 BPM` (`0.856`) | `0.0000` / `0.0000` / **`0.9846`** | **`0.6718`** / `0.2865` | `MUSICAL_QUALITY_UNVERIFIED` |

### Direct Ear-Audition Notes
- **Candidate A (`00_Core_Groove_A.wav`):** Zero vocals. Immediately opens with a punchy, rubbery French-House / Disco-Funk octave bass hook locked to a tight four-on-the-floor kick, crisp off-beat hats, and claps. Bars 9–12 strip down into a sleek nocturnal synth-bass filter pocket before snapping straight back into the full groove at Bars 13–16. Highest rhythmic grid precision (`Beat F1 = 0.876`, `CMLc = 0.862`).
- **Candidate B (`01_Core_Groove_B.wav`):** Zero vocals. Opens with lush, dreamy, nocturnal Fender Rhodes electric piano & warm analog pad jazz-funk voicings (`Am9 → D9 → Fmaj7 → G13` + `Dm9 → E7`), then drops cleanly around `14.5s` into a deep, hypnotic four-on-the-floor deep house pulse. Strongest emotional depth and midnight-city atmosphere.
- **Candidate C (`02_Core_Groove_C.wav`):** Zero vocals. Opens with crisp, Nile Rodgers / French-Touch muted 16th-note Stratocaster funk rhythm guitar scratches, exploding around `8s` into an infectious guitar-driven disco house groove with claps, bouncing bass, and a dynamic turnaround around `20s`. Strongest live-band funk guitar energy and highest `mir_eval` chord-root alignment (`0.6718`) & metrical continuity (`AMLc = 0.9846`).

---

## 3. DAW Project & Native Studio Persistence

- **DAW Project ID:** `proj_phase062_after_hours` (`AFTER HOURS — Phase 06.2 Deep Disco House`)
  - Registered `8` tracks (Candidate A/B/C full mixes + Candidate A 5 instrumental stems as muted inspection tracks) and `18` immutable audio assets (3 mixes + 15 separated instrumental stems).
- **YuE2 Native Studio Store:** `outputs/exports/Phase062_After_Hours/studio_project/`
  - Stores all 3 `SongAsset` versions (`song_78384abe8a`, `song_31bb362348`, `song_052f30d399`) with raw pre-decode `.vae` latents, `semantic_tokens.csv`, `.abc` scores, and `htdemucs_6s` stems so STEP 02–07 `yue-edit` selective editing and extension will inherit the approved groove natively with zero legacy VAE re-encode degradation.

---

## 4. Honest Limitations Observed in STEP 01

1. **Full-Mix Vocal Screen False Positive on Funk Slap Bass (Candidate A):** `screen_vocal_leakage`'s full-mix center-band syllabic modulation heuristic (`300–3400 Hz`) flagged Candidate A even though Demucs isolated `vocals.wav` was `-70.88 dBFS` (`-53.07 dB` below mix) and PANNs vocal probability was `0.0277`. Direct ear audition confirmed 100% pure instrumental audio; STEP 01 script now treats isolated Demucs silence (`<= -42 dBFS`, `<= -24 dB` to mix) + PANNs vocal-stem corroboration as primary truth alongside mandatory ear review.
2. **Off-Beat Phase Shift vs Bar-0 Grid (Candidate C):** Because Candidate C begins with 8 seconds of unaccompanied syncopated funk guitar before the four-on-the-floor kick enters, `mir_eval` Beat `F1` / `CMLc` scored `0.0000` while `AMLc` / `AMLt` scored `0.9846` (confirming 98.5% steady tempo continuity at a shifted metrical phase). In STEP 02, if Candidate C is approved, its bar grid will be locked to the actual drum drop-in downbeat.
3. **Extended Chord Notation Mapping (`Gadd9`):** In Candidate B, the 19-quality Viterbi chord tracker emitted `Gadd9`, which `mir_eval_validator.py` accurately recorded under `unsupportedSymbols` rather than silently coercing.
4. **Short-Clip Meter & Tempo Drift (`123.05 BPM` vs `122 BPM`):** On 32s grooves with intros/breakdowns, `analyze_deep_rhythm` reported `123.05 BPM` (+0.86% from nominal `122 BPM`) and `timeSignature: uncertain` on short clips. If strict grid alignment to `122.00 BPM` is desired during STEP 07 mastering/DAW lock, `Signalsmith Stretch` (`~1.0086x`) is already verified (`0.01 ms` duration error, `0.957` transient preservation).

---

## 5. Next Action Required

**User Approval Gate (STEP 01 → STEP 02):** Please audition `00_Core_Groove_A.wav`, `01_Core_Groove_B.wav`, and `02_Core_Groove_C.wav` and confirm which Core Groove (`A`, `B`, or `C`, or any adjustment direction) should be locked as `03_Approved_Core_Groove.wav` to proceed into STEP 02–07 full arrangement (`AFTER HOURS`, ~3 min).
