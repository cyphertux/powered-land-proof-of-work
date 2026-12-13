"""Zoo de générateurs pseudo-aléatoires et d'algorithmes de tirage.

Objectif : produire des historiques synthétiques de même forme que le Loto
5/49 + Chance (n tirages ordonnés + numéro Chance), engendrés par des générateurs
connus et des algorithmes de tirage réalistes, pour mesurer ce que la batterie
peut réellement distinguer avec la quantité de données disponible.

Chaque générateur fournit des mots de `bits` bits. Les algorithmes de tirage :
  * mod      : rand() % 49 + 1, rejet des doublons ; Chance = rand() % 10 + 1
  * float    : floor(49 * u) + 1 avec u = mot / 2^bits (bits de poids fort)
  * rejet    : bits de poids fort, rejet des valeurs >= 49 (type random.randrange)
  * fy       : mélange de Fisher-Yates partiel avec indices tirés par rejet
  * fy_mod   : Fisher-Yates avec indices par modulo (sans rejet, nombre d'appels fixe)
Les générateurs sont implantés à partir de leurs définitions publiées et vérifiés
par des valeurs de référence connues (tests/test_prng_zoo.py).
"""
from __future__ import annotations

import hashlib
import random
import struct
from dataclasses import dataclass
from typing import Callable

import numpy as np

M32 = 0xFFFFFFFF
M64 = 0xFFFFFFFFFFFFFFFF


# ------------------------------------------------------------------ générateurs
class Gen:
    bits = 32
    name = "gen"

    def next(self) -> int:
        raise NotImplementedError


class LCG(Gen):
    def __init__(self, a, c, m, seed, shift=0, outbits=None, name="lcg"):
        self.a, self.c, self.m, self.x = a, c, m, seed % m
        self.shift = shift
        self.bits = outbits if outbits else (m - 1).bit_length() - shift
        self.mask = (1 << self.bits) - 1
        self.name = name

    def next(self) -> int:
        self.x = (self.a * self.x + self.c) % self.m
        return (self.x >> self.shift) & self.mask


def lcg32_nr(seed):      # Numerical Recipes « ranqd1 », sortie = état complet
    return LCG(1664525, 1013904223, 2 ** 32, seed, name="LCG32 (NR, état complet)")


def msvc_rand(seed):     # rand() de Microsoft C : bits 16..30 d'un LCG 2^32
    return LCG(214013, 2531011, 2 ** 32, seed, shift=16, outbits=15, name="rand() MSVC")


def randu(seed):         # IBM RANDU : x <- 65539 x mod 2^31 (graine impaire)
    return LCG(65539, 0, 2 ** 31, seed | 1, name="RANDU")


def minstd(seed):        # Park-Miller « minimal standard » : 16807 x mod (2^31 - 1)
    g = LCG(16807, 0, 2 ** 31 - 1, max(1, seed % (2 ** 31 - 1)), name="MINSTD")
    g.bits, g.mask = 31, 2 ** 31 - 1
    return g


def lcg16(seed):         # petit LCG 16 bits (période 65536)
    return LCG(25173, 13849, 2 ** 16, seed, name="LCG16")


class Xorshift32(Gen):
    name = "xorshift32"

    def __init__(self, seed):
        self.x = seed & M32 or 2463534242

    def next(self):
        x = self.x
        x ^= (x << 13) & M32
        x ^= x >> 17
        x ^= (x << 5) & M32
        self.x = x
        return x


class Xorshift128(Gen):
    name = "xorshift128"

    def __init__(self, seed):
        sm = SplitMix64(seed)
        self.s = [sm.next64() & M32 or 1 for _ in range(4)]

    def next(self):
        x, y, z, w = self.s
        t = x ^ ((x << 11) & M32)
        w2 = (w ^ (w >> 19)) ^ (t ^ (t >> 8))
        self.s = [y, z, w, w2]
        return w2


