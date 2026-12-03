NO_RELEVANT = "no relevant chunks: unanswerable query, skip it before scoring"


def recall_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    """Share of the relevant chunks that appear in the top k (duplicates count once)."""
    relevant = set(relevant_ids)
    if not relevant:
        raise ValueError(NO_RELEVANT)

    found = relevant.intersection(retrieved_ids[:k])
    return len(found) / len(relevant)


def reciprocal_rank(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    """1 / rank of the first relevant chunk in the top k, else 0.0."""
    relevant = set(relevant_ids)
    if not relevant:
        raise ValueError(NO_RELEVANT)  # same as recall: 0.0 here would silently lower MRR

    for rank, chunk_id in enumerate(retrieved_ids[:k], start=1):
        if chunk_id in relevant:
            return 1.0 / rank
    return 0.0


# ---------------------------------------------------------------------------
# Practice cases. Run:  python metrics.py
# Before running, work out each answer on paper and compare.
# Each case: (name, retrieved list (best first), correct answers, k, expected recall, expected RR)
# ---------------------------------------------------------------------------
PRACTICE = [
    # Real results from your toy run (runs/toy_top5.jsonl)
    (
        "toy q_001: all 3 answers found, first at rank 1",
        [
            "audio_meeting_t0312_c00",
            "pdf_robot_p05_c00",
            "video_vi_demo_t0120_c00",
            "video_demo_t0015_c00",
            "pdf_robot_p05_c01",
        ],
        {"audio_meeting_t0312_c00", "pdf_robot_p05_c00", "pdf_robot_p05_c01"},
        5,
        1.0,
        1.0,
    ),
    (
        "toy q_002: found 1 of 2 answers",
        [
            "msg_navigation_c00",
            "pdf_robot_p05_c00",
            "msg_firmware_c00",
            "audio_meeting_t0312_c00",
            "video_demo_t0098_c00",
        ],
        {"msg_navigation_c00", "audio_meeting_t0455_c00"},
        5,
        0.5,
        1.0,
    ),
    (
        "toy q_009: the answer is at rank 2",
        [
            "video_demo_t0140_c00",
            "pdf_robot_p06_c00",
            "video_demo_t0098_c00",
            "pdf_robot_p05_c00",
            "audio_meeting_t0312_c00",
        ],
        {"pdf_robot_p06_c00"},
        5,
        1.0,
        0.5,
    ),
    # Small hand-made cases
    (
        "found 2 of 3, first hit at rank 2",
        ["x", "B", "y", "A", "z"],
        {"A", "B", "C"},
        5,
        2 / 3,
        0.5,
    ),
    ("nothing found", ["x", "y", "z"], {"A"}, 5, 0.0, 0.0),
    ("answer at rank 4, but k=3 cuts it", ["x", "y", "z", "A"], {"A"}, 3, 0.0, 0.0),
    ("same list with k=4: now it counts", ["x", "y", "z", "A"], {"A"}, 4, 1.0, 0.25),
    ("duplicate result counts once", ["A", "A"], {"A", "B"}, 5, 0.5, 1.0),
    ("k bigger than the list: no crash", ["A"], {"A"}, 10, 1.0, 1.0),
]


if __name__ == "__main__":
    import math

    passed = 0
    for name, retrieved, relevant, k, exp_rec, exp_rr in PRACTICE:
        try:
            rec = recall_at_k(retrieved, relevant, k)
            rr = reciprocal_rank(retrieved, relevant, k)
            ok = (
                rec is not None
                and rr is not None
                and math.isclose(rec, exp_rec)
                and math.isclose(rr, exp_rr)
            )
            got = f"got recall={rec}, rr={rr}"
        except Exception as e:  # an unfinished function shouldn't stop the other cases
            ok, got = False, f"crashed: {type(e).__name__}: {e}"
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            print(f"      expected recall={exp_rec:.3f}, rr={exp_rr:.3f}; {got}")

    # Unanswerable question: no correct answers exist, so both should refuse (raise ValueError).
    for fn in (recall_at_k, reciprocal_rank):
        try:
            fn(["A"], set(), 5)
            print(
                f"FAIL  {fn.__name__} with no correct answers: should raise ValueError, but returned"
            )
        except ValueError:
            print(f"PASS  {fn.__name__} with no correct answers raises ValueError")
            passed += 1
        except Exception as e:
            print(
                f"FAIL  {fn.__name__} with no correct answers: raised {type(e).__name__}, expected ValueError"
            )

    print(f"\n{passed}/{len(PRACTICE) + 2} passed")
