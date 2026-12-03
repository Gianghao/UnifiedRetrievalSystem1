"""Step 1: vectors by hand. Dot product, length, normalisation, cosine (project-note §4).

A vector is just a list of numbers, e.g. [0.6, 0.8]. An embedding model turns
text into such a vector (1,024 numbers for BGE-M3). Retrieval then asks:
"which stored vectors are closest to the question's vector?" This file builds
the four tools used to answer that, using plain numpy and no model.
"""
import numpy as np


def dot(a, b):
    """Dot product: multiply matching numbers, then add them up.

    [0.6, 0.8] . [0.8, 0.6] = 0.6*0.8 + 0.8*0.6 = 0.96
    Bigger = more similar, BUT it also grows when the vectors are longer.
    """
    # np.asarray turns a Python list into a numpy array, so `*` multiplies
    # element by element ([1,2] * [3,4] -> [3,8]) instead of failing on lists.
    # dtype=float avoids integer-only maths. float() returns a plain Python
    # number instead of a numpy scalar, which is easier to print and compare.
    return float(np.sum(np.asarray(a, dtype=float) * np.asarray(b, dtype=float)))


def length(a):
    """Length (norm) of a vector: sqrt(a . a), i.e. Pythagoras in many dimensions.

    length([3, 4]) = sqrt(3*3 + 4*4) = sqrt(25) = 5
    """
    return dot(a, a) ** 0.5  # ** 0.5 is the square root


def normalise(a):
    """Scale a vector to length 1 while keeping its direction.

    [3, 4] / 5 -> [0.6, 0.8], whose length is 1.
    After this, only the DIRECTION of a vector carries information.
    """
    # Dividing a numpy array by a number divides every element by it.
    return np.asarray(a, dtype=float) / length(a)


def cosine(a, b):
    """Cosine similarity: the angle between two vectors, ignoring their length.

    cosine = (a . b) / (|a| * |b|), ranging from -1 (opposite) to 1 (same direction).
    """
    # Brackets matter: divide by BOTH lengths. `x / la * lb` runs left to right
    # as (x / la) * lb, which MULTIPLIES by lb. That bug is invisible on vectors
    # that are already length 1, because multiplying by 1 changes nothing.
    return dot(a, b) / (length(a) * length(b))


def rank(query, docs, score):
    """Return doc names sorted best-first by the given score function.

    `score` is a function passed in (dot or cosine), so the same ranking code
    can be reused to compare the two measures.
    """
    # key=... says "sort each name by its score against the query";
    # reverse=True puts the highest score first.
    return sorted(docs, key=lambda name: score(query, docs[name]), reverse=True)


def main():
    # 1. The note's 2-D example. These vectors are already length 1
    #    (0.6^2 + 0.8^2 = 1), so cosine and dot give the same numbers here.
    q, d1, d2 = [0.6, 0.8], [0.8, 0.6], [0.8, -0.6]
    print("Note example: cosine(q, doc_1) =", round(cosine(q, d1), 4),
          "| cosine(q, doc_2) =", round(cosine(q, d2), 4))
    # Expected: 0.96 (nearly the same direction) and 0.0 (at a right angle, unrelated).

    # 2. Vectors that are NOT normalised: dot and cosine disagree.
    #    b = [10, 10] points 45 degrees away from q but is long (length 14.1).
    #    c = [2, 0.1] points almost exactly along q but is short (length 2.0).
    q = [1, 0]
    docs = {"b": [10, 10], "c": [2, 0.1]}
    for name, v in docs.items():
        print(f"  {name}: dot={dot(q, v):.3f}  cosine={cosine(q, v):.3f}  length={length(v):.3f}")
    print("Unnormalised  -> dot ranks:", rank(q, docs, dot), "| cosine ranks:", rank(q, docs, cosine))
    # dot picks b, because its big length inflates the score.
    # cosine picks c, because its direction is closer to q.

    # 3. Normalise everything: every length is now 1, so
    #    dot = cosine * 1 * 1 = cosine, and both rank the same way.
    #    This is why BGE-M3 vectors are normalised: we can then use the fast
    #    dot product and still get the cosine ranking.
    qn = normalise(q)
    docs_n = {name: normalise(v) for name, v in docs.items()}
    print("Normalised    -> dot ranks:", rank(qn, docs_n, dot), "| cosine ranks:", rank(qn, docs_n, cosine))

    # 4. Self-checks. `assert` stops the program with an error if a check fails.
    #    np.isclose allows tiny floating-point rounding differences.
    a, b = np.array([3.0, -1.5, 2.0]), np.array([0.5, 4.0, -2.0])
    assert np.isclose(dot(a, b), np.dot(a, b))                  # our dot matches numpy's
    assert np.isclose(length(a), np.linalg.norm(a))             # our length matches numpy's
    assert np.isclose(length(normalise(a)), 1.0)                # normalising gives length 1
    assert np.isclose(cosine(a, b), np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))
    assert np.isclose(cosine([0.6, 0.8], [0.8, 0.6]), 0.96)     # the note's numbers
    assert np.isclose(cosine([0.6, 0.8], [0.8, -0.6]), 0.0)
    assert rank(q, docs, dot) != rank(q, docs, cosine)          # unnormalised: they disagree
    assert rank(qn, docs_n, dot) == rank(qn, docs_n, cosine)    # normalised: they agree
    print("All checks passed.")


# Runs main() only when you start this file directly (python vector.py),
# not when another file imports it (import vector).
if __name__ == "__main__":
    main()
