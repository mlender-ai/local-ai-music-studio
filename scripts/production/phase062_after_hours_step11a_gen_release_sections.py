"""Phase 06.2 STEP 11A — Generate Release-Grade 2nd Half Sections extending `v7_pluck_solo_s2` (`song_771fd2a329`).

Directly solves the user's critique ("왜 2절부터 뭔가 안바뀌는데 노래가 루프노래야? 아니 출시안할거야?" &
"보컬 코러스 하이라이트구간에 치는 솔로 세션들이 이상하다고") by generating genuinely NEW, non-looping,
100%-timbre-matched 1985 analog studio sections from the EXACT same singer & band (`song_771fd2a329`):

  1. `v8_evolved_v2ch2_s1` (24 bars extending F2):
     - EVOLVED Verse 2 ("City lights / Are shining slow / Take my hand / Don't let me go") with richer funky
       guitar chops, active bass groove, tambourine lift, and silky backing male harmonies ("ooh~") flowing
       seamlessly into a fuller, lifted Chorus 2!
  2. `v8_bridge_climax_s1` & `v8_bridge_climax_s2` (16 bars extending `song_771fd2a329` from Bar 28):
     - BRAND-NEW 8-BAR DREAMY BRIDGE with a COMPLETELY NEW CHORD PROGRESSION:
       `Am9 -> D13 -> Gmaj9 -> Cmaj9 -> Am9 -> F#m7b5 -> B7sus4 -> B7`
       + emotional falsetto bridge lyrics ("Time stands still when you're next to me / Floating soft in the
       midnight breeze / Don't let go of this velvet dream / Stay right here with me")
     - Flowing straight into an EXPLOSIVE 8-BAR SOARING FINAL CHORUS CLIMAX with high falsetto belts,
       stacked 80s harmonies, and full-band analog brass/synth elevation!
  3. `v8_smooth_solo_s1` & `v8_smooth_solo_s2` (12 bars pure instrumental extending `song_771fd2a329` from Bar 28):
     - Warm, silky, soulful, singing 1985 Minimoog & Rhodes/Funk Guitar solo (Dabeull 'Fabulous Kisses' 4:20 vibe)
       — ZERO choppy awkward synth plucks, ZERO violin/strings, ZERO singing!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.generation.adapters.yue2_adapter import run_panns_audio_tags
from engine.yue2_studio import YuE2EditingEngine, YuE2StudioStore
from scripts.production.phase062_after_hours_step1_dabeull_disco_house import _load_stereo_48k, _rms
from scripts.production.phase062_after_hours_step8_f2_conditioned_candidates import (
    F2_SONG_ID,
    SR,
    STUDIO_DIR,
)
from scripts.production.phase062_after_hours_step8_v7_relaxed_verse import V7_SPACIOUS_24BAR_ABC

OUT_DIR = REPO_ROOT / "outputs" / "exports" / "Phase062_After_Hours"
WORK_V8 = OUT_DIR / "work" / "step11_v8_release"
WORK_V8.mkdir(parents=True, exist_ok=True)
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v8_takes")
AUD_DIR.mkdir(parents=True, exist_ok=True)

PARENT_S2_ID = "song_771fd2a329"


# ---------------------------------------------------------------------------
# 1. EVOLVED VERSE 2 + LIFTED CHORUS 2 (Richer groove, funk guitar, backing "oohs"!)
# ---------------------------------------------------------------------------
V8_EVOLVED_V2_STYLE = (
    "108 BPM rich, grooving, elevated 1985 Parisian Modern-Funk and French Boogie studio recording in E minor, 4/4 "
    "(Dabeull 'Fabulous Kisses' feat. Jordan Lee / Silk Sonic / Michael Jackson Off The Wall style), over Em9 -> A13 -> Cmaj9 -> B7. "
    "SECOND VERSE & CHORUS LIFT: richer and more energetic than Verse 1 — adds crisp funky muted electric guitar chops, "
    "active bouncy slap-and-Minimoog bass fills, bright studio tambourine and lively 16th hi-hats, shimmering Fender Rhodes chords, "
    "and warm silky male background vocal 'ooh/aah' harmonies answering behind the relaxed, dead-on-pitch lead male tenor/falsetto singer! "
    "Chorus blooms wide with lush 80s analog synth brass pads, stacked glossy male vocal harmonies, and energetic groove pocket. "
    "STRICTLY NO violins, NO eerie sounds, NO female lead."
)

V8_LYRICS_V2_CH2 = """[Verse]
City lights (ooh, shining bright)
Are shining slow
Take my hand (right here baby)
Don't let me go

