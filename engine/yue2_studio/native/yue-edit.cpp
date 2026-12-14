// yue-edit.cpp: Native YuE2 selective section editing engine on Apple Metal / GGML
//
// Faithful C++/Metal port of YuE2-ComfyUI's 4-stage inpainting architecture
// (pytraveler/YuE2-ComfyUI, Apache-2.0, commit 97fb0cbf49ad8d61b63ef44d05fc01fb67799ffa)
// built atop ServeurpersoCom/yue2.cpp (MIT, commit e646d52).
//
// Supported operations (--spec <json>):
//   1. "retake"       : AR perform (with prior repetition-penalty history) ->
//                       AR bidirectional join scoring (KV rewind, codec log-prob) ->
//                       NAR windowed RePaint flow matching (held frames clamped on eps->z0) ->
//                       Local haloed VAE decode (raw float32 WAV, zero global normalization)
//   2. "repaint_only" : NAR windowed RePaint + local VAE decode on caller-supplied tokens/latents/held mask
//   3. "score_on"     : AR ABC score continuation from an existing ABC score prefix

#include "audio-io.h"
#include "backend.h"
#include "pipeline.h"
#include "version.h"
#include "yyjson.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <map>
#include <optional>
#include <string>
#include <utility>
#include <vector>

struct NoiseRun {
    int64_t seed   = 0;
    int     offset = 0;
    int     count  = 0;
};

struct FrameSpan {
    int lo = 0;
    int hi = 0;
};

struct EditSpec {
    std::string op = "retake";  // "retake", "repaint_only", "score_on"

    // Prompt conditions for the edit
    std::string style;
    std::string lyrics;
    std::string abc;
    std::string cot = "full";

    // Phase 08 Section 03 internal control extensions:
    // cfg_mode:
    //   "standard"          -> stock yue2_build_negative_ids (style+lyrics only; cancels ABC)
    //   "score_guided"      -> drops ABC from negative stream (amplifies ABC + style + lyrics)
    //   "score_contrastive" -> puts orig_abc/negative_abc in negative stream (steers AWAY from old score TOWARD new ABC)
    std::string      cfg_mode = "standard";
    std::string      negative_style;
    std::string      negative_lyrics;
    std::string      negative_abc;
    int              ar_context_limit = 0;  // 0 = full [0..start); >0 = keep last N frames for AR only (breaks inertia)
    std::vector<int> allowed_counts;        // optional beat-aligned join frame counts for score_joins()

    // Optional original prompt conditions for natural_join baseline scoring
    bool        has_orig_prompt = false;
    std::string orig_style;
    std::string orig_lyrics;
    std::string orig_abc;
    std::string orig_cot = "full";

    // Input artifacts
    std::string           old_tokens_path;
    std::string           old_latents_path;
    std::vector<NoiseRun> noise_runs;

    // For repaint_only: explicit new tokens, known latents, and free (non-held) spans
    std::string            new_tokens_path;
    std::string            known_latents_path;
    std::vector<FrameSpan> free_spans;

    // For score_on: ABC prefix head
    std::string abc_head;
    int         abc_max_tokens = 2048;

    // Target region for retake / break / extend
    int  start            = 0;
    int  stop             = 0;
    int  target_length    = -1;  // default: stop - start
    int  search_width     = -1;  // default: min(50, target_length / 3)
    int  join_frames      = 75;  // 3.0s at 25 Hz
    int  join_step        = 1;   // frame stride during join search (1 = exact)
    bool allow_end        = false;
    int  earliest         = -1;  // min tokens before <|music_end|> allowed
    int  longest          = -1;  // max tokens to generate
    bool score_natural    = true;

    // Seeds & solver parameters
    int64_t      lm_seed           = 42;
    int64_t      noise_seed        = -1;  // default = lm_seed
    int          steps             = 32;
    float        cfg_scale         = -1.0f;
    int          margin            = 12;    // 0.48s seam margin on each side
    int          window            = 1000;  // 40s NAR RePaint context on each side
    int          prefill_chunk     = 2048;
    bool         decode_window_only = true;
    Yue2Sampling abc_sampling      = YUE2_ABC_SAMPLING;
    Yue2Sampling semantic_sampling = YUE2_SEMANTIC_SAMPLING;

    // Output paths
    std::string out_tokens_path;
    std::string out_latents_path;
    std::string out_window_wav_path;
    std::string out_score_path;
    std::string out_report_path;
};

static bool read_text_file(const std::string & path, std::string * out) {
    FILE * f = fopen(path.c_str(), "rb");
    if (!f) {
        fprintf(stderr, "[Edit] FATAL: cannot read %s\n", path.c_str());
        return false;
    }
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (sz < 0) {
        fclose(f);
        return false;
    }
    out->resize((size_t) sz);
    size_t got = sz > 0 ? fread(&(*out)[0], 1, (size_t) sz, f) : 0;
    fclose(f);
    return got == (size_t) sz;
}

static bool write_bytes_file(const std::string & path, const void * data, size_t bytes) {
    FILE * f = fopen(path.c_str(), "wb");
    if (!f) {
        fprintf(stderr, "[Edit] FATAL: cannot open %s for writing\n", path.c_str());
        return false;
    }
    bool ok = bytes == 0 || fwrite(data, 1, bytes, f) == bytes;
    fclose(f);
    if (!ok) {
        fprintf(stderr, "[Edit] FATAL: short write on %s\n", path.c_str());
    }
    return ok;
}

static bool read_latents_f32(const std::string & path, std::vector<float> * out, int * T_out) {
    FILE * f = fopen(path.c_str(), "rb");
    if (!f) {
        fprintf(stderr, "[Edit] FATAL: cannot open latent file %s\n", path.c_str());
        return false;
    }
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    const long frame_bytes = (long) (YUE2_LATENT_DIM * (int) sizeof(float));
    if (sz <= 0 || sz % frame_bytes != 0) {
        fprintf(stderr, "[Edit] FATAL: invalid latent file %s (size=%ld)\n", path.c_str(), sz);
        fclose(f);
        return false;
    }
    *T_out = (int) (sz / frame_bytes);
    out->resize((size_t) (*T_out) * (size_t) YUE2_LATENT_DIM);
    size_t got = fread(out->data(), sizeof(float), out->size(), f);
    fclose(f);
    if (got != out->size()) {
        fprintf(stderr, "[Edit] FATAL: short read on latent file %s\n", path.c_str());
        return false;
    }
    return true;
}

static std::string yy_get_string(yyjson_val * v) {
    return std::string(yyjson_get_str(v), yyjson_get_len(v));
}

static void parse_sampling_obj(yyjson_val * obj, const char * key, Yue2Sampling * s) {
    yyjson_val * node = yyjson_obj_get(obj, key);
    if (!node || !yyjson_is_obj(node)) {
        return;
    }
    yyjson_val * v = nullptr;
    if ((v = yyjson_obj_get(node, "temperature")) && yyjson_is_num(v)) {
        s->temperature = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(node, "top_p")) && yyjson_is_num(v)) {
        s->top_p = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(node, "top_k")) && yyjson_is_int(v)) {
        s->top_k = (int) yyjson_get_int(v);
    }
    if ((v = yyjson_obj_get(node, "repetition_penalty")) && yyjson_is_num(v)) {
        s->repetition_penalty = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(node, "penalty_window")) && yyjson_is_int(v)) {
        s->penalty_window = (int) yyjson_get_int(v);
    }
    if ((v = yyjson_obj_get(node, "min_tokens")) && yyjson_is_int(v)) {
        s->min_tokens = (int) yyjson_get_int(v);
    }
    if ((v = yyjson_obj_get(node, "max_tokens")) && yyjson_is_int(v)) {
        s->max_tokens = (int) yyjson_get_int(v);
    }
}

