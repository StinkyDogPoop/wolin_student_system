# 实施计划：批量操作 + 登录限制 + API Key + 知识库前端

> 日期：2026/05/09

---

## 一、FUNC-06：批量操作

### 现状
- 系统中**没有任何批量 REST API 端点**，所有 CRUD 控制器只有单条操作
- `services/teaching_tools.py` 中有 AI 教学助手内部使用的批量导入工具（JSON 格式），但不对前端暴露
- `services/file_parser_service.py` 已有 Excel/CSV 解析功能（支持 XLSX/XLS/CSV），中文表头映射已内置
- `services/file_generator_service.py` 已有 XLSX 文件生成能力（但用于教学资源，非数据导出）
- 前端完全没有任何批量操作 UI

### 实施内容

#### 1.1 后端：批量导入 API（学生/教师/成绩）
| 端点 | 文件 | 说明 |
|------|------|------|
| `POST /api/students/batch-import` | `controllers/student_controller.py` | 上传 Excel，逐行校验，返回成功/失败明细 |
| `POST /api/teachers/batch-import` | `controllers/teacher_controller.py` | 同上，含职位校验 |
| `POST /api/scores/batch-import` | `controllers/score_controller.py` | 同上，含学号存在性校验 |

**DTO 层新增**：`dtos/batch.py`
- `BatchImportResponse(code, message, total, success_count, fail_count, errors: List[RowError])`
- `RowError(row, field, value, reason)`

**Service 层新增**：`services/batch_import_service.py`
- 复用 `file_parser_service.py` 的 Excel 解析能力
- 逐行校验（必填字段、数据类型、外键存在性）
- 遇错不中断，收集所有错误后统一返回
- 仅在全部通过时提交事务

#### 1.2 后端：模板下载 API
| 端点 | 说明 |
|------|------|
| `GET /api/templates/student-import` | 下载学生导入模板（Excel，含表头+示例行） |
| `GET /api/templates/teacher-import` | 下载教师导入模板 |
| `GET /api/templates/score-import` | 下载成绩导入模板 |

#### 1.3 后端：批量分配班级
| 端点 | 说明 |
|------|------|
| `PUT /api/students/batch-assign-class` | 传入 `stu_ids: List[int]` + `class_id`，批量修改班级 |

#### 1.4 后端：批量删除
| 端点 | 说明 |
|------|------|
| `DELETE /api/students/batch-delete` | 传入 `stu_ids: List[int]`，逐个软删除 |
| `DELETE /api/scores/batch-delete` | 传入 `score_ids: List[int]` |

#### 1.5 后端：数据导出 API
| 端点 | 说明 |
|------|------|
| `GET /api/students/export` | 按当前查询条件导出学生数据为 Excel |
| `GET /api/scores/export` | 导出成绩数据 |
| `GET /api/teachers/export` | 导出教师数据 |

#### 1.6 前端：批量操作 UI（传统 HTML 版）
- 学生管理页：添加「批量导入」「导出」「批量分配班级」「批量删除」按钮
- 教师管理页：添加「批量导入」「导出」按钮
- 成绩管理页：添加「批量导入」「导出」「批量删除」按钮
- 导入流程：下载模板 → 上传文件 → 显示校验结果（成功数/失败数/错误详情表格）→ 确认导入
- 批量删除流程：勾选行 → 点击批量删除 → 二次确认弹窗 → 执行

### 待确认
- [ ] **Q1**：批量导入只需要学生/教师/成绩三个实体？就业信息(employment)需要吗？
- [ ] **Q2**：前端优先完善哪个版本？传统 HTML 版还是 Vue 3 版？还是两个都要？

---

## 二、SEC-02：API Key 管理 — 删除 API Key 生成

### 现状
- API Key 通过 `POST /login/api_key` 生成，存储在 `user_info.api_key`（明文）
- 验证仅通过前缀匹配（`wolin_t_` / `wolin_s_`），不做数据库查询
- 无吊销、过期、审计机制
- 前端已有简单的生成/复制 UI

### 实施内容（按用户要求：删除 API Key 生成）
| 操作 | 文件 | 说明 |
|------|------|------|
| 删除 | `controllers/login_controller.py` L83-110 | 移除 `/login/api_key` 路由 |
| 删除 | `services/login_service.py` L61-74 | 移除 `generate_user_api_key()` |
| 删除 | `repositories/login_repository.py` L25-32 | 移除 `update_user_api_key()` |
| 保留 | `security/__init__.py` 中的校验逻辑 | 保留现有 API Key 校验（已发放的 Key 仍可用） |
| 删除 | `Frontend/js/app.js` L1198-1302 | 移除前端 API Key 管理弹窗 |
| 删除 | `Frontend/index.html` L889-930 | 移除 API Key 弹窗 HTML |
| 删除 | `Frontend/vue/js/app.js` L91-167 | 移除 Vue 版 API Key 弹窗 |

> **注意**：SEC-02 需求中的"需要 Key 生成、列表查看、吊销、过期时间设置的管理功能"被用户明确取消，改为直接删除 API Key 生成功能。现有已发放的 Key 保留可用。

---

## 三、SEC-03：登录失败限制

### 现状
- `user_info` 表中**没有任何**登录失败追踪字段
- `login_service.user_login()` 对"用户不存在"和"密码错误"返回相同 `None`（防用户名枚举，设计正确）
- 无任何速率限制或账户锁定逻辑
- JWT Secret 硬编码在 `dtos/token.py`

### 实施内容