class SplitMix64(Gen):
    name = "SplitMix64"

    def __init__(self, seed):
        self.x = seed & M64
        self.buf = []

    def next64(self):
        self.x = (self.x + 0x9E3779B97F4A7C15) & M64
        z = self.x
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
        return z ^ (z >> 31)

    def next(self):
        if not self.buf:
            v = self.next64()
            self.buf = [v & M32, v >> 32]
        return self.buf.pop()


def _rotl(x, k):
    return ((x << k) | (x >> (64 - k))) & M64


class Xoshiro256ss(Gen):
    name = "xoshiro256**"

    def __init__(self, seed, state=None):
        if state is None:
            sm = SplitMix64(seed)
            state = [sm.next64() for _ in range(4)]
        self.s = list(state)
        self.buf = []

    def next64(self):
        s = self.s
        result = (_rotl((s[1] * 5) & M64, 7) * 9) & M64
        t = (s[1] << 17) & M64
        s[2] ^= s[0]
        s[3] ^= s[1]
        s[1] ^= s[2]
        s[0] ^= s[3]
        s[2] ^= t
        s[3] = _rotl(s[3], 45)
        return result

    def next(self):
        if not self.buf:
            v = self.next64()
            self.buf = [v & M32, v >> 32]
        return self.buf.pop()


class Buffered(Gen):
    """Générateur alimenté par blocs d'octets ou de mots 64 bits (numpy, crypto)."""

    def __init__(self, block_fn: Callable[[], list[int]], name: str):
        self.block_fn = block_fn
        self.buf: list[int] = []
        self.name = name

    def next(self):
        if not self.buf:
            self.buf = self.block_fn()[::-1]
        return self.buf.pop()


def mt19937(seed):
    r = random.Random(seed)
    return Buffered(lambda: [r.getrandbits(32) for _ in range(1024)], "MT19937")


def _np_bitgen(bg, name):
    def block():
        raw = bg.random_raw(512)
        out = []
        for v in raw.tolist():
            out += [v & M32, v >> 32]
        return out
    return Buffered(block, name)


def pcg64(seed):
    return _np_bitgen(np.random.PCG64(seed), "PCG64")


def philox(seed):
    return _np_bitgen(np.random.Philox(seed), "Philox4x64")


def chacha20(seed):
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms
    key = hashlib.sha256(b"chacha-key-" + str(seed).encode()).digest()
    enc = Cipher(algorithms.ChaCha20(key, b"\x00" * 16), mode=None).encryptor()

    def block():
        data = enc.update(b"\x00" * 4096)
        return list(struct.unpack("<1024I", data))
    return Buffered(block, "ChaCha20 (CSPRNG)")


def sha256_ctr(seed):
    state = {"ctr": 0}
    key = str(seed).encode()

    def block():
        out = []
        for _ in range(64):
            d = hashlib.sha256(key + state["ctr"].to_bytes(16, "big")).digest()
            state["ctr"] += 1
            out += list(struct.unpack(">8I", d))
        return out
    return Buffered(block, "SHA-256 CTR (DRBG)")


# ------------------------------------------------------------------ algorithmes de tirage
def _randbelow(g: Gen, n: int) -> int:
    kb = (n - 1).bit_length()
    while True:
        v = g.next() >> (g.bits - kb)
        if v < n:
            return v


def draw_mod(g: Gen, k=5):
    balls = []
    while len(balls) < k:
        v = g.next() % 49 + 1
        if v not in balls:
            balls.append(v)
    return balls, g.next() % 10 + 1


def draw_float(g: Gen, k=5):
    balls = []
    while len(balls) < k:
        v = (g.next() * 49 >> g.bits) + 1
        if v not in balls:
            balls.append(v)
    return balls, (g.next() * 10 >> g.bits) + 1


def draw_reject(g: Gen, k=5):
    balls = []
    while len(balls) < k:
        v = _randbelow(g, 49) + 1
        if v not in balls:
            balls.append(v)
    return balls, _randbelow(g, 10) + 1


