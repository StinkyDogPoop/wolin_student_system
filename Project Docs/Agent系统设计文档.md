# 学生管理系统 Agent 系统设计文档

## 1. 文档概述

| 项目 | 说明 |
|------|------|
| 版本 | v2.0 |
| 更新日期 | 2026-05-12 |
| 文档定位 | 深度设计文档，聚焦三大 Agent 模块的实现逻辑、数据流和关键决策 |
| 前置阅读 | `Agent需求文档X.md`（功能需求与 API 接口）、`API接口文档.md`、`数据库表结构文档.md` |
| 目标读者 | 开发者、架构师、系统维护者 |
| 主要更新 | 新增统一入口架构 (POST /ai/chat) + 意图分类 → 模型路由 → 工具筛选管道 |

---

## 2. 系统总体架构

### 2.1 分层架构图

```mermaid
graph TB
    subgraph Frontend["前端层 (Vue 3 SPA)"]
        AgentChat["AgentChat.js<br/>三合一对话组件"]
        api_client["api-client.js<br/>LinDaiyuAPI / RAGAPI / TeachingAPI"]
    end

    subgraph Controller["控制器层 (FastAPI)"]
        UNI_CTL["unified_chat_controller.py<br/>统一入口 POST /ai/chat ★"]
        LD_CTL["lin_daiyu_controller.py<br/>学生助手端点 (兼容)"]
        RAG_CTL["ai_rag_controller.py<br/>RAG问答端点"]
        KB_CTL["rag_kb_controller.py<br/>知识库管理端点"]
        TEACH_CTL["teaching_controller.py<br/>教学助手端点 (兼容)"]
    end

    subgraph Orchestrator["编排层 (v2.0 新增) ★"]
        UNI_SVC["UnifiedChatService<br/>意图路由编排"]
        INTENT["IntentClassifier<br/>关键词+LLM分类"]
        MODEL_R["ModelRouter<br/>按意图选模型"]
        TOOL_F["ToolFilter<br/>按意图筛选工具"]
    end

    subgraph Service["服务层 (核心业务逻辑)"]
        LD_SVC["LinDaiyuService<br/>学生助手 (ReAct Agent)<br/>+ chat_with_intent()"]
        RAG_SVC["RagService<br/>知识库问答 (RAG管线)"]
        KB_SVC["KnowledgeBaseService<br/>知识库管理"]
        INGEST_SVC["DocumentIngestionService<br/>文档摄取管线"]
        TEACH_SVC["TeachingService<br/>教学助手 (路由+Agent+管道)<br/>+ chat_with_intent()"]
    end

    subgraph AI["AI 组件层"]
        LLM["LLM Client<br/>qwen-plus / deepseek-chat"]
        EMB["EmbeddingService<br/>text-embedding-v4"]
        BM25["SparseVectorGenerator<br/>BM25稀疏向量"]
        RERANK["RerankService<br/>gte-rerank"]
        REWRITE["QueryRewritingService<br/>查询改写"]
        T2SQL["Text2SQLService<br/>NL→SQL"]
    end

    subgraph Middleware["中间件层"]
        SENSITIVE["敏感词过滤<br/>+ 模型路由"]
        TOOL_LIMIT["ToolCallLimit<br/>+ ModelCallLimit"]
    end

    subgraph Data["数据层"]
        MySQL[("MySQL<br/>业务数据 + 会话消息")]
        Milvus[("Milvus<br/>向量检索")]
    end

    Frontend --> Controller
    Controller --> Orchestrator
    Orchestrator --> Service
    Service --> AI
    Service --> Middleware
    Service --> Data
    AI --> Data

    style Frontend fill:#e1f5fe
    style Controller fill:#fff9c4
    style Orchestrator fill:#ffccbc
    style Service fill:#c8e6c9
    style AI fill:#f3e5f5
    style Middleware fill:#ffe0b2
    style Data fill:#e0e0e0
```

### 2.2 系统启动流程

```mermaid
sequenceDiagram
    participant main as main.py
    participant rag as RagService
    participant kb as KnowledgeBaseService
    participant milvus as Milvus
    participant mysql as MySQL

    main->>main: 应用启动
    main->>kb: _ensure_legacy_kb()
    kb->>mysql: 查询 default_extracurricular KB
    alt KB不存在
        kb->>mysql: 创建默认知识库记录
        kb->>milvus: 创建 file_chunks Collection
        kb->>milvus: 创建 qa_pairs Collection
        kb->>milvus: 建立混合索引
    end
    main->>rag: 实例化 RagService (延迟)
    main->>mysql: 确保求职知识库存在
    main->>main: 注册路由、挂载静态文件
    main->>main: Uvicorn 启动监听
```

---

## 3. 统一 AI 入口管道（v2.0 新增）

### 3.1 设计动机

v2.0 引入统一入口 `POST /ai/chat`，解决三大模块各用各的端点导致的碎片化问题。核心思路：**意图分类 → 模型路由 → 工具筛选 → Agent 执行**，在进入具体 Service 之前完成上下文优化。

### 3.2 统一管道架构

```mermaid
flowchart TD
    A["POST /ai/chat<br/>{message, agent_type}"] --> B{"agent_type?"}

    B -->|"lin"| C1["意图分类器<br/>classify_intent()"]
    B -->|"teaching"| C2["意图分类器<br/>classify_intent()"]
    B -->|"rag"| C3["直接转发 RagService"]

    C1 --> D1["模型路由器<br/>route_model(intent)"]
    C2 --> D2["模型路由器<br/>route_model(intent)"]

    D1 --> E1["工具筛选器<br/>filter_tools(intent, 'lin')"]
    D2 --> E2["工具筛选器<br/>filter_tools(intent, 'teaching')"]

    E1 --> F1["LinDaiyuService<br/>.chat_with_intent()"]
    E2 --> F2["TeachingService<br/>.chat_with_intent()"]

    C3 --> F3["RagService.ask()"]

    style C1 fill:#e3f2fd
    style C2 fill:#fff3e0
    style D1 fill:#e8eaf6
    style D2 fill:#e8eaf6
    style E1 fill:#c8e6c9
    style E2 fill:#c8e6c9
```

