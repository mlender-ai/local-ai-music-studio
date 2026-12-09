# AI-Native DAW · Permanent Music Production Policy

**Status:** Active (Permanent — Phase 05.1+)  
**Source of Truth:**
- `config/production/default_policy.json`
- `config/production/engine_routing.json`
- `config/production/instrument_quality.json`
- `engine/production/policy.py`

---

## 1. Core Production Rules (Enforced across UI, REST, MCP, Claude Code, Codex, Antigravity)

1. **YuE2 First (`defaultFullMusicEngine: "yue2-native"`):**
   - Full-music natural-language requests (`"세련된 R&B 힙합 인스트루멘탈 만들어줘"`, `"인디 록 만들어줘"`, `"이 레퍼런스 느낌으로 만들어줘"`) MUST default to **YuE2 Native Audio** (`yue2-native`).
2. **No Silent MIDI Fallback (`allowSilentMidiFallback: false`):**
   - If `yue2-native` is not installed, missing weights/binaries, or fails, the DAW MUST stop honestly, explain the exact missing requirement or error, present explicit alternatives (`Editable MIDI + Pro Instruments`, `Hybrid Mode`), and wait for explicit user selection.
   - It MUST NEVER silently generate low-quality MIDI and present it as a normal full-music generation.
3. **No Preview Instruments in Production (`allowPreviewInstrumentsInProduction: false`):**
   - Legacy Phase 03 lightweight synths (`drum-kit-electronic`, `bass-fm-sub`, `keys-electric-ep`, `guitar-clean-pluck`, `synth-fm-hook`, `pad-warm-analog`, `basic-poly-synth`) are permanently classified as `PREVIEW`.
   - Production planning, generation, and hybrid layering MUST resolve instruments via `engine/production/instrument_resolver.py` (`PRODUCTION_CANDIDATE` or `USER_APPROVED` only), unless the user explicitly overrides with `allowPreviewInstruments=true`.
   - `PREVIEW` voices must never be misrepresented as production-ready or studio-realistic instruments.
4. **Preserve Native Audio (`preserveNativeAudio: true`):**
   - Generated or imported Native Audio is stored untouched (`assetKind: "native_audio_original"`, `protectedFromMidiOverwrite: true`).
   - Editing Native Audio uses non-destructive Audio FX, Demucs stem separation (muting only the source track), or Hybrid Pro Instrument layering — never silently replacing rich Native Audio with flat MIDI transcription.
5. **Instrumental by Default (`instrumentalByDefault: true`):**
   - Unless the user explicitly requests singing/vocals/lyrics (and negative phrasing like `"보컬 없이"`, `"보컬과 허밍은 전혀 사용하지 말고"`, `"무보컬"` is strictly respected as instrumental), generation runs the official YuE2 resting-voice instrumental ABC workflow (`V:Vocal` rests only, `V:Ins` melody) plus post-generation vocal-leakage screening.
6. **Honest Preview & Export Parity (`Studio Preview`):**
   - Playback distinguishes explicitly between `Original Audio`, `Realtime Preview`, `Studio Preview`, `Rendering`, `Outdated Preview`, and `Failed`.
   - Whenever track/master FX, instruments, sends, or automation are present, users can audition the exact revision-tracked Studio Render before exporting WAV.
7. **Honest Sound Design (`autoSoundDesign: true`, Non-Destructive):**
   - Sound Design runs real acoustic diagnosis first. On already-mixed Native Audio, it applies only gentle, acoustically warranted processing (e.g., low-mid mud cleanup, gentle bus/room sheen, headroom protection) and explicitly states when no FX is needed rather than blindly piling reverb/distortion.
8. **Persistent User Music Taste Profile:**
   - Stored in `outputs/daw/taste_profile.json` (gitignored, inspectable, editable, resettable via REST/MCP), separated into global preferences and per-project overrides.
9. **5-Gate Quality Gate & Anti-Fabrication:**
   - Every production take/render can be evaluated across `Gate A` (Engine Integrity), `Gate B` (Production Policy), `Gate C` (Audio Integrity), `Gate D` (Musical Risk Detection), and `Gate E` (Playback Verification).
   - Subjective musicality always stays `UNVERIFIED` until the user listens and decides.
10. **No Paid Services Without Explicit Approval (`requireUserApprovalForPaidServices: true`):**
    - Paid APIs, commercial sample packs, or multi-GB model downloads require explicit user approval.

---

## 2. Engine Routing Table

