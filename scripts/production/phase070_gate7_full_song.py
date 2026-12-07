"""Phase 10 Gate 7 — AFTER HOURS Full Song Production (~3 min, Single Continuous Context).

Chains directly from ear-verified Gate 6 (`gate6_B_hop3_sequential_90s.wav`, `0:00..88.20s`)
using YuE2's native 24,576-token single-chunk context (`source_tokens`, `source_end=88.20s`),
preserving the entire approved `0:00..88.20s` (F2 Core Groove -> Sticky Guitar Build ->
Relaxed Male Verse 1 -> Stacked Chorus 1 -> Funky Post-Chorus) SAMPLE-EXACT while
continuing in ONE UNBROKEN MUSICAL ARC through:
  - Evolved Verse 2 (1:28-1:46)
  - Lifted Chorus 2 (1:46-2:04)
  - Modulated Dreamy Bridge: Am7->D7->Gmaj7->Cmaj7->Am7->F#m7->B7 (2:04-2:22)
  - DR. Fonk Expressive Pitch-Bent Analog Synth Solo (2:22-2:40, pure instrumental!)
  - Explosive Final Chorus Climax + Natural Warm Studio Outro (2:40-3:08)

ZERO unrelated take splicing! ZERO np.interp! ZERO empty-timeline crossfades!
ZERO external mismatched drum fills! ZERO band-ducking! ZERO negative prompt words!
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
    audit_score_compliance,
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
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/phase070_gate7")
G7_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

BPM = 108.0
BAR_SEC = 4.0 * 60.0 / BPM
SR = 48000

# Purely positive style prompt capturing F2 + DR. Fonk (solo/pocket) + Fabulous Kisses (guitar/perc/vocal)
STYLE_FULL_SONG = (
    "1980s french boogie funk, modern disco soul, dabeull analog love style, 108 bpm, E minor, "
    "smooth relaxed silky male soul vocal, laid-back breathy phrasing, lush stacked soul chorus harmonies, "
    "sticky muted wah funk rhythm guitar, warm rhodes electric piano, deep punchy analog synth bass, "
    "expressive monophonic minimoog analog synth lead solo with soulful pitch bends during instrumental solo, "
    "tight linn drum machine groove with natural native fills, light conga and shaker percussion, "
    "natural warm analog studio room mix, graceful stripped bass and rhodes outro fade"
)

# Full 84-bar (~186.7s) 2-voice native ABC: exact match to Gate 6's first 40 bars (0..88.2s) + complete evolved 2nd half!
ABC_FULL_84 = """X:1
T:AFTER HOURS Full Production (Phase 07 Gate 7)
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
% post_chorus_turnaround
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2g2 b2g2 e1d1B2|A2z1^c1 z2e2 a2g2 e1^c1A2|c2z1e1 z2g2 b2a2 g1e1c2|B2z1^d1 z2f2 b2a2 f1^d1B2|
% verse_2_evolved
V: Vocal
"Em7"z2 B2 d2e2 g2e2 d4|"A7"^c4 A2G2 E4 z4|"Cmaj7"z2 G2 B2d2 e2d2 B4|"B7"A4 F2^D2 B,4 z4|
V: Ins
E2z1e1 z2g2 b2g2 e1d1B2|A2z1^c1 z2e2 a2g2 e1^c1A2|c2z1e1 z2g2 b2a2 g1e1c2|B2z1^d1 z2f2 b2a2 f1^d1B2|
V: Vocal
"Em7"z4 e4 d2B2 G4|"A7"z4 ^c4 A2E2 z4|"Cmaj7"z4 d4 B2G2 E4|"B7"F4 ^D2F2 B4 z4|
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
"Am7"z4 e4 c4 A4|"F#m7"z4 A4 F4 ^C4|"B7"F4 ^D4 B4 z4|"B7"z8 f4 ^d4|
V: Ins
A2z2 c2e2 a4 e4|F2z2 A2^c2 f4 ^c4|B2z2 ^d2f2 b4 f4|B2z2 ^d2f2 a2f2 ^d2B2|
% instrumental_synth_solo
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
z2e'2 d'2b2 g2a2 b4|z2^c'2 b2a2 g2a2 ^c'4|z2b2 g2e2 d2e2 g4|z2a2 f2^d2 f2a2 b4|
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
e'3d' b2g2 a2b2 e'4|^c'3b a2g2 e2g2 a4|g3a b2g2 e2g2 b4|a3g f2^d2 B2^d2 f4|
% final_chorus_climax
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
V: Vocal
"Em7"z16|"Em7"z16|
V: Ins
E4 B4 e8|E16|
"""

LYRICS_FULL_84 = """[intro]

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
City lights are shining slow
Take my hand, don't let me go
Midnight breeze is calling soft
You and me, never lost

