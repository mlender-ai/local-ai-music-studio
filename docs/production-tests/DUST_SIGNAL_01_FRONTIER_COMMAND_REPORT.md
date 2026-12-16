# DUST SIGNAL — Original Game Soundtrack 01: *Frontier Command* (Rev2)

**Date:** 2026-12-16  
**Branch:** `feat/controllable-music-production-engine`  
**Active Revision:** **Rev2** *(Rev1 deliverables safely preserved in `outputs/exports/DUST_SIGNAL_01_Frontier_Command/FINAL_DELIVERABLES_Rev1_Backup/`)*  
**Genre:** Cinematic Progressive Rock + Symphonic Rock + Sci-Fi Military Soundtrack  
**Track Status:** **Technical & Direct 8-Clip Agent Ear Audit `PASS`** · **Subjective User Approval: `AGENT_AUDITED_USER_UNVERIFIED`** *(awaiting direct user listening of Rev2)*  
**DAW Policy Compliance:** **DAW DEVELOPMENT ON HOLD** (zero edits to `apps/daw/`, zero new MCP tools, zero new VST installs).

---

## 1. Rev2 Executive Summary — All 4 User Revisions Implemented Surgically

Following direct user listening feedback on Rev1, **Rev2** surgically upgraded the exact 3 musical zones requested using Phase 08's upgraded Apple Metal `yue-edit` (`score_contrastive`, `ar_context_limit`, `allow_end=True`, beat-aligned `allowed_counts`) and sequential YuE2 continuation while **preserving the beloved `112.35 BPM` D-minor rock band core (`Deployment Main Riff → Iron Battalion → Tactical Advance → Armored Push → Desert Silence → Counter Offensive Solo`) bit-exact**:

| # | User Revision Request | Rev2 Engineering Solution & Verified Result |
|---|---|---|
| **1** | **"사막드론 + 솔로첼로가 더 길었으면좋겠어 (40초대까지 서사를 이어가는 느낌)"** | Metal `yue-edit` (`z1_I2_contrastive_cfg195_s9102`) kept `0:00–0:13.0` opening cello/drone and `0:42.9–1:05.6` heavy Marshall riff **100% bit-exact** (`prefExact=True`, `sufExact=True`), seamlessly extending the weeping solo cello narrative through `0:32` and deep desert drone (`bass=-23.51 dB`) all the way to **`0:42.9`**! |
| **2** | **"팜뮤트 보다는 클린 기타 아르페지오 2:33에 나오는 느낌이 더 좋거든 팜뮤트대신에 아르페지오 느낌으로 교체"** | Replaced the entire 16-bar palm-muted intro pulse (`D,3D,3D,2` suppressed via `score_contrastive` `negative_abc` + `negative_style`) with shimmering crystalline clean electric guitar arpeggios (`2:33` *Desert Silence* tone), duetting directly with the solo cello (`0:24–0:32`) and shimmering over the desert drone (`0:32–0:42.9`) into the bit-exact heavy Marshall riff explosion! **Zero palm-mute pulse** in intro or ending. |
| **3** | **"라스트 스탠드에 바이올린같이 오케스트라 요소가 더 가미되면 좋겠어 풍성하게."** | Replaced Hop 3 with lush symphonic violin-forward `z23_B_orchviolins_gainend_cfg180_s9302` → `fin2_B_contrastive_cfg205_s9502`, lifting isolated `Last Stand` (`3:18–4:18`) orchestra stem (`other`) from Rev1's `-31.3 dB` to **`-22.12 dB`** (literally matching heavy electric guitar at `-22.38 dB` — soaring high violins, orchestral strings & French horns trading melodies front-and-center!). |
| **4** | **"마지막에는 fade로 끝나는게아니라 뭔가 기타 게인이 쫭~~하고 나오면서 제대로 마무리해주면 좋겠어."** | Diagnosed high-speed 14s context inertia in 1st/2nd finale passes, reduced `ar_context_limit` to `100` (`4.0s`) with `allow_end=True` + explicit 6-bar sustained D-minor ABC (`ring_R1_yueedit_4sctx_s9601`), achieving **`ended_naturally=True`** on a colossal **5+ second roaring Marshall high-gain electric guitar D-minor power chord ("쫭~~~") + crashing cymbals + soaring final violin chord** releasing naturally into warm studio hall resonance (**ZERO artificial song fade-out!**). |

