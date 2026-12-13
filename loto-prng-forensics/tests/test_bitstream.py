"""Vérification des tests NIST SP 800-22 sur les exemples numériques de la publication.

Suite de référence : les 100 premiers bits du développement binaire de pi
(utilisés par la publication pour plusieurs exemples), reconstruits à partir des
chiffres hexadécimaux de pi pour éviter toute faute de frappe.
"""
import numpy as np
import pytest

from lotoforensics import bitstream as bs

PI_HEX = "3243F6A8885A308D313198A2E0370734"


def pi_bits(n=100):
    bits = "".join(f"{int(c, 16):04b}" for c in PI_HEX)
    bits = bits[2:]          # '0011' -> on garde '11' pour la partie entière 3
    return np.array([int(b) for b in bits[:n]], dtype=np.int8)


def seq(s):
    return np.array([int(c) for c in s], dtype=np.int8)


EPS = pi_bits()


def test_pi_prefix():
    assert "".join(map(str, EPS[:20])) == "11001001000011111101"


@pytest.mark.parametrize("fn,expected", [
    (lambda: bs.monobit(EPS), 0.109599),
    (lambda: bs.block_frequency(EPS, 10), 0.706438),
    (lambda: bs.runs(EPS), 0.500798),
    (lambda: bs.cumulative_sums(EPS, False), 0.219194),
    (lambda: bs.cumulative_sums(EPS, True), 0.114866),
    (lambda: bs.approximate_entropy(EPS, 2), 0.235301),
])
def test_nist_pi_examples(fn, expected):
    assert fn() == pytest.approx(expected, abs=2e-6)


def test_serial_example():
    p1, p2 = bs.serial(seq("0011011101"), 3)
    assert p1 == pytest.approx(0.808792, abs=2e-6)
    assert p2 == pytest.approx(0.670320, abs=2e-6)


def test_apen_example():
    assert bs.approximate_entropy(seq("0100110101"), 3) == pytest.approx(0.261961, abs=2e-6)


def test_longest_run_example():
    e = seq("11001100000101010110110001001100111000000000001001001101010100010001001111"
            "010110100000001101011111001100111001101101100010110010")
    # la publication donne 0.180598 avec des probabilités arrondies à 4 décimales
    assert bs.longest_run(e) == pytest.approx(0.1806, abs=2e-4)


def test_berlekamp_massey():
    assert bs.berlekamp_massey(seq("1101011110001")) == 4
    # suite d'un LFSR de longueur 5 (x^5 + x^2 + 1) : complexité exactement 5
    state = [1, 0, 0, 1, 1]
    out = []
    for _ in range(200):
        out.append(state[0])
        state = state[1:] + [state[0] ^ state[2]]
    assert bs.berlekamp_massey(out) == 5


def test_gf2_rank():
    assert bs.gf2_rank([0b100, 0b010, 0b001], 3) == 3
    assert bs.gf2_rank([0b110, 0b011, 0b101], 3) == 2


def test_bits_uniform_under_h0():
    rng = np.random.default_rng(3)
    from lotoforensics.nullmodel import Shape, simulate
    d = simulate(rng, Shape(3000, 5, False, True, True))
    U, M = bs.draw_integers(d.balls, chance=d.chance)
    assert M == 1906884 * 120 * 10
    bits, b, acc = bs.to_bits(U, M)
    assert b == 31 and 0.9 < acc < 0.97
    assert abs(bits.mean() - 0.5) < 0.01


def e_bits(nbits=1_000_000):
    """Développement binaire de e (partie entière '10' incluse, comme le fichier NIST data.e)."""
    def split(a, b):
        if b - a == 1:
            return 1, b
        m = (a + b) // 2
        p1, q1 = split(a, m)
        p2, q2 = split(m, b)
        return p1 * q2 + p2, q1 * q2
    P, Q = split(0, 80000)
    s = bin(((P + Q) << (nbits + 2)) // Q)[2:][:nbits]
    return (np.frombuffer(s.encode(), dtype=np.uint8) - 48).astype(np.int8)


def test_nist_reference_e():
    """Valeurs de référence NIST SP 800-22 (annexe B) pour le million de bits de e.

    Remarque : l'exemple à 100 bits de la section DFT de la publication n'est pas
    reproductible avec l'algorithme publié (N1 = 48 et non 46) ; la valeur de
    référence sur e, elle, est reproduite exactement.
    """
    e = e_bits()
    assert bs.monobit(e) == pytest.approx(0.953749, abs=2e-6)
    assert bs.block_frequency(e, 100) == pytest.approx(0.619340, abs=2e-6)
    assert bs.runs(e) == pytest.approx(0.561917, abs=2e-6)
    assert bs.longest_run(e) == pytest.approx(0.718945, abs=2e-6)
    assert bs.matrix_rank_test(e) == pytest.approx(0.306156, abs=2e-6)
    assert bs.dft_spectral(e) == pytest.approx(0.847187, abs=2e-6)
    assert bs.cumulative_sums(e, False) == pytest.approx(0.669887, abs=2e-6)
    assert bs.cumulative_sums(e, True) == pytest.approx(0.724266, abs=2e-6)
    p1, p2 = bs.serial(e, 16)
    assert p1 == pytest.approx(0.766182, abs=2e-6) and p2 == pytest.approx(0.462921, abs=2e-6)
    assert bs.approximate_entropy(e, 10) == pytest.approx(0.700073, abs=2e-6)
    # constantes de classes arrondies différemment dans l'implémentation NIST
    assert bs.linear_complexity_block(e, 500) == pytest.approx(0.826335, abs=5e-4)
