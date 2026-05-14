# 学生管理系统 Agent 需求文档 X

## 1. 文档说明

| 项目 | 说明 |
|------|------|
| 系统名称 | 沃林学生管理系统（含教务 CRUD、统计分析、AI 助手与多类 Agent） |
| 后端框架 | Python 3 + FastAPI + Uvicorn |
| 前端 | Vue 3（源码 `Frontend/vue/`，构建产物挂载 `Frontend/`） |
| 关系库 | MySQL（SQLAlchemy ORM） |
| 向量库 | Milvus（支持稠密 + 稀疏混合检索，多知识库 Collection） |
| 大模型 | 阿里云百炼 DashScope（通义千问 qwen-plus 主模型）；DeepSeek Chat Completions（备用模型）；阿里通义万相 wanx-v1（图像生成） |
| 文档定位 | 本需求文档聚焦三大 Agent 模块：**学生助手模块**、**知识库问答模块**、**教学助手模块** |
| 版本 | v2.0 |
| 更新日期 | 2026-05-12 |
| 主要更新 | 统一入口 POST /ai/chat + 意图分类 → 模型路由 → 工具筛选 → Agent 执行 |

---

## 2. 项目结构梳理（仅 Agent 相关部分）

```
student_management/                            # 根目录
│
├── main.py                                    # FastAPI 入口：路由注册、JWT 中间件
├── database.py                                # MySQL 连接、Session 管理
│
├── controllers/                               # HTTP 路由层（Agent 相关 5 文件）
│   ├── unified_chat_controller.py             #   统一 AI 对话入口（POST /ai/chat, /ai/chat/media）★新增
│   ├── lin_daiyu_controller.py                #   学生助手 Agent 控制器（旧端点，向后兼容）
│   ├── ai_rag_controller.py                   #   RAG 知识库问答控制器
│   ├── rag_kb_controller.py                   #   知识库管理控制器
│   └── teaching_controller.py                 #   教学助手 Agent 控制器（旧端点，向后兼容）
│
├── services/                                  # 业务服务层（Agent 相关 14 文件）
│   ├── unified_chat_service.py                #   统一聊天编排服务（意图路由 → 模型路由 → 工具筛选 → Agent执行）★新增
│   ├── intent_classifier.py                   #   意图分类器（关键词匹配 + LLM兜底，7种意图）★新增
│   ├── tool_filter.py                         #   工具筛选器（按意图只暴露3-5个相关工具）★新增
│   ├── lin_daiyu_service.py                   #   学生助手核心服务（ReAct Agent + 多角色 + chat_with_intent）
│   ├── lin_daiyu_tools.py                     #   学生助手才艺工具（飞花令/对联/作文点评/图像生成等，6个Tool）
│   ├── lin_daiyu_career_tools.py              #   学生助手求职工具（简历优化&模拟面试 RAG检索）
│   ├── lin_daiyu_crud_tools.py                #   学生助手 CRUD 工具（成绩波动/行为异常/心理预警/校长信箱/AI问数，全部已集成）
│   ├── lin_daiyu_analysis_tools.py            #   学生助手智能分析+图表工具（教学助手模块复用）
│   ├── emotion_service.py                     #   情绪识别服务（13种情绪 + 3级强度 + 二级红标词）
│   ├── emotion_advanced_service.py            #   高级情绪分析（成绩波动/行为异常检测）
│   ├── teaching_service.py                    #   教学助手核心服务（意图分类 + 工具筛选 + ReAct Agent + chat_with_intent）
│   ├── teaching_tools.py                      #   教学助手工具集（13个工具）
│   ├── multimedia_parser_service.py           #   多媒体解析服务（图片/视频/音频/文档）
│   └── ai/rag_service.py                      #   RAG 问答核心服务
│   ├── rag/knowledge_base_service.py          #   知识库 CRUD 服务
│   ├── rag/document_ingestion_service.py      #   文档摄取入库服务
│   ├── rag/memory_service.py                  #   会话记忆服务
│   ├── rag/query_rewriting_service.py         #   查询改写服务
│   ├── rag/rerank_service.py                  #   重排序服务
│   ├── ai/embedding_service.py                #   向量嵌入服务
│   ├── ai/bm25_service.py                     #   稀疏向量生成服务
│   └── text2sql_service.py                    #   NL → SQL 转换服务
│
├── repositories/                              # 数据访问层（Agent 相关 3 文件）
│   ├── lin_daiyu_repository.py                #   学生助手会话/消息持久化
│   ├── teaching_repository.py                 #   教学助手会话/消息持久化
│   └── vector_db.py                           #   Milvus 向量库操作封装
│
├── models/                                    # ORM 模型（Agent 相关 7 文件）
│   ├── lin_daiyu_session.py                   #   学生助手会话表
│   ├── lin_daiyu_message.py                   #   学生助手消息表
│   ├── teaching_session.py                    #   教学助手会话表
│   ├── teaching_message.py                    #   教学助手消息表
│   ├── knowledge_base.py                      #   知识库元数据表
│   ├── kb_document.py                         #   文档元数据表
│   └── rag_conversation.py                    #   RAG 对话记录表
│   ├── user_preference.py                     #   用户偏好表
│   └── suggestion.py                          #   校长信箱建议表
│
├── config/                                    # Agent 配置层（2 文件）
│   ├── personas.py                            #   学生助手多角色配置（林黛玉/温柔大姐姐 + 共享工具说明）
│   └── teaching_config.py                     #   教学助手角色配置
│
├── middleware/                                 # 中间件层
│   ├── lin_daiyu_middleware.py                #   敏感词过滤 + 模型路由（qwen ↔ deepseek 自动切换）
│   ├── model_router.py                        #   意图模型路由器（按意图选模型 + per-intent 故障切换）★新增
│   ├── agent_middleware.py                    #   Agent工具调用限制中间件（ToolCallLimit + ModelCallLimit）
│   └── permission.py                          #   通用权限中间件
│
├── dtos/                                      # Pydantic 请求/响应模型
│   ├── rag.py                                 #   RAG 问答 + 知识库管理 DTO
│   └── teaching_dto.py                        #   教学助手 DTO
│
├── security/                                  # 安全控制
│   ├── __init__.py                            #   require_auth_or_api_key 依赖注入
│   └── oauth2_with_apikey.py                 #   JWT + API Key 双重认证
│
└── Frontend/vue/                              # Vue 3 前端
    ├── src/components/
    │   ├── AgentChat.vue                      #   Agent 悬浮球对话框（纯 Vue 组件）
    │   └── Layout.vue                         #   全局布局（嵌入 AgentChat）
    └── js/
        ├── AgentChat.js                       #   Agent 对话核心前端组件
        └── api-client.js                      #   API 调用封装（LinDaiyuAPI / RAGAPI / TeachingAPI）
```

---

## 3. 用户与角色

- **学生**：可使用学生助手模块（林黛玉/温柔大姐姐等多角色），进行心理咨询、学习辅导、信息查询等。
- **教师 / 教务**：可使用学生助手模块（只读查询）+ 知识库问答模块 + 教学助手模块（全部功能，含批量数据导入与删除）；教学助手模块强制要求 `require_teacher` 鉴权。
- **管理员**：可管理知识库、查看统计信息、接收系统预警邮件和心理危机预警邮件。
- **鉴权**：除白名单路径外，请求头需携带 `Authorization: Bearer <JWT>` 或有效的 `X-API-Key`。学生助手模块使用 `require_auth_or_api_key`，教学助手模块使用 `require_teacher`。

---

## 4. 统一 AI 入口（★ v2.0 新增架构）

### 4.1 设计动机

v2.0 之前，三大 Agent 模块各用各的端点（学生助手 `/ai/student-assistant/chat`、知识库问答 `/ai/rag/ask/v2`、教学助手 `/ai/teaching/chat`），前端需要调用三套不同的 API。v2.0 引入统一入口 `POST /ai/chat`，按 `agent_type` 参数内部路由到对应模块。

### 4.2 统一入口架构

