"""Retrieval + duplicate-work benchmark over the ORI registries.

Compares two retrievers (BM25 keyword vs TF-IDF cosine "semantic-lite") on a
fixed eval set with author-determined ground truth. Reports:
  * hit-rate@k  (fraction of questions with >=1 ground-truth record in top-k)
  * recall@k    (mean fraction of a question's ground-truth records in top-k)
  * duplicate-detection hit-rate@k (same, restricted to the 'proposed experiment'
    questions -- does retrieval surface the prior OBRI work?)

Writes ori/benchmark/results.json and prints a table. Honest by construction:
if semantic does not beat keyword on this tiny set, the numbers say so.

Run:  .venv/bin/python -m ori.benchmark.run_benchmark
"""

from __future__ import annotations

import json
import os

from ori.benchmark.retrieval import (BM25Retriever, TfidfRetriever, load_corpus,
                                      rank)

HERE = os.path.dirname(os.path.abspath(__file__))
EVAL = os.path.join(HERE, "eval_set.json")
OUT = os.path.join(HERE, "results.json")
KS = (1, 3, 5)


def evaluate(retriever, ids, questions, ks=KS):
    per_q = []
    for q in questions:
        gt = set(q["ground_truth"])
        ranked = [rid for rid, _ in rank(retriever, q["question"], ids)]
        rr = {}
        for k in ks:
            topk = set(ranked[:k])
            hit = len(gt & topk) > 0
            recall = len(gt & topk) / len(gt) if gt else 0.0
            rr[k] = {"hit": hit, "recall": recall}
        # rank of the first ground-truth record (1-indexed), or None
        first = next((i + 1 for i, rid in enumerate(ranked) if rid in gt), None)
        per_q.append({"qid": q["qid"], "type": q["type"],
                      "first_gt_rank": first, "by_k": rr,
                      "top5": ranked[:5]})
    return per_q


def aggregate(per_q, ks=KS, subset=None):
    rows = [p for p in per_q if subset is None or p["type"] == subset]
    n = len(rows)
    agg = {}
    for k in ks:
        hit = sum(1 for p in rows if p["by_k"][k]["hit"]) / n if n else 0.0
        rec = sum(p["by_k"][k]["recall"] for p in rows) / n if n else 0.0
        agg[k] = {"hit_rate": round(hit, 3), "recall": round(rec, 3)}
    mrr = sum((1.0 / p["first_gt_rank"]) for p in rows if p["first_gt_rank"]) / n \
        if n else 0.0
    agg["mrr"] = round(mrr, 3)
    agg["n"] = n
    return agg


def main():
    ids, docs, meta = load_corpus()
    eval_set = json.load(open(EVAL))
    questions = eval_set["questions"]

    retrievers = {"bm25_keyword": BM25Retriever(docs),
                  "tfidf_semantic": TfidfRetriever(docs)}

    results = {"corpus_size": len(ids),
               "n_questions": len(questions),
               "n_duplicate_detection": sum(1 for q in questions
                                            if q["type"] == "duplicate_detection"),
               "retrievers": {}}

    for name, r in retrievers.items():
        per_q = evaluate(r, ids, questions)
        results["retrievers"][name] = {
            "overall": aggregate(per_q),
            "duplicate_detection": aggregate(per_q, subset="duplicate_detection"),
            "lookup": aggregate(per_q, subset="lookup"),
            "per_question": per_q,
        }

    with open(OUT, "w") as f:
        json.dump(results, f, indent=2)

    # pretty print
    print(f"corpus={len(ids)} records, {len(questions)} questions "
          f"({results['n_duplicate_detection']} duplicate-detection)\n")
    hdr = f"{'retriever':<18}" + "".join(f"  hit@{k}  rec@{k}" for k in KS) + "   MRR"
    print(hdr)
    print("-" * len(hdr))
    for name in retrievers:
        o = results["retrievers"][name]["overall"]
        line = f"{name:<18}"
        for k in KS:
            line += f"  {o[k]['hit_rate']:.2f}   {o[k]['recall']:.2f} "
        line += f"  {o['mrr']:.2f}"
        print(line)
    print("\nDUPLICATE-DETECTION subset:")
    for name in retrievers:
        d = results["retrievers"][name]["duplicate_detection"]
        print(f"  {name:<18} hit@1={d[1]['hit_rate']:.2f} hit@3={d[3]['hit_rate']:.2f} "
              f"hit@5={d[5]['hit_rate']:.2f}  recall@5={d[5]['recall']:.2f}  (n={d['n']})")
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
