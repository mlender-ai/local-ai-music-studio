# DUST SIGNAL — Original Game Soundtrack 06C: *Void Protocol* Production & QA Report

**Date:** 2026-12-23  
**Branch:** `feat/controllable-music-production-engine`  
**Subjective Status:** `AGENT_AUDITED_USER_UNVERIFIED` (awaiting final user listening approval on the 5:43 full suite; Stage 1 Rev2 Candidate C *Void Protocol* was explicitly selected by the user: `"후보 C 부터 완곡 만들어줘"`)

---

## 1. Musical Overview & Confirmed Specs

- **Title:** *Void Protocol* (`DUST SIGNAL OST 06C`)
- **Genre / Direction:** Dark Industrial Cyberpunk Sci-Fi RTS Soundtrack (1998 *Terran Two* dark workstation & industrial rock DNA — zero bright 80s synthwave / major-key drift, zero club/EDM 4-on-the-floor drift)
- **Measured Tempo:** `90.0–91.2 BPM` heavy industrial stomp (`180–182 BPM` 16th-note analog sequencer pulse), `4/4`
- **Confirmed Key / Tonality:** **`D# Phrygian` / `D# minor`** (`D# – E – F# – G# – A# – B – C#`) locked across all 5 acts
- **Vocals:** **NONE (100% Pure Instrumental)** — Full-track CPU `htdemucs_6s` `vocals` stem **`-68.21 dB`** (Act I `-87.45 dB`, Act II `-73.86 dB`, Act III `-56.88 dB`, Act IV `-81.19 dB`, Act V `-79.47 dB`)
- **Overlap Crossfade Seams:** **`0`** — 100% single-chain, sample-exact native Apple Metal `yue-edit` (`score_contrastive`) sequential continuation across all 5 acts
- **Mastering Chain:** `26 Hz` 2nd-order HPF + `16.5 kHz` 2nd-order LPF + dark industrial tonal balance EQ + gentle glue compression + smooth $C^\infty$ `tanh` soft-knee peak ceiling (`knee=-3.00 dBFS`, `ceil=-1.75 dBFS`, avoiding `pedalboard.Limiter` metallic percussion discontinuity clicks)

---

## 2. Five-Act Architecture & Continuation Lineage

| Act | Time Range | Source Run ID | RMS | Vocal Stem | Musical Narrative & Key Moments |
|---|---|---|---|---|---|
| **Act I** — *Void Awakening & Cold Protocol* | `0:00.00–0:59.36` | `ost06_rev2_D4_void_protocol_cold_workstation_Fm_s14104` (USER SELECTED Rev2 Candidate C, bit-exact) | `-18.91 dB` | `-87.45 dB` | Desolate deep-space `D#` sub-drone, eerie high sci-fi synth siren & cold echoing workstation chords (`0:00–0:21`) → metallic industrial percussion breach roll (`0:21–0:27`) → icy menacing 16th-note analog bass sequencer & haunting dark `D# Phrygian` workstation counter-melody (`0:27–0:59`, 12 exact bars). |
| **Act II** — *Orbital Breach & Industrial Siege* | `0:59.36–2:21.28` | `ost06C_h1_1_industrial_breach_riffevol_ctx320_cfg210_s14201` (Hop 1 @ `START_FRAME=1484`, join `deltaRatio=1.614`) | `-15.69 dB` | `-73.86 dB` | Alien synth siren pitch-drop (`1:05–1:09`) → crushing heavy industrial guitar power-chords & snarling Moog bass (`1:10–1:42`) → sinister solo acid Phrygian synth break (`1:42–1:48`) → full cyberpunk industrial metal assault (`1:48–2:09`) → filtered breakdown & cavernous sub-bass impact drop (`2:09–2:21`). *(Rejected sibling `C_H1_2`: clipping `AI=FAIL` & vocal artifact.)* |
| **Act III** — *Zero-Gravity Signal & Cold Abyss* | `2:21.28–3:38.40` | `ost06C_h2_2_orbital_ghost_signal_rebuild_ctx200_cfg220_s14302` (Hop 2 @ `START_FRAME=3532`, join `deltaRatio=0.663`) | `-19.16 dB` | `-56.88 dB` | True zero-gravity deep-space sub-wind drop (`2:21–2:25`) → slow resonant-filtered 16th-note Moog sequencer sweep rising from the abyss (`2:25–2:45`) → cold moody industrial RTS march (`2:45–3:27`) → explosive impact (`3:27`) → spine-tingling bare solo `D# Phrygian` 16th-note digital workstation arpeggio tension build (`3:30–3:38`). *(Selected over `C_H2_1` which leaned toward 4-on-the-floor club-kick feel.)* |
| **Act IV** — *Valkyrie Siege & Guitar Climax* | `3:38.40–4:57.48` | `ost06C_h3_1_valkyrie_siege_guitar_climax_ctx360_cfg215_s14401` (Hop 3 @ `START_FRAME=5460`, join `deltaRatio=0.642`) | `-16.44 dB` | `-81.19 dB` | Explosive dark industrial rock & guitar detonation over the blazing 16th-note workstation arpeggio (`3:38–4:00`) → stark solo arpeggio pitch-climb (`4:00–4:15`) → **searing weeping dark Phrygian lead electric guitar solo with expressive bends & whammy-bar divebomb (`4:15–4:37`)** → echoing bare arpeggio & dark sub-bass swell (`4:37–4:56.5`) → dramatic 1s break & snare fill (`4:57.48`). *(Rejected sibling `C_H3_2`: vocal bleed `-32.43 dB`.)* |
| **Act V** — *Signal Lost (Void Bookend Epilogue)* | `4:57.48–5:43.34` | `ost06C_h4_1_void_signal_bookend_ctx200_cfg215_s14501` (Hop 4 @ `START_FRAME=7437`, natural EOS, join `deltaRatio=0.711`) | `-17.59 dB` | `-79.47 dB` | Final crushing dark industrial reprise (`4:57–5:10`) → instant stop into lonely zero-gravity high minor digital chimes (`5:10–5:18`) → **deep desolate `D#` analog space sub-drone (bookending `0:00`!) & aching cold sci-fi lament decaying cleanly to natural EOS orbital silence (`5:18–5:42`)**. |