```
POST /ai/chat  (JSON)          POST /ai/chat/media  (multipart/form-data)
        │                              │
        └──────────┬───────────────────┘
                   ▼
         UnifiedChatService.chat()
                   │
        ┌──────────┼──────────┐
        ▼          ▼          ▼
    agent_type   agent_type  agent_type
     = "lin"     = "teaching"  = "rag"
        │          │          │
        ▼          ▼          ▼
   意图分类器   意图分类器   直接转发
   classify_   classify_   RagService
   intent()    intent()    .ask()
        │          │
        ▼          ▼
   模型路由器   模型路由器
   route_model() route_model()
        │          │
        ▼          ▼
   工具筛选器   工具筛选器
   filter_tools() filter_tools()
        │          │
        ▼          ▼
   LinDaiyuService TeachingService
   .chat_with_intent() .chat_with_intent()
```

### 4.3 意图分类器 (intent_classifier.py)

基于**关键词快速匹配 + LLM 兜底**的意图分类：

| 意图 | 触发词示例 | 适用 Agent |
|------|-----------|-----------|
| `chat` | 飞花令、对联、写诗、聊天、讲故事 | lin / teaching |
| `emotion_support` | 难过、崩溃、焦虑、压力大、失眠 | lin |
| `analysis` | 饼图、分析、占比、可视化、排名 | lin / teaching |
| `career` | 简历、面试、求职、STAR | lin |
| `data_query` | 有多少、成绩、薪资、查询、名单 | lin / teaching |
| `resource_gen` | 教案、PPT、PDF、练习题、家长信 | teaching |
| `batch_ops` | 批量导入、批量删除、模板下载 | teaching |

匹配逻辑：遍历有效意图的关键词列表，返回第一个命中的。无命中时走 LLM 兜底（调用 qwen-plus 分类）。

### 4.4 模型路由器 (middleware/model_router.py)

**能力路由**：按意图选择最合适的模型（非故障切换，是能力匹配）：

| 意图类别 | 首选模型 | 理由 |
|---------|---------|------|
| chat / emotion_support / career / knowledge_qa | **qwen-plus** | 中文文学、情感理解、创意生成 |
| data_query / analysis / resource_gen / batch_ops | **deepseek-chat** | 逻辑推理、结构化输出、数据分析 |

同时保留 **per-intent 故障计数**：同一意图下连续失败 3 次后自动切换到备选模型。

### 4.5 工具筛选器 (services/tool_filter.py)

意图分类后，**不再把全量 11-13 个工具都暴露给 Agent**，而是按意图只暴露 3-5 个相关工具：

| Agent | 意图 | 暴露工具 |
|-------|------|---------|
| lin | chat | flying_flower_game, couplet_game, essay_critique, literature_analysis, image_generation |
| lin | emotion_support | emotion_recognition, score_alert, behavior_anomaly_detection, send_red_flag_alert |
| lin | career | career_knowledge_search |
| lin | analysis | smart_analysis |
| lin | data_query | principal_mailbox |
| teaching | data_query | ai_data_query |
| teaching | analysis | smart_analysis |
| teaching | resource_gen | resource_generation, admin_document |
| teaching | batch_ops | batch_import_*, batch_assign_class, batch_delete_*, template_download |
| teaching | chat | ai_data_query, resource_generation |

### 4.6 chat_with_intent 方法

LinDaiyuService 和 TeachingService 均新增 `chat_with_intent()` 方法，接收预分类的 intent、预筛选的 tools、预路由的 model_client，**跳过服务内部的意图分类/工具筛选/模型选择逻辑**，直接执行 Agent。

### 4.7 新增 API 端点

| 方法 | 路径 | 摘要 | 鉴权 |
|------|------|------|------|
| POST | `/ai/chat` | 统一 AI 对话入口（JSON body） | auth_or_api_key |
| POST | `/ai/chat/media` | 统一 AI 对话入口（multipart/form-data，支持文件上传） | auth_or_api_key |

**统一入口请求体 (JSON)**：
```json
{
    "message": "三年级二班数学平均分多少？",
    "agent_type": "teaching",
    "session_id": "teaching_zhangsan",
    "persona": "lin_daiyu",
    "kb_id": "kb_abc123"
}
```

**参数说明**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| message | string | 是 | 用户输入 |
| agent_type | string | 否(默认"lin") | lin / teaching / rag |
| session_id | string | 否 | 会话ID |
| persona | string | 否 | 角色（仅 lin 有效） |
| kb_id | string | 否 | 知识库ID（仅 rag 有效） |

> **旧端点兼容**：`/ai/student-assistant/chat`、`/ai/lin-daiyu`、`/ai/teaching/chat`、`/ai/rag/ask/v2` 等旧端点继续保留，内部实现已委托给统一入口。

---

## 5. 模块一：学生助手模块

### 5.1 模块概述

学生助手模块是基于 LangChain ReAct Agent 范式构建的智能对话系统，支持多角色切换、情绪感知、心理健康监测、校园服务查询等功能。核心角色为"林黛玉"（半文半白、诗词典故风格），同时支持"温柔大姐姐"等扩展角色。

### 5.2 技术架构

```
前端 AgentChat 组件
    ↓ REST (POST /ai/chat 统一入口 或 GET /ai/student-assistant/chat 旧端点)
UnifiedChatService (统一编排层)
    ├── 意图分类器 (services/intent_classifier.py)
    │   └── 关键词匹配 + LLM兜底 → 7种意图
    ├── 模型路由器 (middleware/model_router.py)
    │   └── 按意图选模型: chat/emotion/career → qwen-plus, data/analysis → deepseek-chat
    ├── 工具筛选器 (services/tool_filter.py)
    │   └── 按意图只暴露 3-5 个相关工具
    ↓
服务 lin_daiyu_service.py (核心调度 — chat_with_intent)
    ├── 敏感词过滤 → middleware/lin_daiyu_middleware.py
    ├── 情绪识别 → services/emotion_service.py
    ├── 红标词预警 → 自动邮件发送 (services/email_service.py)
    ├── 对话上下文 → repositories/lin_daiyu_repository.py
    ├── LangChain ReAct Agent (create_agent)
    │   ├── LLM: 统一入口传入的 model_client (qwen-plus / deepseek-chat)
    │   ├── Middleware: agent_middleware.get_agent_middleware()
    │   │   ├── ToolCallLimitMiddleware (run_limit=8, exit_behavior="continue")
    │   │   └── ModelCallLimitMiddleware (run_limit=12, exit_behavior="end")
    │   ├── Tools (11个 LangChain Tool，经 tool_filter 筛选后 3-5 个)
    │   │   ├── 才艺工具 (lin_daiyu_tools.py): 飞花令/对联/作文点评/文学分析/情绪识别/图像生成
    │   │   ├── 求职工具 (lin_daiyu_career_tools.py): 求职知识检索（RAG召回简历/面试规范）
    │   │   └── CRUD工具 (lin_daiyu_crud_tools.py): 成绩波动预警/行为异常检测/心理预警邮件/校长信箱
    │   └── System Prompt: 角色配置 (config/personas.py) + 共享工具说明
    ├── 响应后处理: ReAct 残留清理 → 兜底规则回复
    ├── 对话持久化: 保存消息 → 定期摘要生成 (每10条触发, ~100字)
    └── 求职闭环: 简历优化→提取岗位/年限/技能→定制面试题库
```

> **v2.0 变化**：统一入口通过 `UnifiedChatService` 进入，走意图分类 → 模型路由 → 工具筛选 → Agent 执行，Agent 不再拿到全量工具。旧端点 (`/ai/student-assistant/chat`) 内部也委托给统一入口。

### 5.3 API 接口清单

