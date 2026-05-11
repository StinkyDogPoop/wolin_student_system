# 学生管理系统 Agent 需求文档

## 1. 文档说明

| 项目 | 说明 |
|------|------|
| 系统名称 | 沃林学生管理系统（含教务 CRUD、统计分析、AI 助手与多类 Agent） |
| 后端框架 | Python 3 + FastAPI + Uvicorn |
| 前端 | React 18 + Vite（源码 `frontend-react/`，构建产物挂载 `frontend/dist`） |
| 关系库 | MySQL（SQLAlchemy ORM） |
| 向量库 | Milvus（名著 RAG、林黛玉多知识库等，可选部署） |
| 大模型 | DeepSeek Chat Completions（通用对话）；阿里云百炼 DashScope（嵌入、对话、Agent 工具调用） |

**关于「二阶段项目需求」来源**：在当前仓库及上级目录中未检索到文件 `二阶段项目需求.md`。本需求说明以现有交付材料 **`docs/林黛玉模块落地需求说明.md`**（八个可选功能与 LangGraph 落地原则）为主干，并与 **`README.md`、`docs/项目架构与代码导读.md`** 及实际代码行为对齐。若您后续补充《二阶段项目需求》原文，可将差异条目合并进本文「附录」。

---

## 2. 项目结构梳理

```
student_management_system_last/              # 根目录 — 前端涉及的功能性文件清单
│
├── main.py                                  # FastAPI 入口：路由注册、JWT 中间件、静态前端挂载
├── database.py                              # MySQL 连接、Session、ORM 建表与补列
│
├── controller/                              # HTTP 路由层（前端用到的 10 文件）
│   ├── login.py                             #   登录/注册/当前用户
│   ├── students.py                          #   学生 CRUD
│   ├── classes.py                           #   班级 CRUD
│   ├── teachers.py                          #   教师 CRUD
│   ├── scores.py                            #   成绩 CRUD
│   ├── employment.py                        #   就业 CRUD
│   ├── statistics.py                        #   统计查询
│   ├── four_novels_rag.py                   #   四大名著 RAG
│   ├── agents.py                            #   百炼 Agent / 林黛玉场景
│   └── __init__.py
│
├── service/                                 # 业务服务层（前端用到的 13 文件）
│   ├── login_service.py                     #   登录服务
│   ├── student_service.py                   #   学生服务
│   ├── class_service.py                     #   班级服务
│   ├── teacher_service.py                   #   教师服务
│   ├── score_service.py                     #   成绩服务
│   ├── employment_service.py                #   就业服务
│   ├── statistics_service.py                #   统计服务
│   ├── daiyu_agent_service.py               #   林黛玉通用管线服务
│   ├── daiyu_scene_graph.py                 #   LangGraph 场景状态机
│   ├── daiyu_scene_service.py               #   场景业务服务
│   ├── daiyu_scene_data.py                  #   场景数据获取
│   └── agent_bailian_service.py             #   百炼 Agent 调度
│   ├── mock_interview_score.py              #   模拟面试评分（agents.py 间接调用）
│   └── __init__.py
│
├── dao/                                     # 数据访问层（前端用到的 11 文件）
│   ├── login.py                             #   登录 DAO
│   ├── student.py                           #   学生 DAO
│   ├── class_.py                            #   班级 DAO
│   ├── teacher.py                           #   教师 DAO
│   ├── score.py                             #   成绩 DAO
│   ├── employment.py                        #   就业 DAO
│   ├── statistics.py                        #   统计 DAO
│   ├── student_home.py                      #   学生首页聚合
│   ├── ai_memory_dao.py                     #   AI 记忆 CRUD
│   ├── mock_interview_repo.py               #   模拟面试归档
│   └── mock_interview_context.py            #   模拟面试上下文
│
├── models/                                  # SQLAlchemy ORM 映射（ 8 文件，account 未用到）
│   ├── login.py                             #   登录/账号（user_info）
│   ├── student.py                           #   学生
│   ├── class_.py                            #   班级
│   ├── teacher.py                           #   教师
│   ├── score.py                             #   成绩
│   ├── employment.py                        #   就业
│   ├── ai_memory.py                         #   AI 记忆四表
│   └── mock_interview_record.py             #   模拟面试记录
│
├── schemas/                                 # Pydantic 请求/响应模型（前端用到的 8 文件）
│   ├── Token.py                             #   JWT Token 配置
│   ├── login.py                             #   登录注册请求体
│   ├── daiyu_scene.py                       #   林黛玉场景请求体
│   ├── score.py                             #   成绩请求体
│   ├── employment.py                        #   就业请求体
│   ├── teacher.py                           #   教师请求体
│   ├── class_.py                            #   班级请求体
│   └── statistics.py                        #   统计请求体
│
├── agent/                                   # 百炼 Agent 工具与文档（13 项）
│   ├── unified_tools.py                     #   统一工具路由
│   ├── score_tools.py                       #   成绩查询工具
│   ├── scheduler_tools.py                   #   日程工具
│   ├── cli_date.py                          #   日期工具
│   ├── campus_stats_tools.py                #   校园统计工具
│   ├── daiyu_math_tools.py                  #   数学工具
│   ├── llm_turn.py                          #   LLM 对话轮次
│   └── daiyu_docs/                          #   黛玉知识文档
│       ├── persona/人设与文风.md            #     人设知识
│       ├── scene/场景话术.md                #     场景话术
│       └── business/学生管理业务要点.md     #     业务要点
│
├── rag_demo/                                # RAG 与 Milvus 向量库（6 文件）
│   ├── milvus_config.py                     #   Milvus 连接配置
│   ├── vdb_init_milvus.py                   #   集合创建与灌库
│   ├── vdb_init.py                          #   向量库初始化
│   ├── daiyu_rag.py                         #   黛玉 RAG 检索
│   ├── daiyu_docx.py                        #   docx 文档解析
│   └── core/rag_qa.py                       #   RAG 问答引擎
│
├── rag/                                     # 切片实验（3 文件）
│   └── sliding_chunking_core.py             #   滑动窗口切片核心
│
├── core/                                    # 基础设施（2 文件）
│   ├── response.py                          #   统一 JSON 响应
│   └── logging_config.py                    #   日志配置
│
├── frontend-react/                          # React 前端源码
│   └── src/pages/                           #   前端页面（前端用到的 10 页）
│       ├── LoginPage.jsx                    #     登录
│       ├── DashboardPage.jsx                #     仪表盘
│       ├── StudentsPage.jsx                 #     学生信息
│       ├── ClassesPage.jsx                  #     班级管理
│       ├── TeachersPage.jsx                 #     教师管理
│       ├── ScoresPage.jsx                   #     成绩管理
│       ├── EmploymentPage.jsx               #     就业信息
│       ├── StatisticsPage.jsx               #     统计分析
│       ├── FourNovelsRagPage.jsx            #     四大名著问答
│       └── LinDaiyuAgentPage.jsx            #     林黛玉
│
└── frontend/                                # 静态资源 / 构建产物
```

