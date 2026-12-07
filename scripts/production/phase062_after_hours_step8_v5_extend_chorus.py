"""Extend winning `v5_male_fab_m2` (`song_9ba6b7ff51`) seamlessly from frame 1100 (44.0s) by +18.24s
so the EXACT same Jordan-Lee-style male singer completes the FULL soaring Chorus (`After hours, show me the way /
Real love, my life, night and day / Hold me closer in the velvet light / Stay right here tonight / Never fade away`)
with ZERO cut, ZERO voice switch, and laser-locked 108 BPM groove!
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
from scripts.production.phase062_after_hours_step8_f2_conditioned_candidates import SR, STUDIO_DIR, audit_harmonic_consonance
from scripts.production.phase062_after_hours_step8_v5_male_fabulous import (
    CONTINUOUS_20BAR_ABC,
    FABULOUS_MALE_STYLE_ALT,
    LYRICS_ARC_1,
    WORK_V5,
)

PARENT_M2_ID = "song_9ba6b7ff51"

# Append 8 more Chorus bars to CONTINUOUS_20BAR_ABC (total 28 bars = 62.22s!)
EXT_28BAR_ABC = CONTINUOUS_20BAR_ABC.rstrip() + """
V: Vocal
"Em7"e4 d2B2 G2B2 d4|"A7"e4 ^c2A2 E2A2 ^c2e2|"Cmaj7"d4 B2G2 E2G2 B2d2|"B7"F4 ^D2F2 B4 z4|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
V: Vocal
"Em7"g4 e2d2 B2d2 e4|"A7"f4 e2^c2 A2^c2 e4|"Cmaj7"d4 B2G2 E4 z4|"B7"B4 F4 z8|
V: Ins
E2z1e1 z2d2 B2A2 G1A1B2|A2z1^c1 z2e2 ^c2B2 A1B1^c2|c2z1e1 z2g2 e2d2 c1B1A2|B2z1^d1 z2f2 a2f2 ^d1^c1B2|
"""


def main() -> None:
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)
    existing = {e.edit_scope_label: e for e in store.list_edits()}

    results = []
    for label, seed in (("v5_m2_chorus_ext_c1", 952011), ("v5_m2_chorus_ext_c2", 952037)):
        print(f"\n================ EXTENDING v5_m2 THROUGH FULL CHORUS: {label} (seed={seed}) ================", flush=True)
        if label in existing:
            song = store.get_song(existing[label].result_song_id)
            print(f"  Reusing {song.song_id} ({song.duration_sec:.2f}s)", flush=True)
        else:
            t0 = time.time()
            song, _, prot = engine.retake_section(
                PARENT_M2_ID,
                start_bar=20,
                end_bar=28,
                start_frame_override=1100,
                stop_frame_override=1111,
                target_length=456,
                search_width=0,
                earliest=456,
                longest=456,
                join_frames=0,
                allow_end=True,
                lm_seed=seed,
                noise_seed=seed,
                style_override=FABULOUS_MALE_STYLE_ALT,
                lyrics_override=LYRICS_ARC_1,
                abc_override=EXT_28BAR_ABC,
                temperature=0.90,
                steps=32,
                cfg_scale=1.0,
                op_name="extend_m2_full_chorus",
                edit_scope_label=label,
                take_version=label,
                requested_changes={"parent": PARENT_M2_ID, "chorus_ext": label},
                set_active=False,
                allow_low_confidence=True,
            )
            print(f"  Generated {song.song_id} in {time.time()-t0:.1f}s | dur={song.duration_sec:.2f}s | prefix_eq={prot.protected_prefix_exact}", flush=True)

        stems_dir = WORK_V5 / label / "stems"
        voc_p = stems_dir / "aligned_48k" / "vocals.wav"
        if not voc_p.is_file():
            audit = engine.separate_stems(song.master_wav_path, stems_dir, model="htdemucs_6s")
            voc_p = Path(audit["stems"]["vocals"])

        voc_48k = _load_stereo_48k(voc_p)
        ch_voc = voc_48k[int(40.0 * SR) :]
        rms_db = round(20.0 * math.log10(_rms(ch_voc)), 2)
        harm = audit_harmonic_consonance(voc_48k, start_s=44.60, n_bars=8)
        rec = {
            "label": label,
            "songId": song.song_id,
            "masterWavPath": song.master_wav_path,
            "vocalsWavPath": str(voc_p),
            "durationSec": round(len(voc_48k) / SR, 2),
            "chorusExtRmsDbfs": rms_db,
            "meanConsonancePct": harm["meanConsonancePct"],
            "meanClashPct": harm["meanClashPct"],
        }
        results.append(rec)
        print(f"  [AUDIT] {label} | dur={rec['durationSec']}s | ChorusRMS={rms_db} dBFS | Cons={rec['meanConsonancePct']}% | Clash={rec['meanClashPct']}%", flush=True)

    (WORK_V5 / "v5_m2_chorus_ext_audit.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
