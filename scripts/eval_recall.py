"""Measure baseline Recall@5 and MRR using vector_search on evaluation/datasets/questions.jsonl.

Usage (from repo root with .venv activated and helpdesk-pg running):
    python scripts/eval_recall.py --department IT --top-k 5
"""

import argparse
import json
import sys
from pathlib import Path

from sqlalchemy import select

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.session import SessionLocal
from app.models.schema import Department
from app.retrieval.embeddings import embed_query
from app.retrieval.vector_search import vector_search


def evaluate_recall(dataset_path: Path, department_name: str, top_k: int) -> None:
    questions = [
        json.loads(line)
        for line in dataset_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    answerable = [q for q in questions if q.get("answerable", True)]

    with SessionLocal() as db:
        dept = db.scalar(select(Department).where(Department.name == department_name))
        if dept is None:
            raise ValueError(f"Department '{department_name}' not found.")

        hits = 0
        reciprocal_ranks = 0.0

        for item in answerable:
            q_vec = embed_query(item["question"])
            results = vector_search(db, q_vec, department_id=dept.id, top_k=top_k)
            returned_files = [r.filename for r in results]
            expected = item["expected_document"]

            if expected in returned_files:
                rank = returned_files.index(expected) + 1
                hits += 1
                reciprocal_ranks += 1.0 / rank
                print(f"[HIT  @{rank}] {item['id']} -> {expected}")
            else:
                print(f"[MISS   ] {item['id']} -> expected {expected}, got {returned_files}")

    total = len(answerable)
    recall = hits / total if total else 0.0
    mrr = reciprocal_ranks / total if total else 0.0
    print("\n--- Baseline Vector Search Results ---")
    print(f"Questions evaluated : {total}")
    print(f"Hits @{top_k}             : {hits}/{total}")
    print(f"Recall@{top_k}            : {recall:.4f} ({recall * 100:.1f}%)")
    print(f"MRR@{top_k}               : {mrr:.4f}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate baseline Recall@K on vector search.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("evaluation/datasets/questions.jsonl"),
    )
    parser.add_argument("--department", type=str, default="IT")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()
    evaluate_recall(args.dataset, args.department, args.top_k)


if __name__ == "__main__":
    main()