[chorus]
After hours, show me the way
Stay with me, night and day
Hold me close in the velvet light
After hours, all through the night

[bridge]
Time stands still when you're next to me
Floating soft in the midnight breeze
Don't wake up from this velvet dream
Just stay right here

[solo]

[chorus]
After hours, show me the way
Stay with me, night and day
Hold me close in the velvet light
After hours, all through the night yeah

[outro]
After hours, stay right here
"""

CHORDS_FULL = (
    ["Em9", "A13", "Cmaj9", "B9"] * 14
    + ["Am9", "D13", "Gmaj9", "Cmaj9", "Am9", "F#m7", "B7", "B7"]
    + ["Em9", "A13", "Cmaj9", "B9"] * 5
    + ["Em9", "Em9"]
)


def main() -> None:
    # Validate relaxed vocal spacing on new 2nd-half sections before generating
    v2_space = validate_vocal_lyric_spacing(
        ["City lights are shining slow", "Take my hand, don't let me go", "Midnight breeze is calling soft", "You and me, never lost"],
        num_bars=8, style_profile="relaxed",
    )
    br_space = validate_vocal_lyric_spacing(
        ["Time stands still when you're next to me", "Floating soft in the midnight breeze", "Don't wake up from this velvet dream", "Just stay right here"],
        num_bars=8, style_profile="relaxed",
    )
    print("[Gate 7] Spacing checks:", v2_space["verdict"], br_space["verdict"], flush=True)

    parent_wav = G6_DIR / "gate6_B_hop3_sequential_90s.wav"
    parent_tok = (G6_DIR / "gate6_B_hop3_sequential_90s_tokens.csv").read_text().strip()
    parent_sha_before = sha256_file(parent_wav)
    anchor_sec = 88.20  # Verified by ear on B_tail_76_90.mp3: clean bar turnaround right before 'City'

    print(f"\n>>> [Gate 7] Launching SINGLE UNBROKEN sequential continuation from {anchor_sec}s -> ~190s (3:10)...", flush=True)
    art = run_yue2_native_generation(
        run_id="AFTER_HOURS_Phase07_Gate7_FullSong_v1",
        out_dir=G7_DIR,
        style=STYLE_FULL_SONG,
        lyrics=LYRICS_FULL_84,
        abc=ABC_FULL_84,
        cot="full",
        duration_sec=192.0,
        lm_seed=7701,
        seed=8701,
        steps=32,
        source_tokens_csv=parent_tok,
        source_start_sec=0.0,
        source_end_sec=anchor_sec,
        parent_run_id="gate6_B_hop3_sequential_90s",
        parent_wav_for_exact_prefix=parent_wav,
        timeout_sec=1200,
    )
    full_wav = Path(art.wav_path)
    assert sha256_file(parent_wav) == parent_sha_before, "Parent Gate 6 WAV hash changed!"
    print(
        f"  DONE Gate 7 Full Song: dur={art.duration_sec}s tokens={art.token_count} "
        f"elapsed={art.elapsed_sec}s rss={art.peak_rss_mb}MB "
        f"prefixExact={art.prefix_pcm_exact} stop={art.stop_reason}",
        flush=True,
    )

    # Separate stems via htdemucs_6s for Vocal Compatibility Gate + Honest Asset Packaging!
    print(">>> [Gate 7] Separating stems via htdemucs_6s for full-length VocalGate & asset packaging...", flush=True)
    sep_out = G7_DIR / "stems_demucs_6s"
    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-o", str(sep_out), str(full_wav)],
        check=True,
    )
    sroot = sep_out / "htdemucs_6s" / full_wav.stem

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

    sep_voc_out = G7_DIR / "AFTER_HOURS_Gate7_Separated_Vocal_NOT_TRUE_DRY.wav"
    inst_bed_out = G7_DIR / "AFTER_HOURS_Gate7_Instrumental_Bed.wav"
    sf.write(str(sep_voc_out), voc_sep.astype(np.float32), SR, subtype="PCM_24")
    sf.write(str(inst_bed_out), bed_sep.astype(np.float32), SR, subtype="PCM_24")

    # Full-track Vocal Compatibility Gate (excluding 18s pure instrumental intro)
    vs = int(18.0 * SR)
    vcg = evaluate_vocal_compatibility_gate(
        voc_sep[vs:], bed_sep[vs:], SR, bar_chords=CHORDS_FULL[8:], bpm=BPM, bass_audio=bas_sep[vs:]
    )
    qg = evaluate_production_quality_gate_v2(
        full_wav,
        expected_bpm=BPM,
        bar_chords=CHORDS_FULL,
        start_offset_sec=0.10,
        is_full_mix=True,
        agent_ear_audited=False,
        user_approved=None,
    )
    cont = analyze_audio_continuity(
        parent_wav, full_wav, edit_method="native_continuation", protected_prefix_sec=anchor_sec - 0.15, run_panns=True
    )
    honest_assets = describe_vocal_asset_honesty(
        native_full_mix=full_wav,
        instrumental_bed=inst_bed_out,
        separated_vocal=sep_voc_out,
        final_mix=full_wav,
    )

    # Export complete start-to-finish lightweight MP3 audition slices (32s chunks covering 100% of track!)
    dur_total = int(np.ceil(art.duration_sec))
    slice_paths = []
    idx = 1
    for ss in range(0, dur_total, 32):
        fn = f"g7_{idx:02d}_{ss:03d}_{min(dur_total, ss+34):03d}s.mp3"
        out_mp3 = AUD_DIR / fn
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(full_wav), "-ss", str(ss), "-t", "34",
             "-ar", "22050", "-b:a", "64k", str(out_mp3), "-loglevel", "error"],
            check=True,
        )
        slice_paths.append(str(out_mp3))
        idx += 1

    report = {
        "experiment": "Phase 10 Gate 7 — AFTER HOURS Full Song Production (Single Continuous Sequential Context)",
        "artifact": art.to_dict(),
        "vocalCompatibilityGate": vcg,
        "qualityGateV2": qg,
        "continuityFromGate6": cont,
        "honestVocalAssets": honest_assets,
        "auditionSlices": slice_paths,
    }
    (G7_DIR / "gate7_full_song_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print("\n=== GATE 7 GENERATION & AUTOMATED AUDIT COMPLETE ===", flush=True)
    print(
        f"  AudioInt={qg['pillars']['audioIntegrity']['status']} "
        f"HarmInt={qg['pillars']['harmonicIntegrity']['status']} (avoid={qg['pillars']['harmonicIntegrity']['detail']['meanAvoidClashPct']}%) "
        f"VocalGate={vcg['verdict']} (fit={vcg['vocalHarmonyFitPct']}%, timbreCos={vcg['singerTimbreContinuityCosine']}) "
        f"PANNsCos={cont.get('pannsTagCosine')} Slices={len(slice_paths)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
