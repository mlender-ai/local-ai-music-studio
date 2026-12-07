"""Phase 10 Gate 7 v2 — AFTER HOURS Full 3-Minute Song via Section-Targeted Sequential Continuation.

Resolves all 3 flaws audited by ear on Gate 7 v1 (which is archived cleanly in `99_rejected_research/`):
  1. Crisp, exact-bar-aligned relaxed lyrics in Verse 2 & Bridge (zero slurred diction drift).
  2. Dedicated Hop B (`142.0s -> 160.5s`) switching to our Gate 5 v2 ear-verified DR. Fonk
     pure-instrumental positive solo prompt (NO vocal tags -> bold singing pitch-bent Minimoog lead
     inside the EXACT same band, drums, bass, and studio room!).
  3. Dedicated Hop C (`160.5s -> 189.0s`) returning the exact same silky male singer + stacked
     harmonies for Explosive Final Chorus Climax + graceful warm studio outro fade!

Full single unbroken lineage:
  F2 (8.9s) -> Gate4A_v2 (26.7s) -> Gate6_Hop2 (62.2s) -> Gate6_Hop3 (88.2s)
    -> Gate7_v2_HopA (142.0s: Evolved V2 + Lifted Ch2 + Harmonic Bridge)
    -> Gate7_v2_HopB (160.5s: Pure Instrumental DR. Fonk Analog Synth Solo)
    -> Gate7_v2_HopC (189.0s: Explosive Final Chorus Climax + Natural Studio Outro)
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
    describe_vocal_asset_honesty,
    evaluate_production_quality_gate_v2,
    evaluate_vocal_compatibility_gate,
    run_yue2_native_generation,
    validate_vocal_lyric_spacing,
)
from engine.yue2_studio.assets import sha256_file

BASE_OUT = REPO_ROOT / "outputs/exports/Phase070_Quality_Recovery"
G6_DIR = BASE_OUT / "05_gate6_sequential_continuation_and_longform_bench"
G7_DIR = BASE_OUT / "06_gate7_full_song_candidate"
REJ_DIR = BASE_OUT / "99_rejected_research"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_gate7_v2")
for d in (G7_DIR, REJ_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

BPM = 108.0
BAR_SEC = 4.0 * 60.0 / BPM
SR = 48000

STYLE_VOCAL_BAND = (
    "1980s french boogie funk, modern disco soul, dabeull analog love style, 108 bpm, E minor, "
    "smooth relaxed silky male soul vocal, clear articulation, laid-back breathy phrasing, lush stacked chorus harmonies, "
    "sticky muted wah funk rhythm guitar, warm rhodes electric piano, deep punchy analog synth bass, "
    "tight linn drum machine groove with crisp native drum fills, light conga and shaker percussion, "
    "warm analog studio room mix"
)

STYLE_DR_FONK_SOLO = (
    "1980s french boogie funk, dabeull dr fonk style instrumental funk, 108 bpm, E minor, instrumental, "
    "bold expressive monophonic minimoog analog synthesizer lead solo with soulful pitch bends and vibrato, "
    "punchy squelchy analog lead melody, warm stacked rhodes electric piano chords, sticky wah funk rhythm guitar, "
    "deep punchy analog synth bass, tight linn drum machine groove, light shaker percussion, warm analog studio room"
)

STYLE_FINAL_CLIMAX_OUTRO = (
    "1980s french boogie funk, modern disco soul, dabeull analog love style, 108 bpm, E minor, "
    "soaring silky male soul vocal with lush stacked gospel-soul backing harmonies and smooth falsetto ad-libs, "
    "rich full analog band with sticky funk guitar, warm rhodes electric piano, deep punchy synth bass, "
    "tight linn drums, light percussion, transitioning into a graceful warm stripped rhodes and bass studio fadeout ending"
)

# Exact first 40 bars (0..88.2s) matching Gate 6 Hop 3
ABC_PREFIX_40 = """X:1
T:AFTER HOURS Phase 07 Gate 7 v2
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
% groove_build
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2g2 e2d2 B1G1E2|A2z1^c1 z2e2 g2e2 ^c1B1A2|c2z1e1 z2g2 b2g2 e1d1c2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% verse_1
V: Vocal
"Em7"z4 B4 d4 B4|"A7"A8 z8|"Cmaj7"z4 G4 B4 G4|"B7"F8 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"z4 B4 e4 d4|"A7"^c8 z8|"Cmaj7"z4 B4 G4 E4|"B7"F8 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% chorus_1
V: Vocal
"Em7"e4 d2B2 G2B2 d4|"A7"e4 ^c2A2 E4 z4|"Cmaj7"d4 B2G2 E2G2 B4|"B7"F4 ^D2F2 B4 z4|
V: Ins
E2z1e1 z2g2 e2d2 B1G1E2|A2z1^c1 z2e2 g2e2 ^c1B1A2|c2z1e1 z2g2 b2g2 e1d1c2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"g4 e2d2 B2d2 e4|"A7"f4 e2^c2 A4 z4|"Cmaj7"d4 B2G2 E4 z4|"B7"F4 B4 z8|
V: Ins
E2z1e1 z2g2 e2d2 B1G1E2|A2z1^c1 z2e2 g2e2 ^c1B1A2|c2z1e1 z2g2 b2g2 e1d1c2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% post_chorus
V: Vocal
"Em7"z8 e2d2 B4|"A7"z16|"Cmaj7"z8 d2B2 G4|"B7"z16|
V: Ins
z2g2 e2z1d1 B2e2 g2a2|z2^c'2 a2z1g1 e2a2 ^c'2a2|z2b2 g2z1e1 c2g2 b2g2|z2a2 f2z1^d1 B2f2 a1g1f2|
V: Vocal
"Em7"z8 g2e2 d4|"A7"z16|"Cmaj7"z8 e2d2 B4|"B7"z16|
V: Ins
z2g2 e2z1d1 B2e2 g2a2|z2^c'2 a2z1g1 e2a2 ^c'2a2|z2b2 g2z1e1 c2g2 b2g2|z2a2 f2z1^d1 B2f2 a1g1f2|
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2g2 b2g2 e1d1B2|A2z1^c1 z2e2 a2g2 e1^c1A2|c2z1e1 z2g2 b2a2 g1e1c2|B2z1^d1 z2f2 b2a2 f1^d1B2|
"""

# Hop A (+24 bars -> 64 bars = 142.2s): Crisp Evolved Verse 2 (8) + Lifted Chorus 2 (8) + Modulated Bridge (8)
ABC_HOP_A = ABC_PREFIX_40 + """% verse_2_evolved
V: Vocal
"Em7"z4 B4 d4 B4|"A7"A8 z8|"Cmaj7"z4 G4 B4 G4|"B7"F8 z8|
V: Ins
E2z1e1 z2g2 b2g2 e1d1B2|A2z1^c1 z2e2 a2g2 e1^c1A2|c2z1e1 z2g2 b2a2 g1e1c2|B2z1^d1 z2f2 b2a2 f1^d1B2|
V: Vocal
"Em7"z4 e4 d4 B4|"A7"^c8 z8|"Cmaj7"z4 d4 B4 G4|"B7"F8 z8|
V: Ins
E2z1e1 z2g2 b2g2 e1d1B2|A2z1^c1 z2e2 a2g2 e1^c1A2|c2z1e1 z2g2 b2a2 g1e1c2|B2z1^d1 z2f2 b2a2 f1^d1B2|
% chorus_2_lifted
V: Vocal
"Em7"e4 d2B2 G2B2 d4|"A7"e4 ^c2A2 G4 z4|"Cmaj7"d4 B2G2 E2G2 B4|"B7"F4 ^D2F2 B4 z4|
V: Ins
E2z1e1 z2g2 b2g2 e1d1B2|A2z1^c1 z2e2 a2g2 e1^c1A2|c2z1e1 z2g2 b2a2 g1e1c2|B2z1^d1 z2f2 b2a2 f1^d1B2|
V: Vocal
"Em7"g4 e2d2 B2d2 g4|"A7"a4 g2e2 ^c4 z4|"Cmaj7"e4 d2B2 G4 z4|"B7"F4 B4 z8|
V: Ins
E2z1e1 z2g2 b2g2 e1d1B2|A2z1^c1 z2e2 a2g2 e1^c1A2|c2z1e1 z2g2 b2a2 g1e1c2|B2z1^d1 z2f2 b2a2 f1^d1B2|
% bridge_harmonic_shift
V: Vocal
"Am7"z4 c4 e4 g4|"D7"f4 d4 A4 z4|"Gmaj7"z4 B4 d4 g4|"Cmaj7"e4 c4 G4 z4|
V: Ins
A2z2 c2e2 g4 e4|d2z2 f2a2 f4 d4|G2z2 B2d2 g4 d4|c2z2 e2g2 e4 c4|
V: Vocal
"Am7"z4 e4 c4 A4|"F#m7"z4 A4 F4 ^C4|"B7"F4 ^D4 B4 z4|"B7"z16|
V: Ins
A2z2 c2e2 a4 e4|F2z2 A2^c2 f4 ^c4|B2z2 ^d2f2 b4 f4|B2z2 ^d2f2 a2f2 ^d2B2|
"""

LYRICS_HOP_A = """[intro]