| 方法 | 路径 | 摘要 | 鉴权 | 参数 |
|------|------|------|------|------|
| POST | `/ai/chat` | **★ 统一入口** — agent_type=lin 走学生助手 | auth_or_api_key | JSON: `message`, `agent_type`, `session_id`, `persona` |
| POST | `/ai/chat/media` | **★ 统一入口** — 支持文件上传 | auth_or_api_key | Form: `message`, `agent_type`, `session_id`, `persona`, `files[]` |
| GET | `/ai/student-assistant/chat` | 学生助手文本聊天（旧端点，向后兼容，内部委托统一入口） | auth_or_api_key | `message`(必填), `session_id`(可选), `persona`(可选) |
| POST | `/ai/student-assistant/chat-with-media` | 学生助手多媒体聊天（旧端点） | auth_or_api_key | Form: `message`, `session_id`, `persona`, `files[]` |
| GET | `/ai/lin-daiyu` | 学生助手文本聊天（旧路径） | auth_or_api_key | 同上 |
| POST | `/ai/lin-daiyu/chat-with-media` | 学生助手多媒体聊天（旧路径） | auth_or_api_key | 同上 |
| GET | `/ai/student-assistant/personas` | 获取可用角色列表 | auth_or_api_key | 无 |

### 5.4 请求/响应数据结构

**文本聊天请求**:
```
GET /ai/student-assistant/chat?message=我考试没考好&session_id=sess_123&persona=lin_daiyu
```

**文本聊天响应**:
```json
{
    "code": 200,
    "content": "想来这位同学心中定是不好受的。只是科举之事，原非一朝一夕之功，何须过于挂怀...",
    "emotion": "难过",
    "images": [
        {"url": "http://host/static/images/gen_xxx.png", "prompt": "一幅安慰人心的山水画"}
    ]
}
```

**多媒体聊天请求**:
```
POST /ai/student-assistant/chat-with-media
Content-Type: multipart/form-data
  message: "请帮我看看这个文件"
  session_id: "sess_123"
  persona: "lin_daiyu"
  files: [audio.mp3, photo.jpg]
```

**多媒体聊天响应**:
```json
{
    "code": 200,
    "content": "...",
    "emotion": "中性",
    "images": [],
    "parsed_media": [
        {"file": "audio.mp3", "file_id": "f_001", "type": "音频", "success": true},
        {"file": "photo.jpg", "file_id": "f_002", "type": "图片", "success": true}
    ]
}
```

**角色列表响应**:
```json
{
    "code": 200,
    "personas": [
        {
            "key": "lin_daiyu",
            "name": "林黛玉",
            "avatar": "/static/avatars/林黛玉.png",
            "welcome": "这位同学，不知有何心事？颦儿洗耳恭听。",
            "placeholder": "与颦儿说说话吧..."
        },
        {
            "key": "gentle_sister",
            "name": "温柔大姐姐",
            "avatar": "/static/avatars/温柔大姐姐.png",
            "welcome": "你好呀！姐姐在这里，有什么想聊的吗？",
            "placeholder": "跟姐姐说说心里话..."
        }
    ]
}
```

### 5.5 核心功能详解

#### 5.5.1 多角色支持

系统支持运行时角色切换，每个角色独立配置：

| 配置项 | 林黛玉 (lin_daiyu) | 温柔大姐姐 (gentle_sister) |
|--------|-------------------|--------------------------|
| 自称 | 颦儿 | 姐姐 |
| 风格关键词 | 半文半白、善用诗词典故、清高孤傲 | 温暖亲切、善解人意、耐心倾听 |
| 欢迎语 | "这位同学，不知有何心事？颦儿洗耳恭听。" | "你好呀！姐姐在这里，有什么想聊的吗？" |
| 情感共鸣 | 借古喻今、以诗寄情 | 共情理解、平等对话 |

角色切换流程：
1. 前端通过 `GET /ai/student-assistant/personas` 获取角色列表
2. 用户在下拉框中切换角色（前端传递 `persona` 参数）
3. 后端 `_set_persona()` 更新角色配置、清除 Agent 缓存
4. 新角色生成独立的 session_id（格式：`student_assistant_{user_id}_{persona}`）

#### 5.5.2 情绪识别系统

系统会对每条用户输入进行情绪分析，输出三种强度级别：

**情绪类型**（13种）：焦虑、委屈、难过、开心、迷茫、愤怒、孤独、自责、恐惧、无奈、期待、感恩、中性

**情绪强度分级**：

| 强度 | 触发条件 | 共情策略 |
|------|---------|---------|
| `normal` | 轻度情绪表达 | 温和共情，自然引导 |
| `elevated` | 中度情绪强度 | 深度共情，主动询问 |
| `severe` | 强烈情绪表达 | 危机干预策略，配合红标词检测 |

**情绪识别输出**：
```json
{
    "emotion": "难过",
    "intensity": "elevated",
    "empathy": "听你这么说，颦儿心里也跟着一沉。",
    "has_red_flag": false,
    "red_flag_tier": null
}
```

#### 5.5.3 二级红标词心理预警系统

系统实现了完善的心理危机识别与预警机制：

**HIGH 级红标词（31种）**——直接自杀/自伤/告别，**立即自动触发邮件预警**：

- 直接自杀意图："不想活了"、"想死"、"活不下去了"、"生无可恋"、"死了算了"、"结束一切"
- 自伤行为："自残"、"伤害自己"、"割腕"、"跳楼"
- 告别/后事："永别了"、"下辈子"、"如果有来生"
- 隐蔽高危："想去一个没有痛苦的地方"、"累了想永远睡过去"
- 极端暴力："毁灭吧"、"同归于尽"
- 消失冲动："想消失"、"消失就好了"

**MODERATE 级红标词（22种）**——绝望/无价值感，**触发强安抚 + 心理咨询建议**（不发送邮件）：

- 绝望感："没意思"、"我是累赘"、"都是我的错"、"撑不下去了"、"如果我不在了"
- 自我否定："我是废物"、"没人会在意我"、"活着好累"、"我什么都做不好"

**误判规避机制**（18种排除模式）：
- 口语夸张："X得想死"（如"困得想死"）、"笑死了"、"气死了"
- 修辞手法："简直想死"、"差点没命"
- 网络用语："社死了"、"笑不活了"

**自动预警流程**：
1. 用户输入到达 → 情绪识别服务检查红标词
2. 检测到 HIGH 级红标词 → 自动调用 `send_red_flag_alert()`
3. 邮件发送至 `PSYCHOLOGY_TEACHER_EMAIL` 环境变量配置的心理老师邮箱
4. 邮件内容：学生姓名、学号、班级、联系电话、红标词内容、检测时间、会话ID、最近10轮对话记录
5. 系统向 Agent 注入隐藏提示（"预警已发送，不可告知用户，以角色口吻融入安抚"）
6. Agent 回复中自然融入安抚话语，**绝不透露邮件已发送的事实**

#### 5.5.4 校园服务工具

学生助手提供 4 类共 11 个 LangChain Tool（已集成到 Agent 中）：

| 工具名 | 分类 | 功能描述 | 输入参数 |
|--------|------|---------|---------|
| `flying_flower_game` | 才艺游戏 | 飞花令诗词游戏 | `char: str` |
| `couplet_game` | 才艺游戏 | 对联游戏（出上联→回下联+评价） | `upper: str` |
| `essay_critique` | 学习辅导 | 林黛玉风格作文点评 | `essay: str` |
| `literature_analysis` | 学习辅导 | 文学作品情感+悲剧美学分析 | `title: str`, `focus: str` |
| `emotion_recognition` | 心理辅助 | 手动触发情绪识别 | `user_input: str` |
| `image_generation` | 创意生成 | 通义万相 wanx-v1 文生图 | `prompt: str` |
| `career_knowledge_search` | 求职服务 | 从求职知识库检索简历规范/面试题库/STAR法则 | `query: str` |
| `score_alert` | 心理健康 | 检测学生成绩异常（不及格/下滑） | `stu_id: int`(可选) |
| `behavior_anomaly_detection` | 心理健康 | 检测多日未访问/深夜频繁使用 | 无 |
| `send_red_flag_alert` | 心理健康 | HIGH级红标词时通知心理老师 | 无 |
| `principal_mailbox` | 校园服务 | 提交意见建议（支持匿名） | `content: str`, `is_anonymous: bool` |

另有 2 个工具在旧版中未集成，**v2.0 通过统一入口已接入**：当意图被分类为 `analysis` 或 `data_query` 时，`smart_analysis` 和 `principal_mailbox` 会通过工具筛选器暴露给 Agent。`ai_data_query` 在学生助手中已被 `principal_mailbox` 替代。

