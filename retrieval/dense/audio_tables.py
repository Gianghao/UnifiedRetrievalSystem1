"""Slide tables for the audio-robustness runs. Scores come from Ngan's eval/score.py (imported, not re-implemented).

python audio_tables.py > ../../results/quan/tables.md
"""

import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

DENSE = Path(__file__).resolve().parent
REPO = DENSE.parents[1]
sys.path.insert(0, str(REPO / "eval"))
import score  # noqa: E402  the one scorer

QUESTIONS = REPO / "eval" / "questions" / "questions_v1_draft.jsonl"
CONDS = ["C0", "C1", "C2", "C3", "C4", "C5"]


def syl(t):
    return re.sub(r"[^\w\s]", " ", unicodedata.normalize("NFC", t).lower()).split()


def edits(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def wer_table():
    """{(cond, asr): corpus WER over all clips}, Tai's rule: lowercase, no punctuation, syllables."""
    ref = {m["source_id"]: syl(m["reference_text"])
           for m in json.loads((DENSE / "data" / "vv34_manifest.json").read_text(encoding="utf-8"))}
    err, tot = defaultdict(int), defaultdict(int)
    for f in (REPO / "results" / "tai" / "runs").glob("*/*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        key = (d["condition"], f.stem.split("_", 2)[2])
        r = ref[d["source_id"]]
        err[key] += edits(r, syl(" ".join(s["text"] for s in d["segments"])))
        tot[key] += len(r)
    return {k: err[k] / tot[k] for k in err}


def main():
    questions = score.read_jsonl(QUESTIONS)
    runs = {}
    for p in sorted((REPO / "results" / "quan").glob("*.jsonl")) + sorted((REPO / "results" / "ngan").glob("*.jsonl")):
        s = score.score_run(questions, str(p))
        cond, asr, method = p.stem.split("_", 2)
        runs[(cond, asr, method)] = s
    wer = wer_table()
    asrs = sorted({a for _c, a in wer})
    methods = sorted({m for _c, _a, m in runs if m.startswith("dense_")})
    n = next(iter(runs.values()))["n_answerable"]

    print(f"Scored with eval/score.py on {QUESTIONS.name}: {n} answerable questions (1 question = {100 / n:.1f} points).\n")
    print("## WER by condition and ASR model (syllables, all 20 clips)\n")
    print("| ASR | " + " | ".join(CONDS) + " |\n|---|" + "---|" * len(CONDS))
    for a in sorted(asrs, key=lambda a: wer[("C0", a)]):
        print(f"| {a} | " + " | ".join(f"{wer[(c, a)]:.2f}" for c in CONDS) + " |")

    def cell(c, a, m):
        s = runs.get((c, a, m))
        return f"{s['hits_at_10']}/{n} · {s['mrr_at_10']:.2f}" if s else "–"

    for a in sorted(asrs, key=lambda a: wer[("C0", a)]):
        print(f"\n## {a}: hits@10 · MRR@10\n")
        print("| Model | perfect text | " + " | ".join(CONDS) + " | C0→C5 |\n|---|---|" + "---|" * (len(CONDS) + 1))
        for m in methods + ["bm25_folded", "bm25_accented"]:
            row = [cell("C0", "perfect", m)] + [cell(c, a, m) for c in CONDS]
            c0, c5 = runs.get(("C0", a, m)), runs.get(("C5", a, m))
            drop = f"−{c0['hits_at_10'] - c5['hits_at_10']}" if c0 and c5 else "–"
            print(f"| {m} | " + " | ".join(row) + f" | {drop} |")

    print("\n## Robustness: hits@10 averaged over the 5 ASR models\n")
    print("| Model | " + " | ".join(CONDS) + " | C0→C5 drop |\n|---|" + "---|" * (len(CONDS) + 1))
    for m in methods:
        avg = [sum(runs[(c, a, m)]["hits_at_10"] for a in asrs) / len(asrs) for c in CONDS]
        print(f"| {m} | " + " | ".join(f"{x:.1f}" for x in avg) + f" | −{avg[0] - avg[-1]:.1f} |")

    print("\n## Candidate recall@50 and citation (top-1, given a hit), averaged over ASR models\n")
    print("| Model | cR@50 C0 | cR@50 C5 | cite C0 | cite C5 |\n|---|---|---|---|---|")
    for m in methods:
        f = lambda c, k: sum(runs[(c, a, m)][k] or 0 for a in asrs) / len(asrs)
        print(f"| {m} | {f('C0', 'candidate_recall_at_50'):.2f} | {f('C5', 'candidate_recall_at_50'):.2f} | "
              f"{f('C0', 'citation_acc_top1_given_hit'):.2f} | {f('C5', 'citation_acc_top1_given_hit'):.2f} |")

    print("\n## Hits@10 by fact type, C0 vs C5, averaged over ASR models\n")
    types = sorted({t for s in runs.values() for t in s["recall_at_10_by_fact_type"]}, key=str)
    print("| Model | " + " | ".join(f"{t} C0 / C5" for t in types) + " |\n|---|" + "---|" * len(types))
    for m in methods:
        cells = []
        for t in types:
            def avg(c):
                v = [runs[(c, a, m)]["recall_at_10_by_fact_type"].get(t, "0/0") for a in asrs]
                return sum(int(x.split("/")[0]) for x in v) / len(asrs), v[0].split("/")[1]
            (h0, tot), (h5, _) = avg("C0"), avg("C5")
            cells.append(f"{h0:.1f} / {h5:.1f} (of {tot})")
        print(f"| {m} | " + " | ".join(cells) + " |")

    print("\n## Resources (from .settings.json, C0 whisper-small run)\n")
    print("| Model | query p50 / p95 ms | embed ~60 audio chunks s | chat 10k embed s | peak VRAM GB |\n|---|---|---|---|---|")
    for m in methods:
        st = json.loads((REPO / "results" / "quan" / f"C0_whisper-small_{m}.settings.json").read_text())
        print(f"| {m} | {st['query_p50_ms']} / {st['query_p95_ms']} | {st['embed_audio_s']} | {st['embed_chat_s']} | {st['peak_vram_gb']} |")


if __name__ == "__main__":
    main()
