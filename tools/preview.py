#!/usr/bin/env python3
"""预览样本经对话模板渲染后的最终训练文本。

用法：
    python tools/preview.py                       # 默认 behavior_sft 第一条
    python tools/preview.py knowledge             # 知识集第一条
    python tools/preview.py behavior BHV-005      # 指定 id
    python tools/preview.py behavior 5            # 指定序号（第 5 条）
    python tools/preview.py behavior 5 --template llama3
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets"

TEMPLATES = {
    "chatml": {
        "name": "ChatML (Qwen / Yi 等)",
        "head": "<|im_start|>{role}\n",
        "tail": "<|im_end|>\n",
        "sep": "",
    },
    "llama3": {
        "name": "Llama 3",
        "head": "<|begin_of_text|><|start_header_id|>{role}<|end_header_id|>\n\n",
        "tail": "<|eot_id|>",
        "sep": "",
    },
    "deepseek": {
        "name": "DeepSeek",
        "head": "<|{role}|>\n",
        "tail": "<|end_of_text|>\n",
        "sep": "\n",
    },
}


def load(dataset):
    key = dataset.lower()
    if key.startswith("k"):
        path = DATA / "knowledge_sft.jsonl"
    else:
        path = DATA / "behavior_sft.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def render(rows, selector, template):
    t = TEMPLATES[template]
    if selector is None:
        row = rows[0]
    elif selector.isdigit():
        row = rows[int(selector) - 1]
    else:
        row = next((r for r in rows if r["id"].lower() == selector.lower()), None)
        if row is None:
            raise SystemExit(f"找不到样本: {selector}")
    parts = []
    labels = []
    for msg in row["messages"]:
        head = t["head"].format(role=msg["role"])
        body = msg["content"]
        tail = t["tail"]
        parts.append(head + body + tail + t["sep"])
        if msg["role"] == "assistant":
            labels.append(("loss", head + body + tail))
        else:
            labels.append(("mask", head + body + tail))
    return row, "".join(parts), labels


def main():
    args = sys.argv[1:]
    dataset = args[0] if args else "behavior"
    selector = args[1] if len(args) > 1 else None
    template = "chatml"
    if "--template" in args:
        i = args.index("--template")
        template = args[i + 1] if i + 1 < len(args) else "chatml"

    rows = load(dataset)
    row, text, labels = render(rows, selector, template)
    t = TEMPLATES[template]

    print(f"模板: {t['name']}")
    print(f"样本: {row['id']}  |  数据集字段: {', '.join(row.keys())}")
    print("=" * 60)
    print(text)
    print("=" * 60)
    print("\n损失掩码:")
    for kind, chunk in labels:
        role = "assistant" if kind == "loss" else "user"
        mark = "参与训练" if kind == "loss" else "mask = -100，不参与"
        preview = chunk.replace("\n", "\\n")
        if len(preview) > 70:
            preview = preview[:67] + "..."
        print(f"  [{role:9}] {mark:14} {preview}")


if __name__ == "__main__":
    main()