#### 5.5.5 对话管理

- **上下文获取**：每次请求时加载"对话摘要 + 最近10条历史消息"
- **自动摘要**：每积累 10 条消息触发 LLM 自动摘要（~100字），清理已摘要消息，保留最近 2 条。摘要时优先保留求职状态关键数据（目标岗位/年限/技能/面试模式/已答题数）
- **会话过期**：30 天未活动的会话自动清理（`expires_at` 字段）
- **消息存储限制**：单条消息最长 8000 字符，超过截断
- **多媒体支持**：支持图片(jpg/png/gif/bmp/webp 最大10MB)、视频(mp4/avi/mov/mkv 最大100MB)、音频(mp3/wav/m4a/ogg 最大50MB)、文档(txt/pdf/doc/docx/md 最大20MB)

#### 5.5.6 求职服务（简历优化 & 模拟面试）

系统集成求职闭环功能，通过专用 RAG 检索工具 + System Prompt 指令驱动：

**求职知识库**：
- 应用启动时自动创建 `career_guidance` 知识库（`main.py` 中 `ensure_career_knowledge_base()`）
- Milvus 集合：`kb_career_guidance_file_chunks` + `kb_career_guidance_qa_pairs`
- 用户在 Agent 对话中上传简历/面试文档后自动入库，供 `求职知识检索` 工具召回

**简历优化标准流程（10步）**：
1. 触发词"简历优化"/"改简历"→ 先调 `求职知识检索` 查规范
2. 接收简历文本，询问目标岗位/行业
3. 自动拆解简历结构：个人信息→工作经历→项目→技能→教育
4. 对标岗位，调 `求职知识检索` 查 JD 关键词
5. 输出六维评分表（专业度/匹配度/结构/亮点/空话/格式）
6. 分板块逐段批注：原文→问题→优化→理由
7. STAR 法则重构项目经历
8. 量化包装：模糊描述→数据化表达
9. 区分应届生/社招，输出 3 版（标注问题版/精简优化版/高端终版）
10. 记住用户岗位/年限/技能/项目亮点，供后续面试联动

**模拟面试标准流程**：
1. 触发词"模拟面试"→ 调 `求职知识检索` 查面试题库
2. 询问目标岗位、年限、面试阶段、模式
3. 生成专属题库，**每次只抛 1 题**
4. 四段式点评：亮点→不足→优化话术→高分参考
5. 回答 ≥5 题或用户说"结束面试"→ 输出复盘报告

**6种面试模式**：通用面/专业面/行为面/压力面/群面/高管终面

**联动规则**：简历优化→提取岗位/技能/项目→进入模拟面试时基于简历内容定制考题

**前端快捷入口**：Agent 对话框顶部显示"📄 简历优化"和"🎯 模拟面试"按钮，面试模式下显示"🔄 切换模式"下拉菜单

#### 5.5.7 模型容错机制

- **模型路由** (`LinDaiyuModelRouter`)：优先使用 `qwen-plus`（百炼），连续失败 3 次后自动切换至 `deepseek-chat`
- **响应清理**：自动移除 ReAct Agent 思考过程残留（Thought/Action/Observation 行、工具调用 JSON 块）
- **响应兜底**：清理后若为空，按情绪类型分发角色配置的规则回复；规则回复未命中则使用硬编码 fallback (13种情绪×1条)
- **连接管理**：每个请求结束后自动关闭数据库连接（`finally: db.close()`）

#### 5.5.8 Agent 工具调用限制中间件

为防止 Agent 陷入无限工具调用循环（Tool Call Loop），系统通过 LangChain 内置的 `ToolCallLimitMiddleware` 和 `ModelCallLimitMiddleware` 进行限制：

| 中间件 | 单次限制 | 超限行为 | 环境变量 |
|--------|---------|---------|---------|
| `ToolCallLimitMiddleware` | 8 次工具调用 | `exit_behavior="continue"`：阻止后续工具调用，让模型基于已有信息继续回复 | `AGENT_TOOL_CALL_RUN_LIMIT` |
| `ModelCallLimitMiddleware` | 12 轮模型调用 | `exit_behavior="end"`：直接终止执行，注入提示消息 | `AGENT_MODEL_CALL_RUN_LIMIT` |

**双重保护机制**：
1. 第一层（ToolCallLimit）：当 Agent 工具调用次数达到 8 次，后续 `tool_call` 会被替换为错误消息返回给模型，模型看到错误后可自然结束对话
2. 第二层（ModelCallLimit）：当 LLM 调用轮数达到 12 轮，Agent 立即终止执行，防止无限循环耗尽资源

**集成方式**：通过 `create_agent(middleware=get_agent_middleware())` 一次性注入两个中间件，学生助手和教学助手均受此保护。默认值可通过环境变量配置。

---

## 6. 模块二：知识库问答模块

### 5.1 模块概述

知识库问答模块提供基于 **Milvus 向量数据库**的 RAG（检索增强生成）能力，支持多知识库管理、文档自动入库、QA 对管理、混合检索（稠密 Dense + 稀疏 Sparse BM25）、查询改写、重排序（Re-rank）、对话记忆与用户偏好配置。

### 5.2 技术架构

```
前端 RAG 问答界面
    ↓ REST
控制器层
    ├── ai_rag_controller.py        (RAG 问答接口)
    └── rag_kb_controller.py        (知识库管理接口)
    ↓
服务层
    ├── RagService                  (问答核心：检索 + LLM 生成)
    │   ├── EmbeddingService        (文本 → 稠密向量)
    │   ├── SparseVectorGenerator   (BM25 稀疏向量生成)
    │   ├── RerankService           (重排序，提高召回精度)
    │   ├── QueryRewritingService   (查询改写，提升检索质量)
    │   └── MemoryService           (对话记忆管理)
    ├── KnowledgeBaseService         (知识库 CRUD + Milvus Collection 管理)
    └── DocumentIngestionService    (文档摄取管线：解析→切片→向量化→入库)
    ↓
数据层
    ├── MySQL (知识库/文档元数据/会话/偏好)
    └── Milvus (向量存储：file_chunks + qa_pairs Collection)
```

### 5.3 API 接口清单

#### 5.3.1 RAG 问答接口

| 方法 | 路径 | 摘要 | 鉴权 | 关键参数 |
|------|------|------|------|---------|
| POST | `/ai/rag/ask` | RAG 问答（密集向量检索） | auth_or_api_key | `question`, `top_k_chunks`, `top_k_qa` |
| POST | `/ai/rag/ask/hybrid` | RAG 问答（混合向量检索 Dense + Sparse） | auth_or_api_key | `question`, `top_k_chunks`, `top_k_qa`, `alpha` |
| POST | `/ai/rag/ask/v2` | RAG 问答 V2（多KB / 记忆 / 重排 / 改写） | auth_or_api_key | `question`, `kb_id`, `session_id`, `enable_rerank`, `enable_query_rewriting` |
| POST | `/ai/rag/ask/hybrid/v2` | RAG 混合问答 V2 | auth_or_api_key | 同上 + `alpha` |
| GET | `/ai/rag/health` | RAG 服务健康检查 | auth_or_api_key | 无 |

#### 5.3.2 知识库管理接口

| 方法 | 路径 | 摘要 | 鉴权 |
|------|------|------|------|
| POST | `/ai/rag/knowledge-bases` | 创建知识库 | auth_or_api_key |
| GET | `/ai/rag/knowledge-bases` | 列出知识库 | auth_or_api_key |
| GET | `/ai/rag/knowledge-bases/{kb_id}` | 获取知识库详情 | auth_or_api_key |
| PUT | `/ai/rag/knowledge-bases/{kb_id}` | 更新知识库 | auth_or_api_key |
| DELETE | `/ai/rag/knowledge-bases/{kb_id}` | 删除知识库 | auth_or_api_key |
| GET | `/ai/rag/knowledge-bases/{kb_id}/stats` | 知识库统计（chunk/QA 数量） | auth_or_api_key |

#### 5.3.3 文档管理接口

