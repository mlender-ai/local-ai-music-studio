# Phase 08 — Controllable Music Production Engine Validation Report

- **Branch:** `feat/controllable-music-production-engine` (branched from `feat/music-production-intelligence-recovery` @ `bc0d885`)
- **Executable Runner:** `.venv/bin/python -m engine.music_control` (zero calls to Gemini, OpenAI, or Anthropic APIs)
- **Regression Script:** `scripts/validation/phase08_regression_suite.py`
- **Quantitative Evidence:** `docs/production-tests/phase080_data/phase08_regression_tests_AE_report.json`
- **Automated Test Suite:** `tests/test_phase08_controllable_engine.py` (`6/6 PASSED`) + `tests/test_phase060_yue2_studio.py` (`7/7 PASSED`) + Phase 07 suites (`23 passed, 1 skipped`)

---

## 1. Real-Audio End-to-End Validation Summary (`TEST A`–`TEST E`)

All 5 tests executed strictly through the standalone agent-free CLI (`python -m engine.music_control run-job <job.json>`) with API keys stripped from the subprocess environment:

| Test | Target Song / Condition | Operations Executed | Technical & Protection Metrics | Direct Ear Audit (`44.1 kHz / 192 kbps` MP3) |
|---|---|---|---|---|
| **TEST A** | **December Table** (`102 BPM F major`, final chorus `244–270s`) | `extract_vocal_score`, `edit_lyric_prosody` + rising melody (`+2..+4 st`), `change_vocal_timbre` (`formant_factor=0.92`), `shift_vocal_timing` (`+0.08s`), `resing_phrase` (donor cadence) | `verificationsPassed=True`, `prefixExact=True`, `suffixExact=True`, **`backingPreservedExact=True` (`maxDiff=1e-7`)**, melody lift `227.77 Hz -> 270.00 Hz (+2.94 st)`, decoupled timbre F0 invariance `227.77 -> 227.74 Hz (-0.00 st)`, `peakVocalTrimDb=0.0` | **`A0` vs `A1`/`A2`/`A3` audited:** backing (drums/bass/Rhodes/sax) untouched; `"テーブルの上に置いてあるわ"` rises cleanly over `Fmaj7`; `A2` shifts timbre deeper with identical melody; `A3` cleanly drops in donor `"置いてあるわ"`. |
| **TEST B** | **Kieru Yume** (`~76 BPM Bb major`, `v1-Rev6.1` master) | `edit_phrase_duration` (2-beat breath at 2nd Pre-Chorus `190.5s`) + `edit_transition_and_fill` (2-beat breath + `s7604` live drum fill at Bridge→Solo `251.45s`) | `verificationsPassed=True`, `evaluation="PASS"`, `prefixExact=True`, `suffixExact=True`, zero new composition, zero vocal/solo alteration | **`B0`–`B3` audited:** clean 2-beat shimmering breath after `"このままで"` (`B1`) and clean 2-beat breath + live drum fill into uncut solo (`B3`). |
| **TEST C** | **AFTER HOURS** (`108 BPM E minor`, `F2` `song_89826d564e`) | Upgraded Metal `yue-edit` `recompose_region` (`17.78–26.67s`) with `cfg_mode="score_contrastive"`, `ar_context_limit=300`, `beat_align_join=True` | `cfgMode="score_contrastive"`, `arContextFrames=300`, `beatAlignedJoin=True`, `chosenFrames=222` (exact 4 bars), **`f2PrefixSampleExact=True`**, **`suffixSampleExact=True`**, **`overlapCorr=[1.0, 1.0]`**, `verification="PASS"`, `technical="PASS"` | **`C0` vs `C1` audited:** `0:00–0:17.8` is bit-exact `F2`; `0:17.8–0:26.7` replaced original vocal-chop section with locked-in instrumental funk groove and rejoined suffix seamlessly on beat. |
| **TEST D** | **Unseen New Song** (*Rain on Platform 9*, `92 BPM D minor` neo-soul/jazz-hop) | `generate` (36s native) → upgraded Metal `recompose_region` (`20–28s`, `score_guided`, `ar_context_limit=250`, beat-aligned joins `183/192/200/208/217`) → `edit_section_energy` (`+1.64 dB`) → `edit_phrase_duration` (`+0.66s` breath) → `rollback` | `prefixExact=True`, `suffixExact=True`, `rollbackRestoredRootExact=True`, beat-aligned join picked `200` (`-3.898`). **Honest Defect Caught:** raw unscaled `yue-synth` float32 root peaked at `+1.28 dBTP` (`115` samples > `0.999`), causing Tier-1 `TechnicalQuality` to flag `UNINTENTIONAL_CLIPPING` → **fixed** in `generate_new_project()` with pure linear `-1.0 dBFS` headroom trim + `match_legacy_window_gain=True`. | **`D0`–`D2` audited:** smooth nocturnal 92 BPM Rhodes/upright bass/vocal groove (`D0`), seamless 8s Rhodes/bass solo recomposition (`D1`), and clean energy lift + 1-beat breath before final vocal line (`D2`). |
| **TEST E** | **Standalone Agent-Free Parity** (`codex_runner` vs `gemini_runner`) | Identical multi-step job in 2 isolated subprocesses with ALL LLM API keys stripped + AST import scan | **`externalLlmCalls=0`**, `identicalStepOrder=True`, `identicalExecutionModes=True`, **`bitIdenticalPcmAudio=True` (`pcmMaxAbsDiff=0.0`)**, `PCM SHA-256 = 5d0d77a65008...` | Deterministic edit pipeline verified bit-for-bit identical independent of invoking agent. |

---

## 2. Honest Evaluation & Limitations (`AGENT_AUDITED_USER_UNVERIFIED`)

1. **Empirical Evaluation Audit (`n = 21` real labeled takes across AFTER HOURS, December Table, Kieru Yume):**
   - Legacy Technical-Only PASS agreed with real user approvals only **`28.6%`** of the time (**`14/15` false positives**!).
   - Global acoustic features alone achieved `LOO ROC-AUC = 0.2444` and `LOSO ROC-AUC = 0.4444` because local 2–3s edit regressions (e.g., Kieru Yume `v1-Rev6.1` vs `v1-Rev6.14`/`v1-Rev6.15`) barely shift whole-song averages. The ranker therefore sets **`rankerCalibrationStatus = "INSUFFICIENT_DATA_OR_LOCAL_EDIT_BLIND_SPOT"`** until `>= 50` local+global labeled pairs are collected.
2. **Subjective Approval Governance:** All newly rendered audio assets in `outputs/exports/Phase08_Controllable_Engine/` remain **`AGENT_AUDITED_USER_UNVERIFIED`** until direct user listening approval.
3. **DAW Hold Maintained:** Zero edits to `apps/daw/`, zero new MCP tools, zero new VST installs.
