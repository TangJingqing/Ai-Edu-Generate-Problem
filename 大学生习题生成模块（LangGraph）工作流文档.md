# 大学生习题生成模块（LangGraph）工作流文档

## 概述
- 目标：基于 LangGraph 构建可配置的大学生习题生成模块，支持自然语言输入主题、题型多选、难度级别、各题型数量，生成结构化题目与参考答案。
- 定位：独立模块，具备良好边界与可扩展性，可集成到现有后端与前端。
- 核心能力：类型化生成策略、难度控制、质量校验、统一输出格式、可选流式生成。

## 用户交互
- 输入：主题（自然语言）、题型（可多选：选择题/填空题/简答题/计算题/论述题/判断题/多选题）、难度（easy/medium/hard）、各题型数量（每种题型独立指定数量）。
- 约束：
  - 题型至少选择一个。
  - 难度映射到出题要求（布鲁姆认知层级）。

## 架构总览
- 前端：表单收集配置 + 按钮多选题型 + 难度下拉 + 各题型数量输入 + 生成按钮；支持流式进度展示。
- 后端：Starlette 路由暴露生成接口；LangGraph 编排生成工作流；按题型策略并发生成；质量校验与统一格式化。
- LLM：DeepSeek 模型作为核心生成器；可选 RAG 接入课程知识库；温度与系统提示控制稳定性与一致性。

## 领域模型
- InputConfig：topic:string, types:list[str], difficulty:str, type_counts:dict[str, int]
- Question（统一抽象）：id, type, prompt, options?, answer, solution_steps?, rubric?, metadata
- Output：items:list[Question], summary:{topic,difficulty,type_counts,types}, version, generated_at

## 设计模式
- Strategy：按题型定义独立生成策略（SingleChoiceStrategy、FillBlankStrategy、ShortAnswerStrategy、CalculationStrategy、EssayStrategy、TrueFalseStrategy、MultiChoiceStrategy）。
- Factory：题型到策略的工厂映射（QuestionStrategyFactory），支持热插拔扩展。
- Builder：QuizBuilder 负责将多策略生成的题目集合装配为统一结构（聚合/排序/编号/去重）。
- Chain of Responsibility：校验管线（重复检测→难度一致性→歧义检测→格式一致性→内容安全），可按需裁剪。
- Adapter：LLMProviderAdapter（DeepSeek/OpenAI）统一推理接口；RAGAdapter统一检索接口。
- Facade：ExerciseService 对外提供简洁 API（generate, generate_stream）。
- Template（可选）：系统提示模板与题型提示模板复用管理。

## LangGraph 工作流
- State：{ messages, input_config, plan, partial_items, final_items, quality_report, retry_count, feedback }
- 节点：
  - InputNormalize：清洗/归一化主题与配置，校验各题型数量。
  - PlanBuilder：根据各题型数量生成出题计划（每类题的个数与顺序）。
  - GeneratorRouter：路由到不同题型策略（并发 Map），每次生成一题或一批。若存在 feedback，将其纳入 Prompt 重试生成。
  - ValidatorPipeline：**逐题校验**评估题目质量（格式、内容匹配度、答案合理性）。
    - **部分成功机制**：校验通过的题目立即进入“已完成”列表（Valid Items）。
    - **增量重试**：校验失败的题目触发 feedback，并仅针对**缺失的数量**进行重试生成，避免回滚所有题目。
  - Aggregator：聚合成统一题集，编号、排序、打标签。
  - Formatter：输出为标准 JSON；支持流式模式下优先输出已通过校验的题目。
  - PersistenceNode：(新增) 负责将生成结果与配置快照异步写入数据库。
  - Done：结束态返回。
- 边：
  - START → InputNormalize → PlanBuilder → GeneratorRouter → ValidatorPipeline
  - 条件边：
    - ValidatorPipeline (All Valid) → Aggregator → Formatter → PersistenceNode → END
    - ValidatorPipeline (Partial Fail & retry_count < 1) → GeneratorRouter (带 feedback 仅重试缺失题目)
    - ValidatorPipeline (Partial Fail & retry_count >= 1) → Aggregator (输出已有的有效题目)

