"""
Milestone 5: a tiny retrieval evaluation.

For each question in samples/hr_handbook_questions.json we know a phrase that
must appear in the chunk that answers it. We run each retrieval mode and check
whether such a chunk is in the top-k results (hit rate @ k). No Claude calls,
so this costs nothing.

Prerequisites: Docker Postgres running, and samples/northwind_hr_handbook.pdf
already uploaded (via the UI or Swagger). Run from the backend folder:

    source venv/bin/activate
    USE_POSTGRES=true python eval.py
    USE_POSTGRES=true python eval.py --k 3
"""

import argparse
import json
import os
import time

os.environ.setdefault("USE_POSTGRES", "true")

from retrieval import retrieve  # noqa: E402

QUESTIONS_FILE = os.path.join(os.path.dirname(__file__), "..", "samples", "hr_handbook_questions.json")
MODES = ["vector", "hybrid", "hybrid_rerank"]


def norm(text: str) -> str:
    return " ".join(text.split())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=3, help="top-k chunks to check")
    args = parser.parse_args()

    with open(QUESTIONS_FILE) as f:
        questions = json.load(f)["questions"]

    hits = {m: 0 for m in MODES}
    seconds = {m: 0.0 for m in MODES}
    print(f"Hit rate @ {args.k} over {len(questions)} questions\n")
    print(f"{'question':58} " + " ".join(f"{m:>13}" for m in MODES))

    for q in questions:
        row = []
        for mode in MODES:
            start = time.time()
            results = retrieve(q["question"], top_k=args.k, mode=mode)
            seconds[mode] += time.time() - start
            found = any(q["expect"] in norm(r["text"]) for r in results)
            hits[mode] += int(found)
            row.append("hit" if found else "MISS")
        print(f"{q['question'][:56]:58} " + " ".join(f"{r:>13}" for r in row))

    print()
    for mode in MODES:
        print(
            f"{mode:>14}: {hits[mode]}/{len(questions)} "
            f"({hits[mode] / len(questions):.0%}), avg {seconds[mode] / len(questions) * 1000:.0f} ms/query"
        )


if __name__ == "__main__":
    main()
