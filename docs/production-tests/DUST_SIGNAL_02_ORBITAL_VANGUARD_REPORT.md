# DUST SIGNAL — Original Game Soundtrack 02: *Orbital Vanguard* — Production & Quality Verification Report

**Date:** 2026-12-17  
**Branch:** `feat/controllable-music-production-engine`  
**Rev1 Status:** **`USER_REJECTED`** *(Preserved untouched in `FINAL_DELIVERABLES/`.)*  
**Rev2 Stage 1 Status:** **`USER_REJECTED`** *(Preserved untouched in `Rev2_Stage1_Candidates/` — hand-written `Dm-Eb-A7` harmonic-minor ABC caused robotic/weird phrasing and lacked dark hollow outer-space emptiness.)*  
**Rev3 Stage 1 Status:** **`USER_SELECTED_FOR_EXPANSION` — Candidate B (`ov02_rev3_B2`, `"b로해봐"`)**  
**Rev3B Full OST Status:** **`AGENT_AUDITED_USER_UNVERIFIED`** *(Full `4:10.50` Master WAV, `4:04.20` Seamless Gameplay Loop WAV & Vorbis OGG, and 4 time-aligned 48 kHz separated stems exported cleanly into `Rev3B_FINAL_DELIVERABLES/`, preserving archived rejected versions untouched; all 3 continuation seams, WAV/decoded OGG loop seams, and 8 overlapping full-bandwidth clips directly ear-audited.)*  
**Standing Policy Honored:** **DAW DEVELOPMENT ON HOLD** (zero edits to `apps/daw/`, zero new MCP tools, zero new VST installs; OST 01 *Frontier Command* untouched).

---

## 00. ACTIVE DELIVERABLE — REVISION 03B Full OST Expansion from User-Selected Candidate B (`AGENT_AUDITED_USER_UNVERIFIED`)

Following the user's selection of **Rev3 Candidate B** (`"b로해봐"` — `ov02_rev3_B2_dark_space_breakbeat_brass_Em_cfg150_s7201`, self-composed `D# minor`, `vocals = -80.11 dB`), **DUST SIGNAL OST 02: *Orbital Vanguard* (Rev3B)** was expanded strictly sequentially from `ov02_rev3_B2` into a cohesive **`4:10.50`** pure-instrumental dark hollow outer-space 1990s sci-fi RTS soundtrack (`117.45–120.0 BPM`, `4/4`, `D# minor`, ZERO vocals, ZERO violin/fantasy dominance, ZERO ethnic duduk/flute, ZERO 4-on-the-floor Eurodance/EDM club drift).

### Final Deliverables (`outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard/Rev3B_FINAL_DELIVERABLES/`)

| Deliverable | Format & Specs | Duration / Size | EBU R128 Loudness | Boundary / Integrity Audit | SHA-256 (first 16) |
|---|---|---:|---|---|---|
| **`DUST_SIGNAL_02_Orbital_Vanguard_Master.wav`** | WAV `48 kHz / 24-bit Stereo` | `4:10.50` (`250.498s`) · `68.80 MiB` | **`I = -15.0 LUFS-I`**, `LRA = 7.5 LU`, **`TP = -2.4 dBTP`** | `AudioIntegrity = PASS`, `0` glitches, 100% ear-verified zero vocal | `2a7d1fb6499aa720` |
| **`DUST_SIGNAL_02_Orbital_Vanguard_Loop.wav`** | WAV `48 kHz / 24-bit Stereo` (`LOOPSTART=0`, `LOOPLENGTH=11721521`) | `4:04.20` (`244.198s`) · `67.07 MiB` | **`I = -14.9 LUFS-I`**, `LRA = 7.4 LU`, **`TP = -2.4 dBTP`** | `AudioIntegrity = PASS`, `loop_seam_wav deltaRatio = 0.157` (`clickFree=True`) | `23efcd42629a7520` |
| **`DUST_SIGNAL_02_Orbital_Vanguard_Loop.ogg`** | OGG Vorbis (`ffmpeg -strict -2 -c:a vorbis -b:a 256k`, `196.8 kbps` VBR, `48 kHz Stereo`, `initial_padding=0`, `LOOPSTART`/`LOOPLENGTH`) | `4:04.20` (`244.199s`) · `5.73 MiB` | **`I = -14.9 LUFS-I`**, `LRA = 7.4 LU`, **`TP = -2.2 dBTP`** | `decodedLoopBoundaryAudit deltaRatio = 1.329` (`clickFree=True`) | `70855ef5b602e5f6` |
| **`stems_demucs_separated/`** (4 files) | WAV `48 kHz / 24-bit Stereo` (time-aligned to `12,023,921` Master samples) | `68.80 MiB` each | `DrumsAndElectronicPerc -22.00 dB` · `BassAndSynthLow -20.94 dB` · `ElectricGuitar_LateEntry -40.47 dB` · `SynthsKeysBrassStrings -23.64 dB` | **Honestly labeled `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK`** (`vocals` bleed `-44.07 dB` = resonant dark war-horn flares; ear-audited zero voice) | Verified time-aligned |

### Rev3B Sequential Continuation Lineage & Root-Cause Failure Diagnostics