| Request Type | Default Route | When Engine Unavailable / Constrained |
|---|---|---|
| Full Music Generation | `yue2-native` (`neural_audio`) | Block & explain honestly + offer `Editable MIDI` or `Hybrid` (zero silent fallback) |
| Existing Native Audio + New Layer / Stem Edit | `hybrid` | Preserve native audio untouched; layer `PRODUCTION_CANDIDATE`/`USER_APPROVED` instruments or Demucs stems |
| Explicit MIDI / Loop / Note Editing | `local-multitrack-composer` / `midi-composer-v3` (`editable_midi`) | Strictly enforce `PRODUCTION_CANDIDATE`/`USER_APPROVED` instruments |
| Exact Drum/Bass Event Lock (`LOCK`) | `hybrid` or `editable_midi` | Explicitly warn that YuE2 cannot hard-guarantee event-level note locks |

---

## 3. Instrument Quality Tiers

- **`PREVIEW`**: Lightweight browser sketch voices (`autoSelectInProduction: false`). Never auto-selected in production.
- **`PRODUCTION_CANDIDATE`**: FluidSynth SF3 multi-sampled instruments (`sf-*`), `pro-drum-rack`, `pro-synth-analog`, `pro-synth-fm`, `pro-sampler` (`autoSelectInProduction: true` when runtime ready; honest realism limitations reported, e.g. SF3 clean guitar vs real R&B guitar).
- **`USER_APPROVED`**: Instruments or external AU/VST3 plugins explicitly approved by the user after listening.
- **`UNAVAILABLE`**: Missing local runtime/SoundFont or unverified host plugins.

---

## 4. Phase 07 Quality Recovery & Musical Integrity Amendments (Permanent · 2026-12-08)

Enforced programmatically via `engine/production_intelligence/`:

1. **DAW Hold Until Song-Level Musical Quality Proven:** No DAW UI/timeline expansion, MCP tool growth, new VST installation, or reckless model hunting while full-song musical quality is unverified.
2. **Main Production Path vs Excluded Paths:**
   - **Main Path:** **YuE2 Native Full-Mix Generation + Sequential Musical Continuation** (`source_tokens` chaining from the latest approved parent, NEVER re-branching every section from the initial seed!).
   - **Permanently Excluded from Main Path:** Splicing unrelated separately generated YuE2 takes together, layering external Apple Loops/drum breaks on top of native drums, raw NumPy synth hero solos, replacing an entire cohesive band with rule-based MIDI/EXS24 playback, and regenerating a whole new song from scratch on every edit.
3. **Time Alignment & Stretch Guard (`time_alignment.py`):**
   - Non-pitch-preserving `np.interp` / linear resampling of musical audio is **FORBIDDEN**.
   - Initial stretch guard is **`±1.0%`**; candidates requiring `> ±1.0%` are rejected/regenerated rather than forcibly warped (pitch-preserving `Signalsmith Stretch` is used only within safe bounds or audited exceptions).
4. **Crossfade Context Guard (`crossfade_guard.py`):**
   - Crossfading incoming audio into empty/silent timeline samples (`< -60 dBFS`) is **FORBIDDEN** (eliminates downbeat kick/chord attack cuts). Crossfades require genuine overlapping tail/pre-roll context placed strictly before Beat 1.
5. **Duplicate Rhythm & Drum Fill Guard (`rhythm_collision.py`):**
   - Full drum breaks (`FULL_DRUM_BREAK`) or snare-body masking layers are automatically blocked from overlaying existing base drums.
   - Drum fills default to **YuE2-native generation**; band-wide ducking (`-12 dB`) and timbrally mismatched bright external snare swaps are forbidden.
6. **Pre-Production VST/Sample Tuning Gate (`instrument_tuning.py`):**
   - Any VST3 (`Surge XT`/`Dexed`) or sample preset MUST pass automated F0, octave-offset, fine-tuning (`±18c`), pitch-bend up/down range, and sustain-wobble probing BEFORE production use.
7. **Context-Aware Harmonic Verification (`harmonic_context.py`):**
   - Harmony MUST be evaluated against per-bar chord context (crediting chord tones like `A13`'s `C#` and `B9`/`B7`'s `D#`, valid tensions, passing notes, chromatic approaches, and resolved cadences) rather than naive global key-scale clash percentages.
8. **Honest Reference & Positive-Only YuE2 Prompting (`reference_v2.py`):**
   - Reference analysis MUST separate `measured`, `estimated`, `user_described`, `musical_interpretation`, `model_instructions`, and `uncontrollable`, and refuses to claim completion when only a URL is provided without accessible audio.
   - Never claim unsupported external-WAV audio conditioning when `AudioTokenizer/MERT` weights are absent.
   - Never include negative timbre tokens (`"zero violin"`, `"no strings"`) in YuE2 `style` prompts (they activate those timbres in attention), and block resonant-wah artifact triggers (`"squelchy"`, `"wah guitar"`, `"auto-wah"`) via `validate_yue2_style_prompt()`; use **clean positive-only timbre descriptions**.
   - Enforce pre-generation structural variation (`audit_composition_variation()`): Verse 2 must differ rhythmically/melodically from Verse 1, Chorus 2 must arrive near song midpoint (`<= 62%`), Post-Chorus must not stall (`<= 8` bars), and Climax must be earned via prior Bridge/Breakdown tension drop.
