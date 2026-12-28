from fractions import Fraction

from hypothesis import given, settings, strategies as st

from dedup.core import clusters, jdist, merge, normalize, render, shingles, units

sets = st.frozensets(st.integers(0, 8))
words = st.sampled_from(["dữ", "liệu", "Dữ", "văn", "bản", "a", "b"])
paragraph = st.lists(words, max_size=5).map(" ".join)
document = st.lists(paragraph, max_size=5).map("\n".join)
corpus = st.lists(document, max_size=6)
theta = st.fractions(0, 1)


@given(sets, sets, sets)
@settings(max_examples=500)
def test_metric(a, b, c):
    assert 0 <= jdist(a, b) <= 1
    assert (jdist(a, b) == 0) == (a == b)
    assert jdist(a, b) == jdist(b, a)
    assert jdist(a, c) <= jdist(a, b) + jdist(b, c)


@given(st.text())
def test_normalize_idempotent(t):
    assert normalize(normalize(t)) == normalize(t)


@given(corpus, theta)
def test_clusters_partition_and_contain_near_pairs(docs, t):
    cs = clusters(docs, t)
    assert sorted(i for c in cs for i in c) == list(range(len(docs)))
    label = {i: n for n, c in enumerate(cs) for i in c}
    for i, x in enumerate(docs):
        for j, y in enumerate(docs):
            if jdist(shingles(x), shingles(y)) <= t:
                assert label[i] == label[j]


@given(st.data(), corpus, theta)
def test_clusters_order_independent(data, docs, t):
    shuffled = data.draw(st.permutations(docs))

    def canon(ds):
        return sorted(sorted(ds[i] for i in c) for c in clusters(ds, t))

    assert canon(docs) == canon(shuffled)


@given(document, document, document)
def test_merge_semilattice(x, y, z):
    a, b, c = units(x), units(y), units(z)
    assert merge(a, b) == merge(b, a)
    assert merge(merge(a, b), c) == merge(a, merge(b, c))
    assert merge(a, a) == a


@given(document, document)
def test_merge_keeps_every_paragraph_once(x, y):
    m = merge(units(x), units(y))
    lines = [normalize(p) for p in render(m).split("\n") if p]
    assert sorted(lines) == sorted(set(units(x)) | set(units(y)))
