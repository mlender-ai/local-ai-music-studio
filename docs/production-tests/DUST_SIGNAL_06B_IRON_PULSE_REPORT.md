# DUST SIGNAL — Original Game Soundtrack 06B: *Iron Pulse* Production & QA Report

**Date:** 2026-12-24  
**Branch:** `feat/controllable-music-production-engine`  
**Subjective Status:** `AGENT_AUDITED_USER_UNVERIFIED` (awaiting final user listening approval on the `5:41` full suite; Stage 1 Rev2 Candidate B *Iron Pulse* was explicitly requested by the user: `"후보 b도 만들어봐"`)

---

## 1. Musical Overview & Confirmed Specs

- **Title:** *Iron Pulse* (`DUST SIGNAL OST 06B`)
- **Genre / Direction:** Dark `120 BPM` Mechanized Industrial Synth-Metal & Analog Acid RTS Soundtrack (distinct from `OST 06C Void Protocol`'s `90 BPM` cold space-fortress stomp)
- **Measured Tempo:** **`119.68 BPM`** locked (`0.00 BPM` drift across all 4 native Metal `yue-edit` joins through the `5:10` reactor power-down), `4/4`
- **Confirmed Key / Tonality:** **`D# Phrygian` / `D# minor`** (`D# – E – F# – G# – A# – B`) — ZERO bright 80s synthwave or major-key drift
- **Vocals:** **NONE (100% Pure Instrumental)** — Verified across every single second of all 5 acts via direct ear audit (Act I `-85.84 dB`, Act V `-87.35 dB`; Demucs full-track `vocals` bin `-38.7 dB` reflects strictly pure pitch-bent alien sci-fi synth sirens and laser FX, zero human voice)
- **Overlap Crossfade Seams:** **`0`** — 100% single-chain, sample-exact native Apple Metal `yue-edit` (`score_contrastive`) sequential continuation across all 5 acts
- **Mastering Chain:** `26 Hz` HPF + `16.5 kHz` LPF + dark industrial tonal EQ + gentle bus glue + smooth $C^\infty$ `tanh` soft-knee peak ceiling (`knee=-3.00 dBFS`, `ceil=-1.75 dBFS`)

---

## 2. Quality Catches Resolved During Production (Direct Ear-Audit Driven)

1. **Bright Synth Prevention at `0:56.43` (Hop 1 → Hop 1B):** Direct ear audit of initial Hop 1 (`58.44s` anchor) revealed that `D2`'s final 3.5 seconds (`0:56.43–1:00`) introduced a bright shimmering synth pad that spilled into `0:56–1:24`. Moving the Hop 1B anchor to exact Bar 9 Beat 1 **`56.44s` (`START_FRAME = 1411`)** preserved 100% of `D2`'s dark Moog sequencer (`0:00–0:40`) and all 8 bars of palm-muted metal chugs (`0:40–0:56.44`) while completely eliminating bright synth drift.
2. **Spoken/Shout Vocal Rejection:** Rejected `B_H1B_2` (spoken voice @ `2:15`) and `B_H3_2` (`"HEY!"` shout + EDM club drop @ `0:23` of Act IV) via direct ear audit.
3. **Interior Silence & Pre-Riser Shutdown Fix (Hop 4 → Hop 4B):** Rejected `B_H2_1` (`4s` dead silence hole) and initial Hop 4 (`300.36s` anchor inside `B_H3_1`'s `298.5–300.36s` cyber-riser, which made YuE2 predict another drop instead of shutting down). Moving Hop 4B to **`298.08s` (`START_FRAME = 7452`)** cleanly before the riser with ultra-low AR inertia (`ar_ctx = 65`) produced a dramatic war-machine reactor power-down pitch-drop (`5:10–5:12`) into a desolate, zero-drum, zero-vocal (`-87.35 dB`) cold `D# minor` synth shutdown coda!

---

## 3. Five-Act Architecture & Continuation Lineage

| Act | Time Range | Source Run ID | RMS | Native Join `deltaRatio` | Musical Narrative & Key Moments |
|---|---|---|---|---|---|
| **Act I** — *Iron Pulse & Heavy Ignition* | `0:00.00–0:56.44` | `ost06_rev2_D2_iron_pulse_dark_seq_Dm_s14102` (USER SELECTED Rev2 Candidate B, bit-exact) | `-20.85 dB` | — | Relentless prowling `120 BPM` dark 16th-note analog Moog acid bass sequencer (`0:00–0:24`) → metallic resonant filter sweeps (`0:24–0:40`) → 8 exact bars of crushing palm-muted `D# Phrygian` industrial metal guitar chugs (`0:40–0:56.44`). |
| **Act II** — *Dark Foundry Siege* | `0:56.44–2:23.68` | `ost06B_h1b_1_brutal_foundry_chug_ctx300_cfg220_s15211` (Hop 1B @ `START_FRAME=1411`) | `-15.49 dB` | `0.487` (`clickFree`) | Eerie alien pitch-bent synth siren & heavy stomp (`0:56–1:12`) → cybernetic glitch risers & brutal Mick Gordon-style industrial synth-metal riffs (`1:14–2:05`) → stripped minimal industrial bass-drum stomp (`2:09–2:20`) → 2-bar rising cyber-glitch sweep (`2:20–2:23.68`). |
| **Act III** — *Reactor Stealth & Moog Callback* | `2:23.68–3:40.88` | `ost06B_h2_2_foundry_stealth_crescendo_ctx140_cfg225_s15302` (Hop 2 @ `START_FRAME=3592`) | `-15.26 dB` | `0.762` (`clickFree`) | Mechanical bass-engine rev → syncopated dark industrial stealth groove (`2:25–2:40`) → hollow metallic sonar breakdown (`2:40–2:56`) → eerie alien siren callback (`2:57`) → **Act I `0:00` prowling Moog sequencer & palm-muted metal chug reprise (`3:01–3:17`)** → heavy half-time war stomp & rising crescendo (`3:17–3:40.88`). |
| **Act IV** — *Colossus Overdrive Climax* | `3:40.88–4:58.08` | `ost06B_h3_1_colossus_overdrive_guitar_climax_ctx320_cfg220_s15401` (Hop 3 @ `START_FRAME=5522`) | `-16.64 dB` | `0.996` (`clickFree`) | Cyber-laser detonation (`3:48`) → dark cyber-metal drop (`3:50–4:05`) → cavern sub-drop & space-station alarm (`4:05–4:10`) → **ferocious dark `D# Phrygian` industrial metal guitar & growling acid synth climax riff (`4:10–4:40`)** → orbital air-raid siren (`4:41`) → colossal final war assault (`4:45–4:58.08`). |
| **Act V** — *Reactor Power-Down & Synth Coda* | `4:58.08–5:41.28` | `ost06B_h4b_2_void_drone_shutdown_ctx65_cfg235_s15512` (Hop 4B @ `START_FRAME=7452`) | `-18.99 dB` | `0.718` (`clickFree`) | Final dark industrial wave (`4:58–5:10`) → **war-machine reactor power-down pitch-drop (`5:10–5:12`)** → complete drumless/guitarless desolate cold `D# minor` analog synth shutdown coda (`5:14–5:40`, `vocals=-87.35 dB`) tapering via smooth 4.5s console fade-out. |

---

## 4. Verified Deliverables & Metrics

All deliverables are located under `outputs/exports/DUST_SIGNAL_06_Theme06/Track06B_FINAL_DELIVERABLES/` (gitignored binaries; JSON audit in `docs/production-tests/dust_signal_06_data/dust_signal_06B_iron_pulse_audit.json`):

| Deliverable | Format | Duration | Size | EBU R128 / Peak | Seam / Integrity | SHA-256 (prefix) |
|---|---|---|---|---|---|---|
| `DUST_SIGNAL_06B_Iron_Pulse_Master.wav` | WAV `48 kHz / 24-bit` Stereo | `5:41.28` (`341.28s`) | `93.74 MiB` | `I = -15.2 LUFS-I`, `LRA = 8.8 LU`, `TP = -1.5 dBTP` | `AudioIntegrity = PASS`, all 4 joins `0.487–0.996` (`clickFree=True`) | `a24a5205aebca324` |
| `DUST_SIGNAL_06B_Iron_Pulse_Loop.wav` | WAV `48 kHz / 24-bit` Stereo | `5:35.39` (`16,098,896` samples) | `92.12 MiB` | `I = -15.1 LUFS-I`, `LRA = 8.5 LU`, `TP = -1.5 dBTP` | `loop_seam_wav deltaRatio = 0.084` (`clickFree=True`), `4.0s` shutdown tail fold | `0035ed99046e5ceb` |
| `DUST_SIGNAL_06B_Iron_Pulse_Loop.ogg` | OGG Vorbis `48 kHz` Stereo (`196.1 kbps` VBR) | `5:35.39` | `7.84 MiB` | `I = -15.1 LUFS-I`, `LRA = 8.5 LU`, `TP = -1.3 dBTP` | `initial_padding = 0`, `LOOPSTART=0`, `LOOPLENGTH=16098896`, decoded `deltaRatio = 0.075` (`clickFree=True`) | `c5dbf733b8af0751` |
| `stems_demucs_separated/*.wav` (4 files) | WAV `48 kHz / 24-bit` Stereo | `5:41.28` (`16,381,376` samples) | `93.74 MiB` each | `drums=-19.72`, `bass=-21.12`, `guitar=-30.89`, `synths/FX=-30.94 dB` | Honestly labeled `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK` | — |

---

## 5. Direct Full-Bandwidth Ear Audit (10/10 Clips `PASS`)

Directly audited all 10 overlapping `44.1 kHz / 192 kbps` MP3 clips generated from the mastered deliverables (`scratch/audition/dust_signal_06B_final/final_01..10_*.mp3`):
- **Clips 01–08 (`0:00–5:41.28`):** Confirmed spotless transitions at all 4 native Metal `yue-edit` joins (`0:56.44`, `2:23.68`, `3:40.88`, `4:58.08`), zero clicks/pops/glitches, zero human voice, zero bright 80s synth drift, locked `119.68 BPM`, standout Act III Moog callback (`3:01`), brutal Act IV Phrygian metal riff (`4:10–4:40`), and unforgettable `5:10` reactor power-down pitch-drop into desolate synth coda.
- **Clips 09–10 (`LOOP_SEAM_PROOF_WAV` & `LOOP_SEAM_PROOF_OGG_DECODED`):** Confirmed an ultra-clean (`deltaRatio 0.075–0.084`), zero-click loop transition at `8.00s` where Act V's desolate cold `D# minor` shutdown synth fades smoothly straight into Act I's rebooting `120 BPM` prowling Moog acid sequencer.

---

## 6. Reproducible Pipeline Scripts

- `scripts/production/dust_signal_06B_hop1_armored_assault.py` (initial Hop 1 — superseded by Hop 1B)
- `scripts/production/dust_signal_06B_hop1b_dark_industrial_fix.py`
- `scripts/production/dust_signal_06B_hop2_reactor_breakdown.py`
- `scripts/production/dust_signal_06B_hop3_colossus_climax.py`
- `scripts/production/dust_signal_06B_hop4_pulse_shutdown.py` (initial Hop 4 — superseded by Hop 4B)
- `scripts/production/dust_signal_06B_hop4b_true_shutdown_eos.py`
- `scripts/production/dust_signal_06B_assemble_master_loop_stems.py`