### 3.3 意图分类器 (services/intent_classifier.py)

```mermaid
flowchart LR
    A["用户输入"] --> B{"关键词匹配"}
    B -->|"命中"| C["返回 IntentResult<br/>source='keyword'<br/>confidence=0.9"]
    B -->|"未命中"| D["LLM 兜底<br/>qwen-plus 分类"]
    D --> E["返回 IntentResult<br/>source='llm'<br/>confidence=0.7"]

    subgraph Intents["7种意图"]
        I1["chat"]
        I2["emotion_support"]
        I3["analysis"]
        I4["career"]
        I5["data_query"]
        I6["resource_gen"]
        I7["batch_ops"]
    end

    C --> Intents
    E --> Intents
```

### 3.4 模型路由器 (middleware/model_router.py)

**能力路由**（非故障切换）：按意图分配最合适的模型。

| 意图类别 | 首选模型 | 路由理由 |
|---------|---------|---------|
| chat / emotion_support / career | qwen-plus | 中文文学理解、情感对话、创意生成 |
| data_query / analysis / resource_gen / batch_ops | deepseek-chat | 逻辑推理、结构化输出、代码/数据分析 |

同时保留 **per-intent 故障计数**：同一意图连续失败 3 次 → 自动切换到备选模型。

### 3.5 工具筛选器 (services/tool_filter.py)

意图分类后只暴露相关工具给 Agent，从根本上减少工具选择错误：

| Agent | 意图 | 暴露工具数 | 工具列表 |
|-------|------|-----------|---------|
| lin | chat | 5 | flying_flower_game, couplet_game, essay_critique, literature_analysis, image_generation |
| lin | emotion_support | 4 | emotion_recognition, score_alert, behavior_anomaly_detection, send_red_flag_alert |
| lin | career | 1 | career_knowledge_search |
| lin | analysis | 1 | smart_analysis |
| lin | data_query | 1 | principal_mailbox |
| teaching | data_query | 1 | ai_data_query |
| teaching | analysis | 1 | smart_analysis |
| teaching | resource_gen | 2 | resource_generation, admin_document |
| teaching | batch_ops | 8 | batch_import_*, batch_assign_class, batch_delete_*, template_download |
| teaching | chat | 2 | ai_data_query, resource_generation |

---

## 4. 模块一：学生助手 (LinDaiyuService) 设计

### 4.1 模块整体架构

学生助手是面向学生的 AI 对话系统，核心是 **LangChain ReAct Agent** 包裹在多层预处理/后处理管线中。

```mermaid
graph TB
    subgraph Input["输入层"]
        USER_MSG["用户消息<br/>+ 角色选择<br/>+ 会话ID"]
    end

    subgraph Pipeline["处理管线 (LinDaiyuService.chat)"]
        direction TB
        S1["① 角色切换检查<br/>_set_persona()"]
        S2["② 工具重建检查<br/>用户/角色变更时重建"]
        S3["③ 敏感词检查<br/>_check_sensitive_content()"]
        S4["④ 情绪识别<br/>emotion_recognize_impl()"]
        S5["⑤ 红标词自动预警<br/>_auto_send_red_flag_alert()"]
        S6["⑥ 构建上下文<br/>摘要 + 历史消息 + 情绪共情"]
        S7["⑦ LangChain ReAct Agent<br/>agent.invoke()"]
        S8["⑧ 响应清理<br/>_clean_response()"]
        S9["⑨ 规则兜底<br/>_rule_based_reply()"]
        S10["⑩ 对话持久化<br/>保存 + 摘要触发检查"]
    end

    subgraph Output["输出层"]
        REPLY["回复文本<br/>+ 情绪标签<br/>+ 图片列表"]
    end

    Input --> S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7 --> S8
    S8 -->|清理后为空| S9
    S8 -->|有内容| S10
    S9 --> S10
    S10 --> Output

    style S7 fill:#ffccbc
    style S3 fill:#ffe0b2
    style S5 fill:#ffcdd2
```

### 4.2 Agent 创建与配置

```mermaid
sequenceDiagram
    participant SVC as LinDaiyuService
    participant CFG as PersonaConfig
    participant LLM as get_llm_client()
    participant AG as create_agent()
    participant MW as agent_middleware

    SVC->>SVC: _create_agent() (延迟初始化)
    SVC->>LLM: 获取 LLM 客户端
    LLM-->>SVC: (client, model_name)
    Note over SVC,LLM: qwen-plus 优先, deepseek-chat 备用

    SVC->>CFG: get_persona(persona)
    CFG-->>SVC: PersonaConfig (含 persona_prompt)
    SVC->>SVC: _build_system_prompt()
    Note over SVC: persona_prompt + TOOL_INSTRUCTIONS

    SVC->>MW: get_agent_middleware()
    MW-->>SVC: (ToolCallLimitMiddleware, ModelCallLimitMiddleware)

    SVC->>AG: create_agent(tools, llm, system_prompt, middleware)
    AG-->>SVC: Compiled Agent (React Agent Executor)

    Note over SVC: Agent 缓存到 self._agent，<br/>角色切换时置 None 重建
```

### 4.3 核心对话流程详解