| 方法 | 路径 | 摘要 | 鉴权 |
|------|------|------|------|
| POST | `/ai/rag/knowledge-bases/{kb_id}/documents` | 上传文档（异步后台入库） | auth_or_api_key |
| GET | `/ai/rag/knowledge-bases/{kb_id}/documents` | 列出文档列表 | auth_or_api_key |
| GET | `/ai/rag/knowledge-bases/{kb_id}/documents/{doc_id}` | 获取文档处理状态 | auth_or_api_key |
| DELETE | `/ai/rag/knowledge-bases/{kb_id}/documents/{doc_id}` | 删除文档（同时删除向量数据） | auth_or_api_key |
| POST | `/ai/rag/knowledge-bases/{kb_id}/qa-pairs` | 批量添加 QA 对 | auth_or_api_key |

#### 5.3.4 对话会话接口

| 方法 | 路径 | 摘要 | 鉴权 |
|------|------|------|------|
| POST | `/ai/rag/sessions` | 创建对话会话 | auth_or_api_key |
| GET | `/ai/rag/sessions` | 列出用户所有会话 | auth_or_api_key |
| GET | `/ai/rag/sessions/{session_id}` | 获取会话历史消息 | auth_or_api_key |
| DELETE | `/ai/rag/sessions/{session_id}` | 删除会话 | auth_or_api_key |

#### 5.3.5 用户偏好接口

| 方法 | 路径 | 摘要 | 鉴权 |
|------|------|------|------|
| GET | `/ai/rag/preferences` | 获取用户偏好配置 | auth_or_api_key |
| PUT | `/ai/rag/preferences` | 更新用户偏好配置 | auth_or_api_key |

### 5.4 请求/响应数据结构

**RAG 问答 V2 请求**:
```json
POST /ai/rag/ask/v2
{
    "question": "《红楼梦》中林黛玉的葬花词体现了怎样的人生观？",
    "kb_id": "kb_abc123",
    "session_id": "sess_456",
    "top_k_chunks": 5,
    "top_k_qa": 3,
    "enable_rerank": true,
    "enable_query_rewriting": true
}
```

**RAG 问答响应**:
```json
{
    "question": "《红楼梦》中林黛玉的葬花词体现了怎样的人生观？",
    "answer": "葬花词体现了林黛玉对生命短暂、美好易逝的深切感悟...",
    "references": [
        {
            "source": "红楼梦_第27回.txt",
            "content": "花谢花飞花满天，红消香断有谁怜...",
            "score": 0.92,
            "doc_id": "doc_001"
        }
    ],
    "chunks_count": 5,
    "qa_pairs_count": 3,
    "data": {
        "session_id": "sess_456"
    }
}
```

**创建知识库请求**:
```json
POST /ai/rag/knowledge-bases
{
    "name": "校规校纪库",
    "domain": "学校规章制度",
    "description": "沃林学校校园管理规定、学生手册、奖惩条例等",
    "chunk_size": 1200,
    "chunk_overlap": 120,
    "chunk_method": "recursive",
    "enable_hybrid": true
}
```

**创建知识库响应**:
```json
{
    "code": 200,
    "message": "知识库创建成功",
    "data": {
        "kb_id": "a1b2c3d4e5f6",
        "name": "校规校纪库",
        "domain": "学校规章制度",
        "description": "沃林学校校园管理规定、学生手册、奖惩条例等",
        "status": "active"
    }
}
```

**文档上传请求**:
```
POST /ai/rag/knowledge-bases/a1b2c3d4e5f6/documents
Content-Type: multipart/form-data
  file: 学生手册_2025.pdf
  chunk_method: recursive
  chunk_size: 1200
  chunk_overlap: 120
```

**文档上传响应**:
```json
{
    "code": 200,
    "message": "文档已提交，后台处理中",
    "data": {"doc_id": "doc_xyz789"}
}
```

**用户偏好配置响应**:
```json
{
    "code": 200,
    "message": "success",
    "data": {
        "default_kb_id": "kb_abc123",
        "preferred_kbs": ["kb_abc123", "kb_def456"],
        "search_top_k": 5,
        "search_alpha": 0.7,
        "enable_rerank": true,
        "enable_query_rewriting": true,
        "enable_memory": true
    }
}
```

### 5.5 核心功能详解

#### 5.5.1 多知识库管理

- **每个知识库独立**对应 MySQL 元数据 + Milvus 两个 Collection（`kb_{id}_file_chunks`、`kb_{id}_qa_pairs`）
- **系统默认知识库** (`default_extracurricular`)：课外读物，首次启动自动创建
- **知识库配置**：每个知识库可独立配置切片大小（默认 1200）、重叠长度（默认 120）、切片方法（recursive / sliding window）、是否启用混合检索
- **自动 KB 选择**：未指定 `kb_id` 时，自动选择第一个有向量数据（chunk_count > 0 或 qa_count > 0）的活跃知识库

#### 5.5.2 双路混合检索

| 检索方式 | 实现 | 适用场景 |
|---------|------|---------|
| 稠密向量检索（Dense） | EmbeddingService 生成 1024 维向量 → Milvus IVF_FLAT 索引 | 语义相似度匹配 |
| 稀疏向量检索（Sparse） | BM25 算法生成稀疏向量 → Milvus SPARSE_INVERTED_INDEX | 关键词精确匹配 |

- **混合权重** `alpha`：控制 Dense vs Sparse 的融合比例（默认 0.7，即 70%语义 + 30%关键词）
- **混合检索公式**：`hybrid_score = alpha * dense_score + (1-alpha) * sparse_score`

#### 5.5.3 查询改写（Query Rewriting）

- 基于 LLM（qwen-plus）的查询改写，将口语化/模糊问题转化为精确检索查询
- 改写策略包括：同义词扩展、指代消解、关键词提取、多角度改写
- 可通过 `enable_query_rewriting` 参数控制开关

#### 5.5.4 重排序（Re-ranking）

- `RerankService` 对初步检索结果进行二次排序
- 提升精确度：将最相关的文档排列到前列
- 处理流程：检索 Top-K → 重排序 → 取最终 Top-N 送入 LLM 生成答案

#### 5.5.5 文档摄取管线

```
上传文件 → 保存到本地 → 创建文档记录（status=processing）
    ↓ 后台异步
解析文档 → 文本分块 → 生成稠密向量 + 稀疏向量
    ↓
存入 Milvus file_chunks Collection → 更新文档状态（status=completed）
```

- **支持格式**：txt、md、docx、pdf、xlsx、csv
- **切片方法**：
  - `recursive`：递归字符分割（默认，兼容性好）
  - `sliding_window`：滑动窗口切片（`rag/sliding_chunking_core.py`）
- **处理状态追踪**：`status` 字段 (`pending` → `processing` → `completed` / `error`)，`progress` 百分比

#### 5.5.6 QA 对管理

- 支持批量添加 QA 对（问答对）
- 每个 QA 对生成稠密向量（可选稀疏向量），存入 `qa_pairs` Collection
- 搜索时同时检索文档块和 QA 对，按分数融合排序

#### 5.5.7 对话记忆

- **会话管理**：create / list / get / delete
- **消息持久化**：role (user/assistant)、content、rewritten_query、sources
- **上下文窗口**：最近 50 条消息
- **用户偏好持久化**：default_kb_id、preferred_kbs、search_top_k、search_alpha、enable_rerank、enable_query_rewriting、enable_memory

#### 5.5.8 LLM 生成

- **模型**：qwen-plus（百炼 DashScope）
- **System Prompt**：`"你是一个知识渊博、回答准确的AI知识问答助手。请根据参考内容回答用户的问题。"`
- **答案生成**：基于检索结果（文档块 + QA 对）的上下文，由 LLM 生成最终答案
- **引用溯源**：响应中包含所有参考来源（文件名、内容片段、相似度分数）

---

## 7. 模块三：教学助手模块

### 6.1 模块概述

教学助手模块是为教师/教务专门设计的 AI 辅助教学系统，基于 LangChain ReAct Agent 范式，提供备课支持、资源生成、学情分析、行政辅助、批量数据操作等能力。仅允许教师角色访问。

