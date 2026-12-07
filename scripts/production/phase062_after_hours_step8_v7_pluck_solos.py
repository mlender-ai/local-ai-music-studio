"""Phase 06.2 STEP 08 v7 (Stage 2) — Bouncy Analog Synth Pluck & Funk Session Solos + Clean Relaxed Verse 2.

Extends directly from our ear-verified, ultra-relaxed, dead-on-pitch `v7_relaxed_v1_s2` (`song_606c2bb3e9`, 53.32s,
Cons 81.3%, Clash 9.8%) to build:
  1. `v7_pluck_solo_s1` & `v7_pluck_solo_s2` (88.36s = 40 continuous bars):
     - Bars 24-27: Completes Chorus Part 2 seamlessly ("Stay with me, night and day / Hold me close in the velvet light")
     - Bars 28-39: FUNKY, BRIGHT, BOUNCY ANALOG SYNTH PLUCK & STACCATO MOOG LEAD SOLO (Prophet-5 / Juno-60 / DX7 FM Plucks
       with crisp, playful short funk bends!) layered over Fender Rhodes Mk1, funky Hohner Clavinet, crisp muted funk guitar,
       bouncy Minimoog bass fills, LinnDrum claps/hi-hats, and cool short male R&B ad-libs ("Yeah", "Ooh baby", "Feel it").
     - STRICTLY NO violin, NO strings, NO slow sliding notes, NO spooky wailing!
  2. `v7_relaxed_v2_clean` (53.32s = 24 bars on F2): Clean relaxed Verse 2 matching `v7_relaxed_v1_s2`!
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.yue2_studio import YuE2EditingEngine, YuE2StudioStore
from scripts.production.phase062_after_hours_step1_dabeull_disco_house import _load_stereo_48k, _rms
from scripts.production.phase062_after_hours_step8_f2_conditioned_candidates import (
    F2_SONG_ID,
    SR,
    STUDIO_DIR,
    audit_harmonic_consonance,
)
from scripts.production.phase062_after_hours_step8_v7_relaxed_verse import (
    V7_LYRICS_V2,
    V7_RELAXED_MALE_STYLE,
    V7_SPACIOUS_24BAR_ABC,
    WORK_V7,
)

PARENT_V7_ID = "song_606c2bb3e9"

PLUCK_FUNK_SOLO_STYLE = (
    "108 BPM bright, funky, joyful, ultra-cool 1985 Parisian Modern-Funk and French Boogie studio recording in E minor, 4/4 "
    "(Dabeull 'DR. Fonk' & 'Fabulous Kisses' / Chromeo / Parcels style), strictly over Em9 -> A13 -> Cmaj9 -> B7. "
    "First 4 bars complete the smooth, relaxed male tenor/falsetto chorus with warm stacked 80s harmonies. "
    "Then the next 12 bars feature a BRIGHT, BOUNCY, INFECTIOUS ANALOG SYNTH PLUCK & FUNKY KEYBOARD SOLO SECTION: "
    "snappy, percussive, crisp 1980s Prophet-5, Juno-60, and DX7 FM ANALOG SYNTH PLUCKS playing catchy syncopated "
    "16th-note funky call-and-response riffs in stereo ping-pong delay, trading off with punchy, bright, playful "
    "Minimoog synth funk licks with crisp quick pitch-wheel pops and funky talkbox-style stabs! "
    "RICH GROOVY FUNK SESSION LAYERS BEHIND THE PLUCKS: warm Fender Rhodes Mk1 chords, percussive Hohner Clavinet D6 "
    "comping, crisp palm-muted funk electric guitar scratches, bouncy slap-funk Minimoog bass fills, disco hi-hats, "
    "and crisp 80s LinnDrum handclaps & tom fills. "
    "Sparse, short, cool male R&B ad-libs ('Yeah', 'Ooh baby', 'Feel that groove') tucked smoothly in the pocket. "
    "STRICTLY NO violin, NO bowed strings, NO orchestral strings, NO slow gliding siren synths, NO long wailing 'Aaaah' vocals, "
    "NO eerie or spooky sounds — purely bright, crisp, percussive, happy-funky 80s disco-boogie synth plucks and funk keys!"
)

PLUCK_SOLO_LYRICS = """[Verse]
Late at night
Just you and me
Feel the groove
So endlessly

