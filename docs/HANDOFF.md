# HANDOFF.md — Multi-Agent Handoff

> **⚠️ DAW DEVELOPMENT ON HOLD (Phase 07–08 · 2026-12-14)**  
> **DAW UI/타임라인 확장, MCP 도구 추가, 신규 VST 설치는 전면 HOLD 상태입니다.**  
> Phase 08에서는 Gemini/Codex 등 외부 LLM API 호출 없이 독립 실행 가능한 **자체 제어 가능 음악 제작·편집 엔진(`engine/music_control/`)**과 Metal `yue-edit` 내부 제어 업그레이드 및 C++17 보컬 DSP를 구축·검증했습니다.

## Phase 08 Snapshot (`feat/controllable-music-production-engine`)

- **Base Branch / Commit:** `feat/music-production-intelligence-recovery` @ `bc0d885`
- **Active Working Branch:** `feat/controllable-music-production-engine`
- **Core Architecture & Reports:**
  - `docs/CONTROLLABLE_MUSIC_PRODUCTION_ENGINE.md` (overall architecture & CLI reference)
  - `docs/research/PHASE_080_PRODUCTION_REVERSE_ENGINEERING.md` (26-take historical audit across AFTER HOURS, December Table, Kieru Yume, Cut The Cord)
  - `docs/research/PHASE_081_YUE2_INTERNAL_CONTROL_AUDIT.md` (9-axis `EXACT / CONDITIONAL / STOCHASTIC / UNSUPPORTED` matrix & C++ Metal upgrades)
  - `docs/production-tests/PHASE_080_CONTROLLABLE_ENGINE_VALIDATION.md` (real-audio `TEST A`–`E` report + ear audit)
- **New Standalone Engine (`engine/music_control/`, ZERO External LLM APIs):**
  - `project.py` · `operations.py` · `vocal_engine.py` · `vocal_dataset.py` · `evaluation.py` · `failure_diagnosis.py` · `reverse_engineering.py` · `yue2_control_audit.py` · `cli.py` · `__main__.py`
  - **Compiled Native C++/Metal Components:**
    - `engine/yue2_studio/native/yue-edit.cpp` (rebuilt into `/Users/cocteau/.gemini/antigravity/scratch/yue2cpp_edit/build/yue-edit` with `cfg_mode="score_guided"/"score_contrastive"`, `ar_context_limit`, and beat-aligned `allowed_counts`)
    - `engine/dsp/vocal_elastic.cpp` (auto-compiles to `engine/dsp/libvocal_elastic.dylib` linking MIT Signalsmith Stretch for formant-preserving pitch/time/formant vocal resynthesis)
  - **Empirical Data & Ranker:** `docs/production-tests/phase080_data/{historical_production_dataset,yue2_control_audit,user_preference_dataset,phase08_regression_tests_AE_report}.json` & `config/production/candidate_ranker_v1.json` (`n=21` real labeled takes; legacy technical-only agreement `28.6%` / `14/15` false positives; honest `INSUFFICIENT_DATA_OR_LOCAL_EDIT_BLIND_SPOT` calibration gate).
- **Reproducible Standalone Commands (Zero External LLM APIs):**
  ```bash
  # Automated regression suite (Phase 08 + YuE2 Studio + Phase 07)
  .venv/bin/pytest -v tests/test_phase08_controllable_engine.py tests/test_phase060_yue2_studio.py tests/test_phase070_production_intelligence.py tests/test_phase070_gate1_failure_detection.py

  # Standalone CLI audits & declarative job execution
  .venv/bin/python -m engine.music_control audit-history
  .venv/bin/python -m engine.music_control audit-yue2
  .venv/bin/python -m engine.music_control train-ranker
  .venv/bin/python -m engine.music_control run-job <job_spec.json>

  # Real-audio end-to-end regression suite (TEST A-E)
  .venv/bin/python -u scripts/validation/phase08_regression_suite.py
  ```
- **Local Real-Audio Validation Artifacts (`outputs/exports/Phase08_Controllable_Engine/` — gitignored WAVs, `AGENT_AUDITED_USER_UNVERIFIED`):**
  - `TEST_A_December_Table/audition/A0..A3_*.wav` (December Table final chorus: original vs rising melody/prosody vs decoupled formant timbre vs donor phrase resing, `backingPreservedExact=True`)
  - `TEST_B_Kieru_Yume/audition/B0..B3_*.wav` (Kieru Yume 2-beat breath & live drum fill preserving vocals/solo sample-exact)
  - `TEST_C_After_Hours/audition/C0..C1_*.wav` (AFTER HOURS F2 + upgraded Metal `yue-edit` `score_contrastive` CFG + `ar_context_limit=300` + beat-aligned `chosenFrames=222`, `overlapCorr=[1.0, 1.0]`)
  - `TEST_D_Unseen_New_Song/audition/D0..D2_*.wav` (Brand-new unseen 92 BPM D minor neo-soul *Rain on Platform 9* generated + Metal recomposed + energy/breath edited + rollback verified)
  - `TEST_E_Standalone_Parity/` (Two isolated API-key-stripped CLI runners proving `bitIdenticalPcmAudio=True`, `pcmMaxAbsDiff=0.0`)