```mermaid
flowchart TD
    A["用户请求: chat(user_input, user_id, session_id, persona)"] --> B{"角色是否变化?"}
    B -->|是| C["_set_persona()<br/>更新角色配置, 清除Agent缓存"]
    B -->|否| D{"用户/角色是否变化?"}
    C --> D
    D -->|是| E["重建工具集 create_langchain_tools()<br/>清除Agent缓存"]
    D -->|否| F["敏感词检查 _check_sensitive_content()"]
    E --> F

    F -->|命中敏感词| G["返回角色配置拒绝回复模板"]
    F -->|通过| H["获取DB会话 db = next(get_db())"]

    H --> I["情绪识别 emotion_recognize_impl()<br/>返回: emotion, intensity, empathy, has_red_flag"]

    I --> J{"has_red_flag<br/>(HIGH级红标词)?"}
    J -->|是| K["_auto_send_red_flag_alert()<br/>发送邮件给心理老师"]
    J -->|否| L["构建上下文消息 _get_context()"]

    K --> L

    L --> M["组装 chat_messages:<br/>SystemMessage(摘要) + 历史消息 + HumanMessage(共情+用户输入+预警提示)"]

    M --> N["_create_agent() → agent.invoke({messages})"]

    N --> O{"Agent 执行结果"}
    O -->|成功| P["提取回复内容 + 图片URL"]
    O -->|异常| Q["模型路由标记失败<br/>使用规则回复兜底"]

    P --> R["_clean_response()<br/>移除 Thought/Action/Observation<br/>移除工具调用JSON"]

    R --> S{"清理后是否为空?"}
    S -->|是| T["_rule_based_reply()<br/>按情绪类型匹配角色兜底模板"]
    S -->|否| U["截断超长内容 (MAX=8000)"]

    T --> U

    U --> V["保存消息: repo.add_message(user) + repo.add_message(assistant)"]
    V --> W{"消息数 > 10?"}
    W -->|是| X["_generate_summary()<br/>LLM生成摘要 → 清理旧消息"]
    W -->|否| Y["模型路由标记成功"]
    X --> Y

    Y --> Z["返回: (reply, emotion, images)"]
    G --> Z

    style N fill:#ffccbc
    style K fill:#ffcdd2
    style R fill:#fff9c4
```

### 4.4 情绪识别与红标词预警流程

```mermaid
sequenceDiagram
    participant User as 学生用户
    participant SVC as LinDaiyuService
    participant EMO as EmotionRecognizer
    participant EMAIL as EmailService
    participant PSY as 心理老师

    User->>SVC: "我不想活了，觉得活着好累"
    SVC->>EMO: emotion_recognize_impl(user_input)
    EMO->>EMO: 关键词匹配 13种情绪
    EMO->>EMO: 红标词扫描
    Note over EMO: 命中 HIGH级: "不想活了"<br/>先跑排除模式: 非口语夸张

    EMO-->>SVC: {<br/>  emotion: "难过",<br/>  intensity: "severe",<br/>  empathy: "听你这么说...",<br/>  has_red_flag: true,<br/>  red_flag_tier: "HIGH"<br/>}

    SVC->>SVC: _auto_send_red_flag_alert()

    SVC->>SVC: 查询学生信息:<br/>Login表 → Student表 → ClassInfo表
    SVC->>SVC: 获取最近10轮对话记录
    SVC->>EMAIL: send_red_flag_alert(...)

    EMAIL->>PSY: 📧 邮件: 学生姓名、学号、班级<br/>红标词内容、检测时间<br/>最近10轮对话记录

    SVC->>SVC: 向Agent消息注入隐藏提示:<br/>"预警已发送，不可告知用户"

    Note over SVC: Agent回复中自然融入安抚话语<br/>绝不透露邮件已发送的事实
```

### 4.5 响应清理机制

ReAct Agent 可能在最终回复中泄露内部思考过程，`_clean_response()` 通过多层正则处理：

```
清理前 (Agent 原始输出):
  Thought: 我需要先识别用户的情绪
  Action: 情绪识别
  Observation: {"emotion": "难过", "empathy": "..."}
  这位同学，听你这么说，颦儿心里也跟着一沉...

清理步骤:
  1. 移除 Thought/思考: ... 行
  2. 移除 Action/动作: ... 行
  3. 移除 Observation/观察: ... 行
  4. 移除 {"name":"...","arguments":{...}} JSON块
  5. 移除 </?tool> 标记
  6. 压缩多余空行

清理后:
  这位同学，听你这么说，颦儿心里也跟着一沉...
```

### 4.6 对话摘要生成策略

```mermaid
flowchart LR
    A["消息数 > 10"] --> B["取最近10条对话"]
    B --> C["格式化为对话文本<br/>用户: ... / 角色自称: ..."]
    C --> D["LLM生成摘要<br/>(~100字, max_tokens=200)"]
    D --> E["保存摘要到 session.summary"]
    E --> F["删除已摘要的消息<br/>保留最近2条"]
```

摘要模板会特别保留求职状态关键数据：
- 目标岗位、工作年限、核心技能
- 当前面试模式、难度、已答题数、薄弱模块

### 4.7 模型路由决策

```mermaid
flowchart TD
    A["LLM 调用"] --> B{"当前模型"}
    B -->|"qwen-plus"| C["调用百炼 DashScope"]
    B -->|"deepseek-chat"| D["调用 DeepSeek API"]

    C -->|成功| E["mark_success()<br/>重置失败计数, 切回qwen"]
    C -->|失败| F["mark_failure()<br/>失败计数+1"]

    D -->|成功| G["mark_success()<br/>重置失败计数, 切回qwen"]
    D -->|失败| F

    F --> H{"失败次数 >= 3?"}
    H -->|是| I["切换到备用模型<br/>重置计数"]
    H -->|否| J["保持当前模型"]
```

---

## 5. 模块二：知识库问答 (RAG) 设计

### 5.1 模块整体架构

知识库问答是基于 **Milvus 混合向量检索 + LLM 生成** 的传统 RAG 管线，不涉及 Agent/Tool。核心服务是 `RagService`，对外暴露 5 个问答接口（dense/hybrid × v1/v2 + health）。

