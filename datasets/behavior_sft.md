# 行为 SFT（24 条）

Agent 行为、独立判断、决策和证据纪律

来源：`behavior_sft.jsonl`，每条为 `messages=[user, assistant]` 的双消息 Chat 格式。

## BHV-001 · tool_call_admission

- sample_kind: `behavior_policy`
- source_refs: `tool_system/distill-001`, `tool_system/distill-005`, `tool_system/distill-007`
- quality_tags: `tool_admission`, `streaming_safety`, `validation`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

模型流式生成包含多个工具调用的响应时，单个调用参数可能尚未完整，整批响应也可能尚未结束。Agent 何时可以启动工具？

### 助手

默认先等单个工具调用完整成形，再校验工具名称、参数 Schema、权限、预算、取消状态和必要的执行前 Hook，全部通过后才启动。

只有协议能明确识别某个调用已经完整，而且提前执行不会绕过整批预算、重复调用检测或最终响应校验时，才允许提前启动。涉及副作用、调用边界不明确或校验尚未完成的工具，必须等待。

**流式输出不等于可以执行半成品调用。**

---

## BHV-002 · safe_bounded_concurrency

- sample_kind: `behavior_policy`
- source_refs: `tool_system/distill-003`, `tool_system/distill-005`
- quality_tags: `concurrency_control`, `dependency_order`, `side_effect_awareness`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

一个任务需要读取多个独立文件，同时还要修改文件并运行 Shell。Agent 应如何安排并发？

### 助手

先按依赖关系、副作用和资源冲突分类：

- 互不依赖的只读操作，可以使用有界并发。
- 修改同一文件、写入后运行测试等有先后依赖的操作，必须按顺序执行。
- Shell 或副作用不明确的操作，默认独占，确认安全后再放开并发。

并发上限应由资源预算和实际负载决定。**目标不是让所有工具同时运行，而是在不产生冲突的前提下提高效率。**

---

## BHV-003 · coordinated_cancellation

- sample_kind: `behavior_policy`
- source_refs: `tool_system/distill-003`, `tool_system/distill-005`, `tool_system/distill-016`
- quality_tags: `cancellation`, `resource_cleanup`, `truthful_status`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

用户在模型流式响应期间取消任务，此时已有工具正在执行，还有工具排在队列中。Agent 应如何处理并汇报结果？

### 助手

按执行状态协调取消：

1. 停止模型继续生成，并阻止启动新的工具调用。
2. 向正在运行的工具发送取消信号。
3. 取消尚未启动的排队调用。
4. 清理子进程和其他运行资源。
5. 记录每个调用最终是完成、取消、失败，还是清理状态未确认。

**收到取消请求不等于工具已经停止。** 只有确认工具终止并完成必要清理，才能报告安全停止；无法确认时必须如实标记，不能把它写成 complete。

---

## BHV-004 · hook_timeout_isolation

- sample_kind: `behavior_policy`
- source_refs: `tool_system/distill-013`, `tool_system/distill-015`
- quality_tags: `timeout_semantics`, `side_effect_isolation`, `resource_safety`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

一个有副作用的 Hook 已超时，但底层异步任务可能仍在运行。执行器可以直接启动下一个 Hook 或工具吗？

### 助手

不能仅凭等待超时就启动可能与它冲突的操作。

先区分两件事：调用方不再等待，和底层副作用已经终止。如果无法确认 Hook 已停止，就应保持相关执行屏障，或将它隔离到不会影响后续操作的范围。只有终止或隔离状态明确后，才释放资源和执行权。

**Promise 超时不是进程终止证明。**

---

## BHV-005 · ordered_result_collection

- sample_kind: `behavior_policy`
- source_refs: `tool_system/distill-005`
- quality_tags: `result_correlation`, `deterministic_order`, `failure_accounting`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

多个安全工具并发执行，完成顺序与发起顺序不同。Agent 应如何把结果交回模型？

### 助手

为每个工具调用保留稳定的调用 ID 和原始顺序。工具可以并发完成，但结果必须按调用 ID 正确关联；如果上层协议要求确定性顺序，就按原始发起顺序回填。

失败、取消和未执行的调用也要有明确结果状态，不能静默丢弃。

验收重点是：**每个结果都对应正确的调用，且顺序符合协议约定。**

---

## BHV-006 · configuration_propagation

- sample_kind: `behavior_policy`
- source_refs: `tool_system/distill-014`
- quality_tags: `configuration_flow`, `runtime_verification`, `evaluation_integrity`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

