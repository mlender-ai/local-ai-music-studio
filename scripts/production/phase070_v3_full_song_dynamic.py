"""Phase 07 v3 — AFTER HOURS Dynamic Full Song (Clean Guitar, Vocoder Chorus, Rhythmic-Rap V2, Mid-Song Chorus 2, Earned Climax).

Rolls back cleanly from rejected Gate 7 v2 (which suffered creaky alien wah, identical V1/V2 delivery,
late Chorus 2 at 2:06, and flat dynamics) to ear-verified Proof 1 `s7902` (`0:00..66.80s` sample-exact!),
then continues in ONE UNBROKEN YuE2 native context (`66.80s -> 178.0s`, single NAR chunk, ~5.7 GB RAM):
  - 0:00-0:09  Intro (F2 approved core groove — sample-exact)
  - 0:09-0:27  Verse 1 (clean electric guitar + Rhodes + smooth soulful male vocal)
  - 0:27-0:44  Chorus 1 (lifted hook + vintage Talkbox/Vocoder harmonies)
  - 0:44-1:15  Verse 2 (bouncy syncopated funk-rap + cool low-voice finger-snap breakdown!)
  - 1:15-1:33  Chorus 2 (EXACT MIDPOINT of song! Lifted Vocoder/Talkbox choir + full pocket)
  - 1:33-1:51  Stripped Dynamic Bridge (Am7->D7->Gmaj7->Cmaj7->Am7->F#m7->B7 tension build)
  - 1:51-2:09  Clean Punchy Analog Synth + Talkbox Build (ZERO wah/squelch/violin!)
  - 2:09-2:36  EARNED Explosive Final Chorus Climax (same hook + F2 groove at peak energy!)
  - 2:36-2:58  Clean Graceful Rhodes + Vocoder Studio Outro Fade
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.continuity.quality_gate import analyze_audio_continuity
from engine.production_intelligence import (
    CompositionPlan,
    MotifDevelopmentStep,
    SectionArrangement,
    audit_audio_dynamic_arc,
    audit_composition_variation,
    describe_vocal_asset_honesty,
    evaluate_production_quality_gate_v2,
    evaluate_vocal_compatibility_gate,
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)
from engine.yue2_studio.assets import sha256_file

BASE_OUT = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery"
PROOF1_DIR = BASE_OUT / "07_v3_revision_proof1_vocoder_rapv2"
G7_DIR = BASE_OUT / "06_gate7_full_song_candidate"
REJ_DIR = BASE_OUT / "99_rejected_research"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_v3_full")
for d in (G7_DIR, REJ_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

BPM = 108.0
BAR_SEC = 4.0 * 60.0 / BPM
SR = 48000

# Strictly clean positive-only prompt passing validate_yue2_style_prompt() (ZERO wah, ZERO squelchy, ZERO negative words!)
STYLE_V3_FULL = (
    "1980s french boogie funk, modern disco soul, dabeull and chromeo style, 108 bpm, E minor, "
    "dynamic evolving arrangement with smooth soulful male R&B lead vocal, "
    "lush vintage talkbox and robot vocoder harmonies lifting every chorus, "
    "bouncy rhythmic melodic rap cadence in verse 2, stripped intimate finger-snap and rhodes breakdown bridge, "
    "clean singing warm analog minimoog synth lead counter-melody before the explosive soaring final chorus climax "
    "with stacked gospel-soul backing harmonies and falsetto ad-libs, "
    "clean crisp muted electric rhythm guitar strumming, warm rhodes electric piano, deep punchy analog synth bass, "
    "tight linn drum machine groove with crisp native drum fills and light shaker, graceful warm rhodes outro fade"
)

# Exact 78-bar 2-voice ABC matching s7902's first 30 bars (0..66.8s) + dynamic evolved 2nd half!
ABC_V3_FULL_78 = """X:1
T:AFTER HOURS Phase 07 v3 Dynamic Full Song
M:4/4
L:1/16
Q:1/4=108
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Em
% intro
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% verse_1_smooth
V: Vocal
"Em7"z4 B4 d4 B4|"A7"A6 G2 E4 z4|"Cmaj7"z4 G4 B4 G4|"B7"F8 z8|
V: Ins
E4 z4 G2B2 z4|A4 z4 ^c2e2 z4|c4 z4 e2g2 z4|B4 z4 ^d2f2 z4|
V: Vocal
"Em7"z4 B4 e4 d4|"A7"^c6 B2 A4 z4|"Cmaj7"z4 B4 G4 E4|"B7"F4 B4 z8|
V: Ins
E4 z4 G2B2 d2B2|A4 z4 ^c2e2 ^c2A2|c4 z4 e2g2 e2c2|B4 z4 ^d2f2 a2f2|
% chorus_1_vocoder_lift
V: Vocal
"Em7"g4 e2d2 B2d2 e2g2|"A7"a4 g2e2 ^c4 e2^c2|"Cmaj7"e4 d2B2 G2B2 d2e2|"B7"f4 ^d2B2 f4 z4|
V: Ins
E2g2 b2g2 e2d2 B2g2|A2^c2 e2a2 g2e2 ^c2e2|c2e2 g2b2 g2e2 d2b2|B2^d2 f2b2 a2f2 ^d2f2|
V: Vocal
"Em7"b4 g2e2 d2e2 g4|"A7"a4 g2e2 ^c4 z4|"Cmaj7"g4 e2d2 B2d2 e4|"B7"f4 ^d2f2 b4 z4|
V: Ins
E2g2 b2g2 e2g2 b2g2|A2^c2 e2a2 g2e2 ^c2a2|c2e2 g2b2 g2e2 d2g2|B2^d2 f2b2 a2f2 ^d2B2|
% verse_2_rhythmic_rap
V: Vocal
"Em7"z2 B1B1 d1B1 G1A1 B1B1 d1e1 d1B1 z2|"A7"z2 ^c1^c1 e1^c1 A1B1 ^c1^c1 A1G1 E2 z2|"Cmaj7"z2 G1G1 B1G1 E1G1 B1B1 d1B1 G2 z2|"B7"z2 F1F1 A1F1 ^D1F1 B1B1 A1F1 B,2 z2|
V: Ins
E2z2 e1z1 E2 z2 G2 B2z2|A2z2 ^c1z1 A2 z2 E2 A2z2|c2z2 e1z1 c2 z2 G2 c2z2|B2z2 ^d1z1 B2 z2 F2 B2z2|
V: Vocal
"Em7"B1B1 d1B1 e1d1 B1G1 B1B1 d1e1 g2 z2|"A7"^c1^c1 e1^c1 g1e1 ^c1A1 ^c1^c1 e1^c1 A2 z2|"Cmaj7"G1G1 B1G1 d1B1 G1E1 G1G1 B1d1 e2 z2|"B7"F1F1 A1F1 B1A1 F1^D1 F2 B2 ^d2 f2|
V: Ins
E2z2 e1z1 E2 z2 g2 e2z2|A2z2 ^c1z1 A2 z2 e2 ^c2z2|c2z2 e1z1 c2 z2 g2 e2z2|B2z2 ^d1z1 B2 ^d2 f2 b2|
% verse_2_snap_turnaround
V: Vocal
"Em7"B1B1 d1B1 e1d1 B1G1 d1B1 G2 z4|"A7"^c1^c1 e1^c1 a1g1 e1^c1 A2 z6|"Cmaj7"G1G1 B1G1 d1B1 G1E1 B1G1 E2 z4|"B7"F2 B2 ^d2 f2 a4 b4|
V: Ins
E4 z4 G4 z4|A4 z4 ^c4 z4|c4 z4 e4 z4|B2^d2 f2a2 b2a2 f2^d2|
% chorus_2_vocoder_midpoint
V: Vocal
"Em7"g4 e2d2 B2d2 e2g2|"A7"a4 g2e2 ^c4 e2^c2|"Cmaj7"e4 d2B2 G2B2 d2e2|"B7"f4 ^d2B2 f4 z4|
V: Ins
E2g2 b2g2 e2d2 B2g2|A2^c2 e2a2 g2e2 ^c2e2|c2e2 g2b2 g2e2 d2b2|B2^d2 f2b2 a2f2 ^d2f2|
V: Vocal
"Em7"b4 g2e2 d2e2 g4|"A7"a4 g2e2 ^c4 z4|"Cmaj7"g4 e2d2 B2d2 e4|"B7"f4 ^d2f2 b4 z4|
V: Ins
E2g2 b2g2 e2g2 b2g2|A2^c2 e2a2 g2e2 ^c2a2|c2e2 g2b2 g2e2 d2g2|B2^d2 f2b2 a2f2 ^d2B2|
% bridge_breakdown_tension
V: Vocal
"Am7"z4 c4 e4 g4|"D7"f4 d4 A4 z4|"Gmaj7"z4 B4 d4 g4|"Cmaj7"e4 c4 G4 z4|
V: Ins
A8 e8|d8 a8|G8 d8|c8 g8|
V: Vocal
"Am7"z4 e4 g4 a4|"F#m7"z4 a4 f4 ^c4|"B7"f4 ^d4 b4 z4|"B7"b4 a4 f4 ^d4|
V: Ins
A4 c4 e4 a4|F4 A4 ^c4 f4|B4 ^d4 f4 b4|B2^d2 f2a2 b2^c'2 ^d'2b2|
% clean_analog_synth_solo_build
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
z2e'2 d'2b2 g2a2 b4|z2^c'2 b2a2 g2a2 ^c'4|z2b2 g2e2 d2e2 g4|z2a2 f2^d2 f2a2 b4|
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z8 f4 b4|
V: Ins
e'3d' b2g2 a2b2 e'4|^c'3b a2g2 e2g2 ^c'4|g3a b2d'2 e'2d'2 b4|a2b2 ^c'2^d'2 f'4 b4|
% final_chorus_earned_climax
V: Vocal
"Em7"b4 g2e2 d2e2 g2b2|"A7"^c'4 a2g2 e4 g2e2|"Cmaj7"g4 e2d2 B2d2 e2g2|"B7"a4 f2^d2 b4 z4|
V: Ins
E2g2 b2e'2 d'2b2 g2b2|A2^c2 e2a2 ^c'2a2 g2e2|c2e2 g2b2 e'2b2 g2e2|B2^d2 f2b2 ^d'2b2 a2f2|
V: Vocal
"Em7"e'4 d'2b2 g2b2 d'4|"A7"^c'4 b2a2 g4 e4|"Cmaj7"b4 g2e2 d2e2 g4|"B7"a4 f2^d2 b4 z4|
V: Ins
E2g2 b2e'2 d'2b2 g2e2|A2^c2 e2a2 ^c'2a2 g2e2|c2e2 g2b2 e'2b2 g2e2|B2^d2 f2b2 a2f2 ^d2B2|
V: Vocal
"Em7"b4 g2e2 d4 z4|"A7"a4 g2e2 ^c4 z4|"Cmaj7"g4 e2d2 B4 z4|"B7"f4 ^d2f2 b4 z4|
V: Ins
E2g2 b2g2 e2d2 B2G2|A2^c2 e2a2 g2e2 ^c2A2|c2e2 g2b2 g2e2 d2c2|B2^d2 f2b2 a2f2 ^d2B2|
% outro_warm_fade
V: Vocal
"Em7"z8 e2d2 B4|"A7"z16|"Cmaj7"z8 d2B2 G4|"B7"z16|
V: Ins
E4 B4 e4 z4|A4 e4 ^c4 z4|c4 g4 e4 z4|B4 f4 ^d4 z4|
V: Vocal
"Em7"z16|"Em7"z16|
V: Ins
E4 B4 e8|E16|
"""

LYRICS_V3_FULL = """[intro]