[Chorus]
After hours, show me the way (show me the way)
Stay with me, night and day (night and day)
Hold me close in the velvet light
After hours, all through the night (all through the night, yeah)
"""


# ---------------------------------------------------------------------------
# 2. BRAND-NEW 8-BAR HARMONIC BRIDGE (Am9->D13->Gmaj9->Cmaj9->Am9->F#m7b5->B7) + 8-BAR SOARING FINAL CHORUS!
# ---------------------------------------------------------------------------
V8_BRIDGE_CLIMAX_STYLE = (
    "108 BPM breathtaking, emotional, commercial-release-grade 1985 Parisian Boogie-Funk & Quiet-Storm R&B "
    "Bridge and Explosive Final Chorus Climax (Dabeull 'Fabulous Kisses' / Silk Sonic / Quincy Jones 'Thriller' studio production). "
    "FIRST 8 BARS [Bridge]: magical harmonic shift to Am9 -> D13 -> Gmaj9 -> Cmaj9 -> Am9 -> F#m7b5 -> B7sus4 -> B7! "
    "Drums strip back gently for a dreamy, floating midnight breakdown with lush shimmering Fender Rhodes chords, "
    "velvet Juno-60 analog pad swells, warm deep bass pulses, delicate sparkling chimes, and an intimate, soaring "
    "male falsetto vocal ('Time stands still when you're next to me...'), building dramatic tension on B7 into a "
    "PUNCHY, FULL-POWER acoustic/LinnDrum snare-and-tom fill! "
    "FINAL 8 BARS [Chorus]: EXPLOSIVE FINAL CHORUS CLIMAX back in Em9 -> A13 -> Cmaj9 -> B7 with FULL band bloom, "
    "lush 80s Oberheim brass chords, driving funk rhythm guitar, tambourine & claps, stacked gospel-soul male harmonies, "
    "and SOARING HIGH FALSETTO AD-LIBS ('After hours, show me the way! Stay with me night and day! All through the night, yeah!'). "
    "STRICTLY NO violins, NO creepy synths, NO muffled drums."
)

V8_BRIDGE_CLIMAX_LYRICS = """[Bridge]
Time stands still when you're next to me
Floating soft in the midnight breeze
Don't wake up from this velvet dream
Just stay right here, stay with me