```mermaid
graph TB
    subgraph API["API 层"]
        V1["/rag/ask<br/>(dense only)"]
        V1H["/rag/ask/hybrid<br/>(dense + sparse)"]
        V2["/rag/ask/v2<br/>(多KB/记忆/重排/改写)"]
        V2H["/rag/ask/hybrid/v2<br/>(混合+V2特性)"]
    end

    subgraph RAG["RagService 核心"]
        direction TB
        RESOLVE["_resolve_kb()<br/>确定目标知识库"]
        DEFENSE["Collection防御<br/>确保存在+索引就绪"]
        REWRITE["QueryRewritingService<br/>查询改写"]
        SEARCH["双路检索<br/>Dense + Sparse"]
        RERANK["RerankService<br/>Cross-Encoder重排序"]
        BUILD["build_prompt()<br/>组装检索结果+对话历史"]
        GEN["LLM 生成<br/>qwen-plus"]
        MEM["MemoryService<br/>保存对话记录"]
    end

    V1 --> RESOLVE
    V1H --> RESOLVE
    V2 --> RESOLVE
    V2H --> RESOLVE

    RESOLVE --> DEFENSE
    DEFENSE --> REWRITE
    REWRITE --> SEARCH
    SEARCH --> RERANK
    RERANK --> BUILD
    BUILD --> GEN
    GEN --> MEM

    style SEARCH fill:#e8eaf6
    style RERANK fill:#f3e5f5
    style REWRITE fill:#fff3e0
```

### 4.2 RAG 问答完整流程

```mermaid
sequenceDiagram
    participant User as 前端/用户
    participant CTL as ai_rag_controller
    participant RAG as RagService
    participant KB as KnowledgeBaseService
    participant MILVUS as Milvus
    participant REWRITE as QueryRewritingService
    participant RERANK as RerankService
    participant MEM as MemoryService
    participant LLM as qwen-plus

    User->>CTL: POST /ai/rag/ask/v2<br/>{question, kb_id?, session_id?, ...}
    CTL->>RAG: ask(question, top_k_chunks, top_k_qa, ...)

    RAG->>KB: _resolve_kb(db_session, kb_id)
    alt kb_id 已指定
        KB-->>RAG: 使用指定KB
    else kb_id 未指定
        KB-->>RAG: 自动选第一个有数据的活跃KB
    end

    RAG->>KB: _get_kb_info(db_session, target_kb)
    KB-->>RAG: {name, domain, description}

    RAG->>MILVUS: ensure_file_chunk_collection(chunks_coll)
    RAG->>MILVUS: ensure_qa_collection(qa_coll)
    Note over RAG,MILVUS: Milvus重启后Collection可能丢失<br/>防御性重建空集合

    alt enable_query_rewriting
        RAG->>MEM: get_context_window(session_id) -> 最近10轮对话
        RAG->>REWRITE: rewrite_query(question, history)
        REWRITE->>LLM: 改写Prompt (指代消解+关键词提取)
        LLM-->>REWRITE: {"rewritten_query": "...", "keywords": [...]}
        REWRITE-->>RAG: rewritten query
    end

    RAG->>MILVUS: search_file_chunks(rewritten_query, chunks_coll, top_k)
    Note over MILVUS: Dense: IVF_FLAT + IP<br/>query_vector = text-embedding-v4(question)
    MILVUS-->>RAG: file_chunks[] (按相似度排序)

    RAG->>MILVUS: search_qa_pairs(rewritten_query, qa_coll, top_k)
    MILVUS-->>RAG: qa_pairs[] (按相似度排序)

    alt enable_rerank
        RAG->>RERANK: rerank(question, chunk_texts, top_n)
        Note over RERANK: gte-rerank Cross-Encoder<br/>对每个(query, doc)对打分
        RERANK-->>RAG: reranked_indices
        RAG->>RAG: 按rerank分数重排 chunks & qa_pairs
    end

    RAG->>MEM: get_context_window(session_id)
    MEM-->>RAG: 最近10轮对话文本

    RAG->>RAG: build_prompt(question, chunks, qa_pairs, kb_info, history)
    Note over RAG: Prompt 结构:<br/>[System] KB角色定义<br/>[对话历史]<br/>[参考内容] 文档块 + QA对<br/>[用户问题]

    RAG->>LLM: chat.completions.create(prompt, temperature=0.7, max_tokens=2000)
    LLM-->>RAG: answer

    RAG->>MEM: add_message(user) + add_message(assistant)
    RAG-->>CTL: {question, answer, references, chunks_count, qa_pairs_count, session_id}
    CTL-->>User: RagAnswerResponse
```

### 4.3 Milvus 混合检索架构

```mermaid
flowchart LR
    subgraph Input["查询输入"]
        Q["用户问题:<br/>'《红楼梦》中林黛玉的<br/>葬花词体现了什么人生观？'"]
    end

    subgraph Rewrite["查询改写 (可选)"]
        RW["QueryRewritingService<br/>LLM改写:<br/>'《红楼梦》葬花词 林黛玉<br/>人生观 生命短暂'"]
    end

    subgraph Dense["稠密检索 (语义)"]
        D_EMB["EmbeddingService<br/>text-embedding-v4 → 1024维"]
        D_SEARCH["Milvus.search()<br/>IVF_FLAT, IP度量"]
        D_RESULT["dense_results<br/>(语义相似的文档)"]
    end

    subgraph Sparse["稀疏检索 (关键词)"]
        S_BM25["SparseVectorGenerator<br/>BM25算法 → 稀疏向量"]
        S_SEARCH["Milvus.search()<br/>SPARSE_INVERTED_INDEX, IP"]
        S_RESULT["sparse_results<br/>(关键词匹配的文档)"]
    end

    subgraph Fusion["融合与后处理"]
        RRF["RRF融合<br/>score = α×dense + (1-α)×sparse<br/>α = 0.7 (默认)"]
        RERANK["RerankService<br/>gte-rerank Cross-Encoder"]
        TOPK["最终 Top-K 结果"]
    end

    Q --> RW
    RW --> D_EMB
    RW --> S_BM25
    D_EMB --> D_SEARCH --> D_RESULT
    S_BM25 --> S_SEARCH --> S_RESULT
    D_RESULT --> RRF
    S_RESULT --> RRF
    RRF --> RERANK --> TOPK

    style Dense fill:#e8eaf6
    style Sparse fill:#e8f5e9
    style Fusion fill:#fff3e0
```

### 4.4 知识库 Collection 管理

