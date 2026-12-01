// ====================================================================================================
//  AARON AI NATIVE CORE v6.0 (C++17 / x86_64 SSE2 Engine)
//  Высокопроизводительное нативное ядро:
//  - Косинусное сходство векторов (SSE2 / x86_64) для мгновенного поиска в векторной памяти
//  - 64-битное FNV-1a хеширование токенов
//  - Нативное декодирование троичного (base-3) шифра API-ключа
// ====================================================================================================

#include <cstdint>
#include <cmath>
#include <cstring>

#if defined(_WIN32)
#define AARON_API extern "C" __declspec(dllexport)
#else
#define AARON_API extern "C"
#endif

AARON_API int aaron_core_version() {
    return 600;
}

AARON_API uint64_t aaron_fnv1a_hash(const uint8_t* data, int len) {
    uint64_t hash = 0xcbf29ce484222325ULL;
    const uint64_t prime = 0x100000001b3ULL;
    for (int i = 0; i < len; ++i) {
        hash ^= static_cast<uint64_t>(data[i]);
        hash *= prime;
    }
    return hash;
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
