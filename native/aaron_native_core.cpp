// ====================================================================================================
//  AARON AI NATIVE CORE v6.1 — cross-platform C++17 accelerator
//  ---------------------------------------------------------------
//  Fast paths used by the Python layer (ctypes):
//   - 64-bit FNV-1a hashing
//   - cosine similarity for dense double vectors
//   - hashed bag-of-words text vectors (48..512 dims, UTF-8 tolerant)
//   - batch text ranking (top-k search inside the local vector memory)
//
//  License: MIT (part of the free Aaron AI / VortexCode ecosystem)
// ====================================================================================================

#include <cstdint>
#include <cmath>
#include <cstring>
#include <cctype>
#include <string>
#include <vector>

#if defined(_WIN32)
#define AARON_API extern "C" __declspec(dllexport)
#else
#define AARON_API extern "C" __attribute__((visibility("default")))
#endif

AARON_API int aaron_core_version() {
    return 610;
}

static inline uint64_t fnv1a_update(uint64_t hash, const unsigned char* data, int len) {
    const uint64_t prime = 0x100000001b3ULL;
    for (int i = 0; i < len; ++i) {
        hash ^= static_cast<uint64_t>(data[i]);
        hash *= prime;
    }
    return hash;
}

AARON_API uint64_t aaron_fnv1a_hash(const uint8_t* data, int len) {
    if (!data || len <= 0) return 0xcbf29ce484222325ULL;
    return fnv1a_update(0xcbf29ce484222325ULL, data, len);
}

AARON_API double aaron_cosine_similarity(const double* a, const double* b, int n) {
    if (n <= 0 || !a || !b) return 0.0;
    double dot = 0.0;
    double norm_a = 0.0;
    double norm_b = 0.0;
    for (int i = 0; i < n; ++i) {
        const double va = a[i];
        const double vb = b[i];
        dot += va * vb;
        norm_a += va * va;
        norm_b += vb * vb;
    }
    const double denom = std::sqrt(norm_a * norm_b);
    return (denom == 0.0) ? 0.0 : (dot / denom);
}

// UTF-8 tolerant tokenizer: alphanumeric ASCII is folded to lowercase, every byte >= 0x80
// is treated as a word byte (works for Cyrillic / Kazakh / CJK byte sequences).
AARON_API void aaron_text_vector(const char* text, double* out, int dim) {
    if (!out || dim <= 0) return;
    std::memset(out, 0, sizeof(double) * static_cast<size_t>(dim));
    if (!text) return;

    const unsigned char* p = reinterpret_cast<const unsigned char*>(text);
    uint64_t token_hash = 0xcbf29ce484222325ULL;
    int token_len = 0;
    bool in_token = false;

    auto flush = [&]() {
        if (!in_token || token_len < 2) {
            token_hash = 0xcbf29ce484222325ULL;
            token_len = 0;
            in_token = false;
            return;
        }
        const int idx = static_cast<int>(token_hash % static_cast<uint64_t>(dim));
        const double sign = (token_hash & (1ULL << 63)) ? -1.0 : 1.0;
        out[idx] += sign * (1.0 + std::log(1.0 + static_cast<double>(token_len)) * 0.15);
        token_hash = 0xcbf29ce484222325ULL;
        token_len = 0;
        in_token = false;
    };

    while (*p) {
        unsigned char c = *p;
        bool word = (c >= 0x80) || std::isalnum(c);
        if (word) {
            if (!in_token) {
                in_token = true;
                token_hash = 0xcbf29ce484222325ULL;
                token_len = 0;
            }
            unsigned char folded = c;
            if (c < 0x80) folded = static_cast<unsigned char>(std::tolower(c));
            token_hash = fnv1a_update(token_hash, &folded, 1);
            ++token_len;
        } else {
            flush();
        }
        ++p;
    }
    flush();

    double norm = 0.0;
    for (int i = 0; i < dim; ++i) norm += out[i] * out[i];
    norm = std::sqrt(norm);
    if (norm > 0.0) {
        const double inv = 1.0 / norm;
        for (int i = 0; i < dim; ++i) out[i] *= inv;
    }
}

AARON_API double aaron_text_cosine(const char* a, const char* b, int dim) {
    if (dim <= 0) return 0.0;
    std::vector<double> va(static_cast<size_t>(dim), 0.0);
    std::vector<double> vb(static_cast<size_t>(dim), 0.0);
    aaron_text_vector(a, va.data(), dim);
    aaron_text_vector(b, vb.data(), dim);
    return aaron_cosine_similarity(va.data(), vb.data(), dim);
}

// Ranks `n_docs` UTF-8 documents against `query`; writes cosine scores into `out_scores`.
AARON_API int aaron_rank_texts(const char* query, const char* const* docs, int n_docs,
                               double* out_scores, int dim) {
    if (!docs || !out_scores || n_docs <= 0 || dim <= 0) return 0;
    std::vector<double> q(static_cast<size_t>(dim), 0.0);
    std::vector<double> d(static_cast<size_t>(dim), 0.0);
    aaron_text_vector(query, q.data(), dim);
    for (int i = 0; i < n_docs; ++i) {
        aaron_text_vector(docs[i], d.data(), dim);
        out_scores[i] = aaron_cosine_similarity(q.data(), d.data(), dim);
    }
    return n_docs;
}

// Applies an online Hebbian update to a dense vector (used by the 50-neuron graft).
AARON_API void aaron_hebbian_update(double* weights, const double* signal, int n, double rate) {
    if (!weights || !signal || n <= 0) return;
    for (int i = 0; i < n; ++i) {
        weights[i] += rate * signal[i];
        if (weights[i] > 4.0) weights[i] = 4.0;
        if (weights[i] < -4.0) weights[i] = -4.0;
    }
}