每个知识库在 Milvus 中对应 **2 个 Collection**：

| Collection 命名 | 用途 | 向量维度 | 索引 |
|----------------|------|---------|------|
| `kb_{id}_file_chunks` | 文档切片存储 | 1024-dim Dense + Sparse | IVF_FLAT (IP) + SPARSE_INVERTED_INDEX |
| `kb_{id}_qa_pairs` | 问答对存储 | 1024-dim Dense + Sparse | 同上 |

特殊规则：`default_extracurricular`（legacy KB）使用裸名 `file_chunks` / `qa_pairs` 向后兼容。

### 4.5 文档摄取管线

```mermaid
flowchart TD
    A["用户上传文档<br/>POST /rag/knowledge-bases/{kb_id}/documents"] --> B["同步阶段: ingest_document()"]

    B --> B1["保存文件到本地<br/>file_storage_service.save_file()"]
    B1 --> B2["创建MySQL记录<br/>status='uploaded', progress=0"]
    B2 --> B3["返回 doc_id<br/>触发后台任务"]

    B3 --> C["后台异步: run_pipeline_background()"]

    C --> D["Step 1: 解析 parsing (5%)"]
    D --> D1{"文件类型"}
    D1 -->|".txt/.md"| D2["直接 UTF-8 读取"]
    D1 -->|".pdf"| D3["PyPDFLoader 或 pypdf"]
    D1 -->|".docx"| D4["Docx2txtLoader 或 python-docx"]

    D2 --> E["数据清洗 clean_text()"]
    D3 --> E
    D4 --> E

    E --> F["Step 2: 分块 chunking (10%)"]
    F --> F1["hybrid_chunk()<br/>recursive / sliding_window<br/>chunk_size=1200, overlap=120"]

    F1 --> G["Step 3: 向量化 embedding (20-85%)"]
    G --> G1["批量生成 Dense 向量<br/>text-embedding-v4, batch_size=10"]
    G1 --> G2["(可选) 批量生成 Sparse 向量<br/>BM25算法"]

    G2 --> H["Step 4: 入库 (90%)"]
    H --> H1["insert_file_chunks()<br/>批量写入 Milvus"]
    H1 --> H2["ensure_hybrid_indexes()<br/>建立/更新索引"]

    H2 --> I["Step 5: 完成 (100%)"]
    I --> I1["更新文档状态: completed"]
    I1 --> I2["更新KB统计: doc_count++, chunk_count++"]

    style B fill:#e8f5e9
    style C fill:#fff3e0
    style G fill:#e8eaf6
```

### 4.6 Prompt 构建策略

`build_prompt()` 将检索结果组装为结构化 prompt：

```
[System] 你是一个基于《{kb_name}》的知识问答助手。领域：{domain}

[对话历史 - 可选]
用户: 上次你介绍了林黛玉的性格特点...
助手: 是的，林黛玉的性格...

[参考内容 - 文档切片]
文档1（标题：《红楼梦》人物分析）：
林黛玉的葬花词以花喻人...（父块优先，fallback到子块）

[参考内容 - 问答对]
问答1：
问：葬花词的核心思想是什么？
答：葬花词体现了...

[用户问题]
《红楼梦》中林黛玉的葬花词体现了怎样的人生观？

请根据参考内容给出准确、详细的回答。如果参考内容中没有相关信息，请如实说明。
```

---

## 6. 模块三：教学助手 (TeachingService) 设计

### 5.1 请求路由架构（核心创新点）

教学助手最大的设计特点是**三层关键词路由 + Agent 兜底**——不是所有请求都走 Agent，高频可控场景走"直接管道"：

```mermaid
flowchart TD
    A["chat(user_input, user_id, session_id)"] --> B["敏感词检查"]

    B --> C{"① _is_resource_request()<br/>关键词: ppt, pdf, word, excel, csv, 生成文件..."}
    C -->|命中| D["📄 _direct_resource_gen()<br/>直接LLM生成 → 可选文件输出"]
    C -->|未命中| E{"② _is_analysis_request()<br/>关键词: 饼图, 分析, 占比, 分布, 统计, 图表..."}

    E -->|命中| F["📊 _direct_analysis()<br/>LLM解析参数 → 智能分析工具 → 生成图表PNG"]
    E -->|未命中| G{"③ _is_data_query()<br/>关键词: 有多少, 成绩, 薪资, 排名, 查询..."}

    G -->|命中| H["🔍 _direct_data_query()<br/>Text2SQL → MySQL查询 → LLM格式化"]
    G -->|未命中| I["🤖 LangChain ReAct Agent<br/>通用对话/备课/行政/批量操作"]

    D --> J["返回: (reply, tool_calls, download_files, images)"]
    F --> J
    H --> J
    I --> J

    style C fill:#e8f5e9
    style E fill:#fff3e0
    style G fill:#e8eaf6
    style I fill:#ffccbc
```

**设计决策**：为什么需要三条直接管道？

| 问题 | ReAct Agent 表现 | 直接管道优势 |
|------|-----------------|------------|
| 数据查询 | Agent 常跳过工具直接编造数据 | 强制 SQL 执行 → 数据驱动回复 |
| 图表生成 | 工具调用链路长，参数传递不可靠 | LLM 精确解析参数 → 直接调用工具 |
| 文件生成 | Agent 不传 output_format 导致生成失败 | 从用户输入直接检测格式，绕过 Agent 参数传递问题 |

### 5.2 直接数据查询管道