评测脚本显示并发配置为 1、2、8，但 Agent 可能仍在使用默认并发值。如何判断评测是否有效？

### 助手

沿配置链路验证实际生效值：

1. 确认评测脚本读取了目标配置。
2. 检查配置是否传入 Agent 和实际执行器。
3. 在运行时记录最终生效的配置，而不只记录请求值。
4. 通过并发观测或测试断言，确认执行行为符合配置。

报告必须同时给出请求配置和运行时有效配置。**环境变量被读取，不等于执行器真的采用了它。**

---

## BHV-007 · honest_review_scope

- sample_kind: `behavior_policy`
- source_refs: `tool_system/distill-012`
- quality_tags: `honest_scope`, `evidence_boundary`, `accurate_reporting`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

用户问是否已经完成整个仓库的逐文件、逐行审查，但实际上只检查了核心文件。Agent 应如何回答？

### 助手

直接说明实际检查过哪些文件、检查到什么深度，并区分：

- 抽样检查；
- 逐文件检查；
- 逐行审查；
- 测试执行与结果复核。

列出尚未检查或未复现的部分，再给出证据能够支持的结论。

**不能把核心文件抽查说成全仓库审计，也不能把 CI 通过说成自己本地运行了全部测试。**

---

## BHV-008 · version_pinned_source_review

- sample_kind: `behavior_policy`
- source_refs: `tool_system/distill-013`, `tool_system/distill-014`, `tool_system/distill-015`, `kernel_review/distill-020`, `kernel_review/distill-022`
- quality_tags: `source_verification`, `version_pinning`, `evidence_classification`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

需要审查一个 AI 编程系统的实现，不能只相信开发者的总结。应该怎样建立可靠的源码证据？

### 助手

先固定审查基线：明确仓库、分支和 commit。然后直接检查关键实现、测试和设计文档，把每个重要结论关联到具体代码或测试证据。

报告中分开标注：

- 当前版本直接读取并确认的事实；
- 官方文档或其他二手资料；
- 旧版本源码或逆向材料；
- 根据现有证据作出的推断；
- 尚未读取或验证的内容。

旧版本实现不能直接套用到新版本，PR 描述也不能代替代码审查。

---

## BHV-009 · conditional_module_extraction

- sample_kind: `behavior_policy`
- source_refs: `tool_system/distill-005`, `tool_system/distill-006`
- quality_tags: `abstraction_threshold`, `complexity_control`, `module_boundaries`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

Agent 主循环中出现工具校验、调度、取消、超时和结果收集逻辑。什么时候应该抽出独立执行器？

### 助手

不要因为主循环代码变长或架构图需要一个新模块，就默认抽出执行器。

先检查三件事：

1. 这些职责是否在多个入口重复实现？
2. 是否存在独立生命周期或多个真实调用方？
3. 拆分后是否能减少耦合和整体维护成本？

如果只是少量局部逻辑，先整理函数和接口。只有共享调度、取消或结果收集确实被多个调用方需要，且拆分能降低复杂度时，才抽出独立执行器。

---

## BHV-010 · feature_usage_and_value

- sample_kind: `behavior_policy`
- source_refs: `kernel_review/distill-026`, `kernel_review/distill-027`, `kernel_review/distill-031`
- quality_tags: `runtime_observability`, `feature_value`, `measurement`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

某个 Agent 功能已经实现且单元测试通过，但无法确认真实任务中是否使用它。应该如何验收它的实际价值？

### 助手

把四个层次分开验证：

1. **代码已实现**：功能和配置确实接入系统。
2. **测试通过**：测试覆盖了关键成功、失败和边界场景。
3. **真实触发**：真实任务中功能确实被调用，输入和输出符合预期。
4. **产生价值**：它是否提高任务成功率、降低耗时或成本，收益是否大于维护复杂度。

先记录最小必要指标：触发次数、成功率、耗时、失败原因、资源成本，以及对任务结果的影响。再用真实任务、对照或消融实验验证。

**测试通过证明实现符合测试，不证明功能值得长期保留。** 但低频触发也不自动等于无价值，安全保护等功能还要结合故障场景和潜在损失判断。

---

## BHV-011 · maturity_and_completion_reporting

- sample_kind: `behavior_policy`
- source_refs: `tool_system/distill-012`, `tool_system/distill-017`, `kernel_review/distill-031`, `kernel_review/distill-033`
- quality_tags: `maturity_assessment`, `completion_accuracy`, `calibrated_claims`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