static bool parse_edit_spec(const char * path, EditSpec * sp) {
    yyjson_doc * doc = yyjson_read_file(path, 0, nullptr, nullptr);
    if (!doc) {
        fprintf(stderr, "[Edit] FATAL: cannot parse spec JSON %s\n", path);
        return false;
    }
    yyjson_val * root = yyjson_doc_get_root(doc);
    if (!root || !yyjson_is_obj(root)) {
        fprintf(stderr, "[Edit] FATAL: spec root is not an object\n");
        yyjson_doc_free(doc);
        return false;
    }

    yyjson_val * v = nullptr;
    if ((v = yyjson_obj_get(root, "op")) && yyjson_is_str(v)) sp->op = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "style")) && yyjson_is_str(v)) sp->style = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "lyrics")) && yyjson_is_str(v)) sp->lyrics = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "abc")) && yyjson_is_str(v)) sp->abc = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "cot")) && yyjson_is_str(v)) sp->cot = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "cfg_mode")) && yyjson_is_str(v)) sp->cfg_mode = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "negative_style")) && yyjson_is_str(v)) sp->negative_style = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "negative_lyrics")) && yyjson_is_str(v)) sp->negative_lyrics = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "negative_abc")) && yyjson_is_str(v)) sp->negative_abc = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "ar_context_limit")) && yyjson_is_int(v)) {
        sp->ar_context_limit = std::max(0, (int) yyjson_get_int(v));
    }
    if ((v = yyjson_obj_get(root, "allowed_counts")) && yyjson_is_arr(v)) {
        size_t idx = 0, max_n = 0;
        yyjson_val * item = nullptr;
        yyjson_arr_foreach(v, idx, max_n, item) {
            if (yyjson_is_int(item)) {
                int c = (int) yyjson_get_int(item);
                if (c >= 1) sp->allowed_counts.push_back(c);
            }
        }
        std::sort(sp->allowed_counts.begin(), sp->allowed_counts.end());
        sp->allowed_counts.erase(std::unique(sp->allowed_counts.begin(), sp->allowed_counts.end()),
                                 sp->allowed_counts.end());
    }

    if ((v = yyjson_obj_get(root, "orig_style")) && yyjson_is_str(v)) {
        sp->orig_style = yy_get_string(v);
        sp->has_orig_prompt = true;
    }
    if ((v = yyjson_obj_get(root, "orig_lyrics")) && yyjson_is_str(v)) {
        sp->orig_lyrics = yy_get_string(v);
        sp->has_orig_prompt = true;
    }
    if ((v = yyjson_obj_get(root, "orig_abc")) && yyjson_is_str(v)) {
        sp->orig_abc = yy_get_string(v);
        sp->has_orig_prompt = true;
    }
    if ((v = yyjson_obj_get(root, "orig_cot")) && yyjson_is_str(v)) {
        sp->orig_cot = yy_get_string(v);
        sp->has_orig_prompt = true;
    }

    if ((v = yyjson_obj_get(root, "old_tokens_path")) && yyjson_is_str(v)) sp->old_tokens_path = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "old_latents_path")) && yyjson_is_str(v)) sp->old_latents_path = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "new_tokens_path")) && yyjson_is_str(v)) sp->new_tokens_path = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "known_latents_path")) && yyjson_is_str(v)) sp->known_latents_path = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "abc_head")) && yyjson_is_str(v)) sp->abc_head = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "abc_max_tokens")) && yyjson_is_int(v)) sp->abc_max_tokens = (int) yyjson_get_int(v);

    if ((v = yyjson_obj_get(root, "start")) && yyjson_is_int(v)) sp->start = (int) yyjson_get_int(v);
    if ((v = yyjson_obj_get(root, "stop")) && yyjson_is_int(v)) sp->stop = (int) yyjson_get_int(v);
    if ((v = yyjson_obj_get(root, "target_length")) && yyjson_is_int(v)) sp->target_length = (int) yyjson_get_int(v);
    if ((v = yyjson_obj_get(root, "search_width")) && yyjson_is_int(v)) sp->search_width = (int) yyjson_get_int(v);
    if ((v = yyjson_obj_get(root, "join_frames")) && yyjson_is_int(v)) sp->join_frames = (int) yyjson_get_int(v);
    if ((v = yyjson_obj_get(root, "join_step")) && yyjson_is_int(v)) sp->join_step = std::max(1, (int) yyjson_get_int(v));
    if ((v = yyjson_obj_get(root, "allow_end")) && yyjson_is_bool(v)) sp->allow_end = yyjson_get_bool(v);
    if ((v = yyjson_obj_get(root, "earliest")) && yyjson_is_int(v)) sp->earliest = (int) yyjson_get_int(v);
    if ((v = yyjson_obj_get(root, "longest")) && yyjson_is_int(v)) sp->longest = (int) yyjson_get_int(v);
    if ((v = yyjson_obj_get(root, "score_natural")) && yyjson_is_bool(v)) sp->score_natural = yyjson_get_bool(v);

    if ((v = yyjson_obj_get(root, "lm_seed")) && yyjson_is_int(v)) sp->lm_seed = yyjson_get_sint(v);
    if ((v = yyjson_obj_get(root, "noise_seed")) && yyjson_is_int(v)) sp->noise_seed = yyjson_get_sint(v);
    if ((v = yyjson_obj_get(root, "steps")) && yyjson_is_int(v)) sp->steps = (int) yyjson_get_int(v);
    if ((v = yyjson_obj_get(root, "cfg_scale")) && yyjson_is_num(v)) sp->cfg_scale = (float) yyjson_get_num(v);
    if ((v = yyjson_obj_get(root, "margin")) && yyjson_is_int(v)) sp->margin = (int) yyjson_get_int(v);
    if ((v = yyjson_obj_get(root, "window")) && yyjson_is_int(v)) sp->window = (int) yyjson_get_int(v);
    if ((v = yyjson_obj_get(root, "prefill_chunk")) && yyjson_is_int(v)) sp->prefill_chunk = std::max(256, (int) yyjson_get_int(v));
    if ((v = yyjson_obj_get(root, "decode_window_only")) && yyjson_is_bool(v)) sp->decode_window_only = yyjson_get_bool(v);

    parse_sampling_obj(root, "abc_sampling", &sp->abc_sampling);
    parse_sampling_obj(root, "semantic_sampling", &sp->semantic_sampling);

    if ((v = yyjson_obj_get(root, "noise_runs")) && yyjson_is_arr(v)) {
        size_t idx = 0, max_n = 0;
        yyjson_val * item = nullptr;
        yyjson_arr_foreach(v, idx, max_n, item) {
            if (yyjson_is_arr(item) && yyjson_arr_size(item) == 3) {
                NoiseRun run;
                run.seed   = yyjson_get_sint(yyjson_arr_get(item, 0));
                run.offset = (int) yyjson_get_int(yyjson_arr_get(item, 1));
                run.count  = (int) yyjson_get_int(yyjson_arr_get(item, 2));
                sp->noise_runs.push_back(run);
            }
        }
    }

    if ((v = yyjson_obj_get(root, "free_spans")) && yyjson_is_arr(v)) {
        size_t idx = 0, max_n = 0;
        yyjson_val * item = nullptr;
        yyjson_arr_foreach(v, idx, max_n, item) {
            if (yyjson_is_arr(item) && yyjson_arr_size(item) == 2) {
                FrameSpan fs;
                fs.lo = (int) yyjson_get_int(yyjson_arr_get(item, 0));
                fs.hi = (int) yyjson_get_int(yyjson_arr_get(item, 1));
                sp->free_spans.push_back(fs);
            }
        }
    }

    if ((v = yyjson_obj_get(root, "out_tokens_path")) && yyjson_is_str(v)) sp->out_tokens_path = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "out_latents_path")) && yyjson_is_str(v)) sp->out_latents_path = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "out_window_wav_path")) && yyjson_is_str(v)) sp->out_window_wav_path = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "out_score_path")) && yyjson_is_str(v)) sp->out_score_path = yy_get_string(v);
    if ((v = yyjson_obj_get(root, "out_report_path")) && yyjson_is_str(v)) sp->out_report_path = yy_get_string(v);

    yyjson_doc_free(doc);
    if (sp->noise_seed < 0) {
        sp->noise_seed = sp->lm_seed;
    }
    return true;
}