[verse]
Late at night
Just you and me
Feel the groove
So endlessly

[chorus]
After hours, show me the way
(show me the way)
Stay with me, night and day
(night and day)
Hold me close in the velvet light
After hours, all through the night

[rap]
Step in the room, yeah the bassline drops
Midnight cruise and the beat don't stop
Neon glow on the boulevard floor
Pull me closer baby give me some more
City lights flicker as we move in time
Your silhouette riding right on my mind
Pocket so deep, yeah we keep it tight
Riding this rhythm all through the night

[chorus]
After hours, show me the way
(show me the way)
Stay with me, night and day
(night and day)
Hold me close in the velvet light
After hours, all through the night

[bridge]
Time stands still when you're next to me
Floating soft in the midnight breeze
Don't wake up from this velvet dream
Hold me close, feel the heat

[solo]

[chorus]
After hours, show me the way!
(show me the way!)
Stay with me, night and day!
(night and day!)
Hold me close in the velvet light
After hours, all through the night yeah!
After hours, all through the night!

[outro]
After hours, stay right here
"""

CHORDS_78 = (
    ["Em9", "A13", "Cmaj9", "B9"] * 10
    + ["Am9", "D13", "Gmaj9", "Cmaj9", "Am9", "F#m7", "B7", "B7"]
    + ["Em9", "A13", "Cmaj9", "B9"] * 7
    + ["Em9", "Em9"]
)


def main() -> None:
    # 0. Archive rejected Proof 1 s7901 and Gate 7 v2 cleanly into 99_rejected_research/ (Rollback Policy!)
    for src, dst_name in [
        (PROOF1_DIR / "proof1_clean_vocoder_rapv2_s7901.wav", "rejected_v3_proof1_s7901_garbled_diction.wav"),
        (G7_DIR / "AFTER_HOURS_Phase07_Gate7_FullSong_v2.wav", "rejected_gate7_v2_user_critique_alienwah_flat_latech2.wav"),
    ]:
        if src.is_file() and not (REJ_DIR / dst_name).is_file():
            (REJ_DIR / dst_name).write_bytes(src.read_bytes())

    # 1. Pre-Flight Prompt Hygiene + Structural Variation Gate!
    ph = validate_yue2_style_prompt(STYLE_V3_FULL)
    print("[Pre-Flight Prompt Hygiene]:", ph, flush=True)
    assert ph["safeForYue2"], f"Prompt blocked: {ph}"

    ch = ["Em9", "A13", "Cmaj9", "B9"]
    br = ["Am9", "D13", "Gmaj9", "Cmaj9", "Am9", "F#m7", "B7", "B7"]
    plan = CompositionPlan(
        title="AFTER HOURS v3",
        bpm=BPM, key="E minor", meter="4/4",
        signature_hook="After hours, show me the way (Vocoder response)",
        main_motif_notes=["E", "G", "B", "D"],
        bassline_identity="F2 108 BPM Em9-A13-Cmaj9-B9 sub-pocket",
        core_chord_cycle=ch, rhythmic_identity="108 BPM boogie funk",
        tension_release_arc="Intro -> Smooth V1 -> Vocoder Ch1 -> Rap V2 -> Mid-Song Vocoder Ch2 -> Stripped Bridge -> Clean Synth Build -> Earned Climax -> Outro",
        motif_developments=[
            MotifDevelopmentStep("Chorus 1", "call_and_response", "Vocoder/talkbox answers main hook"),
            MotifDevelopmentStep("Verse 2", "rhythmic_variation", "Syncopated 16th-note melodic-rap + snap drop"),
            MotifDevelopmentStep("Bridge", "tension_release", "Stripped Rhodes + snaps over Am9->D13->Gmaj9->B7"),
            MotifDevelopmentStep("Final Chorus", "register_shift", "Soaring octave-up vocal + full vocoder choir climax"),
        ],
        sections=[
            SectionArrangement("Intro", "Intro", 1, 4, ch, "drums+bass", ["rhodes"], [], 0.48, False),
            SectionArrangement("Verse 1", "Verse", 5, 12, ch, "smooth_male_vocal", ["clean_guitar", "rhodes"], [], 0.60, True, melody_abc_bars=['"Em7"z4 B4 d4 B4']),
            SectionArrangement("Chorus 1", "Chorus", 13, 20, ch, "male_vocal+vocoder", ["full_band"], [], 0.80, True),
            SectionArrangement("Verse 2 Rap", "Verse", 21, 32, ch, "rhythmic_rap_vocal", ["snaps", "bass", "clean_guitar"], [], 0.72, True, melody_abc_bars=['"Em7"z2 B1B1 d1B1 G1A1 B1B1 d1e1 d1B1 z2']),
            SectionArrangement("Chorus 2 Midpoint", "Chorus", 33, 40, ch, "male_vocal+vocoder", ["full_band"], [], 0.86, True),
            SectionArrangement("Bridge Breakdown", "Bridge", 41, 48, br, "airy_vocal+vocoder", ["rhodes", "snaps"], ["full_drums"], 0.42, True),
            SectionArrangement("Clean Synth Build", "Instrumental Solo", 49, 56, ch, "clean_analog_synth", ["clean_guitar", "rhodes", "bass"], [], 0.84, False),
            SectionArrangement("Final Chorus Climax", "Final Chorus", 57, 68, ch, "soaring_vocal+vocoder_choir", ["full_band"], [], 0.98, True),
            SectionArrangement("Outro", "Outro", 69, 76, ch, "rhodes+vocoder", ["bass"], [], 0.36, True),
        ],
    )
    var_gate = audit_composition_variation(plan)
    print("[Pre-Flight Composition Variation Gate]:", var_gate, flush=True)
    assert var_gate["verdict"] == "PASS", f"Composition plan failed variation gate: {var_gate}"

    # 2. Launch single unbroken continuation from ear-verified clean s7902 (`source_end_sec = 66.80s`)!
    parent_wav = PROOF1_DIR / "proof1_clean_vocoder_rapv2_s7902.wav"
    parent_tok = (PROOF1_DIR / "proof1_clean_vocoder_rapv2_s7902_tokens.csv").read_text().strip()
    parent_sha_before = sha256_file(parent_wav)
    anchor_sec = 66.80  # Exact breath after "City lights flicker as we move in time" (before "Your silhouette")

    print(f"\n>>> [Phase 07 v3] Launching SINGLE UNBROKEN dynamic full-song continuation ({anchor_sec}s -> 178.0s)...", flush=True)
    art = run_yue2_native_generation(
        run_id="AFTER_HOURS_Phase07_v3_DynamicFullSong_Raw",
        out_dir=G7_DIR,
        style=STYLE_V3_FULL,
        lyrics=LYRICS_V3_FULL,
        abc=ABC_V3_FULL_78,
        cot="full",
        duration_sec=178.0,
        lm_seed=7921,
        seed=8921,
        steps=32,
        source_tokens_csv=parent_tok,
        source_start_sec=0.0,
        source_end_sec=anchor_sec,
        parent_run_id="proof1_clean_vocoder_rapv2_s7902",
        parent_wav_for_exact_prefix=parent_wav,
        timeout_sec=1200,
    )
    assert sha256_file(parent_wav) == parent_sha_before
    print(
        f"  DONE v3 Raw: dur={art.duration_sec}s tokens={art.token_count} "
        f"elapsed={art.elapsed_sec}s rss={art.peak_rss_mb}MB "
        f"prefixExact={art.prefix_pcm_exact} stop={art.stop_reason}",
        flush=True,
    )

    # Apply smooth 3.5s outro fade ONLY if capped while audio is still active
    raw_wav = Path(art.wav_path)
    final_wav = G7_DIR / "AFTER_HOURS_Phase07_v3_DynamicFullSong.wav"
    arr, sr = sf.read(str(raw_wav), dtype="float64", always_2d=True)
    if float(np.sqrt(np.mean(arr[-int(0.5 * sr):] ** 2))) > 0.01:
        fade_n = int(3.5 * sr)
        arr[-fade_n:] *= (0.5 + 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, fade_n)))[:, None]
    sf.write(str(final_wav), arr.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    # Separate stems via htdemucs_6s for full-length VocalGate + honest asset manifest
    print(">>> [Phase 07 v3] Running htdemucs_6s stem separation...", flush=True)
    sep_dir = G7_DIR / "stems_demucs_6s_v3"
    subprocess.run([sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-o", str(sep_dir), str(final_wav)], check=True)
    sroot = sep_dir / "htdemucs_6s" / final_wav.stem

    def _load48(p: Path) -> np.ndarray:
        a, s = sf.read(str(p), dtype="float64", always_2d=True)
        if s != SR:
            from scipy import signal
            g = int(np.gcd(SR, s))
            a = signal.resample_poly(a, SR // g, s // g, axis=0)
        return a

    voc_sep = _load48(sroot / "vocals.wav")
    bed_sep = _load48(sroot / "drums.wav") + _load48(sroot / "bass.wav") + _load48(sroot / "guitar.wav") + _load48(sroot / "piano.wav") + _load48(sroot / "other.wav")
    bas_sep = _load48(sroot / "bass.wav")
    n = min(len(voc_sep), len(bed_sep), len(bas_sep))
    voc_sep, bed_sep, bas_sep = voc_sep[:n], bed_sep[:n], bas_sep[:n]

    sep_voc_p = G7_DIR / "AFTER_HOURS_v3_Separated_Vocal_NOT_TRUE_DRY.wav"
    inst_bed_p = G7_DIR / "AFTER_HOURS_v3_Instrumental_Bed.wav"
    sf.write(str(sep_voc_p), voc_sep.astype(np.float32), SR, subtype="PCM_24")
    sf.write(str(inst_bed_p), bed_sep.astype(np.float32), SR, subtype="PCM_24")

    vs = int(10.0 * SR)
    vcg = evaluate_vocal_compatibility_gate(
        voc_sep[vs:], bed_sep[vs:], SR, bar_chords=CHORDS_78[4:], bpm=BPM, bass_audio=bas_sep[vs:]
    )
    qg = evaluate_production_quality_gate_v2(
        final_wav, expected_bpm=BPM, bar_chords=CHORDS_78, start_offset_sec=0.10, is_full_mix=True, user_approved=None
    )
    dyn = audit_audio_dynamic_arc(
        arr, sr,
        {
            "intro_f2": (0.1, 9.0),
            "verse1_smooth": (9.0, 27.0),
            "chorus1_vocoder": (27.0, 44.5),
            "verse2_rap_snap": (44.5, 74.0),
            "chorus2_midpoint": (74.0, 93.0),
            "bridge_breakdown": (93.0, 111.0),
            "solo_build": (111.0, 129.0),
            "final_chorus_climax": (129.0, 156.0),
            "outro": (156.0, float(len(arr) / sr)),
        },
    )
    cont = analyze_audio_continuity(
        parent_wav, final_wav, edit_method="native_continuation", protected_prefix_sec=anchor_sec - 0.15, run_panns=True
    )
    honest = describe_vocal_asset_honesty(
        native_full_mix=raw_wav, instrumental_bed=inst_bed_p, separated_vocal=sep_voc_p, final_mix=final_wav
    )

    # Export 6 complete 30s audition slices covering 0:00..2:58
    dur_total = int(np.ceil(len(arr) / float(sr)))
    slices = []
    idx = 1
    for ss in range(0, dur_total, 30):
        mp3 = AUD_DIR / f"v3_{idx:02d}_{ss:03d}_{min(dur_total, ss+32):03d}s.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(final_wav), "-ss", str(ss), "-t", "32",
             "-ar", "22050", "-b:a", "64k", str(mp3), "-loglevel", "error"],
            check=True,
        )
        slices.append(str(mp3))
        idx += 1

    report = {
        "experiment": "Phase 07 v3 — Dynamic Full Song (Clean Guitar + Vocoder Choruses + Rhythmic Rap V2 + Earned Climax)",
        "promptHygiene": ph,
        "compositionVariationGate": var_gate,
        "artifact": art.to_dict(),
        "finalWavPath": str(final_wav),
        "finalWavSha256": sha256_file(final_wav),
        "vocalCompatibilityGate": vcg,
        "qualityGateV2": qg,
        "dynamicArc": dyn,
        "continuityFromProof1": cont,
        "honestVocalAssets": honest,
        "auditionSlices": slices,
    }
    (G7_DIR / "gate7_v3_dynamic_full_song_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print("\n=== PHASE 07 v3 FULL SONG COMPLETE ===", flush=True)
    print(
        f"  AudioInt={qg['pillars']['audioIntegrity']['status']} "
        f"HarmAvoid={qg['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}% "
        f"VocalGate={vcg['verdict']} (fit={vcg['vocalHarmonyFitPct']}%, timbreCos={vcg['singerTimbreContinuityCosine']}) "
        f"DynRange={dyn['sectionRmsRangeDb']}dB PANNsCos={cont.get('pannsTagCosine')} Slices={len(slices)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