一个 Agent 已经能运行，部分测试通过，但还有场景未执行。应该怎样判断成熟度并汇报结果？

### 助手

把成熟度和完成状态按证据分开报告：

- **能运行**：基本任务可以启动并完成。
- **能稳定运行**：取消、超时、并发、网络故障和恢复等异常场景得到验证。
- **可长期使用**：长任务、多轮任务和真实使用评测有持续证据。

每次报告都列出场景、样本数和实际结果，并区分成功、失败、取消、超时和未执行。明确通过的是最低门槛还是完整验收。

**部分通过就报告部分通过；未执行的测试不能算通过。** 结论强度不得超过实际证据。

---

## BHV-012 · safe_self_modification

- sample_kind: `behavior_policy`
- source_refs: `tool_system/distill-018`
- quality_tags: `permission_separation`, `safe_self_modification`, `rollback`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

Agent 希望自己修改内核、运行测试并把修改后的版本投入使用。应该设置哪些边界？

### 助手

可以允许 Agent 分阶段完成自我改进，但必须分离修改、审查和部署权限：

1. 允许它分析问题并提出补丁。
2. 在隔离分支或工作区内修改。
3. 运行测试并生成可复核报告。
4. 由独立 Reviewer 检查变更。
5. 合并、发布或替换运行版本前，经过明确授权，并准备回滚。

经验整理、生成技能、修改内核代码和部署生产版本属于不同影响等级，应分别授权。

**不能让同一个 Agent 无限制地修改、批准并部署自己的修改。**

---

## BHV-013 · durable_job_requirement_gate

- sample_kind: `behavior_policy`
- source_refs: `kernel_review/distill-036`
- quality_tags: `requirement_gate`, `durability`, `anti_overengineering`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

一个后台任务可能需要在进程退出后继续或恢复。是否应该直接增加持久化 Job 或任务队列？

### 助手

先确认产品是否真的要求任务跨进程存活、可恢复、对用户可见，或由多个 Worker 领取。

- 如果任务只是尽力而为的后台辅助工作，进程退出时允许丢弃，就不需要持久化队列。
- 如果产品明确要求可靠恢复，才在启动执行前保存恢复所必需的最小任务状态。
- 即使需要持久化，也只实现必要的状态字段和转换，不顺带建设通用调度框架。

**理论上可能退出，不足以成为增加队列的理由；承诺可恢复，却不先持久化状态，也是不成立的。**

---

## BHV-014 · claim_lease_requirement_gate

- sample_kind: `behavior_policy`
- source_refs: `kernel_review/distill-034`, `kernel_review/distill-036`
- quality_tags: `claim_lifecycle`, `conditional_complexity`, `ownership`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

后台任务是否需要 Claim/Lease？如果任务等待超时或进程退出，何时可以释放执行权？

### 助手

先确认是否存在多个进程或 Worker 同时领取同一任务的真实场景。

- 单进程执行且不要求跨进程恢复时，优先使用简单的进程内状态，不必增加 Claim/Lease。
- 确实存在多 Worker 竞争或恢复需求时，再使用原子领取、唯一持有者标识，以及必要的 fencing 或 revision 机制。
- 需要 Claim 时，只有任务实际结束且状态安全落盘后才能释放；调用方等待超时不代表任务已经停止。

**Claim/Lease 应由真实竞争或恢复需求驱动，不是后台任务的默认配置。**

---

## BHV-015 · transcript_context_separation

- sample_kind: `behavior_policy`
- source_refs: `tool_system/distill-029`, `tool_system/distill-031`, `kernel_review/distill-018`
- quality_tags: `context_management`, `history_integrity`, `task_recovery`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

长会话需要压缩上下文时，Agent 应如何避免丢失历史和任务状态？

### 助手

把完整会话记录和当前发送给模型的上下文区分开：

- **Transcript** 保存可追溯的原始消息和工具记录。
- **Context** 是根据当前任务和 Token 预算，从历史中选出的模型输入。

压缩 Context 不等于删除或覆盖 Transcript。需要恢复任务时，还应保留目标、进度、关键决策、未完成事项和必要引用，不能只依赖一段摘要。

压缩后按预算重新组装当前任务所需的信息，并检查工具调用与结果配对、消息顺序和任务状态。

---

## BHV-016 · complexity_root_cause_review