9. **Vocal Integrity & Dryness Honesty (`vocal_intelligence.py`):**
   - Co-generated native vocal+band mixes take priority over pasting Demucs-separated vocals onto separate beds.
   - Lyrics must pass relaxed syllable spacing validation BEFORE generation; layback and syncopation are never penalized as timing errors.
   - Demucs-separated vocals MUST be explicitly labeled `SEPARATED_FROM_FULL_MIX_NOT_TRUE_DRY` (never falsely called 100% True Dry).
10. **Revision Change Budget, Dual-Condition Gate & Rollback (`revision_guard.py`):**
    - Default **Change Budget = 1 musical variable per revision** (no shotgun multi-variable edits).
    - Every revision requires BOTH (1) verified improvement on the requested element AND (2) zero regression on preserved strengths (`prefixExact`, audio/rhythm/harmonic integrity).
    - Rejected revisions are NEVER patched on top of; always roll back to the **last user-approved parent** and separate rejected takes under `99_rejected_research/`.
11. **Subjective Musical Quality Honesty (`quality_gate_v2.py`):**
    - Automated metrics (LUFS, BPM, Chroma, PANNs) NEVER grant subjective musical `PASS`. Final approval strictly remains `AGENT_AUDITED_USER_UNVERIFIED` / `MUSICAL_QUALITY_UNVERIFIED` until the user listens and approves.
12. **Melodic Expressiveness (`음율`), YuE2 CoT Songwriting & Session Pocket (`vocal_intelligence.py`):**
    - Avoid overriding YuE2's musical songwriting with stiff, square, manually-typed ABC blocks (`z4 B4 d4 B4` or continuous 8th/16th scale runs) when generating lyrical vocal melodies. For new lyrical compositions, prefer **YuE2 autonomous CoT scoring (`cot="full"`, `abc=""`)** in Proof 1 followed by **pure semantic-token continuation (`cot="off"`, `abc=""`)** or YuE2-idiomatic extended ABC (`V: Ins = Z4|` during vocals) across subsequent hops.
    - Enforce `audit_vocal_melodic_contour()` (catching monotone `< 3.0st` spans or breathless/choppy `< 0.22` rest with excessive turns) and `audit_instrumental_session_pocket()` (catching dense non-groovy arpeggio runs `> 5.4 onsets/s` with `< 0.45` pocket rest) on isolated `htdemucs_6s` CPU stems (avoiding `-d mps` silent-bass scaling glitches on macOS).
13. **Exact Bar-Aligned Continuation, Guided Polyphonic Instrumentation & Unclipped Outros (`continuation_engine.py`, `v7`–`v7c`):**
    - In `cot="full"` sequential continuations, the ABC prefix bar count MUST match the exact audio anchor duration (`anchor_sec / bar_sec`, e.g., `24 bars = 53.33s` for `53.20s`), or YuE2 skips/truncates lyric lines at the join boundary.
    - Keep `V: Ins` in clean single-line ABC (avoid `[E2G2B2]` bracket chords inside `V: Ins`, which suppress YuE2's solo lead generation); drive polyphonic guitar/Rhodes/brass accompaniment via rich chord symbols (`"Em9"`, `"A13"`, `"Cmaj9"`, `"B9"`) + positive style descriptors + guided `cfg_scale` (`1.8`–`2.2`).
    - When extending a minimal long-prefix arrangement (`> 90s`) into a denser full-band polyphonic solo/climax, slice semantic token conditioning to the final ~20s transition window (`trim_semantic_tokens_for_range()`) with guided `cfg_scale` (`1.8`–`2.0`) while keeping the entire `[0..anchor]` parent WAV 100% bit-exact via equal-power splice — breaking minimal-arrangement token inertia without losing BPM, key, groove, or vocal identity.
    - Always supply generous `duration_sec` headroom (`+35s` above planned end) plus explicit pure-instrumental resolving bars after the final vocal line so generation terminates via `natural_eos_stop_token` with zero abrupt vocal cutoff. Resample `htdemucs_6s` outputs (`44.1 kHz`) cleanly to match `48 kHz` masters before writing stems or indexing timestamps.