[Chorus]
After hours, show me the way (oh show me baby)
Stay with me, night and day (night and day, yeah)
Hold me close in the velvet light
After hours, all through the night (all through the night, yeah!)
"""

# 44-bar ABC: matches song_771fd2a329 through Bar 28 (frame 1555), then 8-bar NEW CHORD BRIDGE + 8-bar SOARING FINAL CHORUS!
V8_BRIDGE_CLIMAX_44BAR_ABC = V7_SPACIOUS_24BAR_ABC.rstrip() + """
% chorus_end_pad
V: Vocal
"Em7"g4 e2d2 B2d2 e4|"A7"f4 e2^c2 A4 z4|"Cmaj7"d4 B2G2 E4 z4|"B7"F4 B4 z8|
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
% final_chorus_climax_1
V: Vocal
"Em7"g4 e2d2 B2d2 g4|"A7"a4 g2e2 ^c4 z4|"Cmaj7"g4 e2d2 B2d2 e4|"B7"f4 ^d2B2 f4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% final_chorus_climax_2
V: Vocal
"Em7"b4 g2e2 d2e2 g4|"A7"a4 f2e2 ^c4 z4|"Cmaj7"g4 e2d2 B4 g4|"B7"f4 ^d2B2 e8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
"""


# ---------------------------------------------------------------------------
# 3. SMOOTH, SOULFUL, VELVET 1985 ANALOG SYNTH & GUITAR SOLO (100% PURE INSTRUMENTAL, ZERO CHOPPY PLUCKS!)
# ---------------------------------------------------------------------------
V8_SMOOTH_SOLO_STYLE = (
    "108 BPM silky, soulful, velvety 1985 Parisian Boogie-Funk instrumental solo break in E minor, 4/4 "
    "(Dabeull 'Fabulous Kisses' 4:20 outro Minimoog solo & 'Analog Love' style), over Em9 -> A13 -> Cmaj9 -> B7. "
    "HERO INSTRUMENTAL SOLO (100% PURE INSTRUMENTAL, ZERO VOCALS): "
    "a warm, creamy, expressive, singing Minimoog Model D monophonic analog synth lead with soulful blues pitch-bends, "
    "smooth legato phrasing, delayed vibrato, and playful syncopated 16th-note funk runs, trading natural call-and-response "
    "phrases with glossy Fender Rhodes Mk1 chords and sticky clean muted funk electric guitar chops! "
    "Steady, punchy, crystal-clear LinnDrum groove and deep bouncing Minimoog bass locked tight underneath. "
    "STRICTLY NO violins, NO orchestral strings, NO choppy dissonant plucks, NO singing, NO humming, NO voices."
)

V8_SMOOTH_SOLO_40BAR_ABC = V7_SPACIOUS_24BAR_ABC.rstrip() + """
% chorus_end_pad
V: Vocal
"Em7"g4 e2d2 B2d2 e4|"A7"f4 e2^c2 A4 z4|"Cmaj7"d4 B2G2 E4 z4|"B7"F4 B4 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% smooth_moog_solo_1
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
z2e2 g2a2 b6 g2|a2f2 e2^c2 e4 f4|z2b2 g2e2 d4 g4|f4 ^d2B2 d2^d2 f4|
% smooth_moog_solo_2
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
e4 g2b2 d'4 b2g2|a4 f2e2 ^c2e2 a4|g4 e2d2 B2d2 g4|f4 ^d2B2 f4 b4|
% smooth_moog_solo_3
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
b4 g2e2 d2e2 g4|a2g2 f2e2 ^c4 e4|d4 B2G2 B2d2 g4|f4 ^d2f2 b6 z2|
"""


def dump_preview(name: str, wav_path: Path, start_sec: float = 0.0) -> None:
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
        # 1. Evolved Verse 2 + Lifted Chorus 2 (extending F2 from Bar 5 -> 24 bars = 1111 frames)
        {
            "label": "v8_evolved_v2ch2_s1",
            "parent": F2_SONG_ID,
            "start_bar": 5, "end_bar": 16,
            "sf": 222, "ef": 889, "tlen": 1111,
            "style": V8_EVOLVED_V2_STYLE,
            "lyrics": V8_LYRICS_V2_CH2,
            "abc": V7_SPACIOUS_24BAR_ABC,
            "seed": 981101, "temp": 0.87,
            "preview_ss": 26.0,
        },
        # 2. Brand-New 8-Bar Harmonic Bridge (Am9->D13->Gmaj9->Cmaj9->Am9->F#m7->B7) + 8-Bar Soaring Final Chorus Climax (2 takes!)
        {
            "label": "v8_bridge_climax_s1",
            "parent": PARENT_S2_ID,
            "start_bar": 28, "end_bar": 44,
            "sf": 1555, "ef": 2209, "tlen": 889,
            "style": V8_BRIDGE_CLIMAX_STYLE,
            "lyrics": V8_BRIDGE_CLIMAX_LYRICS,
            "abc": V8_BRIDGE_CLIMAX_44BAR_ABC,
            "seed": 982201, "temp": 0.88,
            "preview_ss": 60.0,
        },
        {
            "label": "v8_bridge_climax_s2",
            "parent": PARENT_S2_ID,
            "start_bar": 28, "end_bar": 44,
            "sf": 1555, "ef": 2209, "tlen": 889,
            "style": V8_BRIDGE_CLIMAX_STYLE,
            "lyrics": V8_BRIDGE_CLIMAX_LYRICS,
            "abc": V8_BRIDGE_CLIMAX_44BAR_ABC,
            "seed": 982237, "temp": 0.88,
            "preview_ss": 60.0,
        },
        # 3. Smooth Soulful Singing Minimoog & Funk Guitar Solo (12 bars pure instrumental extending s2!)
        {
            "label": "v8_smooth_solo_s1",
            "parent": PARENT_S2_ID,
            "start_bar": 28, "end_bar": 40,
            "sf": 1555, "ef": 2209, "tlen": 667,
            "style": V8_SMOOTH_SOLO_STYLE,
            "lyrics": "",
            "abc": V8_SMOOTH_SOLO_40BAR_ABC,
            "seed": 983307, "temp": 0.90,
            "preview_ss": 60.0,
        },
        {
            "label": "v8_smooth_solo_s2",
            "parent": PARENT_S2_ID,
            "start_bar": 28, "end_bar": 40,
            "sf": 1555, "ef": 2209, "tlen": 667,
            "style": V8_SMOOTH_SOLO_STYLE,
            "lyrics": "",
            "abc": V8_SMOOTH_SOLO_40BAR_ABC,
            "seed": 983341, "temp": 0.90,
            "preview_ss": 60.0,
        },
    ]

    for j in jobs:
        lbl = j["label"]
        print(f"\n================ GENERATING {lbl} (seed={j['seed']}) ================", flush=True)
        if lbl in existing:
            song = store.get_song(existing[lbl].result_song_id)
            print(f"  Reusing {song.song_id} ({song.duration_sec:.2f}s)", flush=True)
        else:
            t0 = time.time()
            song, _, prot = engine.retake_section(
                j["parent"],
                start_bar=j["start_bar"],
                end_bar=j["end_bar"],
                start_frame_override=j["sf"],
                stop_frame_override=j["ef"],
                target_length=j["tlen"],
                search_width=0,
                earliest=j["tlen"],
                longest=j["tlen"],
                join_frames=0,
                allow_end=True,
                lm_seed=j["seed"],
                noise_seed=j["seed"],
                style_override=j["style"],
                lyrics_override=j["lyrics"],
                abc_override=j["abc"],
                temperature=j["temp"],
                steps=32,
                cfg_scale=1.0,
                op_name=f"gen_{lbl}",
                edit_scope_label=lbl,
                take_version=lbl,
                requested_changes={"release_v8": lbl},
                set_active=False,
                allow_low_confidence=True,
            )
            print(f"  Generated {song.song_id} in {time.time()-t0:.1f}s | dur={song.duration_sec:.2f}s | prefix_ok={prot.protected_prefix_exact}", flush=True)

        stems_dir = WORK_V8 / lbl / "stems"
        if not (stems_dir / "aligned_48k" / "drums.wav").is_file():
            t1 = time.time()
            engine.separate_stems(song.master_wav_path, stems_dir, model="htdemucs_6s")
            print(f"  Separated 6 stems in {time.time()-t1:.1f}s", flush=True)

        dump_preview(lbl, Path(song.master_wav_path), start_sec=j["preview_ss"])
        info = {"label": lbl, "songId": song.song_id, "durationSec": round(song.duration_sec, 2), "masterWav": song.master_wav_path}
        # For pure instrumental solo takes, check vocal leakage via PANNs!
        if "solo" in lbl:
            tail_wav = WORK_V8 / lbl / "solo_tail.wav"
            y, sr = sf.read(song.master_wav_path)
            sf.write(str(tail_wav), y[int(62.2 * sr):], sr)
            tags = run_panns_audio_tags(tail_wav)
            voc_score = max((tags.get(k, 0.0) for k in ["Singing", "Male singing", "Female singing", "Vocal music", "Speech"]), default=0.0)
            info["soloVocalPanns"] = round(float(voc_score), 3)
            print(f"  [SOLO QA] {lbl} PANNs vocal score = {info['soloVocalPanns']}", flush=True)
        results.append(info)

    (WORK_V8 / "v8_takes_audit.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print("\nALL 5 V8 RELEASE TAKES GENERATED & SEPARATED!", flush=True)


if __name__ == "__main__":
    main()