## 题型生成策略要点
- 选择题：4 选 1；干扰项合理、覆盖常见误解；提供正确项与解析。
- 多选题：4–6 选多；至少 2 个正确项；解析明确每个选项依据。
- 判断题：True/False；必须给出理由；避免争议性陈述。
- 填空题：明确空位与答案；支持同义词与大小写规则；可提供评分 Rubric。
- 简答题：要点清单与评分细则（关键点数量与深度）。
- 计算题：题干、已知条件、解题步骤、最终结果与单位；舍入规则明确。
- 论述题：开放题干与详尽评分 Rubric（结构、论据、反驳、结论）。

## 难度映射（示例）
- easy：记忆/理解；较短计算；单概念题。
- medium：应用/分析；组合概念；中等推理链。
- hard：分析/综合/评价；跨章节综合；多步推理与陷阱。

## 质量校验（Chain）
- 去重与相似度检测（句向量/关键词）。
- 难度一致性分类器（提示词+Heuristics）。
- 歧义与错误事实检测（可选 RAG 事实校验）。
- 格式一致性（选项数、答案存在性、字段完整性）。
- 内容安全与合规（禁止不当内容）。

## API 设计
- POST /api/exercises/generate
  - Request：{ topic, types, difficulty, type_counts }
  - Response：{ items, summary, version, generated_at }
- POST /api/exercises/generate/stream
  - NDJSON：逐题或逐块输出 {type:"item", data:Question}；末尾 {type:"done"}

## 前端交互流程
- 输入主题 → 多选题型按钮（可切换高亮）→ 难度下拉 → 各题型数量输入 → 生成
- 执行中：进度条/逐题流式渲染；失败重试；允许取消。
- 完成后：下载 JSON、复制题目、导出到题库；支持再次调整参数复用上次主题。

## 提示工程
- 系统提示：角色、边界、格式约束、难度字典、课程语域。
- 题型模板：针对每类题的结构化输出要求与质量要点。
- 上下文：可选课程大纲/讲义片段（RAG）。

## 配置管理
- 环境变量：DEEPSEEK_API_KEY、DEEPSEEK_BASE_URL、DEEPSEEK_MODEL、MAX_TOTAL_ITEMS
- 模型参数：temperature、top_p、max_tokens、禁用不必要工具调用。
- 开关：启用/禁用 RAG、启用/禁用 Refine 回路、并发上限。

## 可观测性
- 追踪：LangSmith/事件日志；节点耗时与失败率。
- 指标：题目生成速度、质量评分分布、重试次数。
- 日志：输入摘要与输出质量报告（不记录敏感内容）。

## 测试策略
- 单元测试：各题型策略输出字段完整性与规则符合性。
- 集成测试：工作流端到端，计划分配、并发生成、校验回路。
- 回归集：固定主题与配置产生稳定样本，检测漂移。
- 负载测试：并发请求与内存占用。