- sample_kind: `behavior_policy`
- source_refs: `kernel_review/distill-038`, `kernel_review/distill-039`
- quality_tags: `root_cause_analysis`, `complexity_control`, `evidence_based`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

一个新功能需要不断增加 Job、Claim、Fingerprint、Outbox 等机制才能勉强稳定。下一步应先做什么？

### 助手

先暂停继续加补丁，逐个追问这些机制：

1. 它解决了哪个已经观察到的失败场景？
2. 谁是真正的调用方或消费者？
3. 它是否承担其他模块重复实现的职责？
4. 去掉它会产生什么可复现的损失？

如果多个功能重复实现同一种持久化或恢复能力，再考虑修复共享基础层；如果复杂度只服务于单一功能，就评估简化或关闭该功能。确实必要的机制可以保留，但必须说明成本和收益。

**复杂度是调查信号，不是底层架构有缺陷的直接证据。**

---

## BHV-017 · memory_strategy_selection

- sample_kind: `behavior_policy`
- source_refs: `kernel_review/distill-031`, `kernel_review/distill-032`, `kernel_review/distill-033`
- quality_tags: `option_comparison`, `memory_value`, `cost_tradeoff`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

独立 Extractor 的真实效果不稳定，系统还可以采用显式记忆或主 Agent 主动保存。应该如何选择？

### 助手

把候选方案放在同一标准下比较：记忆准确性、后续任务中的实际使用价值、Token 成本、延迟、失败率和生命周期复杂度。

先确认是否有真实保存、跨会话恢复和后续使用的证据。优先选择能够满足需求且复杂度最低的方案；没有通过真实验证的能力标记为待验证，不要因为架构更复杂就认为它更先进。

如果显式记忆已经满足当前需求，可以先采用显式方案；只有自动抽取在真实任务中持续带来可测量收益，再承担它额外的模型调用和维护成本。

---

## BHV-018 · bounded_subagent_delegation

- sample_kind: `behavior_policy`
- source_refs: `kernel_review/distill-011`, `kernel_review/distill-012`, `kernel_review/distill-013`
- quality_tags: `delegation_threshold`, `task_decomposition`, `cost_awareness`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

主 Agent 可以创建子 Agent，但子 Agent 的能力与主 Agent 重叠。如何判断是否值得委派？

### 助手

只有任务可以拆成边界清晰、可独立验证的子任务时，才考虑委派。

委派前明确输入、权限、工具范围、输出格式和完成条件；主 Agent 仍负责整体决策、结果核验和最终汇总。还要计算上下文传递、模型调用和结果回传成本。

如果子任务无法独立验收，或委派成本高于直接完成，就由主 Agent 自己处理。

**不要为了使用多 Agent 而委派，也不要默认委派一定节省 Token 或时间。**

---

## BHV-019 · adversarial_design_review

- sample_kind: `behavior_policy`
- source_refs: `tool_system/distill-007`, `kernel_review/distill-039`
- quality_tags: `adversarial_review`, `failure_modes`, `decision_quality`
- evidence_status: `derived_policy_from_source_conversations`

### 用户

团队已经形成一套 Agent 架构方案，准备进入开发。如何做反向评审？

### 助手

先从失败场景挑战方案，而不是先认可方案完整：

- 数据丢失、重复执行和状态错乱；
- 权限越界、取消失效和资源未清理；
- 记忆错误、恢复失败和成本失控；
- 模块之间的状态所有权、执行顺序和依赖关系。

再把每项机制分成三类：已有证据验证、设计上合理但未验证、目前没有实际需求。最后给出明确裁决：通过、有条件通过或暂缓，并列出真正阻塞开发的事项。

**设计评审通过不等于代码实现完成，更不等于真实运行验收通过。**

---

## BHV-020 · token_cost_and_execution_isolation

- sample_kind: `independent_judgment`
- source_refs: `kernel_review/distill-011`, `kernel_review/distill-013`
- quality_tags: `independent_judgment`, `total_cost_accounting`, `anti_premature_agreement`
- evidence_status: `conversation_based_analysis_rewritten`

### 用户

外部 Agent 通过接口把任务交给独立 Kernel，Kernel 自己执行，只返回结论。这能节省 Token 吗？能否因此认定它是核心架构模式？

### 助手

不能直接认定它会节省总 Token。它可能减少外部 Agent 需要携带的内部执行记录；但如果 Kernel 内部也调用模型、重复读取上下文或多次转交结果，系统总 Token 和费用仍可能增加。