// Noise-run algebra matching YuE2-ComfyUI inpaint/ops.py
static std::vector<NoiseRun> runs_between(const std::vector<NoiseRun> & runs, int start, int stop) {
    std::vector<NoiseRun> found;
    int at = 0;
    for (const NoiseRun & r : runs) {
        int lo = std::max(start, at);
        int hi = std::min(stop, at + r.count);
        if (lo < hi) {
            found.push_back({ r.seed, r.offset + (lo - at), hi - lo });
        }
        at += r.count;
    }
    return found;
}

static std::vector<NoiseRun> join_runs(const std::vector<NoiseRun> & a,
                                       const std::vector<NoiseRun> & b,
                                       const std::vector<NoiseRun> & c) {
    std::vector<NoiseRun> out;
    auto push_all = [&out](const std::vector<NoiseRun> & src) {
        for (const NoiseRun & r : src) {
            if (r.count <= 0) continue;
            if (!out.empty() && out.back().seed == r.seed && out.back().offset + out.back().count == r.offset) {
                out.back().count += r.count;
            } else {
                out.push_back(r);
            }
        }
    };
    push_all(a);
    push_all(b);
    push_all(c);
    return out;
}

static std::vector<NoiseRun> edited_noise_runs(const std::vector<NoiseRun> & old_runs,
                                               int                           start,
                                               int                           stop,
                                               int64_t                       edit_seed,
                                               int                           count) {
    int total = 0;
    for (const NoiseRun & r : old_runs) {
        total += r.count;
    }
    std::vector<NoiseRun> mid;
    if (count > 0) {
        mid.push_back({ edit_seed, 0, count });
    }
    return join_runs(runs_between(old_runs, 0, start), mid, runs_between(old_runs, stop, total));
}

// Draw exact CPU Gaussian noise matching torch.Generator("cpu").manual_seed(seed)
static std::vector<float> noise_of_runs(const std::vector<NoiseRun> & runs) {
    std::map<int64_t, int> reach;
    int total_frames = 0;
    for (const NoiseRun & r : runs) {
        int end = r.offset + r.count;
        auto it = reach.find(r.seed);
        if (it == reach.end() || end > it->second) {
            reach[r.seed] = end;
        }
        total_frames += r.count;
    }
    std::map<int64_t, std::vector<float>> draws;
    for (const auto & kv_pair : reach) {
        int64_t sd   = kv_pair.first;
        int     rows = kv_pair.second;
        std::vector<float> buf((size_t) rows * (size_t) YUE2_LATENT_DIM);
        torch_cpu_randn((uint64_t) sd, buf.data(), (int64_t) buf.size());
        draws[sd] = std::move(buf);
    }
    std::vector<float> out((size_t) total_frames * (size_t) YUE2_LATENT_DIM);
    size_t dst_frame = 0;
    for (const NoiseRun & r : runs) {
        const auto & src = draws[r.seed];
        memcpy(out.data() + dst_frame * (size_t) YUE2_LATENT_DIM,
               src.data() + (size_t) r.offset * (size_t) YUE2_LATENT_DIM,
               (size_t) r.count * (size_t) YUE2_LATENT_DIM * sizeof(float));
        dst_frame += (size_t) r.count;
    }
    return out;
}

// Chunked prefill into KV cache set (keeps peak attention memory bounded)
static void prefill_chunked(Qwen3LM *                lm,
                            Qw3lmKvCache *           kv,
                            const std::vector<int> & tokens,
                            int                      kv_set,
                            int                      chunk_size,
                            int                      row0,
                            int                      rows) {
    std::vector<float> dummy((size_t) rows);
    qw3lm_kv_trim(kv, kv_set, 0);
    int total = (int) tokens.size();
    for (int off = 0; off < total; off += chunk_size) {
        int n = std::min(chunk_size, total - off);
        qw3lm_forward(lm, kv, tokens.data() + off, n, kv_set, dummy.data(), row0, rows);
    }
}

// Mean log-probability of target suffix tokens (codec space [0..32768))
static double mean_suffix_logprob(const float *            logits_span,
                                  int                      rows,
                                  const std::vector<int> & suffix_ids) {
    const int n = (int) suffix_ids.size();
    if (n <= 0) {
        return 0.0;
    }
    double total_lp = 0.0;
    for (int pos = 0; pos < n; pos++) {
        const float * row = logits_span + (size_t) pos * (size_t) rows;
        int target_idx    = suffix_ids[(size_t) pos] - YUE2_CODEC_OFFSET;
        float max_v       = row[0];
        for (int k = 1; k < rows; k++) {
            if (row[k] > max_v) {
                max_v = row[k];
            }
        }
        double sum_exp = 0.0;
        for (int k = 0; k < rows; k++) {
            sum_exp += exp((double) (row[k] - max_v));
        }
        double log_z = (double) max_v + log(sum_exp);
        total_lp += (double) row[target_idx] - log_z;
    }
    return total_lp / (double) n;
}

// Compute join scores over candidate counts (supports explicit beat-aligned allowed_counts or [lowest..highest])
static std::map<int, double> score_joins(Qwen3LM *                lm,
                                         Qw3lmKvCache *           kv,
                                         const std::vector<int> & context,
                                         const std::vector<int> & new_tokens,
                                         int                      lowest,
                                         int                      highest,
                                         int                      step,
                                         const std::vector<int> & suffix,
                                         int                      chunk_size,
                                         const std::vector<int> * allowed_counts = nullptr) {
    std::map<int, double> scores;
    if (suffix.empty()) {
        return scores;
    }
    std::vector<int> counts;
    if (allowed_counts && !allowed_counts->empty()) {
        for (int cnt : *allowed_counts) {
            if (cnt >= 1 && cnt <= (int) new_tokens.size()) {
                counts.push_back(cnt);
            }
        }
    } else {
        if (lowest > highest || highest > (int) new_tokens.size()) {
            return scores;
        }
        for (int cnt = lowest; cnt <= highest; cnt += std::max(1, step)) {
            counts.push_back(cnt);
        }
    }
    if (counts.empty()) {
        return scores;
    }
    const int min_cnt = counts.front();
    const int row0    = YUE2_CODEC_OFFSET;
    const int rows    = YUE2_CODEC_SIZE;

    std::vector<int> base = context;
    base.insert(base.end(), new_tokens.begin(), new_tokens.begin() + min_cnt);
    if (base.empty()) {
        return scores;
    }

    // Prefill base[:-1] once
    std::vector<int> head(base.begin(), base.end() - 1);
    if (!head.empty()) {
        prefill_chunked(lm, kv, head, 0, chunk_size, row0, rows);
    } else {
        qw3lm_kv_trim(kv, 0, 0);
    }
    const int kv_start = kv->pos[0];
    const int suff_n   = (int) suffix.size();
    std::vector<float> logits_span((size_t) suff_n * (size_t) rows);

    for (int cnt : counts) {
        qw3lm_kv_trim(kv, 0, kv_start);
        std::vector<int> chunk;
        chunk.reserve((size_t) (1 + (cnt - min_cnt) + suff_n));
        chunk.push_back(base.back());
        for (int k = min_cnt; k < cnt; k++) {
            chunk.push_back(new_tokens[(size_t) k]);
        }
        chunk.insert(chunk.end(), suffix.begin(), suffix.end());

        int keep_offset = cnt - min_cnt;
        qw3lm_forward_span(lm, kv, chunk.data(), (int) chunk.size(), 0, logits_span.data(), row0, rows, keep_offset,
                           suff_n);
        double lp   = mean_suffix_logprob(logits_span.data(), rows, suffix);
        scores[cnt] = lp;
    }
    return scores;
}