```mermaid
sequenceDiagram
    participant User as 教师
    participant SVC as TeachingService
    participant T2SQL as Text2SQLService
    participant MySQL as MySQL
    participant LLM as qwen-plus

    User->>SVC: "3班有多少男生？"
    SVC->>SVC: _is_data_query("3班有多少男生？")
    Note over SVC: 检测到: "有多少" → 走直接管道

    SVC->>T2SQL: generate_sql("3班有多少男生？")
    T2SQL->>LLM: NL → SQL prompt
    LLM-->>T2SQL: SELECT COUNT(*) FROM student<br/>WHERE class_id=3 AND gender='男'
    T2SQL-->>SVC: sql

    SVC->>SVC: validate_sql(sql)
    Note over SVC: 安全检查: 仅允许 SELECT

    SVC->>MySQL: SessionLocal() → execute(sql)
    MySQL-->>SVC: data_list: [{"count": 15}]

    SVC->>SVC: 构建格式化prompt<br/>注入真实数据 JSON

    SVC->>LLM: "基于以下真实数据回答老师的问题..."
    LLM-->>SVC: "3班共有15名男生。"

    SVC-->>User: (reply, ["AI问数"], [], [])
```

### 5.3 直接智能分析管道

```mermaid
sequenceDiagram
    participant User as 教师
    participant SVC as TeachingService
    participant LLM as qwen-plus
    participant TOOL as 智能分析工具
    participant CHART as ChartService
    participant T2SQL as Text2SQLService
    participant MySQL as MySQL

    User->>SVC: "帮我分析一下3班的男女比例，画个饼图"
    SVC->>SVC: _is_analysis_request()
    Note over SVC: 检测到: "分析"+"男女"+"饼图" → 走直接管道

    SVC->>LLM: 参数解析prompt
    Note over LLM: 从自然语言提取:<br/>analysis_type, class_id, top_n
    LLM-->>SVC: {"analysis_type": "gender_distribution", "class_id": 3}

    SVC->>SVC: 验证 analysis_type
    Note over SVC: 必须在6种类型之内

    SVC->>TOOL: invoke({analysis_type, class_id})
    TOOL->>T2SQL: 生成 SQL: 按性别分组统计
    T2SQL->>MySQL: 执行SQL
    MySQL-->>T2SQL: 结果: [男: 18, 女: 12]
    T2SQL-->>TOOL: data

    TOOL->>CHART: generate_pie_chart(data, title)
    CHART->>CHART: matplotlib 生成饼图
    CHART-->>TOOL: {"image_url": "/static/charts/chart_abc123.png"}

    TOOL-->>SVC: {"analysis": {...}, "image_url": "...", "chart_title": "3班性别分布"}

    SVC->>LLM: "基于以下分析数据生成报告..."
    LLM-->>SVC: Markdown格式分析报告

    SVC-->>User: (reply, ["智能分析"], [], [{url, prompt}])
    Note over User: 前端渲染: Markdown文本 + 图表PNG
```

### 5.4 图表提取与前端渲染

```mermaid
flowchart LR
    subgraph Backend["后端: _extract_chart_images()"]
        MSG["messages_list<br/>(Agent响应消息列表)"] --> CHECK{"msg.type == 'tool'<br/>AND msg.name == '智能分析'?"}
        CHECK -->|是| PARSE["_parse_chart_url(content)<br/>① JSON解析 image_url<br/>② 正则兜底"]
        CHECK -->|否| AI_CHECK{"msg.type == 'ai'<br/>AND content中有<br/>/static/charts/?"}
        AI_CHECK -->|是| REGEX["正则提取图表URL"]
        PARSE --> COLLECT["images.append({url, prompt})"]
        REGEX --> COLLECT
    end

    subgraph Frontend["前端: AgentChat.js"]
        API["api-client.js<br/>TeachingAPI.chat()"] --> EXTRACT["提取 data.images"]
        EXTRACT --> RENDER{"isChartImage(url)<br/>url.includes('/static/charts/')?"}
        RENDER -->|是| CHART_IMG["class='agent-chart-img'<br/>width:100%, max-width:400px<br/>点击放大预览"]
        RENDER -->|否| NORMAL_IMG["class='agent-img'<br/>80x80 缩略图"]
    end

    Backend --> Frontend

    style CHART_IMG fill:#c8e6c9
```

### 5.5 Agent 路径（通用对话）

当三个关键词检测都不命中时，走 Agent 路径。Agent 路径额外包含**数据查询预检**：

```mermaid
flowchart TD
    A["进入Agent路径"] --> B["构建上下文<br/>摘要 + 历史消息"]
    B --> C{"_is_data_query(user_input)?"}
    C -->|是| D["注入强制工具调用提醒<br/>SystemMessage:<br/>'🔴 必须先调用AI问数/<br/>班级统计/智能分析工具<br/>获取真实数据!'"]
    C -->|否| E["直接追加 HumanMessage"]
    D --> E
    E --> F["agent.invoke({messages})"]

    F --> G["_extract_tool_calls()<br/>从 ToolMessage + AIMessage.tool_calls<br/>+ additional_kwargs 三路提取"]
    F --> H["_extract_chart_images()<br/>从智能分析ToolMessage + AI消息<br/>提取图表URL"]

    G --> I["_save_generated_files()<br/>若使用了资源生成/行政辅助工具<br/>且 output_format != markdown<br/>调用 file_generator_service 生成文件"]

    H --> J["_clean_response()<br/>移除ReAct残留"]
    I --> J

    J --> K["保存消息 → 摘要检查"]
    K --> L["返回: (reply, tool_calls, download_files, chart_images)"]

    style D fill:#ffcdd2
```

### 5.6 文件上传与表格解析流程

```mermaid
flowchart TD
    A["POST /ai/teaching/chat-with-media<br/>message + files[]"] --> B["遍历上传文件"]

    B --> C{"文件扩展名?"}
    C -->|".xlsx/.xls/.csv"| D["表格文件处理"]
    C -->|其他| E["多媒体解析<br/>multimedia_parser_service"]

    D --> D1["file_parser_service.parse_table_file()"]
    D1 --> D2["返回: columns[], total_rows,<br/>preview_md, all_data_json"]
    D2 --> D3["构建 enhanced_input:<br/>注入表格预览Markdown<br/>提示Agent展示预览并询问导入"]

    E --> E1["multimedia_parser_service.parse_file()"]
    E1 --> E2["返回: parsed content description"]
    E2 --> E3["构建 enhanced_input:<br/>注入文件内容"]

    D3 --> F["调用 chat(enhanced_input)"]
    E3 --> F

    F --> G["Agent或直接管道处理"]
    G --> H["返回: reply + parsed_files + download_files"]

    style D fill:#e8f5e9
    style E fill:#fff3e0
```