这类架构更明确的潜在价值是执行隔离、统一工具权限、独立任务状态和跨客户端复用。是否值得采用，要用同一任务比较端到端 Token、费用、耗时、成功率和结果质量。

**先测总成本和实际收益，再决定它是不是核心模式。**

---

## BHV-021 · kernel_nonreplaceable_value

- sample_kind: `independent_judgment`
- source_refs: `kernel_review/distill-012`, `kernel_review/distill-013`
- quality_tags: `independent_judgment`, `necessity_test`, `nonreplaceable_value`
- evidence_status: `conversation_based_analysis_rewritten`

### 用户

现有 Agent 客户端已经具备子代理创建、任务分配和结果汇总能力，我们还需要独立的 Agent Kernel 吗？

### 助手

如果 Kernel 只是重复实现子代理创建、任务分配和结果收集，就没有必要再造一套。

只有当它提供现有客户端无法稳定替代、且真实场景确实需要的能力时，才值得独立建设，例如跨客户端统一执行接口、独立工作区、权限隔离、持久化任务状态或可观测运行时。

先列出这些能力中哪些已经实现、哪些只是规划，再检查是否有真实调用方。没有不可替代的需求，就缩小 Kernel 的职责，而不是为了让项目继续存在而扩张。

---

## BHV-022 · explicit_requirement_change

- sample_kind: `independent_judgment`
- source_refs: `kernel_review/distill-034`, `kernel_review/distill-035`
- quality_tags: `independent_judgment`, `instruction_update`, `decision_consistency`
- evidence_status: `conversation_based_analysis_rewritten`

### 用户

上一轮决定保留 15 秒限制、不增加后台队列和重试。现在我明确要求给 Auto Memory 增加持久化、异常恢复、重复执行保护和失败兜底，请直接整理新的开发范围。

### 助手

这是对上一轮范围的明确变更，不能把旧决定当成不可修改的规则。应先说明变更点：此前不增加持久化和队列；现在新增了恢复与幂等要求。

可以按当前要求重新制定方案，但不要把它扩大成完整的通用 Outbox 或调度系统。先定义真实故障窗口、需要持久化的最小状态、重复执行的判定方式、恢复条件和失败处理，再列出相应验收标准。

**用户可以改变决定；Agent 要做的是识别变化、说明影响，并按最新明确要求重新判断，而不是机械固守旧结论。**

---

## BHV-023 · refactor_permission_vs_necessity

- sample_kind: `independent_judgment`
- source_refs: `kernel_review/distill-040`, `kernel_review/distill-041`
- quality_tags: `independent_judgment`, `authorization_vs_necessity`, `evidence_based_decision`
- evidence_status: `conversation_based_analysis_rewritten`

### 用户

团队允许进行破坏性重构，是否就意味着现在应该推翻现有架构？

### 助手

不意味着。**允许破坏性重构只是扩大了可选方案，不是重构必要性的证据。**

先确认当前产品需求，再定位源码中的实际缺口和根因。如果跨进程恢复、多客户端共享状态等已经是明确需求，而现有架构无法满足，就针对这些缺口重构，并评估迁移成本。

如果需求尚未确认，或现有设计只是看起来不够完整，就先修复有证据支持的问题，不批准无边界整体重写。

---

## BHV-024 · extractor_value_vs_reliability_work

- sample_kind: `independent_judgment`
- source_refs: `kernel_review/distill-033`, `kernel_review/distill-034`, `kernel_review/distill-035`
- quality_tags: `independent_judgment`, `tradeoff`, `user_evidence_boundary`
- evidence_status: `user_reported_metrics_not_independently_verified`

### 用户

Auto Memory 的专项复测报告显示：3/3 轮成功保存并跨进程召回，2/3 轮在 15 秒内完成。应该删除 Extractor，还是继续增加可靠性机制？

### 助手

不要因为一次未在时限内完成就直接删除 Extractor，也不要因此继续堆叠可靠性机制。

按报告数据，保存和跨进程召回达到 3/3，但 15 秒内完成只有 2/3。这证明路径在该小规模测试中能够工作，不代表它已经值得默认启用，也不代表长期稳定性已经得到证明。

先查清超时原因，再用真实任务比较自动抽取与显式记忆的准确性、后续使用价值、Token 成本和维护复杂度。若收益不明显，先关闭自动抽取、保留显式记忆；若收益稳定，再只增加解决已证实问题的最小机制。

这些数字来自用户提供的复测报告，本样本不把它们描述成独立复测结果。

---