// Build RePaint windows matching YuE2-ComfyUI inpaint/core.py:windows_of()
static std::vector<FrameSpan> compute_repaint_windows(const std::vector<uint8_t> & held,
                                                      int                          window,
                                                      int                          max_chunk) {
    const int frames = (int) held.size();
    std::vector<FrameSpan> loose;
    for (int f = 0; f < frames; f++) {
        if (!held[(size_t) f]) {
            if (!loose.empty() && f == loose.back().hi) {
                loose.back().hi = f + 1;
            } else {
                loose.push_back({ f, f + 1 });
            }
        }
    }
    std::vector<FrameSpan> runs;
    for (const FrameSpan & sp : loose) {
        if (sp.hi - sp.lo > max_chunk) {
            fprintf(stderr, "[Edit] FATAL: non-held span %d frames exceeds max acoustic chunk %d\n", sp.hi - sp.lo,
                    max_chunk);
            return {};
        }
        if (!runs.empty() && sp.lo - runs.back().hi <= 2 * window && sp.hi - runs.back().lo <= max_chunk) {
            runs.back().hi = sp.hi;
        } else {
            runs.push_back(sp);
        }
    }
    std::vector<FrameSpan> out;
    for (size_t idx = 0; idx < runs.size(); idx++) {
        int lo      = runs[idx].lo;
        int hi      = runs[idx].hi;
        int floor_f = idx > 0 ? runs[idx - 1].hi : 0;
        int ceil_f  = idx + 1 < runs.size() ? runs[idx + 1].lo : frames;
        int left    = std::min(window, lo - floor_f);
        int right   = std::min(window, ceil_f - hi);
        int room    = max_chunk - (hi - lo);
        if (left + right > room) {
            left  = std::min(left, std::max(room / 2, room - right));
            right = std::min(right, room - left);
        }
        out.push_back({ lo - left, hi + right });
    }
    return out;
}

static void print_usage(const char * prog) {
    fprintf(stderr, "yue-edit (yue2.cpp %s + Phase 06.0 Native Editing)\n\n", YUE2_VERSION);
    fprintf(stderr,
            "Usage: %s --model <gguf> --vae <gguf> --spec <edit_spec.json> [options]\n\n"
            "Required:\n"
            "  --model <gguf>      Backbone GGUF\n"
            "  --vae <gguf>        VAE GGUF\n"
            "  --spec <json>       Edit specification JSON\n\n"
            "Optional:\n"
            "  --device <name>     Compute device (MTL0, CPU, ...)\n"
            "  --max-seq <N>       KV cache size (default: 16384)\n"
            "  --vae-core <N>      VAE tile core frames (default: 512)\n"
            "  --vae-halo <N>      VAE tile halo frames (default: 16)\n"
            "  --no-fa             Disable flash attention\n"
            "  --clamp-fp16        Clamp hidden states to FP16 range\n",
            prog);
}