### Confirmed Rev2 Technical Specifications

| Property | Confirmed Rev2 Measurement |
|---|---|
| **Key / Mode** | **D minor / D Phrygian** (original composition — distinct from Terran Theme 3's E minor) |
| **Tempo / Meter** | **112.35 BPM** · **4/4** (`0.00 BPM` drift locked across all stages!) |
| **Vocals** | **NONE — 100% Pure Instrumental** (`rock-body 0:43..end` CPU `htdemucs_6s` `vocals` stem RMS = **`-67.69 dB`**; full-track `-40.24 dB` reflects acoustic solo cello resonance in `0:00–0:32`; zero human voice verified across all 8 ear-audited clips) |
| **SFX Discipline** | Zero gunfire, explosions, or alarm sirens embedded in the BGM |
| **Full Soundtrack Master** | `4:26.81` (`266.807s`), `48 kHz / 24-bit Stereo WAV`, `73.28 MiB`, **`I = -15.0 LUFS-I`**, `LRA = 11.1 LU`, **`TP = -3.0 dBTP`**, `AudioIntegrity = PASS`, SHA-256 `a426d98e...` |
| **Gameplay Loop (WAV)** | `4:22.457` (`12,597,917` samples), `48 kHz / 24-bit Stereo WAV`, `72.09 MiB`, **`I = -15.0 LUFS-I`**, `TP = -3.0 dBTP`, `loop_seam_wav deltaRatio = 0.553` (`clickFree = True`), SHA-256 `19c9f630...` |
| **Gameplay Loop (OGG)** | `4:22.457`, `48 kHz Stereo OGG Vorbis` (`212.0 kbps` VBR, `6.63 MiB`, `initial_padding = 0`, `LOOPSTART=0`, `LOOPLENGTH=12597917`), **`I = -15.0 LUFS-I`**, `TP = -2.8 dBTP`, `loop_seam_ogg_decoded deltaRatio = 2.418` (`clickFree = True`), SHA-256 `96d54a9b...` |
| **Separated Stems** | 4 time-aligned `48 kHz / 24-bit` (`12,806,717` samples) CPU `htdemucs_6s` stems (`Drums`, `Bass`, `ElectricGuitar_Combined`, `OrchestraAndSynth`) — honestly labeled `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK` |

---

## 2. Reference Acquisition & Real-Audio Musical DNA (*StarCraft — Terran Theme 3*)

Before generating a single bar, the reference track (`https://www.youtube.com/watch?v=a9MqInsKyf0`) was downloaded locally via `.venv/bin/yt-dlp` (`4:28.85`, `48 kHz Stereo`), quantitatively profiled across 18 fifteen-second windows, and **directly ear-audited from `0:00` to `4:28.9`** across 5 overlapping clips (`terran3_part01..05`). Provenance-separated findings are stored in `docs/production-tests/dust_signal_data/ref_terran_theme_3_analysis.json`.

- **Measured Reference Facts:** `129.20 BPM`, `E minor` (`corr = 0.702`), `14.2 dB` RMS dynamic span, stereo width expanding to `0.986` in its mid-track clean electric guitar arpeggio breather.
- **Original Differentiation (DUST SIGNAL Identity):** Zero copied melodies, riffs, scores, or audio. Composed in **D minor / D Phrygian** at **112.35 BPM** with an extended desert drone + solo cello + shimmering clean guitar arpeggio narrative intro, Marshall tube-amp progressive rock riffs, soaring symphonic violins & French horns in *Last Stand*, and a decisive Marshall electric guitar gain ring-out finale.

---

## 3. Rev2 Production Lineage, Failure Diagnostics & Seam Verification

| Stage | Script | Winner & Verified Evidence | Diagnosed & Rejected Candidates |
|---|---|---|---|
| **Stage 1 Rev2 (Intro)** | `dust_signal_rev2_zone1_intro_edit.py` | **`z1_I2_contrastive_cfg195_s9102`** (`drop=42.92s`, `prefExact=True`, `sufExact=True`, `AI=PASS`, `bass=-23.51 dB` deep desert drone, cello+clean arpeggio duet `0:24–0:32`, zero palm-mute) | Compared vs `z1_I1` (cello stops earlier at `0:24`) & `z1_I3` (`score_guided`, lighter drone `-30.15 dB` and clean-crunch lead replacing cello at `0:34`). |
| **Stage 2 & 3 (Core Preserved)** | `dust_signal_02_hop1_...`, `dust_signal_03_hop2_...` | **`ds01_h1_A_cfg150_s8301`** + **`ds01_h2_A_cfg155_s8401`** (100% preserved from Rev1: Iron Battalion → Tactical Advance → Armored Push → `2:29` Desert Silence clean arpeggio → Counter Offensive solo, stopped cleanly before `86s` vocal trigger) | Rev1 Stage 1a `A`/`B`/`C` and Hop 2 `86s` vocal hallucination cleanly excluded. |
| **Stage 4 Rev2 (*Last Stand* Violins)** | `dust_signal_rev2_zone23_orchestral_climax_gain_finale.py` → `dust_signal_rev2_hop4_yueedit_gain_finale.py` | **`z23_B_orchviolins_gainend_cfg180_s9302`** (`other=-19.73 dB`, `+11.6 dB` over Rev1!) → extended via Metal `yue-edit` **`fin2_B_contrastive_cfg205_s9502`** (`other=-21.11 dB`, `guitar=-21.50 dB`, `vocals=-57.34 dB`, `piano=-57.30 dB`, `112.35 BPM`) | `z23_A`/`z23_C` had lower orchestra prominence (`-23.3/-23.6 dB`). 1st finale attempt (`fin_A/B/C` empty ABC `yue-synth`) broke into piano or vocals at `27s` → diagnosed & discarded. |
| **Stage 5 Rev2 (Guitar Gain "쫭~~~" Finale)** | `dust_signal_rev2_hop4_ringout_cadence.py` | **`ring_R1_yueedit_4sctx_s9601`** (`ar_context_limit=100 [4.0s]`, `allow_end=True`, `score_contrastive`, explicit 6-bar sustained D-minor ABC → **`ended_naturally=True`** in `83s`! 5+ seconds of roaring Marshall high-gain D-minor power chord + crash cymbal + final violin chord, `vocals=-56.94 dB`, `piano=-56.99 dB`) | Root-cause fix for 14s high-speed context inertia that prevented `<|music_end|>` in `fin2_A/B/C`. |

### All 3 Rev2 Continuation Seam Verification Results (`dust_signal_07_rev2_assemble_master_loop_stems.py`)
*(Because both Zone 1 `z1_I2` and Zone 2+3 `z23_B → fin2_B → ring_R1` were edited inside continuous bit-exact `yue-edit` latent chains, the entire 4:27 track requires ONLY 3 audio joins!)*

| Seam | Timeline Time | Lag (samples / ms) | Waveform Cross-Corr | RMS Match Gain | Click Audit (`deltaRatio`) | Verdict |
|---|---:|---:|---:|---:|---:|---|
| Seam #1 (`z1_I2 → Hop 1 A`) | `1:05.54` (`65.535s`) | `0` / `0.00 ms` | `0.5348` | `0.9400` | `1.539` | **`clickFree = True` · Ear-verified invisible** |
| Seam #2 (`Hop 1 A → Hop 2 A`) | `1:54.59` (`114.593s`) | `0` / `0.00 ms` | `0.6006` | `0.9262` | `0.609` | **`clickFree = True` · Ear-verified invisible** |
| Seam #3 (`Hop 2 A → ring_R1`) | `3:00.34` (`180.343s`) | `-357` / `-7.44 ms` | `0.6650` | `0.8403` | `0.490` | **`clickFree = True` · Ear-verified invisible** |

---

## 4. Rev2 Section-by-Section Arrangement & Measured Dynamic Arc

| Time | Section | Measured RMS (dBFS) | Musical Role & Texture (Direct Ear Audit) |
|---|---|---:|---|
| `0:00–0:24` | **Frontier Signal (Extended Cello & Drone)** | `-24.97 dB` | Deep wide desert analog synth drone + extended weeping solo cello narrative carrying desert solitude seamlessly past 24s. |
| `0:24–0:43` | **Desert Arpeggio Narrative** | `-20.46 dB` | Crystalline shimmering clean electric guitar arpeggio (`2:33` feel, **zero palm-mute**) enters duetting with the solo cello (`0:24–0:32`), then swells over the deep desert drone through the 40s mark. |
| `0:43–1:00` | **Deployment (Main Riff)** | `-21.35 dB` | Exact bit-preserved Marshall tube-amp overdriven electric guitar main riff slams in on the downbeat at `0:42.9` with live acoustic rock drums & electric bass. |
| `1:00–1:18` | **Iron Battalion** | `-18.50 dB` | Soaring symphonic strings and heroic French horns enter in call-and-response against the driving rock band. |
| `1:18–1:55` | **Tactical Advance** | `-19.84 dB` | Syncopated clean-crunch desert guitar riff variation → live acoustic drum fill → full symphonic prog-rock surge. |
| `1:55–2:29` | **Armored Push** | `-18.17 dB` | Tight syncopated desert groove escalating into heavy orchestral brass/string stabs and driving rhythm guitar assault. |
| `2:29–2:45` | **Desert Silence** | `-22.70 dB` | Tactical de-escalation (`-4.5 dB` drop): shimmering clean electric guitar arpeggio echoing the new opening motif for ear-fatigue relief. |
| `2:45–3:18` | **Counter Offensive (Solo)** | `-16.45 dB` | Singing, expressive bending overdriven lead electric guitar solo escalating into sweeping violin/string arpeggios. |
| `3:18–4:18` | **Last Stand (Lush Symphonic Violins & Rock Climax)** | `-14.99 dB` | Monumental peak (`orchestra/other = -22.12 dB` vs `guitar = -22.38 dB`): soaring symphonic violin section & solo violin melodies, heroic French horns, sweeping strings, virtuoso lead guitar, and thunderous live drums! |
| `4:18–4:26.8` | **Guitar Gain Ring-Out Finale ("쫭~~~")** | `-18.19 dB` | Monumental final cadence slamming onto ONE roaring 5+ second high-gain Marshall D-minor electric guitar power chord + crashing cymbals + soaring final violin chord releasing naturally into studio concert-hall resonance to clean silence (**ZERO artificial song fade-out**). |

---

## 5. Game-Audio Mastering, Seamless Loop Specs & Stems Disclosure

- **Game-BGM Mastering (`-15.0 LUFS-I`, `TP <= -2.8 dBTP`):** Transparent high-pass (`28 Hz`), warm low shelf (`75 Hz`, `+0.4 dB`), clean low-mid tidy (`260 Hz`, `-0.8 dB`), subtle VO/SFX clarity pocket (`2.6 kHz`, `-0.5 dB`), airy violin top polish (`10 kHz`, `-0.35 dB`), gentle `1.28:1` glue compression, and peak protection — `11.1 LU` LRA with zero brickwall fatigue.
- **Seamless Gameplay Loop (`Loop.wav` & `Loop.ogg`):** Trimmed `0.55s` leading air (`sourceStartTrimSec = 0.55s`) and cut cleanly after the roaring `4.5s` final D-minor Marshall electric guitar gain chord (`sourceEndCutSec = 263.0066s`), yielding **`12,597,917` samples (`4:22.457`)**. The remaining `3.80s` natural D-minor guitar gain + studio hall decay tail is folded cleanly over `0:00..3.80s` so the final ringing D-minor high-gain chord dissolves organically right into the opening D-minor desert analog drone & solo cello! Verified gapless in `Loop.ogg` (`initial_padding=0`, `212.0 kbps` VBR, `LOOPSTART=0`, `LOOPLENGTH=12597917`, decoded seam `deltaRatio=2.418`, `clickFree=True`).
- **Honest Demucs Stem Disclosure:** YuE2 renders a unified full-mix stream rather than discrete per-instrument multitracks. All 4 time-aligned `48 kHz / 24-bit` stems (`12,806,717` samples, `73.28 MiB` each) in `FINAL_DELIVERABLES/stems_demucs_separated/` were extracted via CPU `htdemucs_6s` separation and are honestly labeled **`DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK`**:
  - `DUST_SIGNAL_01_Stem_Drums_DemucsSeparated.wav` (`-25.15 dB`)
  - `DUST_SIGNAL_01_Stem_Bass_DemucsSeparated.wav` (`-23.77 dB`)
  - `DUST_SIGNAL_01_Stem_ElectricGuitar_Combined_DemucsSeparated.wav` (`-23.05 dB`)
  - `DUST_SIGNAL_01_Stem_OrchestraAndSynth_DemucsSeparated.wav` (`-27.32 dB` — up `+4.0 dB` full-track average vs Rev1's `-31.32 dB`!)

---

## 6. Direct 8-Clip Full-Song & Loop-Seam Ear Audit Log (Rev2)

All 8 clips covering `0:00–4:26.8` plus both WAV and decoded OGG loop wraps were directly ear-audited via `read_file`:
1. `rev2_01_000_052s_ExtendedCello_CleanArpeggio_RiffDrop.mp3`: Seamless extended weeping solo cello (`0:00–0:32`) + shimmering clean electric guitar arpeggio (`0:24–0:42.9`, zero palm-mute) → explosive beat-exact Marshall riff drop at `0:42.9`.
2. `rev2_02_042_098s_MainRiff_IronBattalion_Seam1.mp3`: Marshall main riff → Iron Battalion orchestra (**Seam #1 @ `1:05.5` invisible**) → Tactical Advance riff variation.
3. `rev2_03_093_145s_TacticalAdvance_Seam2_ArmoredPush.mp3`: Tactical Advance surge → **Seam #2 @ `1:54.6` invisible** → Armored Push.
4. `rev2_04_140_195s_DesertSilence_SoloEntry_Seam3.mp3`: `Desert Silence` shimmering clean guitar arpeggio → soaring *Counter Offensive* lead guitar solo → **Seam #3 @ `3:00.3` invisible** → sweeping violins entering *Last Stand*.
5. `rev2_05_190_245s_CounterOffensivePeak_ViolinLastStand.mp3`: Lush, prominent symphonic violins & French horns trading epic melodies with heavy Marshall guitars and virtuoso lead solo (`orchestra -22.12 dB` vs `guitar -22.38 dB`).
6. `rev2_06_235_end_LastStandPeak_GuitarGainRingoutFinale.mp3`: Soaring violin+guitar climax → massive **5+ second roaring Marshall high-gain D-minor power chord ("쫭~~~")** + crashing cymbals + final violin chord releasing naturally into warm studio hall decay to clean silence (zero artificial fade-out, zero vocals).
7. `rev2_07_LOOP_SEAM_PROOF_WAV.mp3` & 8. `rev2_08_LOOP_SEAM_PROOF_OGG_DECODED.mp3`: Massive final D-minor guitar gain ring-out dissolves organically across `0:10.0` straight into the opening D-minor desert analog drone & solo cello with zero click and zero silence gap in both WAV and decoded OGG.

---

## 7. Deliverables & Reproducible Production Files

- **Local Rev2 Audio Deliverables (`outputs/exports/DUST_SIGNAL_01_Frontier_Command/FINAL_DELIVERABLES/` — gitignored; Rev1 preserved in `FINAL_DELIVERABLES_Rev1_Backup/`):**
  - `DUST_SIGNAL_01_Frontier_Command_Master.wav` (`4:26.81`, `73.28 MiB`, `48 kHz / 24-bit`, SHA-256 `a426d98e...`)
  - `DUST_SIGNAL_01_Frontier_Command_Loop.wav` (`4:22.457`, `72.09 MiB`, `48 kHz / 24-bit`, SHA-256 `19c9f630...`)
  - `DUST_SIGNAL_01_Frontier_Command_Loop.ogg` (`4:22.457`, `6.63 MiB`, `48 kHz Vorbis`, `LOOPSTART=0`, `LOOPLENGTH=12597917`, SHA-256 `96d54a9b...`)
  - `stems_demucs_separated/DUST_SIGNAL_01_Stem_{Drums,Bass,ElectricGuitar_Combined,OrchestraAndSynth}_DemucsSeparated.wav` (`73.28 MiB` each)
- **Committed Rev2 Scripts & Audits:**
  - `scripts/production/dust_signal_rev2_zone1_intro_edit.py`
  - `scripts/production/dust_signal_rev2_zone23_orchestral_climax_gain_finale.py`
  - `scripts/production/dust_signal_rev2_hop4_guitar_gain_finale.py`
  - `scripts/production/dust_signal_rev2_hop4_yueedit_gain_finale.py`
  - `scripts/production/dust_signal_rev2_hop4_ringout_cadence.py`
  - `scripts/production/dust_signal_07_rev2_assemble_master_loop_stems.py`
  - `docs/production-tests/dust_signal_data/rev2_{zone1_intro,zone23_climax_finale,hop4_guitar_gain_finale,hop4_yueedit_gain_finale}_candidates.json`
  - `docs/production-tests/dust_signal_data/dust_signal_01_frontier_command_audit.json`
