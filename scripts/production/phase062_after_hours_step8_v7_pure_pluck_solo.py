"""Generate 2 pure-instrumental 12-bar Bouncy Analog Synth Pluck & Funky Short-Bend Moog Solos
extending directly from our ear-verified `v7_pluck_solo_s2` (`song_771fd2a329`) at Bar 28 (frame 1555),
with `lyrics=""` so YuE2 puts 100% focus into bright, snappy Prophet-5/Juno-60/DX7 Synth Plucks,
punchy funky Moog licks, Rhodes/Clavinet/muted funk guitar, and bouncy bass fills — ZERO violin, ZERO strings!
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
from scripts.production.phase062_after_hours_step8_f2_conditioned_candidates import SR, STUDIO_DIR
from scripts.production.phase062_after_hours_step8_v7_relaxed_verse import V7_SPACIOUS_24BAR_ABC, WORK_V7

PARENT_S2_ID = "song_771fd2a329"

PURE_PLUCK_SOLO_STYLE = (
    "108 BPM bright, joyful, ultra-funky 1985 Parisian Modern-Funk and French Boogie instrumental solo break in E minor, 4/4 "
    "(Dabeull 'DR. Fonk' & 'Analog Love' / Chromeo / Kaytranada style), over Em9 -> A13 -> Cmaj9 -> B7. "
    "HERO INSTRUMENTAL SOLO (12 bars, 100% PURE INSTRUMENTAL, NO SINGING): "
    "bright, snappy, percussive, staccato 1980s Prophet-5, Juno-60, and Yamaha DX7 FM ANALOG SYNTH PLUCKS playing "
    "bouncy, infectious, syncopated 16th-note funky melodies and sparkling stereo-delayed arpeggios, trading off with "
    "a punchy, crisp, funky Minimoog resonant filter-pop synth lead with tight, quick, playful funk pitch-bends! "
    "RICH LAYERED FUNK BACKING SESSION underneath: glistening Fender Rhodes Mk1 chords, percussive funky Hohner Clavinet D6 "
    "riffs, crisp palm-muted funk electric guitar scratches, active slap-funk Minimoog bass fills, disco hi-hats, and "
    "punchy LinnDrum claps & tom fills. "
    "STRICTLY NO violin, NO strings, NO bowed instruments, NO slow gliding siren notes, NO eerie pads, NO vocals, NO singing, NO humming."
)

# 40-bar ABC matching song_771fd2a329 up to Bar 28, then 12 bars of pure crisp staccato Synth Pluck & Funk Clav/Moog Solo!
PURE_PLUCK_40BAR_ABC = V7_SPACIOUS_24BAR_ABC.rstrip() + """
% chorus_end
V: Vocal
"Em7"g4 e2d2 B2d2 e4|"A7"f4 e2^c2 A4 z4|"Cmaj7"d4 B2G2 E4 z4|"B7"F4 B4 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
% instrumental_pluck_solo_1
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
z2B1d1 e1z1g1z1 e1d1B1z1 G1B1d1z1|z2^c1e1 f1z1e1z1 ^c1A1E1z1 A1^c1e1z1|z2B1d1 e1z1g1z1 e1d1B1z1 G1B1d1z1|^d1z1f1z1 a1z1f1z1 ^d1B1^d1f1 b2z2|
% instrumental_pluck_solo_2
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
e1z1g1z1 b1z1g1e1 d1z1B1z1 G1B1d1e1|f1z1e1z1 ^c1z1A1z1 ^c1e1f1a1 f1e1^c1z1|g1z1e1z1 d1z1B1z1 d1e1g1b1 g1e1d1z1|f1z1^d1z1 B1z1^d1f1 a1z1f1^d1 B2z2|
% instrumental_pluck_solo_3
V: Vocal
"Em7"z16|"A7"z16|"Cmaj7"z16|"B7"z16|
V: Ins
b1z1g1e1 d1e1g1b1 a1g1e1d1 B1d1e1z1|a1z1f1e1 ^c1e1f1a1 g1f1e1^c1 A1^c1e1z1|b1z1g1e1 d1e1g1b1 g1e1d1B1 G1B1d1z1|b1a1f1^d1 B1^d1f1a1 b1z1f1z1 B4|
"""


def main() -> None:
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)
    existing = {e.edit_scope_label: e for e in store.list_edits()}

    results = []
    for label, seed in (("v7_pure_pluck_p1", 973011), ("v7_pure_pluck_p2", 973037)):
        print(f"\n================ PURE FUNKY SYNTH PLUCK SOLO: {label} (seed={seed}) ================", flush=True)
        if label in existing:
            song = store.get_song(existing[label].result_song_id)
        else:
            t0 = time.time()
            song, _, prot = engine.retake_section(
                PARENT_S2_ID,
                start_bar=28,
                end_bar=40,
                start_frame_override=1555,
                stop_frame_override=2209,
                target_length=667,
                search_width=0,
                earliest=667,
                longest=667,
                join_frames=0,
                allow_end=True,
                lm_seed=seed,
                noise_seed=seed,
                style_override=PURE_PLUCK_SOLO_STYLE,
                lyrics_override="",
                abc_override=PURE_PLUCK_40BAR_ABC,
                temperature=0.92,
                steps=32,
                cfg_scale=1.0,
                op_name="extend_v7_pure_pluck_solo",
                edit_scope_label=label,
                take_version=label,
                requested_changes={"parent": PARENT_S2_ID, "solo_type": "pure_synth_plucks_moog_clavinet_no_violin"},
                set_active=False,
                allow_low_confidence=True,
            )
            print(f"  Generated {song.song_id} in {time.time()-t0:.1f}s | dur={song.duration_sec:.2f}s | prefix_eq={prot.protected_prefix_exact}", flush=True)

        stems_dir = WORK_V7 / label / "stems"
        if not (stems_dir / "aligned_48k" / "other.wav").is_file():
            engine.separate_stems(song.master_wav_path, stems_dir, model="htdemucs_6s")
        oth = _load_stereo_48k(stems_dir / "aligned_48k" / "other.wav")
        pno = _load_stereo_48k(stems_dir / "aligned_48k" / "piano.wav")
        voc = _load_stereo_48k(stems_dir / "aligned_48k" / "vocals.wav")
        print(
            f"  [AUDIT] {label} | Solo Other={20*math.log10(_rms(oth[int(62.2*SR):])):.1f} dB | "
            f"Piano={20*math.log10(_rms(pno[int(62.2*SR):])):.1f} dB | Voc={20*math.log10(_rms(voc[int(62.2*SR):])):.1f} dB",
            flush=True,
        )
        results.append({"label": label, "songId": song.song_id, "masterWavPath": song.master_wav_path})

    (WORK_V7 / "stage2b_pure_pluck_audit.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Stage 2b complete!", flush=True)


if __name__ == "__main__":
    main()