---

## 3. 用户与角色

- **教师 / 教务**：使用 `user_info` 中 `role=teacher`（默认）账号，可进行学生、班级、教师、成绩、就业、统计等管理操作。
- **学生**：`role=student` 且绑定 `stu_id`；登录后可访问 `/login/me` 获取学生首页聚合数据；可使用面向学生的 AI 能力（依前端与权限设计）。
- **鉴权**：除白名单路径外，请求头需携带 `Authorization: Bearer <JWT>`；业务错误多数以 HTTP 200 + JSON `code` 表达。

---

## 4. 功能性需求（与实现对齐）

### 4.1 认证与用户

- 用户登录（表单账号密码）、教师注册、学生注册。
- 登录成功签发 JWT，载荷含 `sub`（用户名）、`role`、`stu_id` 等。
- `/login/me`：返回当前用户身份；若为学生且存在 `stu_id`，附带学生首页数据。

### 4.2 教务核心业务

- **学生**：按 ID 查询、添加、修改、删除、多条件分页查询（含软删标记筛选）。
- **班级**：多条件查询、创建、按 ID 查询、更新、删除；创建/更新时校验班主任须为「班主任」岗位、授课教师须为「授课老师」。
- **教师**：多条件分页查询、创建、按 ID 查询、更新、删除；删除前校验未绑定班级或学生；手机号唯一等校验。
- **成绩**：按学生 ID 查询成绩列表、录入、修改、按学生 ID + 考试次序删除（次序 0 表示删除该生全部成绩记录）。
- **就业**：就业信息多条件查询、添加（每生一条有效记录约束）、更新、软删除、恢复。
- **统计**：满 18 岁学员统计、多次考试均高于阈值、不及格次数筛选、班级各科平均分、班级人数与性别分布、就业薪资排序、就业时长、班级平均就业时长等。