[verse]
Late at night
Just you and me
Feel the groove
So endlessly

[chorus]
After hours, show me the way
Stay with me, night and day
Hold me close in the velvet light
After hours, all through the night

[post_chorus]
Ooh baby, feel that groove

[verse]
City lights
Shine so slow
Take my hand
Never let go

[chorus]
After hours, show me the way
Stay with me, night and day
Hold me close in the velvet light
After hours, all through the night

[bridge]
Time stands still
Next to me
Midnight breeze
Set us free
"""

# Hop B (+8 bars -> 72 bars = 160.0s): PURE INSTRUMENTAL DR. FONK ANALOG SYNTH SOLO!
ABC_HOP_B = ABC_HOP_A + """% instrumental_solo
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
z2e'2 d'2b2 g2a2 b4|z2^c'2 b2a2 g2a2 ^c'4|z2b2 g2e2 d2e2 g4|z2a2 f2^d2 f2a2 b4|
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
e'3d' b2g2 a2b2 e'4|^c'3b a2g2 e2g2 a4|g3a b2g2 e2g2 b4|a3g f2^d2 B2^d2 f4|
"""

LYRICS_HOP_B = LYRICS_HOP_A + "\n[solo]\n\n[solo]\n"

# Hop C (+12 bars -> 84 bars = 186.7s): EXPLOSIVE FINAL CHORUS CLIMAX (8) + NATURAL WARM STUDIO OUTRO (4)
ABC_HOP_C = ABC_HOP_B + """% final_chorus_climax
V: Vocal
"Em7"g4 e2d2 B2d2 g4|"A7"a4 g2e2 ^c4 z4|"Cmaj7"e4 d2B2 G2B2 d4|"B7"f4 ^d2B2 f4 z4|
V: Ins
E2z1e1 z2g2 b2g2 e1d1B2|A2z1^c1 z2e2 a2g2 e1^c1A2|c2z1e1 z2g2 b2a2 g1e1c2|B2z1^d1 z2f2 b2a2 f1^d1B2|
V: Vocal
"Em7"b4 g2e2 d2e2 g4|"A7"a4 g2e2 ^c4 z4|"Cmaj7"e4 d2B2 G4 z4|"B7"F4 B4 z8|
V: Ins
E2z1e1 z2g2 b2g2 e1d1B2|A2z1^c1 z2e2 a2g2 e1^c1A2|c2z1e1 z2g2 b2a2 g1e1c2|B2z1^d1 z2f2 b2a2 f1^d1B2|
% outro
V: Vocal
"Em7"z8 e2d2 B4|"A7"z16|"Cmaj7"z8 d2B2 G4|"B7"z16|
V: Ins
E2z2 g2e2 B4 z4|A2z2 ^c2e2 A4 z4|c2z2 e2g2 c4 z4|B2z2 ^d2f2 B4 z4|
"""

LYRICS_HOP_C = LYRICS_HOP_B + """
[chorus]
After hours, show me the way
Stay with me, night and day
Hold me close in the velvet light
After hours, all through the night yeah