[Chorus]
After hours, show me the way (the way)
Stay with me, night and day (night and day)
Hold me close in the velvet light
After hours, all through the night

[Instrumental Synth Pluck Solo]
(Yeah)
(Ooh baby, feel that groove)
(Show me the way)
(Right here, yeah)
"""

# Append 4 bars Chorus Part 2 + 12 bars crisp percussive 16th-note Synth Pluck & Funk Keyboard Solo (40 bars total!)
# Notice staccato 16th-note pluck rhythms (`B1z1 d1z1 e2z2`) instead of long sliding notes -> prevents violin/siren sounds!
V7_PLUCK_40BAR_ABC = V7_SPACIOUS_24BAR_ABC.rstrip() + """
% chorus_end
V: Vocal
"Em7"g4 e2d2 B2d2 e4|"A7"f4 e2^c2 A4 z4|"Cmaj7"d4 B2G2 E4 z4|"B7"F4 B4 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% pluck_solo_1
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z12 B2G2|"B7"F4 z12|
V: Ins
B1z1d1z1 e1z1g1z1 e1z1d1z1 B1z1G1z1|^c1z1e1z1 f1z1e1z1 ^c1z1A1z1 E1z1A1z1|g1z1e1z1 d1z1B1z1 G1z1B1z1 d1z1e1z1|f1z1^d1z1 B1z1^d1z1 f1z1a1z1 f2z2|
% pluck_solo_2
V: Vocal
"Em7"z16|"A7"z10 e2^c2 A2|"Cmaj7"z16|"B7"z16|
V: Ins
e1z1g1z1 b1z1g1z1 e1z1d1z1 B1z1e1z1|^c1z1e1z1 a1z1f1z1 e1z1^c1z1 A1z1^c1z1|d1z1e1z1 g1z1b1z1 g1z1e1z1 d1z1B1z1|^d1z1f1z1 a1z1b1z1 f1z1^d1z1 B2z2|
% pluck_solo_3
V: Vocal
"Em7"z8 e2d2 B4|"A7"z16|"Cmaj7"z8 d2B2 G4|"B7"F4 z12|
V: Ins
b1z1g1z1 e1z1g1z1 b1z1a1z1 g1z1e1z1|a1z1f1z1 e1z1^c1z1 a1z1f1z1 e1z1^c1z1|g1z1e1z1 d1z1B1z1 g1z1e1z1 d1z1B1z1|f1z1^d1z1 B1z1^d1z1 f1z1a1z1 b2z2|
"""


def main() -> None:
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)
    existing = {e.edit_scope_label: e for e in store.list_edits()}

    results = []
    # 1. Two bouncy Synth Pluck + Funk Session solo extensions directly from `song_606c2bb3e9`
    for label, seed in (("v7_pluck_solo_s1", 972011), ("v7_pluck_solo_s2", 972047)):
        print(f"\n================ V7 SYNTH PLUCK & FUNK SESSION SOLO: {label} (seed={seed}) ================", flush=True)
        if label in existing:
            song = store.get_song(existing[label].result_song_id)
            print(f"  Reusing {song.song_id} ({song.duration_sec:.2f}s)", flush=True)
        else:
            t0 = time.time()
            song, _, prot = engine.retake_section(
                PARENT_V7_ID,
                start_bar=24,
                end_bar=40,
                start_frame_override=1320,
                stop_frame_override=1333,
                target_length=889,
                search_width=0,
                earliest=889,
                longest=889,
                join_frames=0,
                allow_end=True,
                lm_seed=seed,
                noise_seed=seed,
                style_override=PLUCK_FUNK_SOLO_STYLE,
                lyrics_override=PLUCK_SOLO_LYRICS,
                abc_override=V7_PLUCK_40BAR_ABC,
                temperature=0.90,
                steps=32,
                cfg_scale=1.0,
                op_name="extend_v7_pluck_solo",
                edit_scope_label=label,
                take_version=label,
                requested_changes={"parent": PARENT_V7_ID, "solo_type": "bouncy_analog_synth_plucks_no_violin"},
                set_active=False,
                allow_low_confidence=True,
            )
            print(f"  Generated {song.song_id} in {time.time()-t0:.1f}s | dur={song.duration_sec:.2f}s | prefix_eq={prot.protected_prefix_exact}", flush=True)

        stems_dir = WORK_V7 / label / "stems"
        voc_p = stems_dir / "aligned_48k" / "vocals.wav"
        if not voc_p.is_file():
            audit = engine.separate_stems(song.master_wav_path, stems_dir, model="htdemucs_6s")
            voc_p = Path(audit["stems"]["vocals"])

        voc_48k = _load_stereo_48k(voc_p)
        harm = audit_harmonic_consonance(voc_48k, start_s=53.5, n_bars=12)
        results.append({
            "label": label,
            "songId": song.song_id,
            "masterWavPath": song.master_wav_path,
            "consPct": harm["meanConsonancePct"],
            "clashPct": harm["meanClashPct"],
        })
        print(f"  [AUDIT] {label} | Cons={harm['meanConsonancePct']}% | Clash={harm['meanClashPct']}%", flush=True)

    # 2. Clean relaxed Verse 2 on F2 (`v7_relaxed_v2_s2`, seed=971083)
    label_v2 = "v7_relaxed_v2_s2"
    print(f"\n================ V7 RELAXED VERSE 2: {label_v2} (seed=971083) ================", flush=True)
    if label_v2 in existing:
        song_v2 = store.get_song(existing[label_v2].result_song_id)
    else:
        t0 = time.time()
        song_v2, _, prot2 = engine.retake_section(
            F2_SONG_ID,
            start_bar=5,
            end_bar=16,
            start_frame_override=222,
            stop_frame_override=889,
            target_length=1111,
            search_width=0,
            earliest=1111,
            longest=1111,
            join_frames=0,
            allow_end=True,
            lm_seed=971083,
            noise_seed=971083,
            style_override=V7_RELAXED_MALE_STYLE,
            lyrics_override=V7_LYRICS_V2,
            abc_override=V7_SPACIOUS_24BAR_ABC,
            temperature=0.85,
            steps=32,
            cfg_scale=1.0,
            op_name="extend_v7_relaxed_v2",
            edit_scope_label=label_v2,
            take_version=label_v2,
            requested_changes={"stage": "v7_relaxed_verse2"},
            set_active=False,
            allow_low_confidence=True,
        )
        print(f"  Generated {song_v2.song_id} in {time.time()-t0:.1f}s | prefix_eq={prot2.protected_prefix_exact}", flush=True)

    stems_v2 = WORK_V7 / label_v2 / "stems"
    if not (stems_v2 / "aligned_48k" / "vocals.wav").is_file():
        engine.separate_stems(song_v2.master_wav_path, stems_v2, model="htdemucs_6s")
    voc_v2 = _load_stereo_48k(stems_v2 / "aligned_48k" / "vocals.wav")
    harm_v2 = audit_harmonic_consonance(voc_v2, start_s=26.8, n_bars=12)
    results.append({"label": label_v2, "songId": song_v2.song_id, "masterWavPath": song_v2.master_wav_path, "consPct": harm_v2["meanConsonancePct"], "clashPct": harm_v2["meanClashPct"]})
    print(f"  [AUDIT] {label_v2} | Cons={harm_v2['meanConsonancePct']}% | Clash={harm_v2['meanClashPct']}%", flush=True)

    (WORK_V7 / "stage2_pluck_audit.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Stage 2 (v7 synth pluck solos + relaxed Verse 2) complete!", flush=True)


if __name__ == "__main__":
    main()