### 7.2 技术架构

```
前端 AgentChat 组件（isTeacher=true 时显示"教学助手"标签页）
    ↓ REST (POST /ai/chat 统一入口 或 GET /ai/teaching/chat 旧端点)
UnifiedChatService (统一编排层)
    ├── 意图分类器 (services/intent_classifier.py)
    │   └── 关键词匹配 + LLM兜底 → 教学相关意图
    ├── 模型路由器 (middleware/model_router.py)
    │   └── data_query/analysis/resource_gen/batch_ops → deepseek-chat, chat → qwen-plus
    ├── 工具筛选器 (services/tool_filter.py)
    │   └── 按意图只暴露 1-8 个相关工具
    ↓
服务 teaching_service.py (核心调度 — 意图分类 + 工具筛选 + Agent 执行)
    ├── 统一入口通过 UnifiedChatService → 意图分类器 → 模型路由器 → 工具筛选器 → Agent
    ├── System Prompt: 专业严谨的教学助手角色设定（含数据查询铁律——必须先调工具再回答）
    ├── LangChain ReAct Agent（所有请求统一走 Agent 路径）
    │   ├── Middleware: agent_middleware.get_agent_middleware()
    │   │   ├── ToolCallLimitMiddleware (run_limit=8, exit_behavior="continue")
    │   │   └── ModelCallLimitMiddleware (run_limit=12, exit_behavior="end")
    │   ├── Tools (13个 LangChain Tool，经 tool_filter 筛选后 1-8 个)
    │   │   ├── 数据查询: AI问数 / 班级统计 / 智能分析
    │   │   ├── 内容生成: 资源生成 / 行政辅助
    │   │   ├── 批量导入: 批量导入学生 / 成绩 / 就业 / 教师
    │   │   ├── 批量操作: 批量分配班级 / 批量删除学生 / 批量删除成绩
    │   │   └── 辅助工具: 模板下载
    │   └── 数据查询预检: System Prompt 强制要求先调用工具获取数据再回答
    ├── 响应后处理: ReAct 残留清理 / 图表URL提取 / 文件生成保存
    └── 持久化: 保存消息 → 定期摘要生成
```

> **v2.0 变化**：统一入口通过 `UnifiedChatService` 进入。`chat_with_intent()` 接收预分类的意图、预筛选的工具和预路由的模型客户端，跳过服务内部的分类/筛选/路由逻辑。

### 6.3 API 接口清单

| 方法 | 路径 | 摘要 | 鉴权 | 参数 |
|------|------|------|------|------|
| GET | `/ai/teaching/chat` | 教学助手文本聊天 | `require_teacher` | `message`(必填), `session_id`(可选) |
| POST | `/ai/teaching/chat-with-media` | 教学助手多媒体聊天（支持文件上传） | `require_teacher` | Form: `message`, `session_id`, `files[]` |

### 6.4 请求/响应数据结构

**文本聊天请求**:
```
GET /ai/teaching/chat?message=帮我设计一份关于二次函数的教案&session_id=teach_001
```

**文本聊天响应**:
```json
{
    "code": 200,
    "content": "# 二次函数教学设计\n\n## 一、教学目标\n...",
    "tool_calls": ["资源生成"],
    "download_files": [
        {
            "file_id": "f_download_001",
            "filename": "二次函数教案.docx",
            "file_type": "docx",
            "download_url": "/api/files/download/f_download_001"
        }
    ]
}
```

**多媒体聊天请求**:
```
POST /ai/teaching/chat-with-media
Content-Type: multipart/form-data
  message: "请把这些学生信息导入系统"
  session_id: "teach_001"
  files: [student_list.xlsx]
```

**多媒体聊天响应**:
```json
{
    "code": 200,
    "content": "已解析表格，共 35 条学生记录。确认导入吗？...",
    "tool_calls": ["批量导入学生"],
    "parsed_files": [
        {
            "filename": "student_list.xlsx",
            "type": "table",
            "success": true,
            "columns": ["姓名", "班级", "性别", "年龄", "专业"],
            "total_rows": 35,
            "preview_md": "| 姓名 | 班级 | 性别 | ... |\n|------|------|------|-----|\n| 张三 | 3班  | 男   | ... |"
        }
    ],
    "download_files": []
}
```

### 6.5 核心功能详解

#### 6.5.1 教学角色设定

教学助手采用专业严谨的角色设定，核心原则：

- **专业高效**：回答直击要点，逻辑清晰，避免冗长寒暄
- **深度辅助**：提供多维度的教学建议（导入方式、互动环节设计、难点突破策略）
- **启发创新**：提供多种教学视角（PBL项目式学习、翻转课堂等）
- **客观严谨**：引用数据、文献、知识点需准确无误

#### 6.5.2 工具集（13个）

**数据查询类（3个）**：

| 工具名 | 功能 | 输入参数 |
|--------|------|---------|
| `ai_data_query` | 自然语言跨表查询学生/成绩/班级/就业 | `question: str` |
| `class_stats` | 6种统计分析：性别分布 / 班级平均分 / 成绩分布 / 薪资排名 / 年龄分布 / 班级人数 | `analysis_type`, `class_id`, `exam_order`, `top_n` |
| `smart_analysis` | 数据分析 + 图表生成（饼图/柱状图/直方图） | `analysis_type`, `class_id`, `top_n` |

**内容生成类（2个）**：

| 工具名 | 功能 | 资源类型 | 输出格式 |
|--------|------|---------|---------|
| `resource_generation` | 教学资源生成 | 教案(lesson_plan) / PPT大纲(ppt_outline) / 课堂活动(classroom_activity) / 练习题(exercise_set) / 板书设计(board_design) / 互动游戏(interactive_game) | markdown(默认) / pptx / pdf / docx / xlsx / csv |
| `admin_document` | 行政文档生成 | 家长信(parent_letter) / 班级通知(class_notice) / 期末评语(final_evaluation) | markdown(默认) / docx / pdf |

**output_format 使用规则（重要）**：
- 用户说「生成PPT」→ 必须设 `output_format=pptx`
- 用户说「生成PDF/导出PDF」→ 必须设 `output_format=pdf`
- 用户说「生成Word/导出Word」→ 必须设 `output_format=docx`
- 用户说「生成Excel/导出表格」→ 必须设 `output_format=xlsx`
- 用户说「导出CSV」→ 必须设 `output_format=csv`
- 未指定格式 → `output_format=markdown`（默认）

**批量导入类（4个）**：

| 工具名 | 功能 | 触发条件 |
|--------|------|---------|
| `batch_import_students` | 批量导入学生信息 | 老师上传 Excel/CSV 并确认 |
| `batch_import_scores` | 批量导入考试成绩 | 老师上传 Excel/CSV 并确认 |
| `batch_import_employment` | 批量导入就业信息 | 老师上传 Excel/CSV 并确认 |
| `batch_import_teachers` | 批量导入教师信息 | 老师上传 Excel/CSV 并确认 |

**批量操作类（3个）**：

| 工具名 | 功能 | 安全约束 |
|--------|------|---------|
| `batch_assign_class` | 批量将学生分配到指定班级 | 需先列出名单和目标班级，确认后执行 |
| `batch_delete_students` | 批量软删除学生 | **不可逆！**需先列出待删除项 → 二次确认 → 才可执行 |
| `batch_delete_scores` | 批量删除成绩记录 | **不可逆！**需先列出待删除项 → 二次确认 → 才可执行 |

**辅助工具（1个）**：

| 工具名 | 功能 | 输入参数 |
|--------|------|---------|
| `template_download` | 生成批量导入 Excel 模板 | `template_type`: student / teacher / score / employment |

#### 6.5.3 意图路由架构

教学助手采用**意图分类 + 工具筛选 + Agent 执行**的统一架构，所有请求（含数据查询、图表分析、资源生成）均走 ReAct Agent 路径：

