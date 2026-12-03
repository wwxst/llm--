# Agent 小模型高质量 SFT 数据集 v1.4-clean

只保留两套训练数据，所有样本采用统一的 Chat 格式。

## 数据集

| 文件 | 样本数 | 训练方向 |
|---|---:|---|
| `datasets/knowledge_sft.jsonl` | 6 | 技术知识、架构理解、设计解释 |
| `datasets/behavior_sft.jsonl` | 24 | Agent 行为、独立判断、决策和证据纪律 |

两套数据各有对应的 `.md` 人读版本（`knowledge_sft.md`、`behavior_sft.md`），内容与 JSONL 一一对应，含 id、topic、质量标签、溯源和完整问答；训练只使用 JSONL。

**总计：30 条精选 SFT 候选。**

## 统一格式

每行一条 JSON：

```json
{
  "id": "KDG-001",
  "topic": "session_task_multi_client",
  "sample_kind": "knowledge",
  "source_refs": ["kernel_review/distill-009"],
  "messages": [
    {"role": "user", "content": "用户问题"},
    {"role": "assistant", "content": "高质量回答"}
  ],
  "quality_tags": ["conceptual_clarity"],
  "evidence_status": "architecture_explanation_rewritten",
  "dataset_split": "unassigned"
}
```

## 质量原则

1. 先独立分析，再回应用户。
2. 有证据才改变判断；用户明确改变要求时，重新评估而非机械固守旧结论。
3. 信息足够时明确给出结论。
4. 风险控制与实际风险匹配。
5. 优先简单、可维护的方案，不为架构完整而增加抽象。
6. 区分事实、用户提供的信息、推断和未知。
7. 不编造测试、源码检查或工具执行结果。
8. 每个结论只表达一次，避免重复和空话。
9. 不保留无关第三方产品名称；保留必要协议和技术术语。

## 使用前注意

- 当前没有分配 train/validation/test。
- 不要随机拆分相邻来源样本。
- 这是对话派生 SFT 种子集，不是 logits 蒸馏，也不是从零预训练语料。
- 训练前必须另建独立评测题，验证模型行为是否真正改善。

详细清洗记录见 `metadata/quality_report.md`。
