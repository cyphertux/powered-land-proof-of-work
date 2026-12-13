"""Valeurs de référence des générateurs du zoo (définitions publiées)."""
import numpy as np

from lotoforensics import prng_zoo as z


def take(g, n):
    return [g.next() for _ in range(n)]


def test_minstd_park_miller():
    g = z.minstd(1)
    assert take(g, 5) == [16807, 282475249, 1622650073, 984943658, 1144108930]
    g = z.minstd(1)
    for _ in range(9999):
        g.next()
    assert g.next() == 1043618065          # contrôle classique de Park et Miller (1988)


def test_randu():
    assert take(z.randu(1), 5) == [65539, 393225, 1769499, 7077969, 26542323]
    # structure en plans : 9 x_n - 6 x_{n+1} + x_{n+2} = 0 mod 2^31
    x = take(z.randu(12345), 100)
    assert all((9 * a - 6 * b + c) % 2 ** 31 == 0 for a, b, c in zip(x, x[1:], x[2:]))


def test_msvc_rand():
    assert take(z.msvc_rand(1), 5) == [41, 18467, 6334, 26500, 19169]


def test_xorshift32_marsaglia():
    assert z.Xorshift32(2463534242).next() == 723471715


def test_xorshift128_marsaglia():
    g = z.Xorshift128(0)
    g.s = [123456789, 362436069, 521288629, 88675123]
    assert g.next() == 3701687786


def test_splitmix64_vigna():
    g = z.SplitMix64(1234567)
    assert [g.next64() for _ in range(3)] == [6457827717110365317, 3203168211198807973, 9817491932198370423]


def test_xoshiro256ss_first_output():
    g = z.Xoshiro256ss(0, state=[1, 2, 3, 4])
    assert g.next64() == 11520


def test_chacha20_rfc7539_block():
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms
    key = bytes(range(32))
    nonce = (1).to_bytes(4, "little") + bytes.fromhex("000000090000004a00000000")
    ks = Cipher(algorithms.ChaCha20(key, nonce), mode=None).encryptor().update(b"\x00" * 64)
    assert ks[:16].hex() == "10f1e7e4d13b5915500fdd1fa32071c4"


def test_drawers_valid():
    for entry in z.catalogue():
        B, H = entry.make(300, 1, None)
        assert B.shape == (300, 5) and H.shape == (300,)
        assert ((B >= 1) & (B <= 49)).all() and ((H >= 1) & (H <= 10)).all()
        assert all(len(set(r)) == 5 for r in B.tolist()), entry.key