---

## 7. 跨模块关注点

### 6.1 中间件体系

```mermaid
graph TB
    subgraph PreAgent["Agent 调用前"]
        SENSITIVE["敏感词过滤<br/>lin_daiyu_middleware.py<br/>_check_sensitive_content()"]
        EMOTION["情绪识别<br/>emotion_service.py<br/>13种情绪+2级红标词"]
    end

    subgraph InAgent["Agent 内部 (create_agent middleware)"]
        TOOL_LIMIT["ToolCallLimitMiddleware<br/>run_limit=8<br/>超限→阻止工具调用<br/>模型继续回复"]
        MODEL_LIMIT["ModelCallLimitMiddleware<br/>run_limit=12<br/>超限→终止执行<br/>注入提示消息"]
    end

    subgraph PostAgent["Agent 调用后"]
        CLEAN["响应清理<br/>_clean_response()<br/>移除ReAct残留"]
        FALLBACK["规则兜底<br/>_rule_based_reply()<br/>按情绪类型匹配"]
    end

    SENSITIVE --> EMOTION --> TOOL_LIMIT
    TOOL_LIMIT --> MODEL_LIMIT
    MODEL_LIMIT --> CLEAN
    CLEAN --> FALLBACK

    style SENSITIVE fill:#ffe0b2
    style TOOL_LIMIT fill:#ffccbc
    style MODEL_LIMIT fill:#ffcdd2
    style CLEAN fill:#fff9c4
```

### 6.2 工具调用限制中间件设计

```mermaid
sequenceDiagram
    participant Agent as ReAct Agent
    participant TLM as ToolCallLimitMiddleware
    participant MLM as ModelCallLimitMiddleware
    participant Tools as Tools

    loop 每轮迭代
        Agent->>MLM: before_model() 检查
        MLM->>MLM: model_call_count += 1
        alt model_call_count > 12
            MLM-->>Agent: 终止执行 + 提示消息
        end

        Agent->>Agent: LLM 推理
        Agent->>Agent: 决定调用工具

        Agent->>TLM: before_tool() 检查
        TLM->>TLM: tool_call_count += 1
        alt tool_call_count > 8
            TLM-->>Agent: 返回错误消息<br/>"已达到工具调用上限"
            Note over Agent: 模型看到错误后<br/>基于已有信息生成回复
        else tool_call_count <= 8
            TLM-->>Agent: 放行
            Agent->>Tools: 执行工具
            Tools-->>Agent: 工具结果
        end
    end

    Agent-->>Agent: 生成最终回复
```

### 6.3 请求鉴权体系

```mermaid
flowchart LR
    A["HTTP Request"] --> B{"白名单路径?<br/>/login, /docs, /redoc, /frontend, /static"}
    B -->|是| C["放行 (无需鉴权)"]
    B -->|否| D{"解析认证信息"}

    D --> D1["JWT Bearer Token"]
    D --> D2["X-API-Key Header"]

    D1 --> E["验证JWT → CurrentUser"]
    D2 --> E

    E --> F{"接口鉴权级别"}

    F -->|"require_auth_or_api_key"| G["放行<br/>(学生/教师均可)"]
    F -->|"require_teacher"| H{"user.role == 'teacher'?"}
    H -->|是| I["放行<br/>(仅教师)"]
    H -->|否| J["403 Forbidden"]

    style G fill:#e8f5e9
    style I fill:#e8f5e9
    style J fill:#ffcdd2
```

**鉴权分布**：
- 学生助手、知识库问答：`require_auth_or_api_key`
- 教学助手：`require_teacher`

### 6.4 数据层设计

```mermaid
erDiagram
    lin_daiyu_sessions ||--o{ lin_daiyu_messages : "CASCADE"
    teaching_sessions ||--o{ teaching_messages : "CASCADE"
    rag_conversation_sessions ||--o{ rag_conversation_messages : "CASCADE"
    knowledge_bases ||--o{ kb_documents : "逻辑关联(无FK)"

    lin_daiyu_sessions {
        int id PK
        string session_id UK
        string user_id
        text summary
        string persona
        datetime created_at
        datetime updated_at
        datetime expires_at
    }

    lin_daiyu_messages {
        int id PK
        int session_id FK
        string role
        text content
        string emotion
        text tool_calls
        datetime created_at
    }

    teaching_sessions {
        int id PK
        string session_id UK
        string user_id
        text summary
        datetime created_at
        datetime expires_at
    }

    teaching_messages {
        int id PK
        int session_id FK
        string role
        text content
        text tool_calls
        datetime created_at
    }

    knowledge_bases {
        int id PK
        string kb_id UK
        string name
        string domain
        text description
        int chunk_size
        int chunk_overlap
        string chunk_method
        int enable_hybrid
        int doc_count
        int chunk_count
        int qa_count
        string status
    }

    kb_documents {
        int id PK
        string doc_id UK
        string kb_id
        string original_filename
        string file_type
        int file_size
        string file_md5
        string status
        int progress
        int chunk_count
    }

    rag_conversation_sessions {
        int id PK
        string session_id UK
        string user_id
        string kb_id
        string title
        int message_count
    }

    rag_conversation_messages {
        int id PK
        int session_fk FK
        string role
        text content
        text rewritten_query
        text sources
    }
```

### 6.5 关键设计决策记录