def draw_fy_mod(g: Gen, k=5):
    """Fisher-Yates avec indices par modulo (biaisé, sans rejet) : 6 appels par tirage exactement."""
    arr = list(range(1, 50))
    for i in range(k):
        j = i + g.next() % (49 - i)
        arr[i], arr[j] = arr[j], arr[i]
    return arr[:k], g.next() % 10 + 1


def draw_fy(g: Gen, k=5):
    arr = list(range(1, 50))
    for i in range(k):
        j = i + _randbelow(g, 49 - i)
        arr[i], arr[j] = arr[j], arr[i]
    return arr[:k], _randbelow(g, 10) + 1


# ------------------------------------------------------------------ catalogue
@dataclass
class ZooEntry:
    key: str
    label: str
    family: str
    expectation: str
    make: Callable[[int, int, np.ndarray | None], tuple[np.ndarray, np.ndarray]]


def _seq_entry(gen_fn, drawer):
    def make(n, seed, dates=None):
        g = gen_fn(seed)
        B = np.empty((n, 5), dtype=np.int64)
        H = np.empty(n, dtype=np.int64)
        for t in range(n):
            b, h = drawer(g)
            B[t] = b
            H[t] = h
        return B, H
    return make


def _python_sample(n, seed, dates=None):
    r = random.Random(seed)
    B = np.array([r.sample(range(1, 50), 5) for _ in range(n)], dtype=np.int64)
    H = np.array([r.randint(1, 10) for _ in range(n)], dtype=np.int64)
    return B, H


def _numpy_choice(n, seed, dates=None):
    rng = np.random.Generator(np.random.PCG64(seed))
    B = np.array([rng.choice(np.arange(1, 50), 5, replace=False) for _ in range(n)], dtype=np.int64)
    H = rng.integers(1, 11, size=n)
    return B, H


def _reseed16(n, seed, dates=None):
    master = random.Random(seed)
    B = np.empty((n, 5), dtype=np.int64)
    H = np.empty(n, dtype=np.int64)
    for t in range(n):
        r = random.Random(master.getrandbits(16))
        B[t] = r.sample(range(1, 50), 5)
        H[t] = r.randint(1, 10)
    return B, H


def _reseed_date(n, seed, dates=None):
    """Graine = date du tirage (AAAAMMJJ) : statistiquement parfait, totalement prévisible."""
    if dates is None:
        dates = np.arange(n) + 20081006
    B = np.empty((n, 5), dtype=np.int64)
    H = np.empty(n, dtype=np.int64)
    for t in range(n):
        r = random.Random(int(dates[t]) + 7919 * seed)
        B[t] = r.sample(range(1, 50), 5)
        H[t] = r.randint(1, 10)
    return B, H


def _weighted(eps: float, pattern: str):
    def make(n, seed, dates=None):
        rng = np.random.default_rng(seed)
        idx = np.arange(49)
        if pattern == "moitie":
            s = np.where(np.random.default_rng(12345).permutation(49) < 24, -1.0, 1.0)
        elif pattern == "lineaire":
            s = (idx - 24) / 24.0
        else:   # une boule plus lourde
            s = np.zeros(49)
            s[6] = 1.0
        w = 1.0 + eps * s
        avail = np.ones((n, 49))
        B = np.empty((n, 5), dtype=np.int64)
        for j in range(5):
            p = avail * w
            c = np.cumsum(p, axis=1)
            u = rng.random(n) * c[:, -1]
            pick = (c < u[:, None]).sum(1)
            B[:, j] = pick + 1
            avail[np.arange(n), pick] = 0
        H = rng.integers(1, 11, size=n)
        return B, H
    return make