1. **Stage 1 Parent (`ov02_rev3_B2`, `0:00–0:54.6` — USER SELECTED):** Pitch-black hollow outer-space sub-bass void + ominous echoing low synth-brass horn calls (`0:00–0:15.5`) → gritty dark metallic syncopated industrial electronic sequence (`D# minor`, `vocals = -80.11 dB`).
2. **Stage 2 / Hop 1 (`ov02_rev3B_h1_A`, `rev3B_hop1_candidates.json`, `0:54.6–1:54.4`):** Anchored on `B2 @ 38.88..58.76s` (`19.88s`). Rejected `h1_B` (spoken male vocal at `35s+`). Selected **`h1_A`** (`117.45 BPM`, `60..83s vocals = -58.29 dB`): continues `B2`'s gritty industrial sequence with roaring ominous dark synth-brass flares before slamming into an explosive, punchy dry 1990s syncopated industrial breakbeat, moving dark analog synth bass, and crisp metallic digital keyboard stabs at `1:38.5`.
3. **Stage 3 / Hop 2 (`ov02_rev3B_h2_B`, `rev3B_hop2_candidates.json`, `1:54.4–2:38.6`):** Anchored on `h1_A @ 61.88..82.36s` (`20.48s`). Rejected `h2_A` (French female vocal at `47s`). Selected **`h2_B`** (`119.68 BPM`, per-second Demucs `20..63s vocals = -78..-80 dB`; female vocal entered at `63.0s`) and cut **strictly pre-vocal at `57.90s`** (`5.1s` before vocal!): driving 1990s industrial breakbeat & bass → dramatic 2-bar stop-time sharp cold 1990s FM/digital keyboard solo (`2:27–2:31`) → full heavy breakbeat & keyboard slam-in.
4. **Stage 4 / Hop 3 — Diagnostic Fix (`rev3B_hop3_candidates.json` → `rev3B_hop3_v2_candidates.json`, `2:38.6–3:50.2`):**
   - *v1 Root-Cause Failure:* Using `20.0s` of purely dry 120 BPM breakbeat context + `"Roland and Yamaha"` / `"mysterious space-opera"` caused all 3 v1 takes to drift into Eurodance/house (`H3_A @ 58s`, `H3_C @ 42s`) or Middle-Eastern exotic synth scales (`H3_B @ 37s`). All 3 rejected.
   - *v2 Fix (Phase 08 Section 07):* Reduced context inertia to `12.0s` (`49.48..61.48s`, strictly pre-vocal), removed all club/exotic triggers, anchored style in dark industrial symphonic rock & dark sci-fi warfare (`cfg = 1.45–1.55`). Rejected `V2_B` (Armenian duduk at `30s`) and `V2_C` (male vocals). Selected **`ov02_rev3B_h3v2_A`** (`117.45 BPM`, `vocals = -50.56 dB`, 100% zero human voice): dark hollow outer-space climbing analog synth arpeggio (`2:47–3:03`) → heavy industrial breakbeat + huge rising dark cinematic orchestral brass & low strings swells (`3:03–3:33`) → thunderous dark space-war horn blast (`3:34`) → monumental `~71%–92%` **Orbital Vanguard War Climax** uniting heavy pounding rock drums, crunching overdriven industrial guitar/bass riff, and commanding dark brass (`3:35–3:50`)!
