// Phase 08 Section 05 — Reusable Formant-Preserving Elastic Vocal Resynthesis Library
// Built atop MIT-licensed Signalsmith Stretch (signalsmith-stretch.h).
// Supports sample-accurate piecewise time-warping, continuous per-frame F0 pitch-contour
// reshaping, vibrato modulation, and decoupled formant-factor timbre shifting.

#include "signalsmith-stretch.h"
#include <algorithm>
#include <cmath>

extern "C" int vocal_elastic_warp(
    const float * left,
    const float * right,
    int in_frames,
    float * out_left,
    float * out_right,
    int out_frames,
    const int * src_points,
    const int * dst_points,
    const float * pitch_semitones,
    int point_count,
    float sample_rate,
    float formant_factor,
    float formant_base_hz,
    int preserve_formants
) {
    if (!left || !right || !out_left || !out_right || !src_points || !dst_points || !pitch_semitones) {
        return 2;
    }
    if (in_frames < 64 || out_frames < 64 || point_count < 2 || sample_rate < 8000.0f) {
        return 3;
    }

    signalsmith::stretch::SignalsmithStretch<float> processor(112);
    const int block_samples = std::max(1024, (int) std::lround(sample_rate * 0.055f));
    const int interval_samples = std::max(128, (int) std::lround(sample_rate * 0.008f));
    processor.configure(2, block_samples, interval_samples);

    auto interval = [&](int f) -> int {
        int idx = (int) (std::upper_bound(dst_points, dst_points + point_count, f) - dst_points) - 1;
        return std::max(0, std::min(point_count - 2, idx));
    };
    auto lookup = [&](int f) -> double {
        int j = interval(f);
        double denom = (double) std::max(1, dst_points[j + 1] - dst_points[j]);
        return (double) src_points[j] + (double) (f - dst_points[j]) * (double) (src_points[j + 1] - src_points[j]) / denom;
    };

    double init_rate = (double) std::max(1, src_points[1] - src_points[0]) /
                       (double) std::max(1, dst_points[1] - dst_points[0]);
    int consumed = processor.outputSeekLength(init_rate);
    if (consumed < 0) consumed = 0;
    if (consumed > in_frames) consumed = in_frames;
    const float * start_ptrs[2] = { left, right };
    processor.outputSeek(start_ptrs, consumed);

    int done = 0;
    int stop = std::max(0, out_frames - processor.intervalSamples());
    const float tonality_norm = 8000.0f / sample_rate;
    const float base_norm = std::max(60.0f, std::min(600.0f, formant_base_hz)) / sample_rate;
    const float safe_formant = std::max(0.65f, std::min(1.50f, formant_factor));

    while (done < stop) {
        int end = std::min(done + interval_samples, stop);
        int at = (end + done) / 2 + processor.outputLatency();
        int j = interval(at);
        double denom = (double) std::max(1, dst_points[j + 1] - dst_points[j]);
        float alpha = (float) std::max(0.0, std::min(1.0, (double) (at - dst_points[j]) / denom));
        float semi = pitch_semitones[j] + alpha * (pitch_semitones[j + 1] - pitch_semitones[j]);

        processor.setTransposeSemitones(semi, tonality_norm);
        bool compensate_pitch = (preserve_formants != 0) && (std::fabs(semi) > 0.01f);
        processor.setFormantFactor(safe_formant, compensate_pitch);
        processor.setFormantBase(base_norm);

        int next = (int) std::lround(lookup(end + processor.outputLatency())) + processor.inputLatency();
        if (next < consumed) next = consumed;
        if (next > in_frames) next = in_frames;

        const float * in_ptrs[2] = { left + consumed, right + consumed };
        float * out_ptrs[2] = { out_left + done, out_right + done };
        processor.process(in_ptrs, next - consumed, out_ptrs, end - done);
        done = end;
        consumed = next;
    }

    if (done < out_frames) {
        float * tail_ptrs[2] = { out_left + done, out_right + done };
        processor.flush(tail_ptrs, out_frames - done);
    }
    return 0;
}