```
用户请求 → UnifiedChatService
    │
    ├── ① classify_intent() → 意图分类
    │   识别: data_query / analysis / resource_gen / batch_ops / chat 等
    │
    ├── ② route_model() → 模型路由
    │   data_query/analysis/resource_gen/batch_ops → deepseek-chat
    │   chat → qwen-plus
    │
    ├── ③ filter_tools() → 工具筛选
    │   按意图只暴露 1-8 个相关工具，避免 Agent 误调用
    │
    └── ④ Agent 执行
        chat_with_intent(tools, model_client) → ReAct Agent 自主调用工具
```

**设计理由**：不再使用关键词路由绕过 Agent，而是通过以下三层保障 Agent 可靠性：

| 保障层 | 机制 | 效果 |
|--------|------|------|
| System Prompt 铁律 | "任何涉及数据的查询，必须先调用工具再回答，严禁编造数据" | 从 prompt 层面强制 Agent 走工具路径 |
| 工具筛选 | 按意图只暴露 1-8 个相关工具（如 data_query 意图只给 AI问数 + 智能分析） | Agent 不会拿到无关工具，降低误调用概率 |
| 模型路由 | 复杂意图（数据分析/资源生成）用更强的 deepseek-chat 模型 | 确保 Agent 正确理解意图并调用工具 |

**① 数据查询流程**（意图 = data_query）：
1. `classify_intent` 识别为 `data_query`
2. `filter_tools` 暴露 `AI问数` + `智能分析` 等 2-3 个工具
3. Agent 收到用户问题 + System Prompt 铁律 → 自主调用 `AI问数` 工具
4. `AI问数` 内部调用 `text2sql_service.generate_sql()` 生成 SQL → 验证安全性 → 执行查询
5. 查询结果返回 Agent → Agent 格式化回复
6. 返回格式化的回复 + `tool_calls=["AI问数"]`

**② 智能分析流程**（意图 = analysis）：
1. `classify_intent` 识别为 `analysis`
2. `filter_tools` 暴露 `智能分析` 等工具
3. Agent 调用 `智能分析` 工具（传入分析类型、班级等参数）
4. 工具内部执行 Text2SQL 查询 → 数据处理 → Matplotlib 生成图表 PNG 到 `static/charts/`
5. 将分析结果数据 + 图表 URL 返回 Agent → Agent 格式化 Markdown 回复
6. 返回 `(reply, ["智能分析"], [], [{url, prompt}])`

**③ 资源生成流程**（意图 = resource_gen）：
1. `classify_intent` 识别为 `resource_gen`
2. `filter_tools` 暴露 `资源生成` / `行政辅助` 工具
3. 若用户明确要求文件格式（pptx/pdf/docx/xlsx/csv），Agent 调用工具时传入 `output_format`
4. 工具调用 LLM 生成内容 → 调用 `file_generator_service.generate_file()` 生成可下载文件
5. 若用户未明确要求文件，Agent 直接在对话中用 Markdown 回复

**图表显示**：智能分析生成的 PNG 图表保存到 `static/charts/` 目录，前端通过 `<img>` 标签渲染，支持点击放大查看。

#### 6.5.4 文件上传与表格解析

支持的文件类型：

| 类型 | 扩展名 | 大小限制 | 处理方式 |
|------|--------|---------|---------|
| 表格 | xlsx, xls, csv | 10MB | 自动解析为表格预览，供老师确认后批量导入 |
| 图片 | jpg, jpeg, png, gif, bmp, webp | 10MB | 内容解析识别 |
| 视频 | mp4, avi, mov, mkv | 100MB | 内容分析 |
| 音频 | mp3, wav, m4a, ogg | 50MB | 语音转文字 |
| 文档 | txt, pdf, doc, docx, md | 20MB | 文本提取 |

**表格处理流程**：
1. 老师上传 Excel/CSV → 系统解析为表格预览（前几行 + 列名 + 总行数）
2. 系统展示预览数据，请求老师确认字段映射
3. 老师确认 → 调用对应批量导入工具执行入库
4. 返回导入结果（成功/失败条数）

#### 6.5.5 对话管理

- **上下文管理**：同学生助手模块（摘要 + 历史消息机制）
- **消息存储**：独立使用 `teaching_sessions` + `teaching_messages` 表
- **超长输出处理**：最大 8000 字符截断
- **文件下载**：生成的文件通过 `file_generator_service` 保存并返回 `download_url`

#### 6.5.6 安全约束

- **强制教师鉴权**：所有教学助手端点使用 `require_teacher` 依赖，非教师角色返回 403
- **批量删除二次确认**：批量删除操作不可直接执行，必须先列出待删除项并请求用户二次确认
- **敏感词过滤**：同学生助手模块的敏感词检查机制
- **数据安全验证**：Text2SQL 查询需通过安全验证（仅允许 SELECT 操作）

---

## 8. 三模块对比总结

| 维度 | 学生助手模块 | 知识库问答模块 | 教学助手模块 |
|------|------------|--------------|------------|
| **目标用户** | 学生为主，教师亦可 | 所有用户 | 教师/教务专用 |
| **核心能力** | 心理陪伴 + 校园服务 + 学习辅导 | 知识检索 + 文档问答 | 备课辅助 + 资源生成 + 数据管理 |
| **角色系统** | 多角色可切换（林黛玉/温柔大姐姐） | 无 | 固定（专业教学助手） |
| **Agent 范式** | LangChain ReAct | 传统 RAG 管线 | LangChain ReAct + 意图分类 + 工具筛选 |
| **工具数量** | 11 个（+2个已定义未集成） | 无（检索管线） | 13 个 |
| **检索方式** | Text2SQL (NL→SQL) | Milvus 混合检索 (Dense+Sparse) | Text2SQL (NL→SQL) |
| **文件支持** | 多媒体输入（图片/视频/音频/文档） | 文档入库（txt/md/docx/pdf/xlsx/csv） | 表格解析+文件上传 |
| **情绪感知** | 13种情绪 + 3级强度 + 红标词预警 | 无 | 无 |
| **输出格式** | 纯文本 + 图片 | 纯文本 + 引用 | markdown/pptx/pdf/docx/xlsx/csv + 文件下载 + 图表PNG |
| **中间件** | ToolCallLimit + ModelCallLimit + 敏感词过滤 + 模型路由 | 无 | ToolCallLimit + ModelCallLimit + 敏感词过滤 + 模型路由 |
| **对话模型** | `lin_daiyu_sessions/messages` | `rag_conversations` | `teaching_sessions/messages` |
| **鉴权级别** | `require_auth_or_api_key` | `require_auth_or_api_key` | `require_teacher` |
| **模型** | qwen-plus (主) / deepseek-chat (备) | qwen-plus | qwen-plus (主) / deepseek-chat (备) |
| **报警机制** | 红标词→自动邮件预警心理老师 | 无 | 无 |

---

## 9. 外部依赖与配置

### 8.1 环境变量配置

```bash
# 数据库
SMS_SQLALCHEMY_URL=mysql+pymysql://user:pass@localhost:3306/student_management

# JWT
SECRET_KEY=your-secret-key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# 百炼 DashScope
DASHSCOPE_API_KEY=sk-xxxxxxxx

# DeepSeek（备用模型）
DEEPSEEK_API_KEY=sk-xxxxxxxx

# Milvus 向量库
MILVUS_URI=http://localhost:19530
MILVUS_DB_NAME=student_management

# 邮件预警
SMTP_HOST=smtp.163.com
SMTP_PORT=25
SMTP_USER=your-email@163.com
SMTP_PASS=your-password
SMTP_USE_TLS=false
ADMIN_EMAIL=admin@foxmail.com
PSYCHOLOGY_TEACHER_EMAIL=psychology_teacher@school.edu.cn

# 图像生成
WANX_API_KEY=sk-xxxxxxxx
```

### 8.2 外部服务依赖

| 服务 | 用途 | 必需 |
|------|------|------|
| MySQL | 所有业务数据和对话记录持久化 | 是 |
| Milvus | 知识库向量存储与检索 | 知识库问答模块必需 |
| 百炼 DashScope (qwen-plus) | 主 LLM + 嵌入向量 + 图像生成 | 是 |
| DeepSeek Chat | 备用 LLM（qwen 故障时自动切换） | 建议配置 |
| SMTP 邮件服务器 | 心理预警邮件、校长信箱日报、系统错误报告 | 心理预警功能必需 |