5. **Stage 5 / Hop 4 — Ultra-Low-Inertia Metal `yue-edit` Dark Space Void Bookend (`rev3B_hop4_outro_candidates.json` → `rev3B_hop4_v2_outro_candidates.json`, `3:50.2–4:10.5`):**
   - *v1 Diagnosis:* Starting retake at `frame 2099` (`83.96s`, mid-drum-groove) caused `ar_ctx=100..150` to keep drumming through `102s`.
   - *v2 Fix:* Started retake at `frame 2032` (`81.28s`, right inside `V2_A`'s natural drum-free dark war-horn blast breath) with `ar_context_limit = 75` (`3.0s`) and `cfg_mode="score_contrastive"`. Selected **`ov02_rev3B_h4v2_B`** (`protected_pcm_exact = True`, `drums = -49.2 dB`, **`vocals = -91.46 dB`**): preserves the entire `V2_A` climax **bit-exact** (zero seam between Climax and Outro!) and dissolves naturally into **`B2`'s exact pitch-black outer-space sub-bass pulse + echoing ominous low synth-brass swell (`3:52–4:02`) + haunting cold 1990s digital FM synth arpeggio (`4:02–4:10.5`)**.

### Rev3B Phase-Locked Seams, Dynamic Arc & Direct 8-Clip Ear Audit

- **All 3 Continuation Seams (`clickFree = True`):**
  - **Seam #1** (`0:54.57`, `B2 → h1_A`): `lag = +6.35 ms`, `cc = 0.4891`, `deltaRatio = 0.506` (`PASS` — invisible)
  - **Seam #2** (`1:54.45`, `h1_A → h2_B`): `lag = +15.00 ms`, `cc = 0.6653`, `deltaRatio = 0.488` (`PASS` — invisible)
  - **Seam #3** (`2:38.61`, `h2_B [57.90s pre-vocal] → h3v2_A+h4v2_B`): `lag = -1.19 ms`, `cc = 0.5276`, `deltaRatio = 0.198` (`PASS` — invisible)
- **Measured Section RMS Arc (`LRA = 7.5 LU`):** Dark Void Opening `0:00–0:16` (`-21.18 dB`) → Industrial Space Sequence `0:16–1:38` (`-20.06 dB`) → Syncopated 90s Breakbeat Drive `1:38–2:28` (`-15.75 dB`) → Stop-Time FM Keyboard Solo & Drop `2:28–2:42` (`-16.46 dB`) → Dark Space Analog Arp Build `2:42–3:03` (`-16.75 dB`) → Orchestral Brass Swells Advance `3:03–3:33` (`-13.91 dB`) → **Orbital Vanguard War Climax `3:33–3:50` (`-13.57 dB`)** → Dark Void & Cold FM Arp Bookend Outro `3:50–4:10.5` (`-18.74 dB`).
- **Direct 8-Clip Full-Bandwidth Ear Audit (`dust_signal_02_rev3B_final/*.mp3` — ALL 8 `PASS`):**
  1. `01_000_050s` (`B2` pitch-black space void + low synth-brass + metallic industrial sequence — crisp, heavy, zero vocal)
  2. `02_045_105s` (invisible Seam #1 + dark roaring synth-brass flares + explosive 90s breakbeat drop at `1:38.5`)
  3. `03_100_155s` (invisible Seam #2 + punchy industrial breakbeat + dramatic stop-time sharp 90s FM keyboard solo at `2:27`)
  4. `04_150_205s` (invisible Seam #3 + dark climbing outer-space analog synth arpeggio + surging orchestral brass & low strings swells)
  5. `05_198_240s` (rising dark brass + thunderous space-war horn blast + monster industrial rock/guitar/brass climax + giant horn release into dark space pulse)
  6. `06_224_end` (climax peak → beatless dark void & ominous echoing low synth-brass → haunting cold 1990s FM digital synth arpeggio fading smoothly into deep empty space)
  7. `07_LOOP_SEAM_PROOF_WAV` (`deltaRatio = 0.157`) & 8. `08_LOOP_SEAM_PROOF_OGG_DECODED` (`deltaRatio = 1.329`, `initial_padding = 0`) — at `0:08.0`, the dying cold FM synth arpeggio wraps seamlessly across `B2`'s pitch-black sub-bass void right into `B2`'s opening low synth-brass horn swell with zero click, zero step, and zero gap!
- **Rev3B Audit JSON & Scripts:** `docs/production-tests/dust_signal_02_data/{rev3B_hop1_candidates,rev3B_hop2_candidates,rev3B_hop3_candidates,rev3B_hop3_v2_candidates,rev3B_hop4_outro_candidates,rev3B_hop4_v2_outro_candidates,dust_signal_02_rev3B_orbital_vanguard_audit}.json` · `scripts/production/dust_signal_02_rev3B_{hop1_synth_brass_drive,hop2_mystery_advance,hop3_climax,hop3_v2_dark_war_climax,hop4_dark_space_outro,hop4_v2_void_outro,assemble_master_loop_stems}.py`.

---

## 00A. REVISION 03 — Dark Hollow Outer-Space Stage 1 Candidates (`USER_SELECTED_FOR_EXPANSION` — Candidate B)

### Why Rev2 Was Rejected (`USER_REJECTED`) & Exact Root-Cause Fix
- **User Feedback:** *"아니 아예 다시만들라고 코드진행도 다시만들라고 어둡고 공허한 우주느낌이여야한다고 이상하다고 셋다"*
- **Root Cause:** Forcing dense hand-written 16th-note ABC melodies with `Dm–Eb–A7` (`^c` harmonic minor) onto YuE2 produced weird robotic/arcade/squeaky phrasing and carnival cadences with zero negative space — whereas every user-loved track (`Frontier Command`, `Kieru Yume`, `December Table`) used `abc=""` + `cot="full"` + `cfg=1.45–1.55`.
- **Revision 03 Fix:** Removed ALL hand-written ABC (`abc=""`, `cot="full"`, `cfg=1.50`), discarded all Rev1/Rev2 context, and composed 3 completely fresh dark modal minor outer-space concepts (`C minor`, `E minor`, `D minor Dorian`). Rejected `Rev3_B1` and `Rev3_B3` immediately during ear audit because `"bleak/solitude/distant French horn"` triggered an Armenian duduk reed; selected **`Rev3_A1`**, **`Rev3_B2`**, and **`Rev3_C1`** — all 100% pure cold dark hollow outer-space electronic RTS with `vocals <= -89 dB`, zero violins, zero ethnic winds, and `AudioIntegrity = PASS`.

### Submitted Rev3 Stage 1 Candidates (`outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard/Rev3_DarkSpace_Candidates/`)

| Candidate | File (`48 kHz / 24-bit Stereo`, `45.0s`) | Source Run (Full 60s Tokens Preserved) | Key | BPM | EBU R128 | Vocals RMS | Direct Ear-Audited Profile |
|---|---|---|---:|---:|---|---:|---|
| **Candidate A** | `Orbital_Vanguard_Rev3_Candidate_A.wav` | `ov02_rev3_A1` (`12.0..57.0s`) | `C minor` | `112.35` | `I=-15.6 LUFS`, `TP=-1.3 dBTP` | `-89.78 dB` | Cold hollow deep-space drone (`0:00–0:05`) → lonely echoing metallic FM digital keyboard arpeggio (`0:05–0:23`) → heavy dark pulsing analog synth bass & mechanical electronic groove (`0:23–0:45`). |
| **Candidate B** | `Orbital_Vanguard_Rev3_Candidate_B.wav` | `ov02_rev3_B2` (`7.0..52.0s`) | `E minor` | `95.70` | `I=-22.6 LUFS`, `LRA=9.6 LU`, `TP=-1.3 dBTP` | `-91.63 dB` | Pitch-black cavernous space void & ominous echoing low synth-brass horn call (`0:00–0:08.5`) → gritty, metallic, syncopated dark industrial electronic sequence & brooding bass (`0:08.5–0:45`). |
| **Candidate C** | `Orbital_Vanguard_Rev3_Candidate_C.wav` | `ov02_rev3_C1` (`15.0..60.0s`) | `D minor Dorian` | `117.45` | `I=-16.9 LUFS`, `LRA=5.9 LU`, `TP=-1.3 dBTP` | `-92.38 dB` | Eerie hollow filtered deep-space synth pulse (`0:00–0:09`) → tight dark electronic beat (`0:09–0:25`) → haunting lonely echoing outer-space synth lead floating over the void (`0:25–0:45`). |

- **Manifest & Scripts:** `docs/production-tests/dust_signal_02_data/rev3_dark_space_final3_manifest.json` · `scripts/production/dust_signal_02_rev3_{dark_space_candidates,dark_space_B_fix,export_3_candidates}.py`.
- **User Selection:** User selected **Candidate B** (`"b로해봐"` — `ov02_rev3_B2`, actual key `D# minor` per self-ABC), which has been expanded into the full `4:10.50` OST in Section 00 above (`Rev3B_FINAL_DELIVERABLES/`).

---

## 00B. Archived Rev2 Summary (`USER_REJECTED` — Preserved Untouched)

### Why Rev1 Was Rejected (`USER_REJECTED` — User Feedback & Root-Cause Audit)
User listening rejected `DUST_SIGNAL_02_Orbital_Vanguard_Master.wav` (Rev1) because:
1. Completely different musical direction from *StarCraft — Terran Theme 2*.
2. Dominated by violins and symphonic orchestra rather than electronic keyboards (`ov02_s1_F` had `drums = -32.01 dB`, `other = -17.38 dB`).
3. Felt like Chinese/Indian or exotic fantasy OST (caused by solo flute/clarinet woodwinds & sweeping strings added to avoid EDM).
4. Lacked intricate 1990s digital keyboard main melodies and punchy syncopated electronic beats.
5. Lower genre fidelity and quality than OST 01 (*Frontier Command*).

### Revision 02 Rebuild — Re-Listening & Root-Cause Iterations
- Re-listened directly to `ref_terran_theme_2.wav` specifically at **`0:00–0:46`** and **`1:51–2:48`**, confirming its core identity is **compact-studio 1990s syncopated breakbeat drums + bouncy/dark resonant analog synth bass + prominent Roland/Yamaha digital keyboard leads + punchy synth-brass stabs** (NOT concert-hall violins/harp/woodwinds and NOT 4-on-the-floor house/trance).
- Built strictly **from scratch** (ZERO Rev1 tokens/audio context) in 3 diagnostic rounds:
  - **Round 1 (`rev2_stage1_round1_candidates.json` — `A1`, `B1`, `C1`):** Diagnosed that `cot="full"` with `abc=""` self-generated 24–32 bar drumless `% intro` sections (`A1` `-74.7 dB`, `C1` `-80.2 dB`), while `"progressive electronic"` at `123 BPM` triggered 4-on-the-floor Progressive House in `B1` (`0:23+`).
  - **Round 2 (`rev2_stage1_round2_candidates.json` — `A2`, `B2`, `C2`):** Replaced `% intro` with 24-bar rhythmic syncopated ABC starting on Bar 1 (`% instrumental`) and switched to `1990s breakbeat` vocabulary — locking exact `123.05 BPM`, drums inside `0..10s` (`-22..-25 dB`), and zero violin/fantasy/EDM! Direct ear audit caught bright jazz-funk/major chord cheeriness (`C`/`F`/`G`).
  - **Round 3 + Targeted A Fix (`rev2_stage1_round3_dark_rts_candidates.json`, `rev2_stage1_round3_A_fix.json`):** Removed all upbeat/jazz/funk wording and shifted to dark `D minor / Phrygian` chromatic tension (`Dm–Eb–Gm–Bb–A7`) with gritty 90s industrial breakbeat & digital workstation leads — producing 3 ear-verified winners (`A4b`, `B3`, `C3`).

### Submitted Stage 1 Candidates (`outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard/Rev2_Stage1_Candidates/`)

| Candidate | File (`48 kHz / 24-bit Stereo`, `-15.0 LUFS-I`) | Source Run | Duration | BPM | 1st-10s / Full Drums | Full Bass | Full Vocals | Musical Profile (Direct Ear-Audited) |
|---|---|---|---:|---:|---:|---:|---:|---|
| **Candidate A** | `Orbital_Vanguard_Rev2_Candidate_A.wav` | `ov02_rev2_A4b` (`7.92..42.0s`, Bar 5 exact) | `34.08s` | `123.05` | `-26.45 / -22.53 dB` | `-23.21 dB` | `-56.80 dB` | Pure 90s sci-fi RTS electronic keyboard & FM pluck lead + moving analog synth bass + crisp dry syncopated breakbeat entering at `0:07.4` (no orchestra). |
| **Candidate B** | `Orbital_Vanguard_Rev2_Candidate_B.wav` | `ov02_rev2_B3` (`0.0..42.0s`) | `42.00s` | `123.05` | `-35.24 / -23.75 dB` | `-26.04 dB` | `-41.66 dB` *(synth lead)* | Dark gritty 90s industrial breakbeat (perc hits from `0:03.5`/`0:08`, full groove `0:15`) + squelchy resonant synth lead trading sharp call-and-response with bold punchy synth brass. |
| **Candidate C** | `Orbital_Vanguard_Rev2_Candidate_C.wav` | `ov02_rev2_C3` (`0.0..42.0s`) | `42.00s` | `123.05` | `-27.54 / -22.50 dB` | `-25.57 dB` | `-62.87 dB` | Dark 90s digital keyboard & synth-brass lead from `0:00` + tight breakbeat at `0:07.8` + restrained heroic French horn & low string backing (`0:15–0:31`) while preserving electronic RTS propulsion. |

- **Manifest & Reproducible Scripts:** `docs/production-tests/dust_signal_02_data/rev2_stage1_final3_manifest.json` · `scripts/production/dust_signal_02_rev2_{stage1_candidates,stage1_round2,stage1_round3_dark_rts,stage1_A_fix,export_3_candidates}.py`.
- **Full-song expansion is STRICTLY PAUSED until the user selects Candidate A, B, or C.**

---

## 01. Archived Rev1 Summary & Deliverables (`USER_REJECTED` — Preserved Untouched)

**DUST SIGNAL — OST 02: *Orbital Vanguard*** is a 100% original, pure-instrumental **Cinematic Orchestral Electronica / Symphonic Progressive / Sci-Fi Military Soundtrack** (`129.20 BPM` exact lock across all 4 sequential native YuE2 stages, `4/4`, `D minor`), built to contrast completely against OST 01 (*Frontier Command*, `112.35 BPM` desert electric-guitar rock band + orchestra) while matching its exact in-game loudness (`-15.0 LUFS-I`).

### Final Deliverables (`outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard/FINAL_DELIVERABLES/`)

| Deliverable | Format & Specs | Duration / Size | EBU R128 Loudness | Boundary / Integrity Audit | SHA-256 (first 16) |
|---|---|---:|---|---|---|
| **`DUST_SIGNAL_02_Orbital_Vanguard_Master.wav`** | WAV `48 kHz / 24-bit Stereo` | `4:25.37` (`265.366s`) · `72.88 MiB` | **`I = -15.0 LUFS-I`**, `LRA = 10.0 LU`, **`TP = -3.2 dBTP`** | `AudioIntegrity = PASS`, full-track Demucs `vocals = -87.66 dB` | `e8d0a43148a7b341` |
| **`DUST_SIGNAL_02_Orbital_Vanguard_Loop.wav`** | WAV `48 kHz / 24-bit Stereo` (`LOOPSTART=0`, `LOOPLENGTH=12454346`) | `4:19.47` (`259.466s`) · `71.26 MiB` | **`I = -15.0 LUFS-I`**, `LRA = 8.1 LU`, **`TP = -3.2 dBTP`** | `AudioIntegrity = PASS`, `loop_seam_wav deltaRatio = 0.185` (`clickFree=True`) | `6917385718a53bb7` |
| **`DUST_SIGNAL_02_Orbital_Vanguard_Loop.ogg`** | OGG Vorbis (`ffmpeg -strict -2 -c:a vorbis -b:a 256k`, `220.4 kbps` VBR, `48 kHz Stereo`, `initial_padding=0`, `LOOPSTART`/`LOOPLENGTH`) | `4:19.47` (`259.467s`) · `6.82 MiB` | **`I = -15.0 LUFS-I`**, `LRA = 8.1 LU`, **`TP = -3.0 dBTP`** | `decodedLoopBoundaryAudit deltaRatio = 0.639` (`clickFree=True`) | `0fe4ea76e0373f86` |
| **`stems_demucs_separated/`** (4 files) | WAV `48 kHz / 24-bit Stereo` (time-aligned to `12,737,546` Master samples) | `72.88 MiB` each | `DrumsAndElectronicPerc -24.50 dB` · `BassAndSynthLow -21.95 dB` · `ElectricGuitar_LateEntry -30.03 dB` · `KeysHarpBrassStringsSynth -22.87 dB` | **Honestly labeled `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK`** | Verified time-aligned |

---

## 02. Reference Analysis & Provenance Separation (Section 01–02)

- **Reference:** *StarCraft — Terran Theme 2* (`https://www.youtube.com/watch?v=6ZndkKew65Q&list=PLACGenZLPhm3hiPvPOfqqVaqt4FQq1jkU&index=2`)
- **Direct Listening Proof:** Downloaded locally (`outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard/00_reference/ref_terran_theme_2.wav`, `3:58.76`, `123.05 BPM`, `D minor / Dorian`, `Dynamic Span = 10.9 dB`) and directly ear-audited across all 5 overlapping full-bandwidth clips (`0:00–3:58.8`) via `read_file`. Full provenance-separated record saved in `docs/production-tests/dust_signal_02_data/ref_terran_theme_2_analysis.json` (`measured`, `earAuditedMusicalDNA`, `estimated`, `orbitalVanguardFeatureMapping`, `uncontrollableInYuE2Native`).
- **Extracted Musical Principles Applied (Zero Copied Melody/Riff/Audio):**
  1. **Multi-Speed Counterpoint:** Fast 16th-note workstation keyboard/arp & concert harp motion running *beneath* broad, heroic French horn & sweeping legato string phrases.
  2. **Non-EDM Syncopated Percussion:** Complex military/industrial electronic breakbeat & timpani propulsion instead of 4-on-the-floor dance beats.
  3. **Cosmic Mystery + Tactical Urgency:** Ethereal solo woodwind/flute and vast interstellar strings contrasting with urgent staccato cello ostinatos and sparkling 16th-note harp/keyboard runs.
  4. **Late-Entry Rock Band (~70% mark):** Live acoustic rock drums, articulate electric bass, and melodic/rhythm electric guitar entering only in the final movement (`3:05–4:06`) to widen epic scale without turning OST 02 into OST 01.

---

## 03. Complete Differentiation from OST 01 (*Frontier Command*) (Section 04)

| Dimension | OST 01 — *Frontier Command* | OST 02 — *Orbital Vanguard* |
|---|---|---|
| **Primary Lead Voices** | Marshall overdriven electric guitar + solo cello + brass | Cosmic analog pad, concert harp, 90s workstation digital keys/bells, soaring strings, heroic French horns & solo woodwind |
| **Tempo & Meter** | `112.35 BPM` · `4/4` (`D minor / D Phrygian`) | `129.20 BPM` · `4/4` (`D minor`) |
| **Rhythm Engine** | Acoustic rock band groove throughout | Cello 16th-note ostinato → non-EDM syncopated military/electronic breakbeat → climbing 16th-note Mobilization → late-entry rock drums (`3:05+`) |
| **Rock Band Entry** | From opening deployment (`0:47`) | Strictly late-entry at **`~70%`** (`3:05–4:06`, `ElectricGuitar` full-track RMS `-30.03 dB`) |
| **Ending & Loop Bookend** | Desert cello + palm-muted pulse wind-down | Shimmering crystalline celesta/FM digital bells + concert harp + deep D-minor cosmic analog synth pad (`-25.93 dB`) mirroring `0:00–0:16` |
| **Matched Game Loudness** | `-15.0 LUFS-I` (`TP -3.0 dBTP`) | **`-15.0 LUFS-I`** (`TP -3.2 dBTP`, `LRA 10.0 LU`) |

---

## 04. Honest Production Lineage, Failure Diagnosis & Phase 08 Metal `yue-edit` Interventions

Every intermediate candidate was audited with CPU `htdemucs_6s` AND direct ear audit (`read_file`). Rather than hiding failed iterations, every root-cause fix is documented below:

1. **Stage 1 Foundation (`stage1_foundation_candidates.json` & `stage1_foundation_candidates_v2.json`):**
   - Rejected `s1_A` (mellow chillout woodwind), `s1_B` (drumless solo piano), `s1_C` (explicit scalar ABC triggered 4-on-the-floor EDM), `s1_E` (classical-only strings).
   - **Selected `ov02_s1_F_workstation_symphonic_prog_cfg175_s2203`** (`129.20 BPM`, `D minor`, `vocals = -78.95 dB`): cosmic pad + sparkling concert harp (`0:08–0:15`) → soaring interstellar legato strings & horns (`0:16–0:31`) → urgent 16th-note cello ostinato & roaring heroic French horn theme (`0:31–1:00`).
2. **Euro-Trance EDM Drift Root-Cause Diagnosis & Fix (Hop 1a / Hop 2a–2b → Hop 1 v2):**
   - *Diagnosis:* `ov02_s1_F` started a 129 BPM quarter-note pulse at `61s`, and phrases like `"electronic beat"` / `"16th-note synth sequences"` caused `ov02_h1_B` (`38..78s`) and Hop 2 `A`–`D` to drift into 4-on-the-floor Euro-trance (violating Section 12).
   - *Fix:* Sliced `ov02_s1_F` strictly **PRE-EDM (`41.80..60.32s`)** and replaced trance-triggering phrases with orchestral-breakbeat / 90s PCM workstation terminology (`dust_signal_02_hop1_v2_breakbeat_orchestra.py`).
   - **Breakthrough Winner `ov02_h1v2_D`** (`129.20 BPM` exact lock): 44 seconds of pure non-EDM syncopated industrial/electronic breakbeat + 16th-note staccato strings + workstation keys + horn stabs → ethereal cosmic solo woodwind/flute (`75–82s`)!
3. **Surgical Whisper & Vocal-Hit Removal via Upgraded Apple Metal `yue-edit` (Zero Re-Rolling!):**
   - **Hop 1 Patch (`ov02_h1v2_P1_clean_cfg185_s4501`, `stage2_hop1_v2_clean_patch.json`):** Erased a 2.5s spoken whisper at `34..36.5s` (`[bridge]` trigger) using `cfg_mode="score_contrastive"` (`120 frames = 4.80s exact`), dropping `32..39s` vocals from `-17.90 dB` to **`-87.53 dB`** while preserving `0..31.0s` and `40.5..82.0s` **100% bit-exact (`0.0` max diff)**!
   - **Hop 2 (`ov02_h2v3_A`, `stage3_hop2_v3_candidates.json`) & Patch (`ov02_h2v3_P1_clean_cfg185_s5601`, `stage3_hop2_v3_clean_patch.json`):** Rejected `ov02_h2v3_B` (French vocals at `40s`). Selected `ov02_h2v3_A` (ethereal cosmic flute → sparkling 16th-note concert harp & digital workstation arpeggios → spiraling climbing 16th-note Mobilization build, `62..81s vocals = -86.21 dB`), then surgically erased a 1.5s vocal shout at `58.5..60.1s` via Metal `yue-edit` (`100 frames = 4.00s exact`, `0.0` bit-exact outside patch, verified 100% pure instrumental by direct ear audit!).
4. **Hop 3 Climax (`ov02_h3_A`, `stage4_hop3_candidates.json`) + Hop 4 Low-Inertia *Next Frontier* Bookend Outro (`ov02_h4_B`, `stage5_hop4_outro_candidates.json`):**
   - Rejected `ov02_h3_B` (opera vocal at `62s`). Selected `ov02_h3_A` (`18.2..80.16s` = **`+61.92s`** of pure zero-vocal `-70.23 dB` grand climax uniting late-entry live acoustic rock drums, electric bass, and soaring melodic/rhythm electric guitar with heroic brass, violins, concert harp, and 16th-note workstation keys — vocal only started at `81.08s`).
   - Used low-inertia Apple Metal `yue-edit` (`ov02_h4_B_next_frontier_4sctx_cfg200_s5802`, `start=2004 [80.16s]`, `ar_context_limit=100 [4.0s]`, `cfg_mode="score_contrastive"`) to keep the entire `0..79.5s` climax **bit-exact** (zero seam between Climax and Outro!) and gracefully dissolve into 18 seconds of shimmering crystalline celesta/FM digital bells, concert harp arpeggios, and deep `D minor` cosmic analog synth pad (`drums = -84.96 dB`, `vocals = -84.70 dB`, tapering `-12.7 → -22.8 → -25.3 → -28.9 dB`).

---

## 05. Full-Track Structure, Phase-Locked Joins & Dynamic Arc

### Continuation Seam Audit (Only 3 Joins Across `4:25`, All `clickFree=True`)

| Seam | Song Time | Transition | Lag | Wave Cross-Corr | RMS Match Gain | Click `deltaRatio` | Ear Audit |
|---|---:|---|---:|---:|---:|---:|---|
| **Seam #1** | `0:59.57` | Stage 1 F → Hop 1 P1 (clean) | `+11.58 ms` | `0.7259` | `1.0942` | `1.146` (`PASS`) | Invisible |
| **Seam #2** | `1:57.36` | Hop 1 P1 → Hop 2 P1 (clean) | `+15.02 ms` | `0.8387` | `1.1747` | `0.185` (`PASS`) | Invisible |
| **Seam #3** | `2:58.23` | Hop 2 P1 → Hop 3+4 B (bit-exact climax + outro) | `+5.62 ms` | `0.7849` | `1.2654` | `0.338` (`PASS`) | Invisible |

### Section-by-Section Arrangement & RMS Dynamic Arc (Master WAV, `LRA = 10.0 LU`)

| Time | Section | Musical Role & Active Elements | Measured RMS |
|---|---|---|---:|
| `0:00–0:16` | **Beyond the Atmosphere** | Deep interstellar analog synth pad + delicate solo violin harmonic + sparkling concert harp arpeggio (`0:08–0:15`) | `-28.40 dB` |
| `0:16–0:31` | **Orbital Horizon** | Sweeping cinematic legato symphonic strings & noble French horns opening cosmic scale | `-20.67 dB` |
| `0:31–1:18` | **Orbital Fleet** | Urgent 16th-note cello ostinato + heroic French horn & low brass main theme + deep pulsing bass | `-17.75 dB` |
| `1:18–1:55` | **Tactical Signal / Unknown Sector** | Complex non-EDM syncopated military/electronic breakbeat + crisp 16th-note staccato strings + 90s workstation keys + horn stabs | `-17.66 dB` |
| `1:55–2:44` | **Vast Horizon** | Ethereal cosmic solo woodwind/flute → virtuosic sparkling 16th-note concert harp & 90s digital workstation arpeggios + sweeping strings | `-17.38 dB` |
| `2:44–3:05` | **Mobilization** | Relentless climbing, spiraling 16th-note staccato string & digital synth ostinato ratcheting tension straight into peak | `-20.19 dB` |
| `3:05–4:06` | **Orbital Vanguard (Climax)** | **~70%–92% Late-Entry Band:** live acoustic rock drums, electric bass & soaring melodic/rhythm electric guitar uniting with heroic brass, soaring violins, concert harp & 16th-note digital workstation counterpoint | **`-14.52 dB`** |
| `4:06–4:25` | **Next Frontier (Bookend Outro)** | Brass & drums gracefully release into crystalline celesta/FM metallic digital bells, concert harp arpeggios & deep D-minor cosmic pad mirroring `0:00–0:16` | `-25.93 dB` |

---

## 06. Direct 8-Clip Full-Track & Loop-Seam Ear Audit (`AGENT_AUDITED_USER_UNVERIFIED`)

All 8 full-bandwidth (`44.1 kHz / 192 kbps`) verification clips were directly ear-audited via `read_file`:
1. `final_01_000_050s_BeyondAtmosphere_Harp_Strings_Horns.mp3`: **PASS** — Deep cosmic pad, sparkling concert harp (`0:08`), soaring symphonic strings (`0:16`), urgent cello ostinato & bold French horns (`0:31`). Zero vocals, zero EDM.
2. `final_02_045_100s_OrbitalFleet_Seam1_BreakbeatLaunch.mp3`: **PASS** — Seam #1 (`0:14`) completely invisible; surgically cleaned breath (`0:30`) launches cleanly into non-EDM syncopated breakbeat + staccato strings + workstation synth (`0:35`).
3. `final_03_095_145s_UnknownSector_Seam2_VastHorizonFlute.mp3`: **PASS** — Seam #2 (`0:22`) completely invisible; smooth transition from syncopated breakbeat into ethereal cosmic solo flute (`0:23`) and sparkling 16th-note concert harp & digital keyboard arpeggios (`0:37`).
4. `final_04_140_195s_VastHorizonHarpArp_MobilizationBuild_Seam3.mp3`: **PASS** — Surgically cleaned transition (`0:22`) spotless (zero vocal); spiraling 16th-note Mobilization ostinato crosses invisible Seam #3 (`0:38`) straight into the explosive late-entry live rock drums, bass, orchestra & guitar launch (`0:45`).
5. `final_05_190_245s_OrbitalVanguard_GrandClimax_LateBand.mp3`: **PASS** — Thrilling double-peak symphonic-electronic + progressive rock climax uniting melodic electric guitar, soaring violins/brass, sparkling 16th-note workstation arpeggios & live drums without turning into heavy metal or losing orchestral clarity.
6. `final_06_235_end_ClimaxPeak_NextFrontier_BookendOutro.mp3`: **PASS** — Virtuosic ascending flourish (`0:11`) resolves cleanly at `0:12.5` into serene crystalline metallic FM bells, concert harp & deep cosmic D-minor pad fading smoothly to silence.
7. `final_07_LOOP_SEAM_PROOF_WAV.mp3` & 8. `final_08_LOOP_SEAM_PROOF_OGG_DECODED.mp3`: **PASS** — At the exact `0:08.0` loop wrap boundary, *Next Frontier*'s crystalline bells & D-minor cosmic pad fold seamlessly into *Beyond the Atmosphere*'s opening cosmic pad (`WAV deltaRatio = 0.185`, `decoded OGG deltaRatio = 0.639`, `initial_padding = 0`) with zero click, zero silence gap, and zero harmonic discontinuity.

---

## 07. Honest Disclosure on Separated Stems (Section 11)

YuE2 generates a unified full-mix semantic/acoustic stream rather than 8 discrete native multitrack instruments. The 4 time-aligned `48 kHz / 24-bit` WAV stems in `FINAL_DELIVERABLES/stems_demucs_separated/` were extracted via **CPU `htdemucs_6s`** from the mastered mix (`44.1 kHz → 48 kHz` exact polyphase resample) and are explicitly labeled **`DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK`**:
- `DUST_SIGNAL_02_Stem_DrumsAndElectronicPerc_DemucsSeparated.wav` (`-24.50 dB`) — combines syncopated electronic percussion and late-entry live acoustic rock drums.
- `DUST_SIGNAL_02_Stem_BassAndSynthLow_DemucsSeparated.wav` (`-21.95 dB`) — combines synth bass, low cello pulse, and late-entry electric bass.
- `DUST_SIGNAL_02_Stem_ElectricGuitar_LateEntry_DemucsSeparated.wav` (`-30.03 dB`) — isolates late-entry electric guitar (`3:05–4:06`).
- `DUST_SIGNAL_02_Stem_KeysHarpBrassStringsSynth_DemucsSeparated.wav` (`-22.87 dB`) — combines `other + piano` (90s digital keyboards/bells, concert harp, woodwinds, brass/horns, and symphonic strings).
- Full-track `vocals` stem measured **`-87.66 dB`** (proving 100% zero vocal content across all `265.37s`).

---

## 08. Reproducible Production Assets & Scripts

- **Reference & Stage Audit JSONs (`docs/production-tests/dust_signal_02_data/`):**
  - `ref_terran_theme_2_analysis.json`
  - `stage1_foundation_candidates.json`, `stage1_foundation_candidates_v2.json`
  - `stage2_hop1_v2_candidates.json`, `stage2_hop1_v2_clean_patch.json`
  - `stage3_hop2_v3_candidates.json`, `stage3_hop2_v3_clean_patch.json`
  - `stage4_hop3_candidates.json`, `stage5_hop4_outro_candidates.json`
  - `dust_signal_02_orbital_vanguard_audit.json`
- **Active Winning Pipeline Scripts (`scripts/production/`):**
  - `dust_signal_02_step0_ref_analysis.py`
  - `dust_signal_02_stage1_v2.py`
  - `dust_signal_02_hop1_v2_breakbeat_orchestra.py` → `dust_signal_02_hop1_v2_clean_patch.py`
  - `dust_signal_02_hop2_v3_horizon_mobilization.py` → `dust_signal_02_hop2_v3_clean_patch.py`
  - `dust_signal_02_hop3_climax_outro.py` → `dust_signal_02_hop4_next_frontier_outro.py`
  - `dust_signal_02_assemble_master_loop_stems.py`
