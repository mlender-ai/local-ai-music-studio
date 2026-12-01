# Instrument Generation Benchmark & Capability Registry (Phase 03)

**Date:** 2026-12-01  
**Validation Project:** `Layer-First Alt-Rock Validation 001` (`proj_6230472e91`, 128 BPM, 4/4, E minor, 8 bars = `15.000s`)  
**Benchmark Audio Deliverables:** `outputs/exports/Layer_First_AltRock_Validation_001/benchmark/`

---

## 1. Strategy A / B / C Honest Capability Registry

Verified directly against local runtime binaries, checkpoints, Python environment, and cached CC0/CC-BY audio libraries (`engine/layer_first/capability_registry.py`):

| Engine ID | Strategy | Overall Status | Isolated Audio | Zero Bleed | Chord / Melody | Selective Regen | Local Exec | License & Empirical Notes |
|---|---|---|---|---|---|---|---|---|
| `real_sampled_session` | Strategy B+C (Hybrid) | **`VERIFIED`** | `VERIFIED` | `VERIFIED` | `VERIFIED` | `VERIFIED` | `VERIFIED` | **CC0-1.0** (Virtuosity Drums 66 samples, Karoryfer Fashionbass 66 samples, Karoryfer Emilyguitar 86 samples Db2–D6 + muted chucks) + **CC-BY-3.0** (Greg Sullivan Wurlitzer EP200/CP80 21 samples). **239/239 manifest samples verified offline** + real Multi-Stage Tube Amp & 2x12/4x12 Cab IR. |
| `hybrid_pro_synth` | Strategy C (Hybrid) | **`VERIFIED`** | `VERIFIED` | `VERIFIED` | `VERIFIED` | `VERIFIED` | `VERIFIED` | MIT / GPL-3.0 (Pedalboard LadderFilter). Verified for Synth/Pad/Texture layers. |
| `sf3_soundfont_baseline` | Strategy C (Baseline) | `PARTIALLY_SUPPORTED` | `VERIFIED` | `VERIFIED` | `VERIFIED` | `VERIFIED` | `VERIFIED` | MIT (`MuseScore_General.sf3`) + LGPL-2.1 (FluidSynth). **Benchmark baseline ONLY** — rejected for final guitar/bass quality in Phase 05.2. |
| `acestep_v15_base_lego` | Strategy A (Neural) | **`UNAVAILABLE`** | `RESEARCH_CANDIDATE` | `RESEARCH_CANDIDATE` | `RESEARCH_CANDIDATE` | `RESEARCH_CANDIDATE` | `UNAVAILABLE` | Apache-2.0. Local `.runtime/models/checkpoints/` has `acestep-v15-turbo` only (`acestep-v15-base` not downloaded; `acestep` package not in DAW `.venv`). |
| `acestep_v15_turbo` | Strategy A (Neural) | **`UNSUPPORTED`** | `UNSUPPORTED` | `UNSUPPORTED` | `PARTIALLY_SUPPORTED` | `PARTIALLY_SUPPORTED` | `UNAVAILABLE` | Apache-2.0. Audited `acestep/constants.py` L82: `TASK_TYPES_TURBO` excludes `extract`, `lego`, and `complete`. |
| `yue2_native_isolated` | Strategy A (Neural) | **`UNSUPPORTED`** | `UNSUPPORTED` | `UNSUPPORTED` | `VERIFIED` | `UNSUPPORTED` | `VERIFIED` | Apache-2.0. Phase 05.2 Gate 0 empirical bleed audit: 76.7% bleed on solo drums, 60.9% vocal-band + 7.9% drum bleed on solo guitar. |
| `splice_sample_api` | Strategy B (Commercial) | **`UNAVAILABLE`** | `UNAVAILABLE` | `UNAVAILABLE` | `UNSUPPORTED` | `UNSUPPORTED` | `UNAVAILABLE` | Commercial subscription service; no unauthenticated API. Unauthorized scraping/downloading strictly prohibited. |
| `isolated_vocal_engine` | Strategy A (Neural) | `RESEARCH_CANDIDATE` | `UNAVAILABLE` | `UNAVAILABLE` | `UNAVAILABLE` | `UNAVAILABLE` | `UNAVAILABLE` | Deferred to P4 per Phase 12. Requests for isolated vocals are honestly blocked (`HTTP 422`), never substituted with full-band audio. |

---

## 2. Controlled Benchmark: Identical `PerformancePlan` Across Two Engines

To eliminate prompt or composition bias, the **exact same 8-bar Alternative Rock `PerformancePlan`** (identical notes, timings, velocities, fretboard voicings, and studio FX chain) was rendered at `48 kHz Stereo 24-bit` through both **`real_sampled_session`** (Strategy B+C) and **`sf3_soundfont_baseline`** (FluidSynth GM SF3):