## 目录建议
- src/exercises/models.py（Pydantic 模型）
- src/exercises/strategies/*.py（各题型策略）
- src/exercises/validators/*.py（校验链）
- src/exercises/graph.py（LangGraph 工作流编排）
- src/exercises/service.py（Facade）
- src/exercises/router.py（API 路由整合到后端）
- docs/workflows/exercise-generator.md（本文档）

## 持久化与历史记录功能

### 1. 数据库设计 (MySQL)
用于存储生成的习题记录，支持按用户名、时间和内容查询。增加状态与元数据字段以增强可观测性。

```sql
CREATE TABLE `exercise_generation_history` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
  `username` VARCHAR(64) NOT NULL COMMENT '用户名(关联用户系统)',
  `topic` VARCHAR(255) NOT NULL COMMENT '生题主题',
  `config_snapshot` JSON NOT NULL COMMENT '生题配置快照(题型/难度/各题型数量)',
  `generated_content` JSON COMMENT '生成的题目内容(完整JSON)，失败时可为空',
  `status` ENUM('success', 'failed', 'partial') NOT NULL DEFAULT 'success' COMMENT '生成状态',
  `error_message` TEXT COMMENT '失败时的错误信息',
  `meta_info` JSON COMMENT '元数据(耗时ms/Token消耗/模型版本)',
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '生题时间',
  INDEX `idx_username` (`username`),
  INDEX `idx_created_at` (`created_at`),
  INDEX `idx_topic` (`topic`(20))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='习题生成历史记录表';
```

### 2. 工作流集成 (Workflow Integration)
在 LangGraph 工作流中增加 **PersistenceNode** 或在 **Done** 状态触发回调：
- **位置**：`Aggregator` -> `Formatter` -> **`PersistenceNode`** -> `END`
- **职责**：
  1. 提取 State 中的 `input_config` 作为 `config_snapshot`。
  2. 提取 `final_items` 作为 `generated_content`。
  3. 计算总耗时并记录 `meta_info`。
  4. 异步写入数据库，避免阻塞返回（或作为后台任务）。
  5. 若生成过程中发生异常（在 ErrorHandler 中），记录状态为 `failed` 及错误信息。

### 3. 历史记录 API
提供 RESTful 接口供前端查询。

- **GET /api/history**
  - Query Params: `username`, `page`, `page_size`, `start_date`, `end_date`, `keyword`
  - Response: 分页列表 `{ total, list: [ {id, topic, created_at, status, summary_snapshot} ] }`
- **GET /api/history/{id}**
  - Response: 完整记录 `{ id, config, content, meta }`
- **POST /api/history/{id}/restore** (可选)
  - 功能：直接使用历史配置重新触发生成（复用 `generate` 接口逻辑）。

### 4. 侧边栏历史查询功能 (Frontend)
前端生题页面增加侧边栏（History Sidebar），专注于用户的最近生题体验：

- **默认展示**：
  - 用户进入页面时，自动加载并展示**最近 5 次**生题记录。
  - 列表按生题时间倒序排列。
- **列表项内容**：
  - **主题**：展示生题主题（Topic），过长时截断显示。
  - **时间**：展示生题时间（如 "2023-10-27 10:00" 或相对时间 "2小时前"）。
  - **状态标识**：使用颜色点或图标标记生成状态（成功/失败）。
- **交互操作**：
  - **点击查看详情**：点击列表项后，主界面直接加载并渲染该次生成的**题目详情**（即生成的习题卡片列表）。
  - **同步回填配置**：同时将该次生题的配置参数（题型、难度、各题型数量）自动回填至左侧表单，允许用户在查看详情后基于原配置进行修改并重新生成。
- **更多历史**：列表底部提供“查看更多”按钮，点击可加载更多历史记录或进入完整的历史管理页面。

## 实施计划（MVP）
- MVP1：选择题/判断题/填空题，easy/medium，基础校验与统一格式。
- MVP2：多选题/简答题/计算题/论述题，完整校验与 Rubric。
- MVP3：RAG 接入、Refine 回路、流式生成优化、前端导出。

## 示例请求
```json
{
  "topic": "线性代数中矩阵运算与特征值",
  "types": ["single_choice", "true_false", "fill_blank", "short_answer"],
  "difficulty": "medium",
  "type_counts": {
    "single_choice": 5,
    "true_false": 3,
    "fill_blank": 2,
    "short_answer": 2
  }
}
```

## 示例输出（片段）
```json
{
  "summary": {
    "topic": "线性代数中矩阵运算与特征值",
    "difficulty": "medium",
    "type_counts": {
        "single_choice": 5,
        "true_false": 3,
        "fill_blank": 2,
        "short_answer": 2
    },
    "types": ["single_choice", "true_false", "fill_blank", "short_answer"]
  },
  "items": [
    {
      "id": "Q1",
      "type": "single_choice",
      "prompt": "设A为n×n矩阵，若A可对角化，则下列说法正确的是：",
      "options": ["A与其对角矩阵相似", "A必为对称矩阵", "A特征值全为正", "A不可逆"],
      "answer": "A",
      "explanation": "可对角化说明存在可逆矩阵P使得A=PDP^{-1}，因此A与D相似。"
    },
    {
      "id": "Q2",
      "type": "true_false",
      "prompt": "若矩阵A的两个不同特征值对应的特征向量线性相关。",
      "answer": false,
      "explanation": "不同特征值的特征向量线性无关。"
    }
  ],
  "version": "1.0.0",
  "generated_at": "2026-02-05T08:00:00Z"
}
```