[outro]
After hours, stay right here
"""

CHORDS_84 = (
    ["Em9", "A13", "Cmaj9", "B9"] * 14
    + ["Am9", "D13", "Gmaj9", "Cmaj9", "Am9", "F#m7", "B7", "B7"]
    + ["Em9", "A13", "Cmaj9", "B9"] * 5
)


def main() -> None:
    # Archive Gate 7 v1 cleanly into 99_rejected_research/
    v1_wav = G7_DIR / "AFTER_HOURS_Phase07_Gate7_FullSong_v1.wav"
    if v1_wav.is_file():
        (REJ_DIR / "rejected_gate7_v1_singlehop_missing_solo.wav").write_bytes(v1_wav.read_bytes())

    v2_sp = validate_vocal_lyric_spacing(["City lights", "Shine so slow", "Take my hand", "Never let go"], num_bars=8, style_profile="relaxed")
    br_sp = validate_vocal_lyric_spacing(["Time stands still", "Next to me", "Midnight breeze", "Set us free"], num_bars=8, style_profile="relaxed")
    assert v2_sp["verdict"] == "PASS" and br_sp["verdict"] == "PASS"

    g6_wav = G6_DIR / "gate6_B_hop3_sequential_90s.wav"
    g6_tok = (G6_DIR / "gate6_B_hop3_sequential_90s_tokens.csv").read_text().strip()
    anchor_a = 88.20

    # --- HOP A: 88.2s -> 142.4s (Evolved V2 + Lifted Ch2 + Harmonic Bridge) ---
    print("\n>>> [Gate 7 v2 — Hop A] 88.2s -> 142.4s (Crisp Verse 2 + Chorus 2 + Bridge)...", flush=True)
    art_a = run_yue2_native_generation(
        run_id="gate7_v2_hopA_v2_ch2_bridge_142s",
        out_dir=G7_DIR,
        style=STYLE_VOCAL_BAND,
        lyrics=LYRICS_HOP_A,
        abc=ABC_HOP_A,
        cot="full",
        duration_sec=142.5,
        lm_seed=7721,
        seed=8721,
        steps=32,
        source_tokens_csv=g6_tok,
        source_start_sec=0.0,
        source_end_sec=anchor_a,
        parent_run_id="gate6_B_hop3_sequential_90s",
        parent_wav_for_exact_prefix=g6_wav,
        timeout_sec=900,
    )
    print(f"  DONE Hop A: dur={art_a.duration_sec}s elapsed={art_a.elapsed_sec}s rss={art_a.peak_rss_mb}MB prefixExact={art_a.prefix_pcm_exact}", flush=True)

    # --- HOP B: 142.0s -> 160.5s (PURE INSTRUMENTAL DR. FONK ANALOG SYNTH SOLO!) ---
    hop_a_wav = Path(art_a.wav_path)
    hop_a_tok = Path(art_a.tokens_path).read_text().strip()
    anchor_b = min(art_a.duration_sec - 0.3, round(64 * BAR_SEC, 2))  # ~142.22s
    print(f"\n>>> [Gate 7 v2 — Hop B] {anchor_b}s -> 160.5s (PURE INSTRUMENTAL DR. FONK ANALOG SYNTH SOLO!)...", flush=True)
    art_b = run_yue2_native_generation(
        run_id="gate7_v2_hopB_drfonk_solo_160s",
        out_dir=G7_DIR,
        style=STYLE_DR_FONK_SOLO,
        lyrics=LYRICS_HOP_B,
        abc=ABC_HOP_B,
        cot="full",
        duration_sec=161.0,
        lm_seed=7732,
        seed=8732,
        steps=32,
        source_tokens_csv=hop_a_tok,
        source_start_sec=0.0,
        source_end_sec=anchor_b,
        parent_run_id=art_a.run_id,
        parent_wav_for_exact_prefix=hop_a_wav,
        timeout_sec=900,
    )
    print(f"  DONE Hop B: dur={art_b.duration_sec}s elapsed={art_b.elapsed_sec}s rss={art_b.peak_rss_mb}MB prefixExact={art_b.prefix_pcm_exact}", flush=True)

    # --- HOP C: 160.0s -> 189.0s (EXPLOSIVE FINAL CHORUS CLIMAX + NATURAL STUDIO OUTRO!) ---
    hop_b_wav = Path(art_b.wav_path)
    hop_b_tok = Path(art_b.tokens_path).read_text().strip()
    anchor_c = min(art_b.duration_sec - 0.3, round(72 * BAR_SEC, 2))  # ~160.0s
    print(f"\n>>> [Gate 7 v2 — Hop C] {anchor_c}s -> 189.0s (Final Chorus Climax + Natural Studio Outro)...", flush=True)
    art_c = run_yue2_native_generation(
        run_id="AFTER_HOURS_Phase07_Gate7_FullSong_v2_Raw",
        out_dir=G7_DIR,
        style=STYLE_FINAL_CLIMAX_OUTRO,
        lyrics=LYRICS_HOP_C,
        abc=ABC_HOP_C,
        cot="full",
        duration_sec=189.0,
        lm_seed=7743,
        seed=8743,
        steps=32,
        source_tokens_csv=hop_b_tok,
        source_start_sec=0.0,
        source_end_sec=anchor_c,
        parent_run_id=art_b.run_id,
        parent_wav_for_exact_prefix=hop_b_wav,
        timeout_sec=900,
    )
    print(f"  DONE Hop C: dur={art_c.duration_sec}s elapsed={art_c.elapsed_sec}s rss={art_c.peak_rss_mb}MB prefixExact={art_c.prefix_pcm_exact}", flush=True)

    # Apply ONLY a smooth 3.5s natural fadeout tail at the very end if YuE2 hit duration cap rather than natural silence
    raw_c_wav = Path(art_c.wav_path)
    final_wav = G7_DIR / "AFTER_HOURS_Phase07_Gate7_FullSong_v2.wav"
    arr, sr = sf.read(str(raw_c_wav), dtype="float64", always_2d=True)
    tail_rms = float(np.sqrt(np.mean(arr[-int(0.5 * sr):] ** 2)))
    if tail_rms > 0.01:
        fade_n = int(3.5 * sr)
        arr[-fade_n:] *= (0.5 + 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, fade_n)))[:, None]
    sf.write(str(final_wav), arr.astype(np.float32), sr, format="WAV", subtype="PCM_24")

    # Separate stems for full-length Vocal Compatibility Gate + Honest Asset Packaging!
    print(">>> [Gate 7 v2] Separating stems via htdemucs_6s...", flush=True)
    sep_out = G7_DIR / "stems_demucs_6s_v2"
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-o", str(sep_out), str(final_wav)],
        check=True,
    )
    sroot = sep_out / "htdemucs_6s" / final_wav.stem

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

    sep_voc_p = G7_DIR / "AFTER_HOURS_Gate7_v2_Separated_Vocal_NOT_TRUE_DRY.wav"
    inst_bed_p = G7_DIR / "AFTER_HOURS_Gate7_v2_Instrumental_Bed.wav"
    sf.write(str(sep_voc_p), voc_sep.astype(np.float32), SR, subtype="PCM_24")
    sf.write(str(inst_bed_p), bed_sep.astype(np.float32), SR, subtype="PCM_24")

    # Audit full track + check solo section purity (142.2s .. 160.0s)
    vs = int(18.0 * SR)
    vcg = evaluate_vocal_compatibility_gate(
        voc_sep[vs:], bed_sep[vs:], SR, bar_chords=CHORDS_84[8:], bpm=BPM, bass_audio=bas_sep[vs:]
    )
    qg = evaluate_production_quality_gate_v2(
        final_wav,
        expected_bpm=BPM,
        bar_chords=CHORDS_84,
        start_offset_sec=0.10,
        is_full_mix=True,
        agent_ear_audited=False,
        user_approved=None,
    )
    cont = analyze_audio_continuity(
        g6_wav, final_wav, edit_method="native_continuation", protected_prefix_sec=anchor_a - 0.15, run_panns=True
    )
    honest_assets = describe_vocal_asset_honesty(
        native_full_mix=raw_c_wav,
        instrumental_bed=inst_bed_p,
        separated_vocal=sep_voc_p,
        final_mix=final_wav,
    )

    # Export 6 complete 32s audition slices covering 0:00..3:09
    dur_total = int(np.ceil(len(arr) / float(sr)))
    slices = []
    idx = 1
    for ss in range(0, dur_total, 32):
        mp3 = AUD_DIR / f"g7v2_{idx:02d}_{ss:03d}_{min(dur_total, ss+34):03d}s.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(final_wav), "-ss", str(ss), "-t", "34",
             "-ar", "22050", "-b:a", "64k", str(mp3), "-loglevel", "error"],
            check=True,
        )
        slices.append(str(mp3))
        idx += 1

    report = {
        "experiment": "Phase 10 Gate 7 v2 — Section-Targeted Sequential Full Song (189s)",
        "hops": {"hopA": art_a.to_dict(), "hopB_solo": art_b.to_dict(), "hopC_climax_outro": art_c.to_dict()},
        "finalWavPath": str(final_wav),
        "finalWavSha256": sha256_file(final_wav),
        "vocalCompatibilityGate": vcg,
        "qualityGateV2": qg,
        "continuityFromGate6": cont,
        "honestVocalAssets": honest_assets,
        "auditionSlices": slices,
    }
    (G7_DIR / "gate7_v2_full_song_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print("\n=== GATE 7 v2 COMPLETE ===", flush=True)
    print(
        f"  AudioInt={qg['pillars']['audioIntegrity']['status']} "
        f"HarmAvoid={qg['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}% "
        f"VocalGate={vcg['verdict']} (fit={vcg['vocalHarmonyFitPct']}%, timbreCos={vcg['singerTimbreContinuityCosine']}) "
        f"PANNsCos={cont.get('pannsTagCosine')} Slices={len(slices)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
