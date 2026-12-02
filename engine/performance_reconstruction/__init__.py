"""Phase 05.9 — High-Fidelity Performance Reconstruction & Development Engine.

Core modules:
  - `schema.py`: Continuous Guitar & Drum Performance Representation (`GuitarPerformanceIR`, `DrumPerformanceIR`).
  - `extractor.py`: Real YuE2 performance extraction (Basic Pitch ONNX + continuous F0/bend/vibrato/attack/muting/microtiming/motifs + multi-band drum ghost-note/pocket/fill-in extraction).
  - `nam_processor.py`: Genuine Neural Amp Modeler (`.nam` WaveNet) PyTorch tone processor (explicitly separated from performance generation).
  - `renderers.py`: Apples-to-apples rendering of identical `PerformanceIR` through baseline vs professional NAM/DI chains.
  - `developer.py`: Musical Performance Development Engine (rhythmic variation, accent shift, density/rest sculpting, chord-aware pitch variation, bend/vibrato expression, phrase replacement, drum fill variation).
"""

from .schema import (
    DrumHitEvent,
    DrumPerformanceIR,
    GroovePocketProfile,
    GuitarNoteEvent,
    GuitarPerformanceIR,
    PhraseUnit,
    PitchBendPoint,
    VibratoProfile,
)

__all__ = [
    "DrumHitEvent",
    "DrumPerformanceIR",
    "GroovePocketProfile",
    "GuitarNoteEvent",
    "GuitarPerformanceIR",
    "PhraseUnit",
    "PitchBendPoint",
    "VibratoProfile",
]
