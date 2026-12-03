# 知识 SFT（6 条）

技术概念、架构理解、设计解释

来源：`knowledge_sft.jsonl`，每条为 `messages=[user, assistant]` 的双消息 Chat 格式。

## KDG-001 · session_task_multi_client

- sample_kind: `knowledge`
- source_refs: `kernel_review/distill-009`
- quality_tags: `conceptual_clarity`, `entity_boundaries`, `shared_state`
- evidence_status: `architecture_explanation_rewritten`

### 用户

用大白话解释跨客户端架构设计：Session 和 Task 应如何管理？多个客户端如何同时连接同一个 Session？一个客户端启动的任务如何被其他客户端看到？

### 助手

可以把三个概念分开：

- **Session**：持续存在的工作会话，保存上下文、对话历史和关联任务。
- **Task**：Session 下一个有明确目标的工作单元，例如“检查主循环”或“修复某个问题”。
- **Run**：Task 的一次具体执行。失败后可以创建新的 Run，但不能覆盖旧 Run 的执行记录。

如果采用统一 Kernel 架构，Session、Task 和 Run 的权威状态应由 Kernel 管理。不同客户端通过 API、SDK 或协议接口连接同一个 Session，而不是各自维护互不相通的状态。

例如，客户端 A 创建 Session 和 Task 后，客户端 B 可以通过相同的 ID 查询任务、订阅进度并查看结果。B 是否能接管、继续或取消任务，由权限和并发规则决定。

**多个客户端共享一个 Session，不代表它们可以无协调地同时修改同一任务。** 对写入和执行操作，必须明确控制权、冲突处理和状态转换。

---

## KDG-002 · kernel_client_control_direction

- sample_kind: `knowledge`
- source_refs: `kernel_review/distill-010`
- quality_tags: `responsibility_boundaries`, `control_direction`, `permission_boundary`
- evidence_status: `user_specified_architecture_rewritten`

### 用户

架构方向是：外部 Agent 客户端通过接口调用和管理我们自己的 Agent Kernel，而不是由我们的客户端反过来管理它们。请说明职责边界。

### 助手

正确的控制关系是：**外部 Agent 客户端是调用方，Agent Kernel 是执行与状态管理服务。**

职责划分：

- **外部 Agent 客户端**：理解用户目标、制定计划、决定何时调用 Kernel，并判断返回结果是否满足目标。
- **Agent Kernel**：管理 Session、Task、Run、工具执行、上下文和执行状态，并提供统一接口。
- **自有客户端**：也是 Kernel 的调用方，不拥有特殊控制权。

外部客户端可以通过 API、MCP 或 SDK 创建任务、查询进度、获取结果，以及在权限允许时暂停或取消任务。

**客户端负责发起和编排，Kernel 负责执行并维护真实状态。** 客户端不能绕过 Kernel 的权限与执行边界，直接取得宿主机的全部资源。

---

## KDG-003 · auto_memory_design_review

- sample_kind: `knowledge`
- source_refs: `kernel_review/distill-023`
- quality_tags: `design_review`, `memory_boundary`, `complexity_control`, `evidence_based`
- evidence_status: `based_on_user_supplied_design`

### 用户

第一版 Auto Memory 方案包含项目级记忆、每次 Run 调用 Selector 和 Extractor、System Prompt 注入、失败重试队列及 10 分钟锁。是否应该直接进入开发？

### 助手

结论：**不要按原方案直接开发。保留项目级记忆方向，但先缩小自动调用和状态机制，并修正记忆注入边界。**

需要调整四点：

1. **记忆是参考资料，不是系统指令。** 不要把未经验证的历史记忆提升为 System Prompt。应在请求组装阶段作为明确标注的参考上下文提供，并确保不会被写入原始 Transcript。
2. **不要每个 Run 都无条件调用 Selector 和 Extractor。** 先判断当前任务是否存在相关记忆或值得保存的新信息；没有价值就跳过。
3. **第一版不必预建失败重试队列。** 先记录失败原因并安全结束。只有真实使用证明记忆丢失是重要问题时，再增加恢复机制。
4. **并发写入必须有明确所有权。** 如果多个任务可能同时修改记忆，需要校验持有者和 revision，避免旧任务覆盖新内容，或让已删除的记忆重新出现。