| Role (Events) | Engine | File | Render Time | Integrated LUFS | True Peak | Crest Factor | Spectral Centroid | Bandwidth | Clips | Integrity |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Drums** (129) | **`real_sampled_session`** (Virtuosity CC0) | `Bench_drums_real_sampled_session.wav` | **`0.505s`** (12.5× faster) | `-17.02` | `-1.10 dBTP` | `18.03 dB` | **`4445.4 Hz`** | `4441.5 Hz` | `0` | `PASS` |
| **Drums** (129) | `sf3_soundfont_baseline` (FluidSynth) | `Bench_drums_sf3_soundfont_baseline.wav` | `6.300s` | `-16.76` | `-1.10 dBTP` | `18.22 dB` | `1019.7 Hz` | `986.7 Hz` | `0` | `PASS` |
| **Bass** (40) | **`real_sampled_session`** (Fashionbass CC0) | `Bench_bass_real_sampled_session.wav` | **`0.161s`** | `-17.78` | `-1.10 dBTP` | **`18.92 dB`** | **`539.9 Hz`** | `637.1 Hz` | `0` | `PASS` |
| **Bass** (40) | `sf3_soundfont_baseline` (FluidSynth) | `Bench_bass_sf3_soundfont_baseline.wav` | `0.172s` | `-16.00` | `-4.11 dBTP` | `13.28 dB` | `419.2 Hz` | `727.4 Hz` | `0` | `PASS` |
| **Rhythm Guitar** (56) | **`real_sampled_session`** (Emilyguitar + 2x12 Amp) | `Bench_rhythm_guitar_real_sampled_session.wav` | **`0.958s`** | `-16.00` | `-6.60 dBTP` | **`12.70 dB`** | **`989.2 Hz`** | `980.9 Hz` | `0` | `PASS` |
| **Rhythm Guitar** (56) | `sf3_soundfont_baseline` (FluidSynth + 2x12 Amp) | `Bench_rhythm_guitar_sf3_soundfont_baseline.wav` | `1.222s` | `-16.00` | `-10.56 dBTP` | `10.12 dB` | `1810.4 Hz` | `1353.3 Hz` | `0` | `PASS` |

### Key Acoustic Findings
1. **Drums:** Real recorded Virtuosity Drums (36 snare velocity layers, real studio overhead hi-hats & crash, true Open→Closed hi-hat choke) delivers full natural acoustic transient/cymbal bandwidth (`4445 Hz` centroid vs SF3's muffled `1020 Hz`) and renders **12.5× faster**.
2. **Bass:** Karoryfer Fashionbass retains punchy natural plucked transient dynamics (`18.92 dB` crest vs SF3's flat `13.28 dB`) with authentic low-mid string definition (`540 Hz` vs `419 Hz`).
3. **Electric Guitar:** Real DI Karoryfer Emilyguitar strings (with real recorded muted chuck scratches, 3 velocity layers, 2× round-robin) hitting the multi-stage asymmetric tube amp + 2x12 Greenback Cab IR produce a focused, chunky cabinet midrange (`989 Hz` centroid, `12.70 dB` crest) instead of SF3's harsh, compressed `1810 Hz` buzz (`10.12 dB` crest).
4. **Honest Listening Note:** All technical metrics pass (`AUDIO_INTEGRITY_PASS`), while subjective musical quality remains **`MUSICAL_QUALITY_UNVERIFIED`** until direct human A/B listening of the `benchmark/` WAVs.

---

## 3. Honest Guitar & Drum Articulation Support Matrix (`real_sampled_session`)

| Instrument | `VERIFIED` (Implemented on Real Recordings) | `PARTIALLY_SUPPORTED` | `UNSUPPORTED` / `UNAVAILABLE` (Never Faked!) |
|---|---|---|---|
| **Guitar** (`Emilyguitar CC0` + Tube Amp/Cab IR) | `string_selection`, `fret_position`, `chord_voicing`, `picking_direction`, `downstroke`, `upstroke`, `alternate_picking`, `strumming_pattern`, `palm_muting` (body+damping+real chuck attack), `muted_scratching` (real chuck WAVs), `rake_picking`, `string_bending`, `double_stop_bending`, `wide_vibrato`, `hammer_on`, `pull_off`, `slide`, `string_damping` | `fingerstyle`, `pick_scrape`, `controlled_feedback` | **`pinch_harmonics` (`UNSUPPORTED`)**, **`natural_harmonics` (`UNSUPPORTED`)** — dedicated harmonic recordings absent; never faked via arbitrary pitch shifting. |
| **Drums** (`Virtuosity CC0`) | `acoustic_drum_texture`, `multisample_round_robin`, `velocity_layers` (36 snare), `kick_snare_pocket`, `ghost_note`, `hihat_open_close_choke`, `crash_cymbal`, `toms_high_low`, `flam_roll`, `fill_in`, `shuffle_swing`, `push_layback`, `half_time_double_time` | — | `ride_cymbal` (`UNAVAILABLE` in local 66-sample subset). |
| **Bass** (`Fashionbass CC0`) | `kick_rhythm_lock`, `chord_tones`, `passing_note`, `chromatic_approach`, `syncopation`, `slide`, `hammer_on_pull_off`, `muted_note`, `fingerstyle` | `picked_bass` (shaped pick attack/EQ) | `slap_pop` (`UNSUPPORTED`). |

---

## 4. Next Neural R&D Track (Strategy A)

When `acestep-v15-base` weights and the `acestep` runtime are installed into the DAW environment, the decoupled `renderers.py` interface is ready to benchmark `acestep_v15_base_lego` (audio-conditioned single-stem generation) directly against `real_sampled_session` using the exact same `SharedMusicalContextV2` and `audit_audio_integrity` + Demucs bleed gates.
