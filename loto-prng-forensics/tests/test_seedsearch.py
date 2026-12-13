"""Valeurs de référence des générateurs utilisés par la recherche de graines.

Les valeurs Java et glibc ont été produites avec les implémentations réelles (JDK `java.util.Random`,
`srand`/`rand` de la glibc) ; celles de MSVC sont la suite publiée de `rand()` après `srand(1)`.
Les tirages de référence suivent la même convention que `seedsearch` : 5 valeurs distinctes de
`x % 49 + 1` (Java : `nextInt(49) + 1`), puis numéro Chance `x % 10 + 1` (Java : `nextInt(10) + 1`).
"""
import numpy as np

from lotoforensics import seedsearch as s

SEEDS = [1, 20190101, 1546369200, 123456789]

JAVA_DRAWS = {1: ([47, 30, 1, 7, 14], 5), 20190101: ([4, 33, 24, 29, 30], 5),
              1546369200: ([30, 32, 27, 6, 43], 10), 123456789: ([30, 8, 42, 11, 5], 5)}
GLIBC_DRAWS = {1: ([16, 40, 38, 6, 30], 6), 20190101: ([15, 37, 44, 39, 22], 9),
               1546369200: ([9, 24, 48, 22, 27], 9), 123456789: ([20, 48, 13, 44, 46], 1)}


def test_java_util_random():
    # new Random(42).nextInt() -> -1170105035, 234785527 (next(32) = 32 bits de poids fort de l'état 48 bits)
    st = (42 ^ s.JAVA_MULT) & s.MASK48
    out = []
    for _ in range(2):
        st = (st * s.JAVA_MULT + 0xB) & s.MASK48
        v = st >> 16
        out.append(v - (1 << 32) if v >= 1 << 31 else v)
    assert out == [-1170105035, 234785527]
    assert s.java_next_int(42, 7, bound=10)[0] == [0, 3, 8, 4, 0, 5, 5]
    for seed in SEEDS:
        assert s.lib_java(seed) == JAVA_DRAWS[seed]


def test_glibc_rand():
    g = s.glibc_stream(1)
    assert [next(g) for _ in range(7)] == [1804289383, 846930886, 1681692777, 1714636915,
                                          1957747793, 424238335, 719885386]
    for seed in SEEDS:
        assert s.lib_glibc(seed) == GLIBC_DRAWS[seed]


def test_msvc_rand():
    assert s._msvc_values(np.array([1]), 7)[0].tolist() == [41, 18467, 6334, 26500, 19169, 15724, 11478]


def test_vectorised_search_matches_scalar():
    """La recherche par fenêtre (vectorisée) doit produire les mêmes tirages que les versions scalaires."""
    seeds = np.array(SEEDS + [0, 2 ** 31 - 1, 1765000000], dtype=np.int64)
    for values, scalar in ((s._msvc_values, s.lib_msvc), (s._java_values, s.lib_java)):
        balls, _, chance, done = s._first_distinct(values(seeds, 60), 5)
        assert done.all()
        for i, seed in enumerate(seeds):
            exp_balls, exp_chance = scalar(int(seed))
            assert balls[i].tolist() == exp_balls
            assert int(chance[i]) == exp_chance
