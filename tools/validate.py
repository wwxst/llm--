#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets"
META = ROOT / "metadata"

def read_jsonl(name):
    path = DATA / name
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [row["id"] for row in rows]
    assert len(ids) == len(set(ids)), f"duplicate IDs in {name}"
    return rows

manifest = json.loads((META / "manifest.json").read_text(encoding="utf-8"))
knowledge = read_jsonl("knowledge_sft.jsonl")
behavior = read_jsonl("behavior_sft.jsonl")

assert len(knowledge) == manifest["datasets"]["knowledge_sft"]["count"]
assert len(behavior) == manifest["datasets"]["behavior_sft"]["count"]

for dataset_name, rows in [("knowledge", knowledge), ("behavior", behavior)]:
    for row in rows:
        assert len(row["messages"]) == 2, (dataset_name, row["id"])
        assert row["messages"][0]["role"] == "user", (dataset_name, row["id"])
        assert row["messages"][1]["role"] == "assistant", (dataset_name, row["id"])
        assert all(m["content"].strip() for m in row["messages"]), (dataset_name, row["id"])
        assert row["dataset_split"] == "unassigned", (dataset_name, row["id"])

assert len({r["id"] for r in knowledge + behavior}) == len(knowledge) + len(behavior)
assert all(r["sample_kind"] == "knowledge" for r in knowledge)
assert all(r["sample_kind"] in {"behavior_policy", "independent_judgment"} for r in behavior)

print("VALID")
print(f"knowledge_sft={len(knowledge)}")
print(f"behavior_sft={len(behavior)}")
print(f"total={len(knowledge)+len(behavior)}")