---

## 10. 前端整合

三个模块在前端通过 `AgentChat.js` 组件统一呈现：

- **左上角标签页切换**：学生助手 / 知识库问答 / 教学助手（仅教师可见）
- **学生助手额外功能**：角色下拉选择器（林黛玉/温柔大姐姐），显示角色头像和欢迎语；求职快捷按钮（📄简历优化 / 🎯模拟面试 + 模式切换）
- **通用功能**：文本输入、文件上传（拖拽/粘贴/点击）、语音录音、消息展示（Markdown 渲染）、图片预览
- **下载功能**：教学助手生成的文件通过下载链接获取

### 前端组件文件清单

| 文件 | 功能 |
|------|------|
| `Frontend/vue/src/components/AgentChat.vue` | Agent 悬浮球对话框（Vue 3 单文件组件） |
| `Frontend/vue/src/components/Layout.vue` | 全局布局（嵌入 AgentChat） |
| `Frontend/vue/js/AgentChat.js` | Agent 对话核心逻辑（JS + template） |
| `Frontend/vue/js/api-client.js` | API 调用封装（LinDaiyuAPI / RAGAPI / TeachingAPI） |

---

## 11. 验收建议

### 11.1 学生助手模块验收

- [ ] 角色切换：验证林黛玉和温柔大姐姐角色可正常切换，session 独立
- [ ] 文本对话：发送不同情绪的消息，验证情绪识别正确、回复风格符合角色设定
- [ ] 工具调用：测试飞花令/对联/AI问数/图像生成等工具是否正常调用
- [ ] 红标词预警：使用 HIGH 级红标词测试，验证邮件是否自动发送给心理老师
- [ ] 校长信箱：提交建议，验证数据库记录是否正确保存
- [ ] 多媒体输入：上传图片/音频/文档，验证解析和回复正确性
- [ ] 对话摘要：连续发送 10+ 条消息，验证摘要自动生成（含求职状态保留）
- [ ] 模型切换：模拟 qwen 连续失败，验证是否自动切换到 deepseek
- [ ] 简历优化：点击快捷按钮触发，验证六维评分表 + 逐段批注 + STAR重构 + 3版输出
- [ ] 模拟面试：6种模式切换，每次只出1题，四段式点评，≥5题输出复盘报告
- [ ] 求职联动：先简历优化再模拟面试，验证面试题基于简历内容定制

### 11.2 知识库问答模块验收

- [ ] 知识库 CRUD：创建/查看/更新/删除知识库
- [ ] 文档上传：上传各种格式（txt/md/docx/pdf），验证后台异步入库
- [ ] 文档状态：查看入库进度和状态
- [ ] QA 对管理：批量添加 QA 对，验证可被检索到
- [ ] 问答：分别测试密集检索、混合检索、V2（多KB/重排/改写）
- [ ] 多 KB 选择：创建多个知识库，验证自动选择和指定选择的正确性
- [ ] 会话管理：创建/切换/删除会话，验证对话记忆
- [ ] 用户偏好：修改偏好配置，验证下次请求生效

### 11.3 教学助手模块验收

- [ ] 权限验证：使用学生账号访问教学助手，验证返回 403
- [ ] 备课支持：请求生成教案/PPT大纲/课堂活动，验证内容质量
- [ ] 资源生成：指定不同输出格式（markdown/pptx/pdf/docx），验证文件可下载
- [ ] 学情查询：使用 AI问数/班级统计/智能分析，验证返回真实数据
- [ ] 行政辅助：生成家长信/班级通知/期末评语
- [ ] 批量导入：上传 Excel/CSV 表格，验证解析预览和确认导入
- [ ] 批量操作安全：验证批量删除需要二次确认，不能直接执行
- [ ] 模板下载：下载各类导入模板

### 11.4 前端验收

- [ ] 标签页切换：学生助手 / 知识库问答 / 教学助手三个标签正常显示和切换
- [ ] 角色选择器：学生助手标签页下角色下拉菜单正常
- [ ] 文件上传：拖拽和点击上传均正常工作
- [ ] Markdown 渲染：结构化内容（表格/代码/标题）正常显示
- [ ] 消息持久化：刷新页面后对话历史仍然存在

---

## 12. 附录：关键代码索引

| 模块 | 文件 | 核心类/函数 | 行数(约) |
|------|------|-----------|---------|
| 统一入口-控制器 | `controllers/unified_chat_controller.py` | `POST /ai/chat`, `/ai/chat/media` | 150 |
| 统一入口-服务 | `services/unified_chat_service.py` | `UnifiedChatService` / `chat()` / `chat_with_media()` | 288 |
| 意图分类器 | `services/intent_classifier.py` | `classify_intent()` / 7种意图 + 关键词库 | ~150 |
| 模型路由器 | `middleware/model_router.py` | `IntentModelRouter` / per-intent故障切换 | ~120 |
| 工具筛选器 | `services/tool_filter.py` | `filter_tools()` / 按意图暴露3-5个工具 | ~80 |
| 学生助手-控制器 | `controllers/lin_daiyu_controller.py` | 5个端点函数 | 198 |
| 学生助手-核心服务 | `services/lin_daiyu_service.py` | `LinDaiyuService` / `chat()` + `chat_with_intent()` | 640+ |
| 学生助手-工具 | `services/lin_daiyu_crud_tools.py` | `create_crud_tools()`（全部已集成） | 405 |
| 学生助手-才艺工具 | `services/lin_daiyu_tools.py` | 6个 LangChain Tool | ~300 |
| 学生助手-求职工具 | `services/lin_daiyu_career_tools.py` | `求职知识检索` Tool + RAG检索 | ~115 |
| 学生助手-分析工具 | `services/lin_daiyu_analysis_tools.py` | 智能分析+图表工具（通过统一入口已接入） | ~200 |
| 情绪识别 | `services/emotion_service.py` | `EmotionRecognizer` / `emotion_recognize_impl()` | ~400 |
| 角色配置 | `config/personas.py` | `PersonaConfig` / `TOOL_INSTRUCTIONS` | ~300 |
| 知识库-问答控制器 | `controllers/ai_rag_controller.py` | 5个端点函数 | 175 |
| 知识库-管理控制器 | `controllers/rag_kb_controller.py` | 18个端点函数 | 411 |
| 知识库-核心服务 | `services/ai/rag_service.py` | `RagService` / `ask()` / `ask_hybrid()` | ~400 |
| 知识库-管理服务 | `services/rag/knowledge_base_service.py` | `KnowledgeBaseService` | 138 |
| 文档摄取 | `services/rag/document_ingestion_service.py` | `DocumentIngestionService` | ~300 |
| 查询改写 | `services/rag/query_rewriting_service.py` | `QueryRewritingService` | ~100 |
| 重排序 | `services/rag/rerank_service.py` | `RerankService` | ~100 |
| 教学助手-控制器 | `controllers/teaching_controller.py` | 2个端点函数 | 159 |
| 教学助手-核心服务 | `services/teaching_service.py` | `TeachingService` / `chat()` + `chat_with_intent()` | ~400 |
| 教学助手-工具 | `services/teaching_tools.py` | 13个 LangChain Tool | ~800 |
| 中间件-风格 | `middleware/lin_daiyu_middleware.py` | `_check_sensitive_content()` / 模型路由 | ~200 |
| 中间件-Agent限制 | `middleware/agent_middleware.py` | `ToolCallLimitMiddleware` / `ModelCallLimitMiddleware` | ~63 |
| 邮件服务 | `services/email_service.py` | `send_red_flag_alert()` / `send_error_report()` / `send_daily_suggestions()` | 226 |
| 前端-对话组件 | `Frontend/vue/js/AgentChat.js` | AgentChat 组件 | ~800 |
| 前端-API 客户端 | `Frontend/vue/js/api-client.js` | LinDaiyuAPI / RAGAPI / TeachingAPI / UnifiedChatAPI | ~650 |

---

*文档版本：基于代码库 snapshot 深度分析整理，与现有实现对齐。*
*生成日期：2026-05-11*