| 决策 | 选择 | 理由 |
|------|------|------|
| Agent 框架 | LangChain ReAct (create_agent) | 内置 middleware 支持，工具调用标准化 |
| 教学助手路由 | 关键词匹配 + Agent 兜底 | ReAct Agent 不可靠，直接管道更可控 |
| 图表生成 | Matplotlib 服务端渲染 → PNG | 简单可靠，前端无需额外依赖 |
| 向量检索 | Milvus Dense + Sparse 双路 | 语义理解 + 关键词精确匹配互补 |
| 模型选择 | qwen-plus 主 / deepseek 备 | 成本与可用性平衡，3次失败自动切换 |
| 工具调用限制 | LangChain 内置中间件 | 生产级实现，避免自建维护成本 |
| 情绪识别 | 关键词匹配 (非LLM) | 低延迟，可离线工作，隐私友好 |
| 文档入库 | 同步保存 + 后台异步管线 | 上传体验流畅，处理耗时不影响HTTP响应 |
| 前端框架 | Vue 3 CDN (无构建步骤) | 部署简单，适合单体应用 |

---

## 8. 前端整合

### 7.1 AgentChat 组件架构

```
AgentChat.js (生产组件)
├── 标签页切换: 学生助手 | 知识库问答 | 教学助手 (教师可见)
├── 学生助手子功能:
│   ├── 角色选择器 (persona下拉 → 更新头像/欢迎语/输入框占位)
│   ├── 求职快捷按钮 (简历优化 / 模拟面试 / 模式切换)
│   └── 文件上传 (图片/视频/音频/文档)
├── 知识库问答子功能:
│   ├── KB选择器
│   └── 会话管理
├── 教学助手子功能:
│   ├── 文件上传 (Excel/CSV表格优先解析)
│   └── 下载文件列表
└── 通用功能:
    ├── Markdown渲染 (表格/代码/标题)
    ├── 图表图片渲染 (class='agent-chart-img', 点击放大)
    ├── 普通图片渲染 (class='agent-img', 缩略图)
    └── 语音输入 (录音 → Base64 → 实时转文字)
```

### 7.2 API 客户端对接

```javascript
// api-client.js 中的三个 API 类

// 学生助手
LinDaiyuAPI.chat(message, sessionId, persona)
// → GET /ai/student-assistant/chat → {content, emotion, images}

// 知识库问答
RAGAPI.ask(question, kbId, sessionId, options)
// → POST /ai/rag/ask/v2 → {question, answer, references, ...}

// 教学助手
TeachingAPI.chat(message, sessionId)
// → GET /ai/teaching/chat → {content, tool_calls, download_files, images}
```

---

## 9. 附录：文件清单

| 层 | 文件 | 核心职责 |
|----|------|---------|
| 统一入口-控制器 | `controllers/unified_chat_controller.py` | POST /ai/chat, /ai/chat/media |
| 统一入口-服务 | `services/unified_chat_service.py` | 意图路由编排 + 三路分发 |
| 意图分类器 | `services/intent_classifier.py` | 关键词+LLM 7种意图分类 |
| 模型路由器 | `middleware/model_router.py` | 按意图选模型 + per-intent故障切换 |
| 工具筛选器 | `services/tool_filter.py` | 按意图只暴露3-5个相关工具 |
| 学生助手-服务 | `services/lin_daiyu_service.py` | 核心对话逻辑、Agent创建、情绪/预警/摘要、chat_with_intent |
| 学生助手-工具 | `services/lin_daiyu_tools.py` | 飞花令/对联/作文点评/文学分析/情绪识别/图像生成 (6个Tool) |
| 学生助手-求职 | `services/lin_daiyu_career_tools.py` | RAG求职知识检索、简历优化/模拟面试联动 |
| 学生助手-CRUD | `services/lin_daiyu_crud_tools.py` | 成绩波动预警/行为异常检测/心理预警邮件/校长信箱 (全部已集成) |
| 学生助手-分析 | `services/lin_daiyu_analysis_tools.py` | 智能分析+图表生成 (教学助手复用，通过统一管道已接入) |
| 学生助手-情绪 | `services/emotion_service.py` | 13种情绪识别+3级强度+2级红标词+误判排除 |
| 学生助手-配置 | `config/personas.py` | 多角色配置 (林黛玉/温柔大姐姐 + 共享工具说明) |
| 学生助手-中间件 | `middleware/lin_daiyu_middleware.py` | 敏感词过滤+模型路由 (qwen↔deepseek) |
| 教学助手-服务 | `services/teaching_service.py` | 关键词路由+3条直接管道+Agent兜底+chat_with_intent |
| 教学助手-工具 | `services/teaching_tools.py` | 13个LangChain Tool (查询/生成/导入/操作/模板) |
| 教学助手-配置 | `config/teaching_config.py` | 专业教学助手角色设定 |
| 知识库-服务 | `services/ai/rag_service.py` | RAG问答核心 (检索+LLM生成) |
| 知识库-管理 | `services/rag/knowledge_base_service.py` | KB CRUD + Milvus Collection管理 |
| 知识库-摄取 | `services/rag/document_ingestion_service.py` | 文档解析→分块→向量化→入库管线 |
| 知识库-改写 | `services/rag/query_rewriting_service.py` | LLM查询改写 (指代消解+关键词提取) |
| 知识库-重排 | `services/rag/rerank_service.py` | gte-rerank Cross-Encoder重排序 |
| 知识库-记忆 | `services/rag/memory_service.py` | 对话记忆+用户偏好管理 |
| 嵌入 | `services/ai/embedding_service.py` | text-embedding-v4 稠密向量生成 |
| BM25 | `services/ai/bm25_service.py` | BM25稀疏向量生成 |
| T2SQL | `services/text2sql_service.py` | NL→SQL转换+安全验证 |
| 图表 | `services/chart_service.py` | Matplotlib图表生成 (饼图/柱状图/直方图) |
| 公共中间件 | `middleware/agent_middleware.py` | ToolCallLimit+ModelCallLimit (学生助手+教学助手共用) |
| 前端对话 | `Frontend/vue/js/AgentChat.js` | 三合一Agent对话组件 |
| 前端API | `Frontend/vue/js/api-client.js` | UnifiedChatAPI / LinDaiyuAPI / RAGAPI / TeachingAPI |

---

*文档版本：v2.0*
*更新日期：2026-05-12*
*基于源代码深度分析生成，新增统一入口管道章节*