---

## 3. Verified Deliverables & Metrics

All deliverables are located under `outputs/exports/DUST_SIGNAL_06_Theme06/Track06C_FINAL_DELIVERABLES/` (gitignored binaries; JSON audit in `docs/production-tests/dust_signal_06_data/dust_signal_06C_void_protocol_audit.json`):

| Deliverable | Format | Duration | Size | EBU R128 / Peak | Seam / Integrity | SHA-256 (prefix) |
|---|---|---|---|---|---|---|
| `DUST_SIGNAL_06C_Void_Protocol_Master.wav` | WAV `48 kHz / 24-bit` Stereo | `5:43.34` (`343.34s`) | `94.30 MiB` | `I = -15.0 LUFS-I`, `LRA = 10.6 LU`, `TP = -1.5 dBTP` | `AudioIntegrity = PASS`, all 4 joins `0.642–1.614` (`clickFree=True`) | `0e8b168cdea02c36` |
| `DUST_SIGNAL_06C_Void_Protocol_Loop.wav` | WAV `48 kHz / 24-bit` Stereo | `5:36.93` (`16,172,576` samples) | `92.54 MiB` | `I = -15.0 LUFS-I`, `LRA = 10.3 LU`, `TP = -1.5 dBTP` | `loop_seam_wav deltaRatio = 0.881` (`clickFree=True`), `3.8s` drone tail fold | `d0a8312e94e65ae9` |
| `DUST_SIGNAL_06C_Void_Protocol_Loop.ogg` | OGG Vorbis `48 kHz` Stereo (`184.1 kbps` VBR) | `5:36.93` | `7.39 MiB` | `I = -15.0 LUFS-I`, `LRA = 10.3 LU`, `TP = -1.4 dBTP` | `initial_padding = 0`, `LOOPSTART=0`, `LOOPLENGTH=16172576`, decoded `deltaRatio = 0.865` (`clickFree=True`) | `15cf82ec209274d8` |
| `stems_demucs_separated/*.wav` (4 files) | WAV `48 kHz / 24-bit` Stereo | `5:43.34` (`16,480,256` samples) | `94.30 MiB` each | `drums=-22.41`, `bass=-22.23`, `guitar=-38.27`, `synths/atmos=-23.48 dB` | Honestly labeled `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK` | — |

---

## 4. Direct Full-Bandwidth Ear Audit (10/10 Clips `PASS`)

Directly audited all 10 overlapping `44.1 kHz / 192 kbps` MP3 clips generated from the mastered deliverables (`scratch/audition/dust_signal_06C_final/final_01..10_*.mp3`):
- **Clips 01–08 (`0:00–5:43.34`):** Confirmed spotless transitions at all 4 native Metal `yue-edit` joins (`0:59.36`, `2:21.28`, `3:38.40`, `4:57.48`), zero clicks/pops/glitches, zero vocal bleed, locked dark `D# Phrygian / D# minor` mood throughout, huge dynamic contrast (`10.6 LU`), standout weeping lead guitar solo + divebomb (`4:15–4:37`), and haunting natural EOS space-drone bookend (`5:18–5:42`).
- **Clips 09–10 (`LOOP_SEAM_PROOF_WAV` & `LOOP_SEAM_PROOF_OGG_DECODED`):** Confirmed an invisible, zero-click transition at `8.00s` where Act V's desolate `D#` deep-space lament dissolves straight into Act I's opening `D#` space sub-drone and eerie sci-fi synth siren.

---

## 5. Reproducible Pipeline Scripts

- `scripts/production/dust_signal_06C_hop1_industrial_breach.py`
- `scripts/production/dust_signal_06C_hop2_abyss_breakdown.py`
- `scripts/production/dust_signal_06C_hop3_valkyrie_climax.py`
- `scripts/production/dust_signal_06C_hop4_void_epilogue.py`
- `scripts/production/dust_signal_06C_assemble_master_loop_stems.py`