- **Latest Original Game OST Deliverable — DUST SIGNAL 01: *Frontier Command* (Active = Rev1 Bit-Exact Restored in `outputs/exports/DUST_SIGNAL_01_Frontier_Command/FINAL_DELIVERABLES/`; Rev2 User-Rejected & Archived in `FINAL_DELIVERABLES_Rev2_Rejected/`):**
  - **Report & Audits:** `docs/production-tests/DUST_SIGNAL_01_FRONTIER_COMMAND_REPORT.md` · `docs/production-tests/dust_signal_data/{ref_terran_theme_3_analysis,stage1_foundation_candidates_v2,stage2_hop1_candidates,stage3_hop2_candidates,stage4_hop3_candidates,stage5_hop4_outro_candidates,dust_signal_01_frontier_command_audit}.json`
  - **Reproducible 6-Stage Pipeline:** `scripts/production/dust_signal_{01_stage1_foundation,01_stage1_v2,02_hop1_tactical_and_silence,03_hop2_silence_and_solo,04_hop3_climax_and_outro,05_hop4_return_to_frontier,06_assemble_master_loop_stems}.py`
  - **Final Audio Files (`48 kHz / 24-bit Stereo`, `112.35 BPM` locked `0.00 BPM` drift across all 5 hops, `D minor / D Phrygian`, 100% pure instrumental, all 4 seams + WAV/OGG loop seams verified `clickFree=True` & directly ear-audited via 8 clips):**
    - `DUST_SIGNAL_01_Frontier_Command_Master.wav` (`4:29.50`, `I=-15.0 LUFS-I`, `LRA=12.9 LU`, `TP=-3.0 dBTP`)
    - `DUST_SIGNAL_01_Frontier_Command_Loop.wav` (`4:29.851`, `LOOPSTART=0`, `LOOPLENGTH=12952826`, `I=-15.1 LUFS-I`, `TP=-3.0 dBTP`, `deltaRatio=0.133`)
    - `DUST_SIGNAL_01_Frontier_Command_Loop.ogg` (`6.38 MiB`, `ffmpeg -strict -2 -c:a vorbis -b:a 256k`, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=12952826`, `I=-15.1 LUFS-I`, `TP=-2.8 dBTP`, decoded `deltaRatio=0.335`)
    - `stems_demucs_separated/DUST_SIGNAL_01_Stem_{Drums,Bass,ElectricGuitar_Combined,OrchestraAndSynth}_DemucsSeparated.wav` (honestly labeled `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK`).
- **Latest Original Game OST Deliverable — DUST SIGNAL 02: *Orbital Vanguard* (Rev1 & Rev2 = `USER_REJECTED` archived untouched; Rev3 Candidate B `ov02_rev3_B2` = `USER_SELECTED_FOR_EXPANSION`; Active Full OST Rev3B = `AGENT_AUDITED_USER_UNVERIFIED` in `outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard/Rev3B_FINAL_DELIVERABLES/`):**
  - **Report & Audits:** `docs/production-tests/DUST_SIGNAL_02_ORBITAL_VANGUARD_REPORT.md` · `docs/production-tests/dust_signal_02_data/{rev3_dark_space_final3_manifest,rev3B_hop1_candidates,rev3B_hop2_candidates,rev3B_hop3_candidates,rev3B_hop3_v2_candidates,rev3B_hop4_outro_candidates,rev3B_hop4_v2_outro_candidates,dust_signal_02_rev3B_orbital_vanguard_audit}.json`
  - **Reproducible Rev3B Full Pipeline Scripts:** `scripts/production/dust_signal_02_rev3_{dark_space_candidates,dark_space_B_fix,export_3_candidates}.py` · `scripts/production/dust_signal_02_rev3B_{hop1_synth_brass_drive,hop2_mystery_advance,hop3_climax,hop3_v2_dark_war_climax,hop4_dark_space_outro,hop4_v2_void_outro,assemble_master_loop_stems}.py`
  - **Final Audio Files (`48 kHz / 24-bit Stereo`, `117.45 BPM`, `D# minor`, 100% pure instrumental dark hollow outer-space 1990s RTS electronic + orchestral brass & late-entry rock climax + beatless dark void/FM-arp bookend outro, all 3 seams + WAV/OGG loop seams `clickFree=True` & directly ear-audited via 8 clips):**
    - `DUST_SIGNAL_02_Orbital_Vanguard_Master.wav` (`4:10.50`, `68.80 MiB`, `I=-15.0 LUFS-I`, `LRA=7.5 LU`, `TP=-2.4 dBTP`)
    - `DUST_SIGNAL_02_Orbital_Vanguard_Loop.wav` (`4:04.20`, `LOOPSTART=0`, `LOOPLENGTH=11721521`, `I=-14.9 LUFS-I`, `TP=-2.4 dBTP`, `deltaRatio=0.157`)
    - `DUST_SIGNAL_02_Orbital_Vanguard_Loop.ogg` (`5.73 MiB`, `ffmpeg -strict -2 -c:a vorbis -b:a 256k`, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=11721521`, `I=-14.9 LUFS-I`, `TP=-2.2 dBTP`, decoded `deltaRatio=1.329`)
    - `stems_demucs_separated/DUST_SIGNAL_02_Stem_{DrumsAndElectronicPerc,BassAndSynthLow,ElectricGuitar_LateEntry,SynthsKeysBrassStrings}_DemucsSeparated.wav` (honestly labeled `DEMUCS_HTDEMUCS_6S_CPU_SEPARATED_NOT_NATIVE_MULTITRACK`).
- **Latest Original Game OST Deliverables — DUST SIGNAL 03 Dual-Track Suite (`OST 03A` *Starry Frontier* & `OST 03C` *Outlaw Convoy*, Terran Theme 4 DNA, `5:13–5:22`, `AGENT_AUDITED_USER_UNVERIFIED`):**
  - **Report & Audits:** `docs/production-tests/DUST_SIGNAL_03_THEME03_REPORT.md` · `docs/production-tests/dust_signal_03_data/{ref_terran_theme_4_measured,ref_terran_theme_4_analysis,stage1_round1_candidates,stage1_final3_manifest,trackA_hop1..4b_*,dust_signal_03A_starry_frontier_audit,trackC_hop1..4b_*,dust_signal_03C_outlaw_convoy_audit}.json`
  - **Reproducible Scripts:** `scripts/production/dust_signal_03_{stage1_candidates,export_stage1_candidates}.py` · `scripts/production/dust_signal_03A_{hop1_frontier_anthem,hop2_military_symphonic,hop3_grand_climax,hop4_western_guitar_outro,hop4b_epilogue_resolve,assemble_master_loop_stems}.py` · `scripts/production/dust_signal_03C_{hop1_outlaw_convoy,hop2_canyon_ambush,hop3_badlands_climax,hop4_outlaw_slide_outro,hop4b_outlaw_epilogue_resolve,assemble_master_loop_stems}.py`
  - **Track A (`outputs/exports/DUST_SIGNAL_03_Theme03/TrackA_FINAL_DELIVERABLES/`, `89.10 BPM`, `D# minor`, 10-clip ear-audited `PASS`, zero vocals):**
    - `DUST_SIGNAL_03A_Master.wav` (`5:13.55`, `86.12 MiB`, `I=-14.9 LUFS-I`, `LRA=11.6 LU`, `TP=-2.9 dBTP`) · `DUST_SIGNAL_03A_Loop.wav` (`5:07.45`, `deltaRatio=0.316`) · `DUST_SIGNAL_03A_Loop.ogg` (`6.94 MiB`, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=14757806`, decoded `deltaRatio=0.766`) + 4 honest CPU `htdemucs_6s` 48 kHz stems.
  - **Track C (`outputs/exports/DUST_SIGNAL_03_Theme03/TrackC_FINAL_DELIVERABLES/`, `89.10 BPM`, `D# minor`, 10-clip ear-audited `PASS`, full-track `vocals=-83.68 dB`):**
    - `DUST_SIGNAL_03C_Master.wav` (`5:22.28`, `88.52 MiB`, `I=-15.0 LUFS-I`, `LRA=12.1 LU`, `TP=-3.4 dBTP`) · `DUST_SIGNAL_03C_Loop.wav` (`5:15.84`, `deltaRatio=0.103`) · `DUST_SIGNAL_03C_Loop.ogg` (`6.64 MiB`, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=15160065`, decoded `deltaRatio=0.139`) + 4 honest CPU `htdemucs_6s` 48 kHz stems.
  - **Game Repo Push (`mlender-ai/dust-signal` `main @ 57130a9`):** Unified `-15.0 LUFS-I` game-ready `_loop.ogg`, `_loop.m4a`, `_master.mp3` for `03_starry_frontier` & `04_outlaw_convoy` exported via `scripts/production/dust_signal_ost_pack_add_03_04.py` and pushed with `manifest.json` (`v1.1.0`), `docs/ost/README.md`, and `public/credits.txt`.
- **Latest Original Game OST Deliverables — DUST SIGNAL OST 04 Dual-Track Zero-Brass Dark Southern Blues-Rock Suite (`OST 04A` *Iron Canyon Outlaw* & `OST 04B` *Dust Bowl Gunslinger*, `5:27–5:31`, `USER_APPROVED` & Pushed to `mlender-ai/dust-signal` `main @ 250b3a7`):**
  - **Report & Audits:** `docs/production-tests/DUST_SIGNAL_04_DARK_SOUTHERN_BLUES_REPORT.md` · `docs/production-tests/dust_signal_04_data/{stage1_round1_candidates,stage1_final2_manifest,track04A_hop1..4_*,dust_signal_04A_iron_canyon_outlaw_audit,track04B_hop1..4b_*,dust_signal_04B_dust_bowl_gunslinger_audit}.json`
  - **Reproducible Scripts:** `scripts/production/dust_signal_04_{stage1_dark_southern_blues,export_stage1_candidates}.py` · `scripts/production/dust_signal_04A_{hop1_heavy_outlaw_groove,hop2_midnight_canyon_breakdown,hop3_outlaw_blues_climax,hop3b_sustained_outlaw_climax,hop4_smoky_guitar_epilogue,assemble_master_loop_stems}.py` · `scripts/production/dust_signal_04B_{hop1_noir_badlands_march,hop2_ghost_town_standoff,hop3_badlands_noir_climax,hop4_desert_drone_epilogue,hop4b_noir_drone_resolve,assemble_master_loop_stems}.py` · `scripts/production/dust_signal_ost_pack_add_05_06.py`
  - **Track 04A (`outputs/exports/DUST_SIGNAL_04_DarkSouthernBluesRock/Track04A_FINAL_DELIVERABLES/`, `83.35 BPM`, `D# minor`, ZERO brass, ZERO vocals, 10-clip ear-audited `PASS`):**
    - `DUST_SIGNAL_04A_Master.wav` (`5:27.39`, `89.92 MiB`, `I=-15.0 LUFS-I`, `LRA=11.4 LU`, `TP=-3.2 dBTP`) · `DUST_SIGNAL_04A_Loop.wav` (`5:21.29`, `deltaRatio=0.028`) · `DUST_SIGNAL_04A_Loop.ogg` (`5.70 MiB`, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=15421785`, decoded `deltaRatio=0.839`) + 4 honest CPU `htdemucs_6s` 48 kHz stems.
  - **Track 04B (`outputs/exports/DUST_SIGNAL_04_DarkSouthernBluesRock/Track04B_FINAL_DELIVERABLES/`, `83.35 BPM`, `D# minor`, ZERO brass, ZERO vocals, 10-clip ear-audited `PASS`):**
    - `DUST_SIGNAL_04B_Master.wav` (`5:31.06`, `90.93 MiB`, `I=-15.0 LUFS-I`, `LRA=7.7 LU`, `TP=-3.2 dBTP`) · `DUST_SIGNAL_04B_Loop.wav` (`5:24.46`, `deltaRatio=1.331`) · `DUST_SIGNAL_04B_Loop.ogg` (`4.92 MiB`, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=15574054`, decoded `deltaRatio=1.320`) + 4 honest CPU `htdemucs_6s` 48 kHz stems.
  - **Game Repo Push (`mlender-ai/dust-signal` `main @ 250b3a7`):** Packed & pushed `05_iron_canyon_outlaw_{loop.ogg,loop.m4a,master.mp3}` & `06_dust_bowl_gunslinger_{loop.ogg,loop.m4a,master.mp3}` at unified `-15.0 LUFS-I` (`TP <= -2.7 dBTP`), preserving Tracks 01–04 untouched, updating `manifest.json` (`v1.2.0`, 6 tracks), `docs/ost/README.md`, and `public/credits.txt` (8-clip decoded verification PASS).
- **Latest Original Game OST Deliverables — DUST SIGNAL OST 05 Complete 3-Track Suite (*Diablo 1 Tristram* Dark Gothic Acoustic Frontier DNA, ALL 3 Expanded to ~6-Min Suites, `USER_APPROVED` & Pushed to `mlender-ai/dust-signal` `main @ 7c971ce`):**
  - **Reports & Audits:** `docs/production-tests/DUST_SIGNAL_05_ASHEN_OUTPOST_REPORT.md` · `docs/production-tests/DUST_SIGNAL_05BC_RUSTED_RELIC_AND_CINDER_ELEGY_REPORT.md` · `docs/production-tests/dust_signal_05_data/{ref_tristram_*,stage1_*,track05A_*,dust_signal_05A_ashen_outpost_audit,track05B_*,dust_signal_05B_rusted_relic_audit,track05C_*,dust_signal_05C_cinder_elegy_audit}.json`
  - **Reproducible Scripts:** `scripts/production/dust_signal_05_{stage1_tristram_dark_acoustic,stage1_round2_acoustic_lead,export_stage1_candidates}.py` · `scripts/production/dust_signal_05A_*.py` (7 scripts) · `scripts/production/dust_signal_05B_*.py` (6 scripts) · `scripts/production/dust_signal_05C_*.py` (6 scripts) · `scripts/production/dust_signal_ost_pack_add_07_08_09.py`
  - **Track 05A — *Ashen Outpost* (`outputs/exports/DUST_SIGNAL_05_Theme05/Track05A_FINAL_DELIVERABLES/`, `76.000 BPM` `0.000` drift, `D# minor`, 0% vocals, drumless `-39.87 dB`, 10-clip ear-audited `PASS`):**
    - `DUST_SIGNAL_05A_Ashen_Outpost_Master.wav` (`5:58.99`, `98.60 MiB`, `I=-15.0 LUFS-I`, `LRA=8.7 LU`, `TP=-3.1 dBTP`, `AudioInt=PASS`) · `Loop.wav` (`5:52.05`, `16,898,499` samples, `deltaRatio=0.196`) · `Loop.ogg` (`5.64 MiB`, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=16898499`, decoded `deltaRatio=0.204`) + 4 honest CPU `htdemucs_6s` 48 kHz stems.
  - **Track 05B — *Rusted Relic* (`outputs/exports/DUST_SIGNAL_05_Theme05/Track05B_FINAL_DELIVERABLES/`, `71.78 BPM` `0.000` drift, `A minor`, ZERO overlap seams / 4 sample-exact native Metal `yue-edit` joins `3.453/1.649/0.043/0.947`, full-track `vocals=-63.23 dB`, natural EOS ringing `Am` chord, 10-clip ear-audited `PASS`):**
    - `DUST_SIGNAL_05B_Rusted_Relic_Master.wav` (`5:51.34`, `96.50 MiB`, `I=-15.0 LUFS-I`, `LRA=11.2 LU`, `TP=-3.2 dBTP`, `AudioInt=PASS`) · `Loop.wav` (`5:45.79`, `16,597,856` samples, `deltaRatio=0.032`) · `Loop.ogg` (`6.07 MiB`, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=16597856`, decoded `deltaRatio=0.030`) + 4 honest CPU `htdemucs_6s` 48 kHz stems.
  - **Track 05C — *Cinder Elegy* (`outputs/exports/DUST_SIGNAL_05_Theme05/Track05C_FINAL_DELIVERABLES/`, `76.00 BPM` `0.000` drift, `E minor`, ZERO overlap seams / 4 sample-exact native Metal `yue-edit` joins `0.528/0.787/0.751/0.118`, 0% human vocals verified by direct ear audit, Act V `drums=-85.37 dB` / `vocals=-81.08 dB`, cathedral tail decay, 10-clip ear-audited `PASS`):**
    - `DUST_SIGNAL_05C_Cinder_Elegy_Master.wav` (`5:54.80`, `97.45 MiB`, `I=-15.0 LUFS-I`, `LRA=7.2 LU`, `TP=-3.1 dBTP`, `AudioInt=PASS`) · `Loop.wav` (`5:45.80`, `16,598,336` samples, `deltaRatio=0.237`) · `Loop.ogg` (`5.89 MiB`, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=16598336`, decoded `deltaRatio=0.236`) + 4 honest CPU `htdemucs_6s` 48 kHz stems (`SoloCelloAndChamberStrings` combines `other+vocals+piano` to retain 100% of solo bowed cello energy).
  - **Game Repo Push (`mlender-ai/dust-signal` `main @ 7c971ce`):** Packed & pushed `07_ashen_outpost_*`, `08_rusted_relic_*`, `09_cinder_elegy_*` (`_loop.ogg`, `_loop.m4a`, `_master.mp3`, unified `-15.0 LUFS-I`, OGG/M4A seams `0.027–0.244` all 6 directly ear-audited `PASS`), preserving Tracks 01–06 untouched, updating `manifest.json` (`v1.3.0`, 9 tracks), `docs/ost/README.md`, and `public/credits.txt`.
- **Active Stage 1 Candidates — DUST SIGNAL OST 06 (*Terran Two* `2BiiqC3SD24` 1998 Industrial Synth-Rock & Cosmic RTS DNA, `AGENT_AUDITED_USER_UNVERIFIED`):**
  - **Audits & Scripts:** `docs/production-tests/dust_signal_06_data/{ref_2BiiqC3SD24_*,stage1_round1_candidates,stage1_round2_candidates,stage1_final3_manifest,stage1_rev2_dark_b_candidates,stage1_rev2_dark_b_final3_manifest}.json` · `scripts/production/dust_signal_06_{stage1_terran2_candidates,stage1_round2_dark_workstation,export_stage1_candidates,rev2_dark_b_candidates,rev2_export_dark_b_candidates}.py`
  - **Rev1 Candidates (Archived, `Stage1_Candidates/`):** `DUST_SIGNAL_06_Candidate_{A,B,C}.wav` (user requested re-generating 3 darker candidates from Candidate B elements since `T4` shifted into bright `D# major` at `0:30`).
  - **Active Rev2 Dark B-Element 60s Mastered Candidates (`outputs/exports/DUST_SIGNAL_06_Theme06/Stage1_Rev2_DarkB/`, `-15.0 LUFS-I`, `TP <= -1.6 dBTP`, `48 kHz / 24-bit Stereo`, `AI=PASS`, 0% vocals):**
    - `DUST_SIGNAL_06_Rev2_Candidate_A.wav` (*Dark Valkyrie*, `D1`, `T4` bit-exact `0:00–0:28.24` + `score_contrastive` dark `D# minor` industrial drop, `123.05 BPM`, `vocals=-54.89 dB`)
    - `DUST_SIGNAL_06_Rev2_Candidate_B.wav` (*Iron Pulse*, `D2`, `119.68 BPM`, `D# Phrygian`, `vocals=-85.84 dB`) — **USER SELECTED SECOND FOR FULL SUITE EXPANSION** (`"후보 b도 만들어봐"`).
    - `DUST_SIGNAL_06_Rev2_Candidate_C.wav` (*Void Protocol*, `D4`, `90.0 BPM` stomp, `D# Phrygian`, `vocals=-87.45 dB`) — **USER SELECTED FIRST FOR FULL SUITE EXPANSION** (`"후보 C 부터 완곡 만들어줘"`).
  - **Completed Full Suite — Track 06C (*Void Protocol*, `outputs/exports/DUST_SIGNAL_06_Theme06/Track06C_FINAL_DELIVERABLES/`, `docs/production-tests/DUST_SIGNAL_06C_VOID_PROTOCOL_REPORT.md`, `AGENT_AUDITED_USER_UNVERIFIED`):**
    - **Audits & Scripts:** `docs/production-tests/dust_signal_06_data/{track06C_hop1..4_*,dust_signal_06C_void_protocol_audit}.json` · `scripts/production/dust_signal_06C_{hop1_industrial_breach,hop2_abyss_breakdown,hop3_valkyrie_climax,hop4_void_epilogue,assemble_master_loop_stems}.py`
    - **Final Audio Files (`48 kHz / 24-bit Stereo`, `90.0–91.2 BPM`, locked dark `D# Phrygian / D# minor`, ZERO overlap seams / 4 native Metal `yue-edit` joins `1.614 / 0.663 / 0.642 / 0.711`, full-track `vocals=-68.21 dB`, 10-clip ear-audited `PASS`):**
      - `DUST_SIGNAL_06C_Void_Protocol_Master.wav` (`5:43.34`, `94.30 MiB`, `I=-15.0 LUFS-I`, `LRA=10.6 LU`, `TP=-1.5 dBTP`, `AudioInt=PASS`)
      - `DUST_SIGNAL_06C_Void_Protocol_Loop.wav` (`5:36.93`, `16,172,576` samples, `deltaRatio=0.881`) · `DUST_SIGNAL_06C_Void_Protocol_Loop.ogg` (`7.39 MiB`, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=16172576`, decoded `deltaRatio=0.865`) + 4 honest CPU `htdemucs_6s` 48 kHz stems.
  - **Completed Full Suite — Track 06B (*Iron Pulse*, `outputs/exports/DUST_SIGNAL_06_Theme06/Track06B_FINAL_DELIVERABLES/`, `docs/production-tests/DUST_SIGNAL_06B_IRON_PULSE_REPORT.md`, `AGENT_AUDITED_USER_UNVERIFIED`):**
    - **Audits & Scripts:** `docs/production-tests/dust_signal_06_data/{track06B_hop1..4b_*,dust_signal_06B_iron_pulse_audit}.json` · `scripts/production/dust_signal_06B_{hop1_armored_assault,hop1b_dark_industrial_fix,hop2_reactor_breakdown,hop3_colossus_climax,hop4_pulse_shutdown,hop4b_true_shutdown_eos,assemble_master_loop_stems}.py`
    - **Final Audio Files (`48 kHz / 24-bit Stereo`, `119.68 BPM` locked `0.00 BPM` drift, pure dark `D# Phrygian / D# minor`, ZERO overlap seams / 4 native Metal `yue-edit` joins `0.487 / 0.762 / 0.996 / 0.718`, 0% human vocals verified end-to-end, 10-clip ear-audited `PASS`):**
      - `DUST_SIGNAL_06B_Iron_Pulse_Master.wav` (`5:41.28`, `93.74 MiB`, `I=-15.2 LUFS-I`, `LRA=8.8 LU`, `TP=-1.5 dBTP`, `AudioInt=PASS`)
      - `DUST_SIGNAL_06B_Iron_Pulse_Loop.wav` (`5:35.39`, `16,098,896` samples, `deltaRatio=0.084`) · `DUST_SIGNAL_06B_Iron_Pulse_Loop.ogg` (`7.84 MiB`, `initial_padding=0`, `LOOPSTART=0`, `LOOPLENGTH=16098896`, decoded `deltaRatio=0.075`) + 4 honest CPU `htdemucs_6s` 48 kHz stems.
  - **Final Game Repo Push (`mlender-ai/dust-signal` `main @ 5b1eaff`, 11-Track OST Complete):** Packed & pushed `10_void_protocol_*` (`ogg deltaRatio=0.944`, `m4a deltaRatio=0.855`) & `11_iron_pulse_*` (`ogg deltaRatio=0.080`, `m4a deltaRatio=0.078`) via `scripts/production/dust_signal_ost_pack_add_10_11.py` (`I=-15.1..-15.2 LUFS-I`, `TP <= -1.5 dBTP`, 4 decoded seams directly ear-audited `PASS`), preserving Tracks 01–09 untouched, updating `manifest.json` (`v1.4.0`, 11 tracks), `docs/ost/README.md`, and `public/credits.txt`.
- **Active Stage 1 Candidates — `Go_Loco_TechHouse_01` (*Rafael & N.O.Y — Go Loco* `lfrUYORJ9tE` Latin-Balkan Tech House DNA, `AGENT_AUDITED_USER_UNVERIFIED`):**
  - **Audits & Scripts:** `docs/production-tests/ref_go_loco_data/{ref_lfrUYORJ9tE_measured,ref_lfrUYORJ9tE_analysis,stage1_tech_house_candidates,stage1_final3_manifest}.json` · `scripts/production/go_loco_01_{stage1_tech_house_candidates,export_stage1_candidates}.py`
  - **Exported 60s Club-Mastered Candidates (`outputs/exports/Go_Loco_TechHouse_01/Stage1_Candidates/`, `48 kHz / 24-bit Stereo`, `129.2 BPM`, `TP=-1.2 dBTP`, `AI=PASS`, 100% original, all raw + mastered ear-audited `PASS`):**
    - `TechHouse_01_Candidate_A.wav` (*Bazaar Bounce*, `T4`, `129.2 BPM`, `F# minor / Phrygian`, `I=-12.7 LUFS-I`): Stuttered vocal-chop riser + Balkan reed wail + hip-house MC chant + explosive Balkan/Latin sax drop + rap verse.
    - `TechHouse_01_Candidate_B.wav` (*Fuego Floor*, `T2`, `129.2 BPM`, `D minor`, `I=-11.9 LUFS-I`): Dry female hip-house MC rap + vocal-chop groove + Latin congas/shakers + punchy Latin brass drop.
    - `TechHouse_01_Candidate_C.wav` (*Velvet Bassline*, `T3`, `129.2 BPM`, `F# minor`, `I=-11.6 LUFS-I`): Dark minimal tech house + rubbery rolling sub-bass + pitched-down male club vocal hook + Balkan clarinet & muted trumpet riff drop.
  - **Active Rev2 Candidate A-Style Pure Word-Chop 60s Candidates (`outputs/exports/Go_Loco_TechHouse_01/Stage1_Rev2_AChop/`, `stage1_rev2_achop_final3_manifest.json`, `scripts/production/go_loco_01_rev2_{a_chopped_candidates,export_achop_candidates}.py`, ZERO sentence lyrics — pure `Culo / Señorita / Loco / Bounce / Uno, dos, tres / Dale` DJ word-chopping & mixing, `48 kHz / 24-bit Stereo`, `TP=-1.2 dBTP`, `AI=PASS`, all raw + mastered ear-audited `PASS`):**
    - `TechHouse_01_Rev2_Candidate_A.wav` (*Señorita Bounce*, `R2`, `~129 BPM`, `F# minor`, `I=-12.3 LUFS-I`): Bouncing sax-riff opener + whisper-chopped `"Señorita / Bounce / Uno, dos, tres / Culo / Loco"` → slamming `0:31` minimal bassline drop.
    - `TechHouse_01_Rev2_Candidate_B.wav` (*Bazaar Chop Drop*, `R4`, `129.2 BPM`, `E minor / A modal`, `I=-11.7 LUFS-I`): Stuttered vocal-chop riser → pounding kick + funky Balkan/Latin sax & horn riff + snare/vocal-stutter build → `0:51` peak-hour club drop.
    - `TechHouse_01_Rev2_Candidate_C.wav` (*Culo Fuego Chop*, `R3`, `123.05 BPM`, `D# minor / Phrygian`, `I=-11.9 LUFS-I`): Dark hypnotic underground `"Culo cu-cu-culo / Uno, dos, tres"` + snarling dark acid-Balkan groove + Latin congas & ultra-minimal `"Loco bounce / Señorita dale bounce"` triggers. *(Rev2 rejected by user as too vocal-dense / chaining words together.)*
  - **Active Rev3 Instrumental-First Ultra-Sparse DJ Cue 60s Candidates (`outputs/exports/Go_Loco_TechHouse_01/Stage1_Rev3_SparseDJ/`, `stage1_rev3_sparsedj_final3_manifest.json`, `scripts/production/go_loco_01_rev3_{sparse_dj_candidates,export_sparsedj_candidates}.py`, 85–98% pure instrumental club groove + ONLY occasional isolated 1-word DJ cue drops, `48 kHz / 24-bit Stereo`, `I=-12.0..-12.1 LUFS-I`, `TP=-1.2 dBTP`, `AI=PASS`, all raw + mastered ear-audited `PASS`):**
    - `TechHouse_01_Rev3_Candidate_A.wav` (*Loco Sax Groove*, `V1`, `E minor`, `vocAct=1.7%`): Balkan/Latin sax hook + minimal rolling groove + rare single dry `"Loco"` (`0:14`, `0:59`).
    - `TechHouse_01_Rev3_Candidate_B.wav` (*Señorita Tribal Drop*, `V2`, `123.05 BPM`, `F# minor`, `vocAct=1.7%`): Tribal Latin congas + isolated `"Señorita"` (`0:03`) & `"Uno, dos, tres"` (`0:31`) delay chops + filthy `0:45` minimal sub-bass & horn drop.
    - `TechHouse_01_Rev3_Candidate_C.wav` (*Bazaar Reed 129*, `V3`, `129.2 BPM`, `D# Phrygian / modal`) — **USER SELECTED FOR FULL CLUB MIX EXPANSION** (`"후보 c로가자"`).
  - **Completed Full Club Mix — Track C (*Bazaar Reed 129*, `outputs/exports/Go_Loco_TechHouse_01/TrackC_BazaarReed129_FINAL_MASTER/`, `AGENT_AUDITED_USER_UNVERIFIED`):**
    - **Audits & Scripts:** `docs/production-tests/ref_go_loco_data/{trackC_hop1_candidates,trackC_hop2_candidates,trackC_hop3_outro_candidates,trackC_hop4_eos_candidates,trackC_bazaar_reed_129_final_audit}.json` · `scripts/production/go_loco_01C_{hop1_groove_evolution,hop2_breakdown_climax,hop3_dj_outro,hop4_natural_eos,assemble_final_master}.py`
    - **Final Audio Files (`3:56.80`, `48 kHz / 24-bit Stereo`, `129.20 BPM` locked `0.000 BPM` drift, `D# Phrygian`, ZERO overlap seams / 4 native Metal `yue-edit` joins `0.817 / 0.336 / 0.266 / 0.124`, `vocAct=5.1%` with ONLY 3 isolated drop cues `"Loco."` / `"Uno, dos, tres!"`, 4-slice end-to-end ear-audited `PASS`):**
      - `Bazaar_Reed_129_FINAL_MASTER.wav` (`65.04 MB`, `I=-12.3 LUFS-I`, `LRA=9.2 LU`, `TP=-1.2 dBTP`, `AudioInt=PASS`)
      - `Bazaar_Reed_129_FINAL_MASTER.mp3` (`320 kbps CBR`, `9.04 MB`, `I=-12.3 LUFS-I`, `TP=-1.0 dBTP`).

---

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
  - **Latest Final Commercial Release Master & Compact Delivery Pack (`outputs/exports/Phase070_Kieru_Yume_FINAL_RELEASE/`, `v1-Rev6.19` 4/4 Beat-Locked 5-Seam 100% Original-Audio Master — ZERO New Composition, `zeroSpliceAt2m18Vocal=True`, `zeroSpliceAt2m22Arpeggio=True`, `zeroSpliceAt2m59=True`, `zeroSpliceAt4m01=True`, `exact4_4Beat3DecelBreathRestored=True`, `pureSoloAhToCh2KickCrashRestored=True`, `exactV1Rev6BridgeToSoloRestored=True`, `zeroSustainedDropouts=True`: `Seam #2 @ orig 136.75s` [`2:21.67`, `lag=-559`, `cc=0.8331`, `deltaRatio=0.483`] + `Seam #3 @ 3:08.88` exact 4/4 Beat-3+150ms decel breath [`s7501 82.346s → s7402 100.680s`, `0.0 dB` vocal-free `-29.4 dB` match, `deltaRatio=0.383`] into unbroken drumless `"こーのーまーまーでー"`, 5s session & pure solo `"はああああ〜〜〜"` + `Seam #4 @ 3:19.16` Beat-1 kick crash [`s7402 110.650s → s7501 85.850s`, `deltaRatio=0.537`] into untouched Chorus 2 + `Seam #5 @ 4:16.48` exact restored `v1-Rev6` `s7501 141.20s → s7604 16.00s` `20ms` crash [`deltaRatio=0.483`] into uncut 51s solo & 14.0s fade-out; `5:09.1`, `I=-10.9 LUFS`, `LRA=4.7 LU`, ALL 5 seams `clickFree=True <= 1.012`, `AudioInt=PASS`, `invertedPhaseBlocks=0`, `44.1 kHz / 16-bit` TPDF dither):** `Kieru_Yume_wo_Daite_FINAL_MASTER.mp3` (`11.79 MB`, 320k CBR, `TP=-1.5 dBTP`), `.m4a` (`9.62 MB`, 256k AAC, `TP=-1.7 dBTP`), `.flac` (`30.36 MB`, lossless, `TP=-1.7 dBTP`), `_CD_16bit.wav` (`52.00 MB`) — all 5 seams directly ear-audited via `44.1 kHz / 192 kbps` 6-clip pass (`phase070_kieru_yume_final_release_master_audit.json`, script `scripts/production/phase070_kieru_yume_v1rev619_final_release_master.py`, `AGENT_AUDITED_USER_UNVERIFIED`).
  - **Prior Baselines & Archived Rejected Research (`99_rejected_research/`):** `v1-Rev6.1` (`5:02.5`, clean 3-seam parent), `v1-Rev7`/`v1-Rev7.1` (archived SVC vocal conversion research), `v1-Rev6.3`–`v1-Rev6.18` (rolled-back forced 4-beat pause, newly-composed take, HPF whisper, patchwork, & Beat-3→4 skip experiments), `v1-Rev5` (`5:05.6`), `v1-Rev4` (`4:59.6`), `v1-Rev3` (`5:35.0`), `v1-Rev2` (`5:34.3`), and `v1-Rev` (`5:23.6`, `s7101[0:00..36.12s]` bit-exact).
  - Scripts & Audits: `scripts/production/phase070_kieru_yume_v1rev_{stage1_from_s7101,stage2_ch2_bridge,stage3_solo_and_bookend_outro,stage3a_puresolo,finalize_and_audit}.py`, `scripts/production/phase070_kieru_yume_v1rev2_relaxed_breath_seamless_outro.py`, `scripts/production/phase070_kieru_yume_v1rev3_{native_guitar_outro,build_and_audit}.py`, `scripts/production/phase070_kieru_yume_v1rev4_zero_stop_guitar_outro.py`, `scripts/production/phase070_kieru_yume_v1rev5_uncut_solo_pure_fadeout.py`, `scripts/production/phase070_kieru_yume_v1rev6_clean_3seam_master.py`, `scripts/production/phase070_kieru_yume_v1rev63_{spot3_bridge,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev64_{hopA_breaks_and_spot3,hop1b_and_hop2b_tight,spot1_hira,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev65_{unified_arcs,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev66_final_release_master.py`, `scripts/production/phase070_kieru_yume_v1rev67_{spot1_2nd_twin,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev68_{spot1_hop1a_from_v1,spot1_hop1b_whisper,s9411_extend,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev69_{spot1_hop1a_exact97p68,spot1_hop1a_highcfg,spot1_hop1b_2nd_mirror,spot1_drumstop_whisper,short_ctx_drumless,posonly_whisper,posonly_tight_twin,exact_lyrics_posonly,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev610_{spot1_hop1a_zero_naaa,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev611_final_release_master.py`, `scripts/production/phase070_kieru_yume_v1rev612_final_release_master.py`, `scripts/production/phase070_kieru_yume_v1rev613_{native_single_take,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev614_final_release_master.py`, `scripts/production/phase070_kieru_yume_v1rev615_{native_spotA_spotB,final_release_master}.py`, `scripts/production/phase070_kieru_yume_v1rev616_final_release_master.py`, `scripts/production/phase070_kieru_yume_v1rev617_final_release_master.py`, `scripts/production/phase070_kieru_yume_v1rev618_final_release_master.py`, `scripts/production/phase070_kieru_yume_v1rev619_final_release_master.py`, `scripts/production/phase070_kieru_yume_v1rev7_full_human_vocal.py` (archived SVC research), `docs/production-tests/phase070_data/phase070_kieru_yume_v1rev{,2,3,4,5}_full_song_audit.json`, `phase070_kieru_yume_final_release_master_audit.json`, `phase070_kieru_yume_v1rev7_human_vocal_final_audit.json`.
- **Full Audit & Evidence Reports:** `docs/production-tests/PHASE_070_MUSIC_QUALITY_RECOVERY.md` (`AFTER HOURS`) · `docs/production-tests/PHASE_071_KIERU_YUME_WO_DAITE_PRODUCTION_REPORT.md` (〈消えゆく夢を抱いて〉 full `v1`→`v1-Rev6.19` 4/4 Beat-Locked 5-Seam 100% Original-Audio Final Master & SVC R&D).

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
