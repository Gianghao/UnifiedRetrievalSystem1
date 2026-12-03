"""Step 2: first real embeddings with BGE-M3 (project-note §3, §5).

Embeds a few sentences, checks shape and length, prints a similarity table,
then tries a paraphrase, an exact-code and a cross-lingual query.
"""
import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_ID = "BAAI/bge-m3"
# Exact Hugging Face commit, so this run can be repeated with identical weights.
MODEL_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"

SENTENCES = [
    "The robot uses differential drive.",                       # 0 robot movement
    "The robot moves using two independent motors.",            # 1 robot movement (paraphrase of 0)
    "Robot movement is controlled by ROS 2 Humble.",            # 2 robot + exact version name
    "Error ERR_4021 means the left motor driver overheated.",   # 3 exact code (NOT the queried one)
    "The battery lasts about three hours per charge.",          # 4 robot, different topic
    "Robot di chuyển bằng hai bánh xe được điều khiển riêng.",  # 5 Vietnamese: robot moves with two separately driven wheels
    "Simmer the tomato sauce for twenty minutes.",              # 6 unrelated (cooking)
    "It will rain heavily in Hanoi tomorrow.",                  # 7 unrelated (weather)
]

QUERIES = {
    "paraphrase": "How does the robot move?",
    "exact code": "What causes ERR_4012?",  # corpus only has ERR_4021: a lookalike, not a match
    "cross-lingual (vi)": "Pin của robot dùng được bao lâu?",  # "How long does the robot's battery last?"
}


def main():
    # Load the model. The first run downloads ~2.3 GB into the Hugging Face cache
    # (outside the repo); later runs load it from disk.
    # revision= pins the exact model files; device="cuda" runs it on the GPU.
    model = SentenceTransformer(MODEL_ID, revision=MODEL_REVISION, device="cuda")

    # --- Part 1: turn text into vectors -------------------------------------
    # encode() takes a list of strings and returns a numpy array with one row
    # per sentence. normalize_embeddings=True scales every row to length 1
    # (the normalise() function from Step 1, done for us).
    vecs = model.encode(SENTENCES, normalize_embeddings=True)

    # axis=1 means "compute the length of each ROW", giving one length per sentence.
    lengths = np.linalg.norm(vecs, axis=1)
    print("shape:", vecs.shape)  # (8, 1024): 8 sentences x 1,024 numbers each
    print("lengths:", np.round(lengths, 4))  # all 1.0 because we normalised

    # Self-checks: right shape, and every vector has length 1 (allowing tiny
    # rounding error, atol=0.001).
    assert vecs.shape == (len(SENTENCES), 1024)
    assert np.allclose(lengths, 1.0, atol=1e-3)

    # --- Part 2: compare every sentence with every other ---------------------
    # `@` is matrix multiplication. vecs is (8, 1024) and vecs.T (transposed)
    # is (1024, 8), so the result is (8, 8): cell [i][j] is dot(sentence i,
    # sentence j). Because all vectors have length 1, each dot product IS the
    # cosine similarity (Step 1, part 3). So this one line does 64 cosines.
    sims = vecs @ vecs.T
    print("\nSimilarity table (rows/cols = sentence index):")
    # Header row: column numbers, each right-aligned in 5 characters ({j:>5}).
    print("     " + " ".join(f"{j:>5}" for j in range(len(SENTENCES))))
    for i, row in enumerate(sims):
        # {s:5.2f} prints each score with 2 decimals. The diagonal is 1.00
        # because every sentence is identical to itself.
        print(f"{i:>3}  " + " ".join(f"{s:5.2f}" for s in row))

    # --- Part 3: search, the core of dense retrieval -------------------------
    # For each test query: embed it with the SAME model and settings as the
    # sentences (rule from project-note §3), score it against every sentence,
    # and print the sentences best-first.
    for kind, query in QUERIES.items():
        # encode() expects a list, so wrap the query in [ ]; [0] takes the single
        # row back out, giving a vector of shape (1024,).
        q = model.encode([query], normalize_embeddings=True)[0]

        # (8, 1024) @ (1024,) -> (8,): one score per sentence. Again dot == cosine.
        scores = vecs @ q
        print(f"\n[{kind}] {query}")

        # np.argsort returns the INDEXES that would sort the array, smallest
        # first. Negating the scores makes it largest first, so best match first.
        # This is exactly "top-k" retrieval, here with k = all sentences.
        for i in np.argsort(-scores):
            print(f"  {scores[i]:.3f}  [{i}] {SENTENCES[i]}")

    # What to look for in the output (see notes/log.md):
    # - paraphrase: the robot-movement sentences rank top despite different words.
    # - exact code: ERR_4021 ranks top for an ERR_4012 query. Dense retrieval sees
    #   "similar-looking", not "exactly equal". This is where BM25 does better.
    # - cross-lingual: a Vietnamese question finds the English battery sentence.
    # - unrelated sentences still score ~0.3-0.4, so a score is only useful for
    #   ranking, never as "% relevant".


# Runs main() only when started directly: python first_embeddings.py
if __name__ == "__main__":
    main()
