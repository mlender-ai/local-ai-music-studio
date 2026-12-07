"""Phase 06.2 STEP 11B — Generate F2-Conditioned New-Chord Dreamy Bridge & Pure-Instrumental Velvet Analog Solo.

Extends `F2_SONG_ID` (`song_89826d564e`) directly so YuE2 cleanly obeys:
  1. Brand-new Bridge chord progression (`Am9 -> D13 -> Gmaj9 -> Cmaj9 -> Am9 -> F#m7b5 -> B7sus4 -> B7`)
     with dreamy stripped-back Rhodes/Juno-60 breakdown & emotional male falsetto lyrics!
  2. 100% Pure Instrumental Velvet Minimoog + Rhodes + Funk Guitar Solo (`lyrics=""`, PANNs vocal < 0.15)
     with smooth, singing, blues-bent analog phrasing — ZERO choppy staccato plucks, ZERO violin!
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.generation.adapters.yue2_adapter import run_panns_audio_tags
from engine.yue2_studio import YuE2EditingEngine, YuE2StudioStore
from scripts.production.phase062_after_hours_step8_f2_conditioned_candidates import (
    F2_SONG_ID,
    SR,
    STUDIO_DIR,
)

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
WORK_V8 = OUT_DIR / "work" / "step11_v8_release"
WORK_V8.mkdir(parents=True, exist_ok=True)
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v8_takes")
AUD_DIR.mkdir(parents=True, exist_ok=True)

# 1. Dreamy Harmonic Bridge (Bars 1-4 frozen F2 -> Bars 5-12 Brand-New Chord Progression Bridge!)
BRIDGE_STYLE = (
    "108 BPM dreamy, emotional, lush 1985 Parisian Boogie-Funk & Quiet-Storm R&B Bridge breakdown "
    "(Dabeull 'Fabulous Kisses' 2:45 breakdown / Silk Sonic / DeBarge vibe). "
    "After the intro, drums pull back gently into a floating, spacious midnight breakdown over a FRESH chord change: "
    "Am9 -> D13 -> Gmaj9 -> Cmaj9 -> Am9 -> F#m7b5 -> B7sus4 -> B7! "
    "Silky shimmering Fender Rhodes chords, warm billowing Juno-60 analog synth pads, subtle deep bass pulses, "
    "delicate wind-chime shimmer, and an intimate, laid-back, dead-on-pitch MALE falsetto/tenor vocal with lush "
    "80s reverb & stacked harmonies, building emotional lift on B7 into a crisp full-power drum turnaround! "
    "STRICTLY NO violins, NO harsh synths, NO female lead."
)

BRIDGE_LYRICS = """[Bridge]
Time stands still when you're next to me
Floating soft in the midnight breeze
Don't wake up from this velvet dream
Just stay right here, stay with me
"""

BRIDGE_16BAR_ABC = """X:1
T:After Hours v8 Dreamy Bridge
M:4/4
L:1/16
Q:1/4=108
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Em
% intro_f2
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% bridge_new_chords_1
V: Vocal
"Am9"z2c2 e4 g4 e4|"D13"f4 d2c2 A4 z4|"Gmaj9"z2B2 d4 f4 d4|"Cmaj9"e4 d2B2 G4 z4|
V: Ins
A4 c4 e4 g4|d4 f4 a4 f4|G4 B4 d4 f4|c4 e4 g4 b4|
% bridge_new_chords_2
V: Vocal
"Am9"z2c2 e4 g4 a4|"F#m7"f4 e2d2 c4 z4|"B7sus4"e4 d2B2 A4 B4|"B7"^d8 f8|
V: Ins
A4 c4 e4 a4|F4 A4 c4 e4|B4 e4 a4 f4|B2z2 ^d2f2 b4 z4|
% bridge_resolve
V: Vocal
"Em7"e8 z8|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
"""

# 2. Pure Instrumental Velvet Analog Solo (12 bars extending F2, ZERO vocals, ZERO choppy plucks, ZERO violin!)
VELVET_SOLO_STYLE = (
    "108 BPM silky, soulful, warm 1985 Parisian Modern-Funk and French Boogie instrumental solo break in E minor, 4/4 "
    "(Dabeull 'Fabulous Kisses' 4:20 outro Minimoog solo & 'Analog Love' style), over Em9 -> A13 -> Cmaj9 -> B7. "
    "100% PURE INSTRUMENTAL SOLO (ZERO SINGING, ZERO VOICES): "
    "a creamy, singing, expressive vintage Minimoog Model D analog synth solo with smooth soulful pitch-bends, "
    "warm resonant low-pass filter, delayed vibrato, and musical breathing phrases trading smoothly with lush "
    "Fender Rhodes Mk1 electric piano chords and clean funky muted electric guitar chops over the tight LinnDrum "
    "and deep gliding bass pocket. "
    "STRICTLY NO violins, NO strings, NO choppy awkward staccato plucks, NO singing, NO humming, NO vocals."
)

VELVET_SOLO_16BAR_ABC = """X:1
T:After Hours v8 Velvet Minimoog Solo
M:4/4
L:1/16
Q:1/4=108
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Em
% intro_f2
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% velvet_solo_1
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
z2e2 g2a2 b6 g2|a2f2 e2^c2 e4 f4|z2b2 g2e2 d4 g4|f4 ^d2B2 d2^d2 f4|
% velvet_solo_2
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
e4 g2b2 d'4 b2g2|a4 f2e2 ^c2e2 a4|g4 e2d2 B2d2 g4|f4 ^d2B2 f4 b4|
% velvet_solo_3
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
b4 g2e2 d2e2 g4|a2g2 f2e2 ^c4 e4|d4 B2G2 B2d2 g4|f4 ^d2f2 b6 z2|
"""


def dump_preview(name: str, wav_path: Path, start_sec: float = 8.0) -> None:
    out_mp3 = AUD_DIR / f"{name}.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(wav_path), "-ss", f"{start_sec:.2f}", "-ar", "22050", "-b:a", "64k", str(out_mp3), "-loglevel", "error"],
        check=True,
    )


def main() -> None:
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)
    existing = {e.edit_scope_label: e for e in store.list_edits()}
    results = []

    jobs = [
        ("v8_f2_bridge_s1",      BRIDGE_STYLE,      BRIDGE_LYRICS, BRIDGE_16BAR_ABC,      984101, 0.86, False),
        ("v8_f2_bridge_s2",      BRIDGE_STYLE,      BRIDGE_LYRICS, BRIDGE_16BAR_ABC,      984139, 0.88, False),
        ("v8_f2_velvet_solo_s1", VELVET_SOLO_STYLE, "",            VELVET_SOLO_16BAR_ABC, 985207, 0.89, True),
        ("v8_f2_velvet_solo_s2", VELVET_SOLO_STYLE, "",            VELVET_SOLO_16BAR_ABC, 985243, 0.89, True),
    ]

    for lbl, style, lyrics, abc, seed, temp, is_solo in jobs:
        print(f"\n================ GENERATING {lbl} (seed={seed}) ================", flush=True)
        if lbl in existing:
            song = store.get_song(existing[lbl].result_song_id)
            print(f"  Reusing {song.song_id} ({song.duration_sec:.2f}s)", flush=True)
        else:
            t0 = time.time()
            song, _, prot = engine.retake_section(
                F2_SONG_ID,
                start_bar=5,
                end_bar=16,
                start_frame_override=222,
                stop_frame_override=889,
                target_length=667,
                search_width=0,
                earliest=667,
                longest=667,
                join_frames=0,
                allow_end=True,
                lm_seed=seed,
                noise_seed=seed,
                style_override=style,
                lyrics_override=lyrics,
                abc_override=abc,
                temperature=temp,
                steps=32,
                cfg_scale=1.0,
                op_name=f"gen_{lbl}",
                edit_scope_label=lbl,
                take_version=lbl,
                requested_changes={"release_v8b": lbl},
                set_active=False,
                allow_low_confidence=True,
            )
            print(f"  Generated {song.song_id} in {time.time()-t0:.1f}s | dur={song.duration_sec:.2f}s | prefix_ok={prot.protected_prefix_exact}", flush=True)

        stems_dir = WORK_V8 / lbl / "stems"
        if not (stems_dir / "aligned_48k" / "drums.wav").is_file():
            t1 = time.time()
            engine.separate_stems(song.master_wav_path, stems_dir, model="htdemucs_6s")
            print(f"  Separated 6 stems in {time.time()-t1:.1f}s", flush=True)

        dump_preview(lbl, Path(song.master_wav_path), start_sec=8.5)
        info = {"label": lbl, "songId": song.song_id, "durationSec": round(song.duration_sec, 2), "masterWav": song.master_wav_path}
        if is_solo:
            y, sr = sf.read(song.master_wav_path, dtype="float32")
            tail = y[int(9.0 * sr):]
            if tail.ndim == 2:
                tail = tail.mean(axis=1)
            tags = run_panns_audio_tags(tail, sr)
            voc_score = max((tags.get(k, 0.0) for k in ["Singing", "Male singing", "Female singing", "Vocal music", "Speech"]), default=0.0)
            info["soloVocalPanns"] = round(float(voc_score), 3)
            print(f"  [SOLO QA] {lbl} PANNs vocal score = {info['soloVocalPanns']}", flush=True)
        results.append(info)

    (WORK_V8 / "v8b_bridge_solo_audit.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print("\nALL 4 F2-CONDITIONED BRIDGE & VELVET SOLO TAKES COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