int main(int argc, char ** argv) {
    if (argc < 2) {
        print_usage(argv[0]);
        return 1;
    }

    const char *       model_path = nullptr;
    const char *       vae_path   = nullptr;
    const char *       spec_path  = nullptr;
    const char *       device     = nullptr;
    Yue2PipelineParams params;
    params.max_seq = 16384;

    for (int i = 1; i < argc; i++) {
        bool last = i + 1 >= argc;
        if (!strcmp(argv[i], "--model") && !last) {
            model_path = argv[++i];
        } else if (!strcmp(argv[i], "--vae") && !last) {
            vae_path = argv[++i];
        } else if (!strcmp(argv[i], "--spec") && !last) {
            spec_path = argv[++i];
        } else if (!strcmp(argv[i], "--device") && !last) {
            device = argv[++i];
        } else if (!strcmp(argv[i], "--max-seq") && !last) {
            params.max_seq = atoi(argv[++i]);
        } else if (!strcmp(argv[i], "--vae-core") && !last) {
            params.vae_core = atoi(argv[++i]);
        } else if (!strcmp(argv[i], "--vae-halo") && !last) {
            params.vae_halo = atoi(argv[++i]);
        } else if (!strcmp(argv[i], "--no-fa")) {
            params.no_fa = true;
        } else if (!strcmp(argv[i], "--clamp-fp16")) {
            params.clamp_fp16 = true;
        } else {
            print_usage(argv[0]);
            return 1;
        }
    }

    if (!model_path || !vae_path || !spec_path) {
        print_usage(argv[0]);
        return 1;
    }
    if (device && !backend_set_device(device)) {
        print_usage(argv[0]);
        return 1;
    }

    EditSpec sp;
    if (!parse_edit_spec(spec_path, &sp)) {
        return 1;
    }

    Yue2Cot cot = YUE2_COT_FULL;
    if (!yue2_cot_parse(sp.cot, &cot)) {
        fprintf(stderr, "[Edit] FATAL: invalid cot '%s'\n", sp.cot.c_str());
        return 1;
    }

    Timer total_timer;
    ModelStore * store = store_create(EVICT_STRICT);
    Yue2Pipeline pipeline;
    pipeline.store = store;
    if (!pipeline_configure(&pipeline, model_path, vae_path, params)) {
        store_free(store);
        return 1;
    }

    BPETokenizer * tok = store_bpe(store, model_path);
    auto bpe_enc       = [tok](const std::string & s) { return bpe_encode(tok, s); };

    // ------------------------------------------------------------------
    // Operation: score_on (ABC score continuation from abc_head)
    // ------------------------------------------------------------------
    if (sp.op == "score_on") {
        Timer t_score;
        std::vector<int> open_ids    = yue2_build_prompt_ids(bpe_enc, cot, sp.style, sp.lyrics, nullptr);
        std::vector<int> written_ids = bpe_enc(sp.abc_head);
        std::vector<int> full_prefix = open_ids;
        full_prefix.insert(full_prefix.end(), written_ids.begin(), written_ids.end());

        Yue2Sampling abc_s = sp.abc_sampling;
        abc_s.max_tokens   = sp.abc_max_tokens;
        abc_s.min_tokens   = std::min(abc_s.min_tokens, abc_s.max_tokens);

        Qwen3LM * lm = require_lm(&pipeline, {});
        if (!lm) {
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        std::vector<Yue2Generation> plans;
        {
            ModelHandle lm_hold(store, lm);
            if (!yue2_generate(lm, &pipeline.kv, { full_prefix }, {}, 1.0f, abc_s, sp.lm_seed, YUE2_PHASE_ABC, &plans,
                               nullptr, nullptr, &written_ids)) {
                pipeline_free(&pipeline);
                store_free(store);
                return 1;
            }
        }
        std::vector<int> merged = written_ids;
        merged.insert(merged.end(), plans[0].tokens.begin(), plans[0].tokens.end());
        std::string full_abc = bpe_decode(tok, merged);

        if (!sp.out_score_path.empty()) {
            if (!write_bytes_file(sp.out_score_path, full_abc.data(), full_abc.size())) {
                pipeline_free(&pipeline);
                store_free(store);
                return 1;
            }
        }
        if (!sp.out_report_path.empty()) {
            yyjson_mut_doc * doc  = yyjson_mut_doc_new(nullptr);
            yyjson_mut_val * root = yyjson_mut_obj(doc);
            yyjson_mut_doc_set_root(doc, root);
            yyjson_mut_obj_add_str(doc, root, "op", "score_on");
            yyjson_mut_obj_add_int(doc, root, "head_tokens", (int64_t) written_ids.size());
            yyjson_mut_obj_add_int(doc, root, "generated_tokens", (int64_t) plans[0].tokens.size());
            yyjson_mut_obj_add_bool(doc, root, "truncated", plans[0].truncated);
            yyjson_mut_obj_add_real(doc, root, "total_ms", t_score.ms());
            char * js = yyjson_mut_write(doc, YYJSON_WRITE_PRETTY | YYJSON_WRITE_FP_TO_FLOAT, nullptr);
            if (js) {
                write_bytes_file(sp.out_report_path, js, strlen(js));
                free(js);
            }
            yyjson_mut_doc_free(doc);
        }
        pipeline_free(&pipeline);
        store_free(store);
        return 0;
    }

    // Build prompt & configurable CFG negative stream (Phase 08 Section 03)
    bool has_score = (cot != YUE2_COT_OFF) && !sp.abc.empty();
    if (cot != YUE2_COT_OFF && sp.abc.empty()) {
        cot       = YUE2_COT_OFF;
        has_score = false;
    }
    std::vector<int> abc_ids = has_score ? bpe_enc(sp.abc) : std::vector<int>{};
    std::vector<int> prefix  = yue2_build_prompt_ids(bpe_enc, cot, sp.style, sp.lyrics, has_score ? &abc_ids : nullptr);
    float            guidance = sp.cfg_scale < 0.0f ? yue2_default_guidance(cot) : sp.cfg_scale;
    std::string      effective_cfg_mode = sp.cfg_mode;
    std::vector<int> negative;
    if (guidance != 1.0f) {
        if (sp.cfg_mode == "score_guided") {
            // Unconditional stream drops ABC entirely so CFG amplifies ABC + style + lyrics together!
            negative = yue2_build_negative_ids(bpe_enc, YUE2_COT_OFF, nullptr);
        } else if (sp.cfg_mode == "score_contrastive") {
            // Contrastive CFG: uncond carries old/negative ABC (and same or negative style/lyrics)
            // so uncond + cfg * (cond - uncond) explicitly pushes AR logits AWAY from old score TOWARD new ABC!
            std::string neg_st  = !sp.negative_style.empty() ? sp.negative_style : (!sp.orig_style.empty() ? sp.orig_style : sp.style);
            std::string neg_lyr = !sp.negative_lyrics.empty() ? sp.negative_lyrics : (!sp.orig_lyrics.empty() ? sp.orig_lyrics : sp.lyrics);
            std::string neg_sc  = !sp.negative_abc.empty() ? sp.negative_abc : sp.orig_abc;
            if (!neg_sc.empty() && cot != YUE2_COT_OFF) {
                std::vector<int> neg_abc_ids = bpe_enc(neg_sc);
                negative = yue2_build_prompt_ids(bpe_enc, cot, neg_st, neg_lyr, &neg_abc_ids);
            } else {
                // Fallback to score_guided if no reference old score was supplied
                effective_cfg_mode = "score_guided";
                negative = yue2_build_negative_ids(bpe_enc, YUE2_COT_OFF, nullptr);
            }
        } else {
            effective_cfg_mode = "standard";
            negative = yue2_build_negative_ids(bpe_enc, cot, has_score ? &abc_ids : nullptr);
        }
        fprintf(stderr, "[Edit] CFG=%.2f mode=%s (prefix=%zu, negative=%zu tokens)\n",
                (double) guidance, effective_cfg_mode.c_str(), prefix.size(), negative.size());
    }

    // State produced for Stage 3 (NAR RePaint) & Stage 4 (VAE Decode)
    std::vector<int>      final_codec;
    std::vector<float>    known_latents;
    std::vector<uint8_t>  held_mask;
    std::vector<NoiseRun> final_runs;

    int    ar_context_frames   = 0;
    int    ar_generated_frames = 0;
    int    chosen_frames       = 0;
    bool   ended_naturally     = false;
    bool   has_join_score      = false;
    double chosen_join_score   = 0.0;
    bool   has_natural_join    = false;
    double natural_join_score  = 0.0;
    std::map<int, double> join_scores;

    double natural_ms = 0.0;
    double perform_ms = 0.0;
    double join_ms    = 0.0;
    double nar_ms     = 0.0;
    double vae_ms     = 0.0;

    // ------------------------------------------------------------------
    // Stage 1 & 2: AR Perform + Bidirectional Join Scoring (op == "retake")
    // ------------------------------------------------------------------
    if (sp.op == "retake") {
        std::string old_csv;
        std::vector<int> old_codec;
        if (!read_text_file(sp.old_tokens_path, &old_csv) || !pipeline_parse_tokens(old_csv, &old_codec)) {
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        std::vector<float> old_latents;
        int T_lat_file = 0;
        if (!read_latents_f32(sp.old_latents_path, &old_latents, &T_lat_file)) {
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        const int T_old = (int) old_codec.size();
        if (T_lat_file != T_old) {
            fprintf(stderr, "[Edit] FATAL: old_tokens (%d) != old_latents (%d)\n", T_old, T_lat_file);
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        if (sp.start < 0 || sp.stop < sp.start || sp.stop > T_old) {
            fprintf(stderr, "[Edit] FATAL: invalid region [%d, %d) for T_old=%d\n", sp.start, sp.stop, T_old);
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }

        const int removed    = sp.stop - sp.start;
        const int target_len = sp.target_length > 0 ? sp.target_length : removed;
        if (target_len < 1) {
            fprintf(stderr, "[Edit] FATAL: target_length must be >= 1\n");
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        const bool at_end = (sp.stop >= T_old);
        const int  ar_ctx_lo = (sp.ar_context_limit > 0 && sp.start > sp.ar_context_limit)
                                   ? (sp.start - sp.ar_context_limit)
                                   : 0;
        const int  ar_ctx_len = sp.start - ar_ctx_lo;
        const size_t max_pref_len = (guidance != 1.0f && negative.size() > prefix.size()) ? negative.size() : prefix.size();
        const int  room   = pipeline.kv.cfg.max_seq_len - (int) max_pref_len - ar_ctx_len - target_len - 2;
        if (room < 0) {
            fprintf(stderr, "[Edit] FATAL: max_prefix (%zu) + ar_ctx (%d) + target (%d) exceeds max_seq (%d)\n",
                    max_pref_len, ar_ctx_len, target_len, pipeline.kv.cfg.max_seq_len);
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        const int width = sp.search_width >= 0 ? std::min(sp.search_width, room)
                                               : std::max(0, std::min({ 50, target_len / 3, room }));
        const int shortest = std::max(1, target_len - width);
        int longest_raw = sp.longest > 0 ? sp.longest : (target_len + width);
        if (!sp.allowed_counts.empty()) {
            longest_raw = std::max(longest_raw, sp.allowed_counts.back());
        }
        const int longest  = std::min(longest_raw, target_len + room);
        const int earliest = (at_end || sp.allow_end)
                                 ? (sp.earliest >= 1 ? sp.earliest : std::max(1, target_len - 50))
                                 : longest;

        std::vector<int> old_ids((size_t) T_old);
        for (int f = 0; f < T_old; f++) {
            old_ids[(size_t) f] = old_codec[(size_t) f] + YUE2_CODEC_OFFSET;
        }

        std::vector<int> context = prefix;
        context.insert(context.end(), old_ids.begin() + ar_ctx_lo, old_ids.begin() + sp.start);
        std::vector<int> neg_context;
        if (guidance != 1.0f) {
            neg_context = negative;
            neg_context.insert(neg_context.end(), old_ids.begin() + ar_ctx_lo, old_ids.begin() + sp.start);
        }

        const int pen_win = sp.semantic_sampling.penalty_window;
        const int hist_lo = std::max(0, sp.start - pen_win);
        std::vector<int> prior_history(old_ids.begin() + hist_lo, old_ids.begin() + sp.start);

        const int suffix_end = std::min(T_old, sp.stop + sp.join_frames);
        std::vector<int> suffix(old_ids.begin() + sp.stop, old_ids.begin() + suffix_end);

        ar_context_frames = sp.start - ar_ctx_lo;
        fprintf(stderr,
                "[Edit] Retake [%d, %d) (removed=%d, target=%d, ar_ctx=%d [from %d], search=[%d..%d], allowed=%zu, longest=%d, earliest=%d, suffix=%zu)\n",
                sp.start, sp.stop, removed, target_len, ar_context_frames, ar_ctx_lo, shortest, target_len + width,
                sp.allowed_counts.size(), longest, earliest, suffix.size());

        // Load AR half once for natural_join + perform + join scoring
        Qwen3LM * lm = require_lm(&pipeline, {});
        if (!lm) {
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        std::vector<int> new_ids;
        {
            ModelHandle lm_hold(store, lm);
            if (!qw3lm_kv_sets(&pipeline.kv, guidance != 1.0f ? 2 : 1)) {
                pipeline_free(&pipeline);
                store_free(store);
                return 1;
            }

            // Optional natural join baseline of the original song at sp.stop
            if (sp.score_natural && !at_end && !suffix.empty() && removed > 0) {
                Timer t_nat;
                std::vector<int> orig_pref = prefix;
                if (sp.has_orig_prompt) {
                    Yue2Cot oc = cot;
                    yue2_cot_parse(sp.orig_cot, &oc);
                    bool o_has_sc = (oc != YUE2_COT_OFF) && !sp.orig_abc.empty();
                    std::vector<int> o_abc = o_has_sc ? bpe_enc(sp.orig_abc) : std::vector<int>{};
                    orig_pref = yue2_build_prompt_ids(bpe_enc, o_has_sc ? oc : YUE2_COT_OFF,
                                                      sp.orig_style.empty() ? sp.style : sp.orig_style,
                                                      sp.orig_lyrics.empty() ? sp.lyrics : sp.orig_lyrics,
                                                      o_has_sc ? &o_abc : nullptr);
                }
                std::vector<int> nat_ctx = orig_pref;
                nat_ctx.insert(nat_ctx.end(), old_ids.begin(), old_ids.begin() + sp.start);
                std::vector<int> orig_seg(old_ids.begin() + sp.start, old_ids.begin() + sp.stop);
                auto nat_scores = score_joins(lm, &pipeline.kv, nat_ctx, orig_seg, removed, removed, 1, suffix,
                                              sp.prefill_chunk);
                if (nat_scores.count(removed)) {
                    has_natural_join   = true;
                    natural_join_score = nat_scores[removed];
                    fprintf(stderr, "[Edit] Natural join baseline at frame %d: %.4f (%.0f ms)\n", sp.stop,
                            natural_join_score, t_nat.ms());
                }
                natural_ms = t_nat.ms();
            }

            // Stage 1: AR Perform with prior repetition penalty history
            {
                Timer t_perf;
                Yue2Sampling sem = sp.semantic_sampling;
                sem.min_tokens   = earliest;
                sem.max_tokens   = longest;
                std::vector<std::vector<int>> prefs = { context };
                std::vector<std::vector<int>> negs;
                if (guidance != 1.0f) {
                    negs.push_back(neg_context);
                }
                std::vector<Yue2Generation> gen_out;
                if (!yue2_generate(lm, &pipeline.kv, prefs, negs, guidance, sem, sp.lm_seed, YUE2_PHASE_SEMANTIC,
                                   &gen_out, nullptr, nullptr, &prior_history)) {
                    pipeline_free(&pipeline);
                    store_free(store);
                    return 1;
                }
                new_ids             = std::move(gen_out[0].tokens);
                ended_naturally     = !gen_out[0].truncated;
                ar_generated_frames = (int) new_ids.size();
                perform_ms          = t_perf.ms();
            }

            // Stage 2: Bidirectional Join Scoring (KV cache rewind, with optional beat-aligned allowed_counts)
            if (ended_naturally) {
                chosen_frames = (int) new_ids.size();
            } else if (at_end || suffix.empty() || (width == 0 && sp.allowed_counts.empty())) {
                chosen_frames = std::min(target_len, (int) new_ids.size());
            } else {
                Timer t_join;
                int hi_bound = std::min(target_len + width, (int) new_ids.size());
                int lo_bound = std::min(shortest, hi_bound);
                const std::vector<int> * allowed_ptr = sp.allowed_counts.empty() ? nullptr : &sp.allowed_counts;
                join_scores  = score_joins(lm, &pipeline.kv, context, new_ids, lo_bound, hi_bound, sp.join_step, suffix,
                                           sp.prefill_chunk, allowed_ptr);
                join_ms      = t_join.ms();
                if (!join_scores.empty()) {
                    int    best_c = join_scores.begin()->first;
                    double best_s = -std::numeric_limits<double>::infinity();
                    for (const auto & kvp : join_scores) {
                        if (kvp.second > best_s) {
                            best_s = kvp.second;
                            best_c = kvp.first;
                        }
                    }
                    chosen_frames     = best_c;
                    chosen_join_score = best_s;
                    has_join_score    = true;
                    fprintf(stderr, "[Edit] Join search (allowed=%zu, [%d..%d] step %d) -> chosen=%d (score=%.4f vs natural=%.4f) in %.0f ms\n",
                            sp.allowed_counts.size(), lo_bound, hi_bound, sp.join_step, chosen_frames, chosen_join_score,
                            has_natural_join ? natural_join_score : 0.0, join_ms);
                } else {
                    chosen_frames = std::min(target_len, (int) new_ids.size());
                }
            }
        }

        // Assemble spliced semantic tokens, noise runs, known latents, and held mask
        const int T_new = T_old - removed + chosen_frames;
        final_codec.reserve((size_t) T_new);
        for (int f = 0; f < sp.start; f++) {
            final_codec.push_back(old_codec[(size_t) f]);
        }
        for (int f = 0; f < chosen_frames; f++) {
            final_codec.push_back(new_ids[(size_t) f] - YUE2_CODEC_OFFSET);
        }
        for (int f = sp.stop; f < T_old; f++) {
            final_codec.push_back(old_codec[(size_t) f]);
        }

        if (sp.noise_runs.empty()) {
            fprintf(stderr, "[Edit] FATAL: noise_runs required for RePaint continuity\n");
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        final_runs = edited_noise_runs(sp.noise_runs, sp.start, sp.stop, sp.noise_seed, chosen_frames);

        known_latents.assign((size_t) T_new * (size_t) YUE2_LATENT_DIM, 0.0f);
        held_mask.assign((size_t) T_new, 0);
        if (sp.start > 0) {
            memcpy(known_latents.data(), old_latents.data(),
                   (size_t) sp.start * (size_t) YUE2_LATENT_DIM * sizeof(float));
            memset(held_mask.data(), 1, (size_t) sp.start);
        }
        const int tail_n = T_old - sp.stop;
        if (tail_n > 0) {
            memcpy(known_latents.data() + (size_t) (sp.start + chosen_frames) * (size_t) YUE2_LATENT_DIM,
                   old_latents.data() + (size_t) sp.stop * (size_t) YUE2_LATENT_DIM,
                   (size_t) tail_n * (size_t) YUE2_LATENT_DIM * sizeof(float));
            memset(held_mask.data() + (size_t) (sp.start + chosen_frames), 1, (size_t) tail_n);
        }
        // Release MARGIN frames on each side of the edit for seamless acoustic blending
        const int free_lo = std::max(0, sp.start - sp.margin);
        const int free_hi = std::min(T_new, sp.start + chosen_frames + sp.margin);
        for (int f = free_lo; f < free_hi; f++) {
            held_mask[(size_t) f] = 0;
        }
    } else if (sp.op == "repaint_only") {
        std::string tok_csv;
        if (!read_text_file(sp.new_tokens_path, &tok_csv) || !pipeline_parse_tokens(tok_csv, &final_codec)) {
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        int T_lat_file = 0;
        if (!read_latents_f32(sp.known_latents_path, &known_latents, &T_lat_file)) {
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        const int T_new = (int) final_codec.size();
        if (T_lat_file != T_new) {
            fprintf(stderr, "[Edit] FATAL: new_tokens (%d) != known_latents (%d)\n", T_new, T_lat_file);
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        final_runs = sp.noise_runs;
        held_mask.assign((size_t) T_new, 1);
        for (const FrameSpan & fs : sp.free_spans) {
            int lo = std::max(0, fs.lo);
            int hi = std::min(T_new, fs.hi);
            for (int f = lo; f < hi; f++) {
                held_mask[(size_t) f] = 0;
            }
        }
    } else {
        fprintf(stderr, "[Edit] FATAL: unknown op '%s'\n", sp.op.c_str());
        pipeline_free(&pipeline);
        store_free(store);
        return 1;
    }

    // ------------------------------------------------------------------
    // Stage 3: Windowed NAR Acoustic RePaint (Metal)
    // ------------------------------------------------------------------
    const int T_new      = (int) final_codec.size();
    const int max_chunk  = (pipeline.kv.cfg.max_seq_len - (int) prefix.size() - 3) / 2;
    if (max_chunk < 1) {
        fprintf(stderr, "[Edit] FATAL: prefix too long for acoustic context\n");
        pipeline_free(&pipeline);
        store_free(store);
        return 1;
    }

    std::vector<float>     eps_full    = noise_of_runs(final_runs);
    std::vector<float>     out_latents = known_latents;
    std::vector<FrameSpan> windows     = compute_repaint_windows(held_mask, sp.window, max_chunk);
    if (windows.empty()) {
        fprintf(stderr, "[Edit] FATAL: no valid RePaint windows\n");
        pipeline_free(&pipeline);
        store_free(store);
        return 1;
    }

    int changed_lo = T_new;
    int changed_hi = 0;
    int held_count = 0;
    for (int f = 0; f < T_new; f++) {
        if (!held_mask[(size_t) f]) {
            changed_lo = std::min(changed_lo, f);
            changed_hi = std::max(changed_hi, f + 1);
        } else {
            held_count++;
        }
    }

    {
        Timer t_nar;
        int row0 = 0, rows = 0;
        yue2_phase_rows(YUE2_PHASE_SEMANTIC, &row0, &rows);
        if (!qw3lm_kv_sets(&pipeline.kv, 1)) {
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        for (size_t wi = 0; wi < windows.size(); wi++) {
            const int w_lo   = windows[wi].lo;
            const int w_hi   = windows[wi].hi;
            const int w_len  = w_hi - w_lo;
            const int ar_len = (int) prefix.size() + w_len + 1;
            fprintf(stderr, "[Edit] RePaint window %zu/%zu: frames [%d, %d) (%d frames, %.1f s, ar_len=%d)\n", wi + 1,
                    windows.size(), w_lo, w_hi, w_len, (double) w_len / (double) YUE2_FRAME_RATE, ar_len);

            // Prefill AR KV cache for [prefix + codec[w_lo:w_hi] + MUSIC_END]
            std::vector<int> seq = prefix;
            seq.reserve((size_t) ar_len);
            for (int f = w_lo; f < w_hi; f++) {
                seq.push_back(final_codec[(size_t) f] + YUE2_CODEC_OFFSET);
            }
            seq.push_back(YUE2_MUSIC_END);
            {
                Qwen3LM * lm_w = require_lm(&pipeline, {});
                if (!lm_w) {
                    pipeline_free(&pipeline);
                    store_free(store);
                    return 1;
                }
                ModelHandle lm_w_hold(store, lm_w);
                prefill_chunked(lm_w, &pipeline.kv, seq, 0, sp.prefill_chunk, row0, rows);
            }

            // Solve NAR RePaint over [w_lo, w_hi)
            {
                Yue2NAR * nar = require_nar(&pipeline, {});
                if (!nar) {
                    pipeline_free(&pipeline);
                    store_free(store);
                    return 1;
                }
                ModelHandle nar_hold(store, nar);
                const size_t n_floats = (size_t) w_len * (size_t) YUE2_LATENT_DIM;
                std::vector<float>   state_w(eps_full.begin() + (ptrdiff_t) ((size_t) w_lo * YUE2_LATENT_DIM),
                                             eps_full.begin() + (ptrdiff_t) ((size_t) w_hi * YUE2_LATENT_DIM));
                const float *        eps_w   = eps_full.data() + (size_t) w_lo * (size_t) YUE2_LATENT_DIM;
                const float *        known_w = known_latents.data() + (size_t) w_lo * (size_t) YUE2_LATENT_DIM;
                const uint8_t *      held_w  = held_mask.data() + (size_t) w_lo;

                if (!nar_solve_repaint(nar, &pipeline.kv, state_w.data(), eps_w, known_w, held_w, w_len, ar_len, 0,
                                       sp.steps)) {
                    pipeline_free(&pipeline);
                    store_free(store);
                    return 1;
                }
                memcpy(out_latents.data() + (size_t) w_lo * (size_t) YUE2_LATENT_DIM, state_w.data(),
                       n_floats * sizeof(float));
            }
        }
        nar_ms = t_nar.ms();
    }

    // ------------------------------------------------------------------
    // Stage 4: Local Haloed VAE Decode (Raw Unnormalized Float32 WAV)
    // ------------------------------------------------------------------
    const int halo        = params.vae_halo;
    const int fade_frames = (4800 + YUE2_HOP - 1) / YUE2_HOP;  // 3 frames covers 0.1s (4800 samples)
    int dec_low           = 0;
    int dec_high          = T_new;
    if (sp.decode_window_only && changed_lo < changed_hi) {
        int win_first = std::max(0, changed_lo - halo - fade_frames);
        int win_end   = std::min(T_new, changed_hi + halo + fade_frames);
        dec_low       = std::max(0, win_first - halo);
        dec_high      = std::min(T_new, win_end + halo);
    }

    int T_dec_audio = 0;
    if (!sp.out_window_wav_path.empty()) {
        Timer t_vae;
        VAEGGML * vae = require_vae(&pipeline);
        if (!vae) {
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        ModelHandle vae_hold(store, vae);
        std::vector<float> audio_win;
        const int T_dec_lat = dec_high - dec_low;
        fprintf(stderr, "[Edit] Local VAE decode: frames [%d, %d) (%d frames, %.2f s) out of %d\n", dec_low, dec_high,
                T_dec_lat, (double) T_dec_lat / (double) YUE2_FRAME_RATE, T_new);
        if (!pipeline_decode(&pipeline, vae, out_latents.data() + (size_t) dec_low * (size_t) YUE2_LATENT_DIM,
                             T_dec_lat, &audio_win, &T_dec_audio, nullptr, nullptr)) {
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        // Write raw float32 WAV without audio_normalize (zero global gain scaling!)
        if (!audio_write_wav(sp.out_window_wav_path.c_str(), audio_win.data(), T_dec_audio, YUE2_SAMPLE_RATE,
                             WAV_F32)) {
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
        vae_ms = t_vae.ms();
    }

    // Write output tokens & latents
    if (!sp.out_tokens_path.empty()) {
        std::string csv = pipeline_format_tokens(final_codec) + "\n";
        if (!write_bytes_file(sp.out_tokens_path, csv.data(), csv.size())) {
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
    }
    if (!sp.out_latents_path.empty()) {
        if (!write_bytes_file(sp.out_latents_path, out_latents.data(), out_latents.size() * sizeof(float))) {
            pipeline_free(&pipeline);
            store_free(store);
            return 1;
        }
    }

    // Write detailed JSON telemetry report
    if (!sp.out_report_path.empty()) {
        yyjson_mut_doc * doc  = yyjson_mut_doc_new(nullptr);
        yyjson_mut_val * root = yyjson_mut_obj(doc);
        yyjson_mut_doc_set_root(doc, root);

        yyjson_mut_obj_add_str(doc, root, "op", sp.op.c_str());
        yyjson_mut_obj_add_str(doc, root, "cfg_mode", effective_cfg_mode.c_str());
        yyjson_mut_obj_add_real(doc, root, "cfg_scale", (double) guidance);
        yyjson_mut_obj_add_int(doc, root, "ar_context_limit", sp.ar_context_limit);
        yyjson_mut_obj_add_bool(doc, root, "beat_aligned_join_filter", !sp.allowed_counts.empty());
        yyjson_mut_obj_add_int(doc, root, "start_frame", sp.start);
        yyjson_mut_obj_add_int(doc, root, "stop_frame", sp.stop);
        yyjson_mut_obj_add_int(doc, root, "ar_context_frames", ar_context_frames);
        yyjson_mut_obj_add_int(doc, root, "ar_generated_frames", ar_generated_frames);
        yyjson_mut_obj_add_int(doc, root, "chosen_frames", chosen_frames);
        yyjson_mut_obj_add_bool(doc, root, "ended_naturally", ended_naturally);
        if (has_join_score) {
            yyjson_mut_obj_add_real(doc, root, "join_score", chosen_join_score);
        }
        if (has_natural_join) {
            yyjson_mut_obj_add_real(doc, root, "natural_join_score", natural_join_score);
        }
        if (!join_scores.empty()) {
            yyjson_mut_val * js_obj = yyjson_mut_obj(doc);
            for (const auto & kvp : join_scores) {
                char kbuf[32];
                snprintf(kbuf, sizeof(kbuf), "%d", kvp.first);
                yyjson_mut_obj_add(js_obj, yyjson_mut_strcpy(doc, kbuf), yyjson_mut_real(doc, kvp.second));
            }
            yyjson_mut_obj_add_val(doc, root, "join_scores_by_count", js_obj);
        }

        yyjson_mut_obj_add_int(doc, root, "total_new_frames", T_new);
        yyjson_mut_obj_add_int(doc, root, "changed_start_frame", changed_lo);
        yyjson_mut_obj_add_int(doc, root, "changed_stop_frame", changed_hi);
        yyjson_mut_obj_add_int(doc, root, "held_frames_count", held_count);
        yyjson_mut_obj_add_int(doc, root, "margin_frames", sp.margin);

        yyjson_mut_val * wins_arr = yyjson_mut_arr(doc);
        for (const FrameSpan & ws : windows) {
            yyjson_mut_val * pair = yyjson_mut_arr(doc);
            yyjson_mut_arr_add_int(doc, pair, ws.lo);
            yyjson_mut_arr_add_int(doc, pair, ws.hi);
            yyjson_mut_arr_add_val(wins_arr, pair);
        }
        yyjson_mut_obj_add_val(doc, root, "nar_windows", wins_arr);

        yyjson_mut_obj_add_int(doc, root, "decode_low_frame", dec_low);
        yyjson_mut_obj_add_int(doc, root, "decode_high_frame", dec_high);
        yyjson_mut_obj_add_int(doc, root, "decode_audio_samples", T_dec_audio);
        yyjson_mut_obj_add_int(doc, root, "vae_halo_frames", halo);
        yyjson_mut_obj_add_int(doc, root, "hop_samples", YUE2_HOP);

        yyjson_mut_val * runs_arr = yyjson_mut_arr(doc);
        for (const NoiseRun & r : final_runs) {
            yyjson_mut_val * item = yyjson_mut_arr(doc);
            yyjson_mut_arr_add_sint(doc, item, r.seed);
            yyjson_mut_arr_add_int(doc, item, r.offset);
            yyjson_mut_arr_add_int(doc, item, r.count);
            yyjson_mut_arr_add_val(runs_arr, item);
        }
        yyjson_mut_obj_add_val(doc, root, "new_noise_runs", runs_arr);

        yyjson_mut_val * tim = yyjson_mut_obj(doc);
        yyjson_mut_obj_add_real(doc, tim, "natural_ms", natural_ms);
        yyjson_mut_obj_add_real(doc, tim, "perform_ms", perform_ms);
        yyjson_mut_obj_add_real(doc, tim, "join_ms", join_ms);
        yyjson_mut_obj_add_real(doc, tim, "nar_ms", nar_ms);
        yyjson_mut_obj_add_real(doc, tim, "vae_ms", vae_ms);
        yyjson_mut_obj_add_real(doc, tim, "total_ms", total_timer.ms());
        yyjson_mut_obj_add_val(doc, root, "timing", tim);

        char * js = yyjson_mut_write(doc, YYJSON_WRITE_PRETTY | YYJSON_WRITE_FP_TO_FLOAT, nullptr);
        if (js) {
            write_bytes_file(sp.out_report_path, js, strlen(js));
            free(js);
        }
        yyjson_mut_doc_free(doc);
    }

    fprintf(stderr, "[Edit] Complete in %.1f s (perform=%.1fs, join=%.1fs, nar=%.1fs, vae=%.1fs)\n",
            total_timer.ms() / 1000.0, perform_ms / 1000.0, join_ms / 1000.0, nar_ms / 1000.0, vae_ms / 1000.0);
    pipeline_free(&pipeline);
    store_free(store);
    return 0;
}
