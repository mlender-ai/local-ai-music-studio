# DUST SIGNAL — Original Game Soundtrack 01: *Frontier Command*

**Date:** 2026-12-16  
**Branch:** `feat/controllable-music-production-engine`  
**Genre:** Cinematic Progressive Rock + Symphonic Rock + Sci-Fi Military Soundtrack  
**Track Status:** **Active Deliverable = Rev1 (Rolled Back Bit-Exact)** · Rev2 (`z1_I2`/`z23_B`/`ring_R1`) **USER REJECTED** & archived in `FINAL_DELIVERABLES_Rev2_Rejected/`  
**DAW Policy Compliance:** **DAW DEVELOPMENT ON HOLD** (zero edits to `apps/daw/`, zero new MCP tools, zero new VST installs).

---

## 1. Executive Summary & Confirmed Musical Identity

*Frontier Command* is an original `4:29.5` instrumental in-game BGM crafted for **DUST SIGNAL** using `local-ai-music-studio`'s sequential native YuE2 production workflow, real-audio reference DNA extraction, phase-locked seamless continuation, game-audio mastering, and sample-exact wrap-around loop engineering.

| Property | Confirmed Measurement |
|---|---|
| **Key / Mode** | **D minor / D Phrygian** (original composition — distinct from Terran Theme 3's E minor) |
| **Tempo / Meter** | **112.35 BPM** · **4/4** (`0.00 BPM` drift locked across all 5 sequential YuE2 hops!) |
| **Vocals** | **NONE — 100% Pure Instrumental** (full-track CPU `htdemucs_6s` `vocals` stem RMS = `-41.08 dB`; zero human voice verified across all 8 ear-audited clips) |
| **SFX Discipline** | Zero gunfire, explosions, or alarm sirens embedded in the BGM |
| **Full Soundtrack Master** | `4:29.50` (`269.500s`), `48 kHz / 24-bit Stereo WAV`, **`I = -15.0 LUFS-I`**, `LRA = 12.9 LU`, **`TP = -3.0 dBTP`**, `AudioIntegrity = PASS` |
| **Gameplay Loop (WAV)** | `4:29.851` (`12,952,826` samples), `48 kHz / 24-bit Stereo WAV`, **`I = -15.1 LUFS-I`**, `TP = -3.0 dBTP`, `loop_seam_wav deltaRatio = 0.133` (`clickFree = True`) |
| **Gameplay Loop (OGG)** | `4:29.851`, `48 kHz Stereo OGG Vorbis` (`198.3 kbps` VBR, `initial_padding = 0`, `LOOPSTART=0`, `LOOPLENGTH=12952826`), **`I = -15.1 LUFS-I`**, `TP = -2.8 dBTP`, `loop_seam_ogg_decoded deltaRatio = 0.335` (`clickFree = True`) |
| **Separated Stems** | 4 time-aligned `48 kHz / 24-bit` CPU `htdemucs_6s` stems (`Drums`, `Bass`, `ElectricGuitar_Combined`, `OrchestraAndSynth`) — honestly labeled `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK` |

---

## 2. Reference Acquisition & Real-Audio Musical DNA (*StarCraft — Terran Theme 3*)

Before generating a single bar, the reference track (`https://www.youtube.com/watch?v=a9MqInsKyf0`) was downloaded locally via `.venv/bin/yt-dlp` (`4:28.85`, `48 kHz Stereo`), quantitatively profiled across 18 fifteen-second windows, and **directly ear-audited from `0:00` to `4:28.9`** across 5 overlapping clips (`terran3_part01..05`). Provenance-separated findings are stored in `docs/production-tests/dust_signal_data/ref_terran_theme_3_analysis.json`.

### What Was Extracted (Principles Only — Zero Copied Melody, Riff, Score, or Audio)
- **Measured Reference Facts:** `129.20 BPM`, `E minor` (`corr = 0.702`), `14.2 dB` RMS dynamic span (`-24.3 dB` outro to `-10.1 dB` climax), onset density doubling from `3.6/s` (opening guitar theme) to `6.7–7.4/s` (tactical chug engine at `1:15–2:00`), stereo width expanding to `0.986` in the mid-track clean arpeggio breather (`2:15–2:30`).
- **Ear-Audited Musical Principles Adopted:**
  1. **Concise Atmospheric Entry (`< 18s`):** Wide analog desert pad + sparse haunting texture launching promptly into rhythmic motion without an overly long ambient intro.
  2. **Unhurried, Expressive Electric Guitar Theme:** Warm tube-amp overdriven guitar with space, bends, vibrato, and palm-muted vs open power-chord contrast — NOT cluttered speed metal.
  3. **Live Rock Band Pocket:** Tightly synchronized acoustic kick/snare and articulate picked electric bass driving military momentum.
  4. **Call-and-Response Orchestration:** Heroic French horns, low brass, cello ostinato, and soaring strings answering guitar motifs rather than forming a muddy unison wall.
  5. **Mid-Track Tactical De-Escalation (`Desert Silence`):** Clean guitar arpeggios and low strings give ear-fatigue relief before the second-half escalation.
  6. **Expressive Lead Solo → Monumental Climax → Bookend Outro:** Singing bending electric guitar lead feeding into a harmonically expanded rock+orchestra climax, then releasing cleanly back into the opening frontier texture for invisible game looping.
- **Original Differentiation (DUST SIGNAL Identity):** Shifted to **D minor / D Phrygian** at **112.35 BPM** (slower, heavier armored desert-march weight than Terran 3's 129.2 BPM E minor), built around an original haunting solo cello + palm-muted desert pulse + Marshall overdriven progressive-rock riff + deeper acoustic symphonic orchestra fusion.

---

## 3. Sequential Native Production Lineage & Failure Diagnostics

All audio was generated natively on Apple Silicon Metal via `yue-synth` (`YuE2-3B-Q8_0.gguf` + `YuE2-Vae-F32.gguf`) using 5 sequential continuation stages, preserving the exact band tone, mix room, key (`D minor`), and tempo (`112.35 BPM`) end-to-end.

| Stage | Script | Candidates Audited | Winner & Key Evidence | Rejected Candidates & Diagnosed Lessons |
|---|---|---|---|---|
| **Stage 1a** | `dust_signal_01_stage1_foundation.py` | 3 (`A`, `B`, `C`) | *(None — diagnosed & pivoted)* | Bright scalar 8th-note ABC in `V: Ins` pushed `A` into 80s pop/sax synth and `B` into drumless synth; `C` had authentic desert guitar (`vocals=-75.9 dB`) but drifted to 76 BPM blues without orchestra. |
| **Stage 1b** | `dust_signal_01_stage1_v2.py` | 3 (`D`, `E`, `F`) | **`ds01_s1_D_symphprog_self_cfg150_s8201`** (`74.0s`, **`112.35 BPM`**, `Dm/Phrygian`, `vocals=-56.14 dB`, `AudioInt=PASS`) | Self-planned `cot="full"` with positive-only symphonic prog-rock anchors delivered desert drone + haunting cello (`0:00–0:13`) → palm-muted deployment build (`0:13–0:47`) → heavy Marshall guitar riff + live drums (`0:47–1:04`) → Iron Battalion orchestral launch (`1:04–1:10`). |
| **Stage 2 (Hop 1)** | `dust_signal_02_hop1_tactical_and_silence.py` | 3 (`A`, `B`, `C`) | **`ds01_h1_A_cfg150_s8301`** (`112.35 BPM`, `vocals=-59.66 dB`, `0-sample` lock @ `70.00s`) | Locked seamlessly onto `s1_D @ 70.00s` (`lag=0`, `cc=0.5348`), unfolding Iron Battalion orchestral peak → syncopated clean-crunch riff variation → acoustic drum fill & Tactical Advance prog-rock surge. |
| **Stage 3 (Hop 2)** | `dust_signal_03_hop2_silence_and_solo.py` | 3 (`A`, `B`, `C`) | **`ds01_h2_A_cfg155_s8401`** (`112.35 BPM`, `0-sample` lock @ `119.06s`; `18.0..83.5s` **`vocals=-70.55 dB`**) | Delivered Armored Push → shimmering `Desert Silence` clean guitar arpeggio (`2:33–2:49`) → expressive bending distorted lead guitar solo (`2:49–3:05`). **Critical QA catch:** `"singing"` in prompt triggered a vocal hallucination at `86.0s` — sliced cleanly at `83.50s` (`2.5s` earlier, vocals `-72.3 dB`). |
| **Stage 4 (Hop 3)** | `dust_signal_04_hop3_climax_and_outro.py` | 3 (`A`, `B`, `C`) | **`ds01_h3_B_cfg165_s8502`** (`112.35 BPM`, `cc=0.7330` lock @ `185.06s`, 100% pure instrumental) | Carried the Counter Offensive solo to a soaring sustained peak (`3:05–3:23`) then launched `Last Stand` (`3:23–4:15`): massive syncopated prog-rock riffs, twin guitar harmonies, sweeping strings & French horns, blistering descending guitar run, and triumphant final cadence. |
| **Stage 5 (Hop 4)** | `dust_signal_05_hop4_return_to_frontier.py` | 2 (`A`, `B`) | **`ds01_h4_outro_A_cfg160_s8601`** (`cc=0.6229` lock @ `254.56s`, 100% pure instrumental) | Candidate `B` rejected by ear audit for an Italian vocal entry at `14s`. Candidate `A` cleanly released the crashing finale into the exact opening `D minor` palm-muted desert pulse + solo cello + analog drone (`4:15–4:30`). |

### All 4 Continuation Seam Verification Results (`dust_signal_06_assemble_master_loop_stems.py`)
| Seam | Timeline Time | Lag (samples / ms) | Waveform Cross-Corr | RMS Match Gain | Click Audit (`deltaRatio`) | Verdict |
|---|---:|---:|---:|---:|---:|---|
| Seam #1 (`Stage 1 → Hop 1`) | `1:09.98` (`69.975s`) | `0` / `0.00 ms` | `0.5348` | `0.9400` | `1.539` | **`clickFree = True` · Ear-verified invisible** |
| Seam #2 (`Hop 1 → Hop 2`) | `1:59.03` (`119.032s`) | `0` / `0.00 ms` | `0.6006` | `0.9262` | `0.609` | **`clickFree = True` · Ear-verified invisible** |
| Seam #3 (`Hop 2 → Hop 3`) | `3:05.03` (`185.032s`) | `-437` / `-9.10 ms` | `0.7330` | `0.8288` | `0.313` | **`clickFree = True` · Ear-verified invisible** |
| Seam #4 (`Hop 3 → Hop 4`) | `4:14.53` (`254.531s`) | `+598` / `+12.46 ms` | `0.6229` | `0.9333` | `0.481` | **`clickFree = True` · Ear-verified invisible** |

---

## 4. Section-by-Section Arrangement & Measured Dynamic Arc

The mastered track exhibits a genuine **`12.6 dB`** section-level dynamic arc (`12.9 LU` EBU R128 LRA) — avoiding wall-of-sound fatigue while ensuring clear escalation into `Last Stand`:

| Time | Section | Measured RMS (dBFS) | Musical Role & Texture (Direct Ear Audit) |
|---|---|---:|---|
| `0:00–0:13` | **Frontier Signal** | `-27.20 dB` | Wide analog desert synth drone + haunting solo cello establishing desolate frontier tension. |
| `0:13–0:47` | **Deployment (Build)** | `-24.84 dB` | Tight palm-muted desert guitar/bass pulse + deep cello swells gathering military momentum. |
| `0:47–1:04` | **Deployment (Main Riff)** | `-20.90 dB` | Heavy Marshall tube-amp overdriven electric guitar main riff locks in with live acoustic drums & articulate electric bass. |
| `1:04–1:22` | **Iron Battalion** | `-17.92 dB` | Soaring symphonic strings and heroic French horns/brass enter in call-and-response against the driving rock band. |
| `1:22–1:59` | **Tactical Advance** | `-19.21 dB` | Exposed syncopated clean-crunch desert guitar riff variation → live acoustic tom/snare fill → full symphonic prog-rock surge. |
| `1:59–2:33` | **Armored Push** | `-17.58 dB` | Tight syncopated desert groove escalating into heavy brass/string stabs and driving rhythm guitar assault. |
| `2:33–2:49` | **Desert Silence** | `-22.00 dB` | Tactical de-escalation (`-4.4 dB` drop): shimmering wide clean electric guitar arpeggio + low strings & restrained pulse preventing ear fatigue. |
| `2:49–3:23` | **Counter Offensive (Solo)** | `-16.32 dB` | Expressive, singing overdriven lead electric guitar solo (bends, vibrato, sustained melodic climax) supported by full live rhythm section & orchestral swells. |
| `3:23–4:15` | **Last Stand (Climax)** | `-14.59 dB` | Monumental peak: colossal syncopated progressive-rock riffs, twin lead guitar harmonies, soaring strings & French horns, blistering descending guitar run (`3:56`), and triumphant final cadence. |
| `4:15–4:29.5` | **Return to Frontier** | `-19.72 dB` | Clean cymbal/chord release back into the opening `D minor` palm-muted desert pulse + solo cello + analog drone for seamless looping or studio fade-out. |

---

## 5. Game-Audio Mastering, Seamless Loop Specs & Stems Disclosure

### A. Game-BGM Mastering Chain (`dust_signal_06_assemble_master_loop_stems.py`)
- **Non-Fatiguing In-Game EQ:** Clean sub-rumble HPF (`32 Hz`), gentle low-mid mud tidy (`240 Hz`, `-0.9 dB`) keeping bass/kick/cello articulate, subtle VO/SFX clarity pocket (`2.8 kHz`, `-0.6 dB`) leaving breathing room for unit voices, gunfire, and UI cues, and warm air polish (`9.5 kHz`, `-0.5 dB` tilt) preventing long-session high-frequency fatigue.
- **Loudness & Headroom:** Calibrated directly to **`-15.0 LUFS-I`** (right in the middle of the `-16..-14 LUFS-I` game BGM spec) with **`-3.0 dBTP`** true peak (WAV) / **`-2.8 dBTP`** (OGG) and **`12.9 LU`** LRA — zero brickwall squashing.

### B. Sample-Exact Seamless Gameplay Loop (`Loop.wav` & `Loop.ogg`)
- **Loop Geometry:** Trimmed `0.500s` leading near-silence (`sourceStartTrimSec = 0.500s`) and cut on a beat-aligned point in *Return to Frontier* (`sourceEndCutSec = 270.3505s`), yielding **`12,952,826` samples (`269.851s`)** at `48 kHz`.
- **Wrap-Around Tail Fold:** The `3.20s` decaying *Return to Frontier* desert pulse/cello tail past the loop end was tapered with a `cos^1.35` curve and additively folded over the opening `3.20s` of *Frontier Signal* (with a `60 ms` sine entry ramp on the dry start).
- **OGG Vorbis Gapless Encoding:** Encoded via `ffmpeg -strict -2 -c:a vorbis -b:a 256k` (`198.3 kbps` actual VBR, `6.38 MiB` / `6,690,369 bytes`, verified `initial_padding=0` via `ffprobe`) with embedded Vorbis metadata tags `LOOPSTART=0` and `LOOPLENGTH=12952826`.
- **Verified Loop Seam Metrics & Ear Audit:**
  - `DUST_SIGNAL_01_Frontier_Command_Loop.wav`: `deltaRatio = 0.133`, `clickFree = True`, ear-audited via `final_07_LOOP_SEAM_PROOF_WAV.mp3` (zero click, zero silence gap, organic *Return to Frontier* → *Frontier Signal* cello reset).
  - `DUST_SIGNAL_01_Frontier_Command_Loop.ogg` (decoded round-trip): `deltaRatio = 0.335`, `clickFree = True`, ear-audited via `final_08_LOOP_SEAM_PROOF_OGG_DECODED.mp3` (indistinguishable from WAV loop seam).

### C. Time-Aligned 48 kHz Stems — Honest Provenance Disclosure
Per Section 11 of the production brief: **YuE2 renders a unified full-mix semantic/acoustic stream rather than discrete native per-instrument multitracks.** Accordingly, the 4 time-aligned `48 kHz / 24-bit` stems (`12,936,000` samples each, `74.02 MiB` each) in `outputs/exports/DUST_SIGNAL_01_Frontier_Command/FINAL_DELIVERABLES/stems_demucs_separated/` were extracted via CPU `htdemucs_6s` separation from the mastered mix and are explicitly labeled **`DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK`**:
- `DUST_SIGNAL_01_Stem_Drums_DemucsSeparated.wav` (`-24.99 dB` RMS)
- `DUST_SIGNAL_01_Stem_Bass_DemucsSeparated.wav` (`-24.28 dB` RMS)
- `DUST_SIGNAL_01_Stem_ElectricGuitar_Combined_DemucsSeparated.wav` (`-21.91 dB` RMS — Rhythm & Lead Guitar combined)
- `DUST_SIGNAL_01_Stem_OrchestraAndSynth_DemucsSeparated.wav` (`-31.32 dB` RMS — Orchestra, Cello, Brass, Strings & Synth combined; raw `piano` `-54.71 dB`, raw `vocals` `-41.08 dB`)

---

## 6. Direct 8-Clip Full-Song & Loop-Seam Ear Audit Log

Every second of the final `4:29.5` master plus both the WAV and decoded OGG loop seams were directly listened to via `read_file`:
1. `final_01_000_050s_FrontierSignal_DeploymentBuild.mp3` (`0:00–0:50`): Clean desert drone + solo cello → crisp palm-muted desert pulse; zero vocals/artifacts.
2. `final_02_045_100s_DeploymentRiff_IronBattalion_Seam1.mp3` (`0:45–1:40`): Heavy Marshall main riff + acoustic rock drums → soaring Iron Battalion orchestra; **Seam #1 (`1:10.0`) 100% invisible**.
3. `final_03_095_145s_TacticalAdvance_Seam2_DesertGroove.mp3` (`1:35–2:25`): Syncopated guitar variation + live drum fill → Tactical Advance surge; **Seam #2 (`1:59.0`) 100% invisible**.
4. `final_04_140_195s_ArmoredAssault_DesertSilence_SoloEntry_Seam3.mp3` (`2:20–3:15`): Brass/strings assault → clean `Desert Silence` arpeggio → singing bending lead guitar solo; **Seam #3 (`3:05.0`) 100% invisible**; zero vocal bleed.
5. `final_05_190_245s_CounterOffensivePeak_LastStandClimax.mp3` (`3:10–4:05`): Soaring sustained guitar solo peak → thunderous `Last Stand` syncopated riffs + sweeping orchestral strings/horns + blistering descending guitar run (`3:56`); zero clipping/mud/vocals.
6. `final_06_235_end_LastStandFinish_Seam4_ReturnToFrontier.mp3` (`3:55–4:29.5`): Triumphant `Last Stand` finale → **Seam #4 (`4:14.5`) 100% invisible** → bookend desert pulse + solo cello clean fade-out.
7. `final_07_LOOP_SEAM_PROOF_WAV.mp3` (last `8s` → seam `0:08.0` → first `8s` of `Loop.wav`): Zero click, zero silence gap; *Return to Frontier* pulse dissolves organically into opening *Frontier Signal* drone & solo cello.
8. `final_08_LOOP_SEAM_PROOF_OGG_DECODED.mp3` (decoded `Loop.ogg` seam at `0:08.0`): Gapless, click-free, aurally identical to WAV loop seam.

---

## 7. 10-Point Final Evaluation Criteria Audit

| # | Evaluation Criterion | Agent Ear & Metric Audit | Final Approval Status |
|---|---|---|---|
| 1 | Memorable original electric guitar theme? | Distinct D minor / Phrygian Marshall-overdrive main riff (`0:47`), tactical variation (`1:22`), clean arpeggio (`2:33`), and singing bending lead solo (`2:49–3:23`). | `AGENT_AUDITED_USER_UNVERIFIED` |
| 2 | Live rock band interplay (guitar, bass, drums)? | Unified YuE2 native live band pocket at locked `112.35 BPM` with palm-mute/open dynamics and live fills. | `AGENT_AUDITED_USER_UNVERIFIED` |
| 3 | Orchestra plays true musical role? | Solo cello opening/closing, low string ostinatos, heroic French horns & soaring strings in call-and-response (never muddy unison wall). | `AGENT_AUDITED_USER_UNVERIFIED` |
| 4 | Desert sci-fi military atmosphere? | Vast analog desert drone, heavy armored march pulse, heroic brass/guitar determination (zero horror/medieval clichés, zero gunfire SFX). | `AGENT_AUDITED_USER_UNVERIFIED` |
| 5 | Cohesive musical identity throughout? | 5-stage sequential continuation locked to `112.35 BPM` (`0.00 BPM` drift) and `D minor`, 4 invisible seams. | `AGENT_AUDITED_USER_UNVERIFIED` |
| 6 | Natural progression & clear section contrast? | 10 distinct sections spanning `12.6 dB` RMS (`-27.20 dB` to `-14.59 dB`) with genuine mid-track `Desert Silence` relief. | `AGENT_AUDITED_USER_UNVERIFIED` |
| 7 | Lead electric guitar & orchestra synergy? | Expressive bending solo feeds directly into twin guitar + brass/strings climax in `Last Stand`. | `AGENT_AUDITED_USER_UNVERIFIED` |
| 8 | Non-fatiguing over extended gameplay loops? | `-15.0 LUFS-I`, `12.9 LU` LRA, `-3.0 dBTP`, gentle `2.8 kHz` VO/SFX pocket & `9.5 kHz` air roll-off. | `AGENT_AUDITED_USER_UNVERIFIED` |
| 9 | Seamless looping without cuts or doubling? | Sample-exact `12,952,826`-sample wrap-around loop verified click-free in both WAV (`0.133`) & decoded OGG (`0.335`, `initial_padding=0`). | `AGENT_AUDITED_USER_UNVERIFIED` |
| 10 | Original DUST SIGNAL identity (no copying)? | Completely new `D minor / 112.35 BPM` themes & arrangement inspired solely by Terran Theme 3's structural principles. | `AGENT_AUDITED_USER_UNVERIFIED` |

---

## 8. Deliverables & Reproducible Production Files

- **Local Audio Deliverables (gitignored under `outputs/exports/DUST_SIGNAL_01_Frontier_Command/FINAL_DELIVERABLES/`):**
  - `DUST_SIGNAL_01_Frontier_Command_Master.wav` (`74.02 MiB`, `48 kHz / 24-bit`, SHA-256 `94ae6a4e...`)
  - `DUST_SIGNAL_01_Frontier_Command_Loop.wav` (`74.12 MiB`, `48 kHz / 24-bit`, SHA-256 `be9f0cef...`)
  - `DUST_SIGNAL_01_Frontier_Command_Loop.ogg` (`6.38 MiB`, `48 kHz Vorbis`, `LOOPSTART=0`, `LOOPLENGTH=12952826`, SHA-256 `0a520712...`)
  - `stems_demucs_separated/DUST_SIGNAL_01_Stem_{Drums,Bass,ElectricGuitar_Combined,OrchestraAndSynth}_DemucsSeparated.wav` (`74.02 MiB` each)
- **Committed Reproducible Scripts & Audit Data:**
  - `scripts/production/dust_signal_01_stage1_foundation.py`
  - `scripts/production/dust_signal_01_stage1_v2.py`
  - `scripts/production/dust_signal_02_hop1_tactical_and_silence.py`
  - `scripts/production/dust_signal_03_hop2_silence_and_solo.py`
  - `scripts/production/dust_signal_04_hop3_climax_and_outro.py`
  - `scripts/production/dust_signal_05_hop4_return_to_frontier.py`
  - `scripts/production/dust_signal_06_assemble_master_loop_stems.py`
  - `docs/production-tests/dust_signal_data/ref_terran_theme_3_analysis.json`
  - `docs/production-tests/dust_signal_data/stage{1_foundation_candidates_v2,2_hop1_candidates,3_hop2_candidates,4_hop3_candidates,5_hop4_outro_candidates}.json`
  - `docs/production-tests/dust_signal_data/dust_signal_01_frontier_command_audit.json`
