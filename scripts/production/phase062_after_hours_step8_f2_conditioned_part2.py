"""Generate the remaining 3 F2-conditioned 4-bar female soulful phrases (`verse1b`, `chorus2`, `verse2`)
using the exact proven `song_89826d564e` `222..667` `yue-edit` recipe!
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

from engine.generation.adapters.yue2_adapter import run_panns_audio_tags
from engine.yue2_studio import YuE2EditingEngine, YuE2StudioStore
from scripts.production.phase062_after_hours_step1_dabeull_disco_house import _load_stereo_48k, _rms
from scripts.production.phase062_after_hours_step8_f2_conditioned_candidates import (
    CHORUS_MELODY_ABC,
    F2_SONG_ID,
    FEMALE_SOUL_STYLE,
    SR,
    STUDIO_DIR,
    VERSE_MELODY_ABC,
    WORK_DIR,
    _make_f2_vocal_abc,
    audit_harmonic_consonance,
)

SPECS = [
    (
        "v3_female_verse1b",
        FEMALE_SOUL_STYLE,
        "[Verse]\nFeel the rhythm pull us in the groove\nStay right here, don't ever let it move\n",
        _make_f2_vocal_abc(VERSE_MELODY_ABC),
        881071,
    ),
    (
        "v3_female_chorus2",
        FEMALE_SOUL_STYLE,
        "[Chorus]\nAfter hours, feel the music glow\nDon't let go, we take it nice and slow\n",
        _make_f2_vocal_abc(CHORUS_MELODY_ABC),
        881089,
    ),
    (
        "v3_female_verse2",
        FEMALE_SOUL_STYLE,
        "[Verse]\nCity lights are fading soft and slow\nPull me deeper in the afterglow\n",
        _make_f2_vocal_abc(VERSE_MELODY_ABC),
        881103,
    ),
]


def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    store = YuE2StudioStore(STUDIO_DIR)
    engine = YuE2EditingEngine(store)
    existing_edits = {e.edit_scope_label: e for e in store.list_edits()}

    results = []
    for label, style, lyrics, abc, seed in SPECS:
        print(f"\n================ F2-CONDITIONED yue-edit: {label} (seed={seed}) ================", flush=True)
        if label in existing_edits:
            song = store.get_song(existing_edits[label].result_song_id)
            print(f"  Reusing existing song={song.song_id}", flush=True)
        else:
            t0 = time.time()
            song, _, prot = engine.retake_section(
                F2_SONG_ID,
                start_bar=5,
                end_bar=12,
                start_frame_override=222,
                stop_frame_override=667,
                target_length=445,
                lm_seed=seed,
                noise_seed=seed,
                style_override=style,
                lyrics_override=lyrics,
                abc_override=abc,
                steps=32,
                cfg_scale=1.0,
                join_frames=75,
                op_name="retake",
                edit_scope_label=label,
                take_version=label,
                requested_changes={"vocal_phrase": label},
                set_active=False,
                allow_low_confidence=True,
            )
            print(
                f"  Generated song={song.song_id} in {time.time()-t0:.1f}s | dur={song.duration_sec:.2f}s | "
                f"prefix_eq={prot.protected_prefix_exact} suffix_eq={prot.protected_suffix_exact}",
                flush=True,
            )

        stems_dir = WORK_DIR / label / "stems"
        aligned_voc = stems_dir / "aligned_48k" / "vocals.wav"
        if aligned_voc.is_file():
            voc_path = aligned_voc
        else:
            audit = engine.separate_stems(song.master_wav_path, stems_dir, model="htdemucs_6s")
            voc_path = Path(audit["stems"]["vocals"])

        voc_48k = _load_stereo_48k(voc_path)
        win_voc = voc_48k[int(17.5 * SR) : int(27.0 * SR)]
        voc_rms_db = round(20.0 * math.log10(_rms(win_voc)), 2)
        panns = run_panns_audio_tags(win_voc.astype(np.float32), SR)
        harm = audit_harmonic_consonance(voc_48k, start_s=17.85, n_bars=4)

        rec = {
            "label": label,
            "songId": song.song_id,
            "masterWavPath": song.master_wav_path,
            "vocalsWavPath": str(voc_path),
            "bars9_12VocRmsDbfs": voc_rms_db,
            "pannsVocalProb": panns.get("maxVocalProb"),
            "harmonicAudit": harm,
        }
        results.append(rec)
        print(
            f"  [AUDIT] {label} | Bars9-12 Voc RMS={voc_rms_db} dBFS | PANNs={panns.get('maxVocalProb')} | "
            f"Consonance={harm['meanConsonancePct']}% | Clash={harm['meanClashPct']}%",
            flush=True,
        )
        for pb in harm["perBar"]:
            print(f"    Bar {pb['bar']+4:2d} (cyc {pb['cyc']}): cons={pb['consPct']:5.1f}% clash={pb['clashPct']:4.1f}% top={pb['top']}", flush=True)

    out_json = WORK_DIR / "part2_audit.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved part2 audit -> {out_json}", flush=True)


if __name__ == "__main__":
    main()
