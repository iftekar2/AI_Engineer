import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from fastapi.testclient import TestClient

from customer_service_project import MODEL_NAME, SYSTEM_PROMPT
from main import app

client = TestClient(app)


def run_once(tickets: list[dict]) -> dict:
    cat_hits = urg_hits = exact_hits = 0
    misses = []

    for t in tickets:
        resp = client.post("/triage", json={"text": t["text"]})
        if resp.status_code != 200:
            misses.append({
                "id": t["id"],
                "case_type": t["case_type"],
                "error": f"HTTP {resp.status_code}: {resp.json()}",
            })
            continue

        data = resp.json()
        cat_ok = data["category"] == t["expected_category"]
        urg_ok = data["urgency"] == t["expected_urgency"]

        cat_hits += cat_ok
        urg_hits += urg_ok
        exact_hits += (cat_ok and urg_ok)

        if not (cat_ok and urg_ok):
            miss = {
                "id": t["id"],
                "case_type": t["case_type"],
                "expected": [t["expected_category"], t["expected_urgency"]],
                "got": [data["category"], data["urgency"]],
            }
            misses.append(miss)
            print(
                f"  [MISS #{t['id']} | {t['case_type']}] "
                f"expected={tuple(miss['expected'])} got={tuple(miss['got'])}"
            )

    n = len(tickets)
    print(f"  -> Category: {cat_hits}/{n} | Urgency: {urg_hits}/{n} | Exact: {exact_hits}/{n}\n")
    return {
        "total": n,
        "category_hits": cat_hits,
        "urgency_hits": urg_hits,
        "exact_hits": exact_hits,
        "misses": misses,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", default="baseline", help="Experiment name, e.g. baseline or iter1")
    parser.add_argument("--runs", type=int, default=3, help="Number of passes over tickets.json")
    parser.add_argument("--tickets", default="tickets.json")
    parser.add_argument("--out", default="eval_results.jsonl")
    args = parser.parse_args()

    tickets = json.loads(Path(args.tickets).read_text())

    for r in range(1, args.runs + 1):
        print(f"=== {args.label} (run {r}/{args.runs}) ===")
        summary = run_once(tickets)
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "label": args.label,
            "run": r,
            "model": MODEL_NAME,
            "system_prompt": SYSTEM_PROMPT,
            **summary,
        }
        with open(args.out, "a") as f:
            f.write(json.dumps(record) + "\n")


if __name__ == "__main__":
    main()