### 4.3 通用 AI 助手（DeepSeek）

- 查询 AI 配置状态（不含密钥）。
- 多轮对话与非流式/流式 Chat Completions（依赖环境变量 `DEEPSEEK_API_KEY`）。

### 4.4 四大名著 RAG（Milvus + 百炼）

- 构建向量库：西游/红楼/水浒文本切块写入集合（默认 `novels_4`）；《三国演义》可通过独立 hybrid 集合合并稠密检索。
- 问答接口：支持书名与元数据过滤、Top-K 检索与 LLM 生成答案。

### 4.5 Text2SQL（只读）

- 自然语言转 SQL 查询教务库，返回列名与行数据（带安全约束，只读）。

### 4.6 百炼 Agent 与林黛玉

- **日程 / 成绩 Agent**：基于百炼工具调用的对话接口。
- **林黛玉通用管线**：意图分类、RAG、工具、审核、记忆；支持流式输出。
- **林黛玉场景（LangGraph）**：统一 `scene` 参数驱动八大功能（与 `docs/林黛玉模块落地需求说明.md` 一致），包括：期末评语（`report_card`）、违纪沟通教练（`discipline_coach`）、公告润色（`notice_polish`）、校规问答（`regulation_qa`）、成绩诊断（`score_diagnosis`）、班会策划（`class_meeting_plan`）、模拟面试（`mock_interview`）、分组助手（`group_assign`）等；内置 RAG、审核与记忆持久化。
- **模拟面试结束**：生成评分并写入成绩相关数据与用户最近面试字段；支持清空会话。
- **知识库维护**：黛玉多目录灌 Milvus、场景知识库上传（txt/md/docx）、红楼专项初始化等管理接口（需权限与密钥配置）。

### 4.7 非功能性需求（实现现状）

- 请求日志：方法、路径、耗时。
- 统一 JSON 包装：`code`、`message`、`data`。
- 健康检查 `/health`；根路径重定向至前端。

---

## 5. 与「二阶段 / 林黛玉八项」的映射

| 需求项（林黛玉说明文档） | 实现要点 |
|--------------------------|----------|
| 功能 1 期末评语 Agent + 查成绩 | `scene=report_card`，图内拉取成绩事实与生成约束 |
| 功能 2 违纪话术教练 | `scene=discipline_coach` |
| 功能 3 公告润色 | `scene=notice_polish` |
| 功能 4 校规 RAG | `scene=regulation_qa` + 校规 Milvus 集合 |
| 功能 5 成绩诊断 | `scene=score_diagnosis` |
| 功能 6 班会策划 | `scene=class_meeting_plan` |
| 功能 7 模拟面试 | `scene=mock_interview` + 结束评分接口 |
| 功能 8 智能分组 | `scene=group_assign` |
| LangGraph 编排 | `service/daiyu_scene_graph.py` |

---

## 6. 外部依赖与配置（摘要）

- MySQL：`SMS_SQLALCHEMY_URL` 或 `SMS_MYSQL_*`（见 `database.py`）。
- JWT：见 `schemas/Token.py`（生产环境需替换密钥与白名单策略）。
- DeepSeek：`DEEPSEEK_API_KEY`。
- 百炼 / Milvus：`DASHSCOPE_API_KEY` 或 `ALIYUN_API_KEY`，`MILVUS_URI`、`MILVUS_DB_NAME` 及各业务集合名环境变量（见 `rag_demo/milvus_config.py` 与各模块注释）。

---

## 7. 验收建议

- 教务接口：登录后对各 CRUD 与统计路径做联调，校验 401/业务 `code`。
- Agent：配置密钥与 Milvus 后，逐 `scene` 验证对话、RAG 命中与审核兜底。
- 前端：`npm run build` 后由 `main.py` 挂载，浏览器访问 `/frontend/`。

---

*文档版本：与代码库 snapshot 同步整理。*