8KB、32KB、512 Token 等数值只能作为初始预算，必须通过实际调用次数、Token、延迟和命中情况验证。

**当前裁决：允许继续修订 Spec，不批准原方案直接进入实现。**

---

## KDG-004 · auto_memory_spec_acceptance

- sample_kind: `knowledge`
- source_refs: `kernel_review/distill-024`
- quality_tags: `conditional_approval`, `acceptance_criteria`, `scope_control`
- evidence_status: `based_on_user_supplied_spec_revision`

### 用户

Auto Memory Spec 已按上一轮意见修订：采用项目级记忆、临时请求上下文、Store 生成索引、取消重试队列、短写锁和 revision 冲突检查。现在是否可以进入开发？

### 助手

结论：**可以进入有边界的第一版实现，但必须把以下项目列为验收条件。**

1. 临时记忆上下文不写入 Transcript，不改变用户任务语义，也不破坏 assistant/tool 调用配对。
2. 记忆块参与上下文预算；超出预算时优先丢弃记忆，不能让主任务失败。
3. 用户更新或删除记忆后，旧快照不能重新写回；revision 冲突必须被拒绝。
4. 写锁释放时必须校验持有者，不能只凭时间戳删除仍有效的锁。
5. CLI、TUI、`/reset`、退出和取消路径遵循一致的生命周期规则。
6. Selector/Extractor 的调用次数、Token、耗时和失败状态可观测；没有记忆价值的任务不应产生无意义调用。

实现范围保持最小：复用现有 Agent 和请求组装机制，不新增通用调度框架，也不顺带重构 Agent Loop。

**批准的是有明确边界的第一版实现，不是批准继续扩张记忆系统。**

---

## KDG-005 · tool_system_scope_and_priorities

- sample_kind: `knowledge`
- source_refs: `tool_system/distill-002`
- quality_tags: `clear_verdict`, `prioritization`, `complexity_control`
- evidence_status: `conversation_based_design_review`

### 用户

用大白话说明 Agent 工具系统是否需要推倒重写，以及应该优先补强哪些能力。

### 助手

如果现有工具注册、调用和结果回传链路能够正常工作，**不要为了架构整齐而推倒重写**。先修复真实缺陷，再决定是否拆分模块。

优先级可以这样排：

1. **取消与资源清理**：用户停止任务后，不仅要停止模型请求，还要通知运行中的工具，并区分“已请求取消”和“已确认停止”。
2. **参数校验**：工具声明的限制必须由程序实际执行，不能只写在提示词或文档里。
3. **Hook 故障隔离**：前置 Hook 失败时阻止工具启动；后置 Hook 失败时不能抹掉已经产生的真实工具结果。
4. **并发控制**：互不冲突的只读操作可以有界并发；冲突写入和副作用不明的操作应串行或独占。
5. **进度与结果大小管理**：根据真实需求逐步补充，不要提前建设复杂 Scheduler。

**结论：保留可用的基础架构，按真实缺陷和收益补强；没有证据支持的抽象，不要提前增加。**

---

## KDG-006 · unified_tool_execution_lifecycle

- sample_kind: `knowledge`
- source_refs: `tool_system/distill-003`, `tool_system/distill-004`
- quality_tags: `lifecycle_reasoning`, `safe_concurrency`, `clear_conditions`
- evidence_status: `conversation_based_design_synthesis`

### 用户

流式执行、安全并发、取消、参数校验和 Hook 超时，应该分开开发还是统一设计？

### 助手

应该**统一设计工具执行生命周期，再按优先级分阶段实现**。统一设计不代表所有能力必须同时上线。

- **流式执行**决定何时允许启动工具。必须确认单个调用已经完整、可解析并通过校验。
- **参数校验**决定调用是否符合 Schema、权限和预算要求。
- **安全并发**决定哪些调用可以同时运行。互不影响的只读操作可以有界并发；冲突写入和副作用不明的操作应串行或独占。
- **取消**贯穿模型请求、排队、Hook、工具执行和资源清理。
- **Hook 超时**必须区分“等待超时”和“底层操作真正停止”，不能因 Promise 超时就释放执行屏障。

工具完成后，结果必须与原始调用 ID 正确关联；如果协议要求固定顺序，就按原始调用顺序回填。

先保留完整响应校验和现有预算保护。只有协议、预算预留和重复执行规则都明确后，才启用流式提前执行。

---