#### 3.1 数据库迁移
`user_info` 表新增 3 个字段：
```sql
ALTER TABLE user_info ADD COLUMN failed_login_attempts INT DEFAULT 0;
ALTER TABLE user_info ADD COLUMN locked_until DATETIME NULL;
ALTER TABLE user_info ADD COLUMN last_failed_login DATETIME NULL;
```

#### 3.2 Model 层
`models/login.py` 新增字段：
```python
failed_login_attempts = Column(Integer, default=0)
locked_until = Column(DateTime, nullable=True)
last_failed_login = Column(DateTime, nullable=True)
```

#### 3.3 Repository 层
`repositories/login_repository.py` 新增方法：
- `increment_failed_attempts(db, username)` → attempts+1, 更新 last_failed_login
- `reset_failed_attempts(db, username)` → 归零
- `lock_account(db, username, locked_until)` → 设置锁定时间
- `is_account_locked(db, username)` → 检查 locked_until > now()

#### 3.4 Service 层
`services/login_service.py` 的 `user_login()` 改造：
1. 登录前检查账户是否锁定 → 已锁定返回 `{"error": "locked", "locked_until": "...", "remaining_minutes": N}`
2. 密码错误 → `increment_failed_attempts()` → 若 ≥5 次 → `lock_account(15分钟)` → 记录日志
3. 登录成功 → `reset_failed_attempts()`

#### 3.5 Controller 层
`controllers/login_controller.py` 区分三种返回：
- 200：登录成功
- 400：账号或密码错误
- 423：账户已锁定（含剩余时间）

#### 3.6 前端
登录表单处理 423 状态码，显示"账户已被锁定，请于 X 分钟后重试"

### 待确认
- [ ] **Q3**：锁定阈值用 5 次失败 / 15 分钟锁定，这个参数合适吗？需要可通过 `.env` 配置吗？

---

## 四、AI-02：知识库管理前端界面

### 现状（重要发现）
**Vue 3 版前端已经存在 `KBManagementPage.js`（332行）**，包含：
- 知识库列表 + 创建/删除
- 文档上传/列表/删除 + 状态显示
- QA 对批量添加
- 会话列表/删除
- 通过 `AgentChat` 中的"管理知识库"按钮进入

**但不完善的地方：**
1. 缺少知识库**编辑**功能（API 有 `PUT`，前端无编辑弹窗）
2. 缺少用户偏好设置面板（API 完整，前端无）
3. 缺少会话消息查看（API 有，前端只列不查）
4. 文档上传无拖拽功能和进度条（当前是同步上传，无实时进度）
5. 文档上传不暴露分块参数（chunk_size/chunk_overlap/chunk_method）
6. QA 对只支持批量添加，不支持查看已添加的 QA 列表和删除
7. AgentChat 中 RAG 对话的 session_id 不会被持久化（跨页面刷新丢失）
8. 传统 HTML 版（`Frontend/js/app.js` L1304-1466）只有简单聊天 UI，没有管理界面

### 实施内容

#### 4.1 Vue 版 KBManagementPage 增强
| 功能 | 说明 |
|------|------|
| KB 编辑弹窗 | 修改 name/domain/description/chunk_size/chunk_overlap |
| KB 统计展示 | 显示 chunk_count、qa_count、doc_count |
| 文档拖拽上传 | 拖拽区域 + 点击选择 + 文件类型/大小限制提示 |
| 上传进度模拟 | 后端改为 `BackgroundTasks` 异步处理，前端轮询 `GET /docs/{doc_id}` 状态 |
| 分块参数配置 | 上传时可选设置 chunk_size/chunk_overlap/chunk_method |
| QA 对列表 | 从 Milvus 查询已入库 QA 对并列表展示，支持单条删除 |
| 会话消息查看 | 点击会话展开最近消息列表 |

#### 4.2 新增：用户偏好设置面板
- 默认知识库选择
- 搜索参数配置（top_k、alpha、rerank、query rewriting、memory 开关）

#### 4.3 修复：RAG 会话持久化
- 后端 `rag_service.ask()` 返回值增加 `session_id`
- 前端 AgentChat 收到 session_id 后存储到 localStorage

#### 4.4 传统 HTML 版（`Frontend/js/app.js`）
- 保持现有 RAG 聊天功能
- 不新增管理界面（管理功能仅在 Vue 版提供）

### 待确认
- [ ] **Q4**：以上增强范围合适吗？传统 HTML 版是否需要也加管理界面？
- [ ] **Q5**：Vue 3 版前端目前是否在正常使用？`npm run dev` 命令是什么？

---

## 五、实施顺序建议

| 阶段 | 模块 | 预估工作量 |
|------|------|-----------|
| **第一步** | SEC-03：登录失败限制 | 后端为主，改动集中，1-2 小时 |
| **第二步** | SEC-02：删除 API Key 生成 | 清理工作，30 分钟 |
| **第三步** | FUNC-06：批量操作 | 前后端均需大量开发，3-4 小时 |
| **第四步** | AI-02：知识库前端增强 | 前端为主，2-3 小时 |

---

## 需要你确认的关键问题

1. **批量导入范围**：学生/教师/成绩三个够吗？就业信息(employment)需要吗？
2. **前端版本优先级**：批量操作 UI 先做传统 HTML 版还是 Vue 3 版？还是两个都要？
3. **锁定参数**：5次失败 / 15分钟锁定，可以吗？需要通过 .env 配置吗？
4. **知识库前端范围**：Vue 版增强计划是否合适？传统 HTML 版需要也加管理界面吗？
5. **Vue 3 前端**：目前 Vue 3 版是否正常可用？启动命令是什么？