def catalogue() -> list[ZooEntry]:
    E = ZooEntry
    return [
        E("ideal", "Modèle nul (PCG64, Fisher-Yates vectorisé)", "contrôle", "non détecté",
          lambda n, s, d=None: _ideal(n, s)),
        E("chacha_fy", "ChaCha20 + Fisher-Yates", "CSPRNG", "non détecté", _seq_entry(chacha20, draw_fy)),
        E("sha256_rej", "SHA-256 CTR + rejet", "CSPRNG/DRBG", "non détecté", _seq_entry(sha256_ctr, draw_reject)),
        E("mt_sample", "MT19937 + random.sample (Python)", "PRNG F2-linéaire", "non détecté", _python_sample),
        E("pcg_choice", "PCG64 + Generator.choice (numpy)", "PRNG (LCG permuté)", "non détecté", _numpy_choice),
        E("xoshiro_fy", "xoshiro256** + Fisher-Yates", "PRNG F2-linéaire brouillé", "non détecté",
          _seq_entry(lambda s: Xoshiro256ss(s), draw_fy)),
        E("philox_float", "Philox4x64 + échelle flottante", "PRNG à compteur", "non détecté",
          _seq_entry(philox, draw_float)),
        E("minstd_float", "MINSTD + échelle flottante", "LCG premier", "non détecté", _seq_entry(minstd, draw_float)),
        E("msvc_mod", "rand() MSVC + modulo", "LCG 2^32 tronqué", "biais modulo infime",
          _seq_entry(msvc_rand, draw_mod)),
        E("xorshift128_mod", "xorshift128 + modulo", "PRNG F2-linéaire", "complexité linéaire",
          _seq_entry(lambda s: Xorshift128(s), draw_mod)),
        E("xorshift32_mod", "xorshift32 + modulo", "PRNG F2-linéaire", "complexité linéaire",
          _seq_entry(lambda s: Xorshift32(s), draw_mod)),
        E("lcg32_mod", "LCG32 état complet + modulo", "LCG 2^32", "bits faibles périodiques",
          _seq_entry(lcg32_nr, draw_mod)),
        E("xorshift32_fymod", "xorshift32 + Fisher-Yates modulo (sans rejet)", "PRNG F2-linéaire",
          "complexité linéaire <= 32", _seq_entry(lambda s: Xorshift32(s), draw_fy_mod)),
        E("lcg32_fymod", "LCG32 état complet + Fisher-Yates modulo", "LCG 2^32", "parité de Chance figée",
          _seq_entry(lcg32_nr, draw_fy_mod)),
        E("lcg16_mod", "LCG16 + modulo", "LCG minuscule", "période courte",
          _seq_entry(lcg16, draw_mod)),
        E("randu_float", "RANDU + échelle flottante", "LCG défectueux", "réseau 3D (15 plans)",
          _seq_entry(lambda s: randu(2 * s + 1), draw_float)),   # graines impaires distinctes
        E("mt_reseed16", "MT19937 réinitialisé à chaque tirage (graine 16 bits)", "graine faible",
          "collisions", _reseed16),
        E("mt_reseed_date", "MT19937 réinitialisé avec la date (AAAAMMJJ)", "graine prévisible",
          "invisible statistiquement", _reseed_date),
        E("bias_half_2", "Boules pondérées ±2 % (24 vs 25 boules)", "biais physique", "?", _weighted(0.02, "moitie")),
        E("bias_half_5", "Boules pondérées ±5 %", "biais physique", "?", _weighted(0.05, "moitie")),
        E("bias_half_10", "Boules pondérées ±10 %", "biais physique", "?", _weighted(0.10, "moitie")),
        E("bias_linear_10", "Poids linéaire en fonction du numéro (±10 %)", "biais physique", "?",
          _weighted(0.10, "lineaire")),
        E("bias_one_20", "Une boule 20 % plus « probable »", "biais physique", "?", _weighted(0.20, "une")),
    ]


def _ideal(n, seed):
    from .nullmodel import Shape, simulate
    d = simulate(np.random.default_rng(seed), Shape(n, 5, False, True, True))
    return d.balls, d.chance
