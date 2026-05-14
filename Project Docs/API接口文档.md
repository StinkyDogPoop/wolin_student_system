# 沃林学生管理系统 — API 接口文档

## 1. 文档说明

| 项目 | 说明 |
|------|------|
| 系统名称 | 沃林学生管理系统 |
| 后端框架 | Python 3 + FastAPI + Uvicorn |
| 基础路径 | `http://host:8000` |
| 鉴权方式 | JWT Bearer Token + API Key（X-API-Key Header） |
| 响应格式 | 统一 JSON：`{"code": int, "message": str, "data": any}` |
| API 文档 | Swagger: `/docs`，ReDoc: `/redoc` |

### 1.1 认证说明

| 认证方式 | Header | 适用角色 | 说明 |
|---------|--------|---------|------|
| JWT Token | `Authorization: Bearer <token>` | 所有用户 | 通过 `/login/login` 获取 |
| API Key | `X-API-Key: <key>` | 所有用户 | 教师 Key 以 `wolin_t_` 开头，学生 Key 以 `wolin_s_` 开头 |

### 1.2 鉴权级别

| 级别 | 依赖函数 | 说明 |
|------|---------|------|
| 公开 | 无 | 白名单路径或登录/注册 |
| 登录即可 | `require_auth_or_api_key` | 学生和教师均可访问 |
| 仅教师 | `require_teacher` | 仅 role=teacher 可访问 |

### 1.3 通用响应格式

```json
{
    "code": 200,
    "message": "操作成功描述",
    "data": {},
    "access_token": "JWT_TOKEN (仅登录接口返回)",
    "token_type": "bearer"
}
```

---

## 2. 认证模块 — `/login`

路由前缀：`/login` | 鉴权：无需认证（白名单）

### 2.1 用户登录

```
POST /login/login
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| username | Form | string | 是 | 用户名 |
| password | Form | string | 是 | 密码 |
| grant_type | Form | string | 否 | OAuth2 模式，固定 "password" |
| scope | Form | string | 否 | OAuth2 作用域 |
| client_id | Form | string | 否 | OAuth2 客户端ID |
| client_secret | Form | string | 否 | OAuth2 客户端密钥 |

**成功响应 (code=200)**：
```json
{
    "code": 200,
    "message": "登入成功",
    "data": {
        "username": "zhangsan",
        "name": "张三",
        "role": "teacher",
        "phone": "13800138000"
    },
    "access_token": "eyJhbGciOi...",
    "token_type": "bearer"
}
```

**账户锁定响应 (code=423)**：
```json
{
    "code": 423,
    "message": "账户已被锁定，请于 15 分钟后重试",
    "data": {"locked": true, "remaining_minutes": 15}
}
```

### 2.2 用户注册

```
POST /login/register
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| username | Body | string | 是 | 用户名（字母开头，4-16位） |
| password | Body | string | 是 | 密码（字母开头，4-16位） |
| confirm_password | Body | string | 是 | 确认密码（须与密码一致） |
| name | Body | string | 是 | 真实姓名 |
| phone | Body | string | 是 | 手机号（用于匹配身份） |
| stu_id | Body | int | 否 | 学生ID（可选，用于关联学生记录；留空则按姓名自动匹配） |

**Schema**: `LoginRegistration`

**成功响应 (code=200)**：
```json
{
    "code": 200,
    "message": "注册成功，身份为：teacher",
    "data": {"username": "...", "name": "...", "role": "teacher", "phone": "...", "stu_id": null}
}
```

---

## 3. 学生模块 — `/students`

路由前缀：`/students` | 鉴权：查询类 `require_auth_or_api_key`，增删改 `require_teacher`

### 3.1 多条件查询学生

```
POST /students/stu_query
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| stu_id | Form | int | 否 | None | 学生编号 |
| class_id | Form | int | 否 | None | 班级编号 |
| name | Form | string | 否 | '' | 学生姓名 |
| origin | Form | string | 否 | '' | 籍贯 |
| graduate_school | Form | string | 否 | '' | 毕业院校 |
| major | Form | string | 否 | '' | 专业 |
| enroll_time | Form | string | 否 | '' | 入学时间 |
| graduate_time | Form | string | 否 | '' | 毕业时间 |
| education | Form | string | 否 | '' | 学历 |
| advisor_id | Form | int | 否 | None | 顾问ID |
| max_age | Form | int | 否 | 120 | 最大年龄 |
| min_age | Form | int | 否 | 0 | 最小年龄 |
| gender | Form | string | 否 | '' | 性别（男/女） |
| is_deleted | Form | int | 否 | 0 | 是否删除（0=未删除，1=已删除） |
| page | Form | int | 否 | 1 | 页码 |
| limit | Form | int | 否 | 10 | 每页数量 |

**响应说明**：查询结果中每个学生对象已自动附加老师信息字段（`class_name`、`head_teacher_name`、`head_teacher_phone`、`class_teacher_name`、`class_teacher_phone`、`advisor_name`、`advisor_phone`），便于"我的信息"页面直接展示。

### 3.2 按 ID 查询学生

```
GET /students/{stu_id}
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| stu_id | Path | int | 是 | 学生ID |

**响应说明**：返回完整的含老师信息的学生对象（同 3.1 查询响应格式）。

### 3.3 添加学生

```
POST /students/stu_add
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| class_id | Form | int | 是 | 班级编号 |
| name | Form | string | 是 | 学生姓名 |
| origin | Form | string | 否 | 籍贯 |
| graduate_school | Form | string | 否 | 毕业院校 |
| major | Form | string | 否 | 专业 |
| enroll_time | Form | string | 否 | 入学时间 |
| graduate_time | Form | string | 否 | 毕业时间 |
| education | Form | string | 否 | 学历 |
| advisor_id | Form | int | 是 | 顾问ID |
| age | Form | int | 否 | 年龄 |
| gender | Form | string | 否 | 性别（男/女） |

### 3.4 修改学生

```
PUT /students/stu_update
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| stu_id | Form | int | 是 | 学生ID |
| class_id | Form | int | 否 | 班级编号 |
| name | Form | string | 否 | 学生姓名 |
| origin | Form | string | 否 | 籍贯 |
| graduate_school | Form | string | 否 | 毕业院校 |
| major | Form | string | 否 | 专业 |
| enroll_time | Form | string | 否 | 入学时间 |
| graduate_time | Form | string | 否 | 毕业时间 |
| education | Form | string | 否 | 学历 |
| advisor_id | Form | int | 否 | 顾问ID |
| age | Form | int | 否 | 年龄 |
| gender | Form | string | 否 | 性别 |

### 3.5 删除学生（逻辑删除）

```
DELETE /students/stu_del?stu_id={stu_id}
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| stu_id | Query | int | 是 | 学生ID |

### 3.6 批量分配班级

```
PUT /students/batch-assign-class
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| stu_ids | Body | int[] | 是 | 学生ID列表 |
| class_id | Body | int | 是 | 目标班级ID |

### 3.7 批量删除学生

```
DELETE /students/batch-delete
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| stu_ids | Body | int[] | 是 | 学生ID列表 |

---

## 4. 班级模块 — `/classes`

路由前缀：`/classes` | 鉴权：查询类 `require_auth_or_api_key`，增删改 `require_teacher`

### 4.1 多条件查询班级

```
GET /classes/cls_query
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| class_name | Query | string | 否 | None | 班级名称 |
| head_teacher_id | Query | int | 否 | None | 班主任ID |
| teacher_id | Query | int | 否 | None | 授课老师ID |
| start_time | Query | date | 否 | None | 开班时间（YYYY-MM-DD） |
| skip | Query | int | 否 | 0 | 跳过行数 |
| limit | Query | int | 否 | 10 | 获取行数 |

### 4.2 按 ID 查询班级

```
GET /classes/{class_id}
```

### 4.3 创建班级

```
POST /classes/cls_add
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| class_name | Body | string | 是 | 班级名称（唯一） |
| start_time | Body | date | 是 | 开班时间 |
| head_teacher_id | Body | int | 是 | 班主任ID（须为"班主任"岗位） |
| teacher_id | Body | int | 是 | 授课老师ID（须为"授课老师"岗位） |

**Schema**: `ClassCreate`

### 4.4 更新班级

```
PUT /classes/cls_update/{class_id}
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| class_id | Path | int | 是 | 班级ID |
| class_name | Form | string | 否 | 新班级名称 |
| start_time | Form | date | 否 | 新开班时间 |
| head_teacher_id | Form | int | 否 | 新班主任ID |
| teacher_id | Form | int | 否 | 新授课老师ID |

### 4.5 删除班级

```
DELETE /classes/cls_del/{class_id}
```

---

## 5. 教师模块 — `/teachers`

路由前缀：`/teachers` | 鉴权：查询类 `require_auth_or_api_key`，增删改 `require_teacher`

### 5.1 多条件查询教师

```
GET /teachers/tc_query
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| name_search | Query | string | 否 | '' | 教师姓名搜索 |
| phone_search | Query | string | 否 | '' | 手机号筛选（输入"del"搜索为空） |
| gender_search | Query | string | 否 | '' | 性别筛选（男/女/del） |
| position_search | Query | string | 否 | '' | 职位筛选（班主任/授课老师/咨询顾问/del） |
| page | Query | int | 否 | 1 | 页码 |
| size | Query | int | 否 | 3 | 每页数量 |

### 5.2 按 ID 查询教师

```
GET /teachers/{teacher_id}
```

### 5.3 创建教师

```
POST /teachers/tc_add
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| name | Form | string | 是 | 姓名（最大20字符） |
| gender | Form | string | 否 | 性别（男/女） |
| phone | Form | string | 否 | 手机号（11位，唯一） |
| position | Form | string | 否 | 职位（班主任/授课老师/咨询顾问） |

### 5.4 更新教师

```
PUT /teachers/tc_update/{teacher_id}
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| teacher_id | Path | int | 是 | 教师ID |
| name | Form | string | 否 | 姓名（留空不更新） |
| gender | Form | string | 否 | 性别（输入"del"清除） |
| phone | Form | string | 否 | 手机号（输入"del"清除） |
| position | Form | string | 否 | 职位（输入"del"清除） |

### 5.5 删除教师

```
DELETE /teachers/tc_del/{teacher_id}
```

删除前校验：教师不能已绑定班级或学生。

---

## 6. 成绩模块 — `/scores`

路由前缀：`/scores` | 鉴权：查询类 `require_auth_or_api_key`，增删改 `require_teacher`

### 6.1 按学生 ID 查询成绩

```
GET /scores/{stu_id}
```

### 6.2 录入成绩

```
POST /scores/score_add
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| stu_id | Body | int | 是 | 学生ID |
| exam_order | Body | int | 是 | 考试次序 |
| score | Body | float | 是 | 考试成绩 |

**Schema**: `ScoreRegistration`

### 6.3 修改成绩

```
PUT /scores/score_update
```

参数同 `ScoreRegistration`。

### 6.4 删除成绩

```
DELETE /scores/score_del?stu_id={stu_id}&exam_order={exam_order}
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| stu_id | Query | int | 是 | 学生ID |
| exam_order | Query | int | 否 | 0=删除该生全部成绩，>0=删除指定次序 |

### 6.5 批量删除成绩

```
DELETE /scores/batch-delete
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| score_ids | Body | int[] | 是 | 成绩ID列表 |

---

## 7. 就业模块 — `/employment`

路由前缀：`/employment` | 鉴权：查询类 `require_auth_or_api_key`，增删改 `require_teacher`

### 7.1 多条件查询就业信息

```
GET /employment/emp_info
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| stu_id | Query | int | 否 | 学生ID |
| name | Query | string | 否 | 学生姓名 |
| company | Query | string | 否 | 公司名称 |
| salary | Query | float | 否 | 薪资 |
| class_id | Query | int | 否 | 班级ID |
| class_name | Query | string | 否 | 班级名称 |

### 7.2 添加就业信息

```
POST /employment/emp_add
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| stu_id | Body | int | 是 | 学生ID（每生一条有效记录） |
| employ_open_time | Body | datetime | 是 | 求职开放时间 |
| offer_time | Body | datetime | 是 | Offer发放时间 |
| company | Body | string | 否 | 公司名称 |
| salary | Body | int | 否 | 薪资（元/月） |

**Schema**: `ReqEmpstu`

### 7.3 更新就业信息

```
PUT /employment/emp_update
```

参数同 `ReqEmpstu`。

### 7.4 删除就业信息（软删除）

```
DELETE /employment/emp_del?stu_id={stu_id}
```

### 7.5 恢复就业信息

```
POST /employment/emp_restore?stu_id={stu_id}
```

---

## 8. 统计分析模块 — `/statistics`

路由前缀：`/statistics` | 鉴权：全部 `require_teacher`

### 8.1 满18岁学员统计

```
GET /statistics/age_obove18
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| class_id | Query | int | 否 | 班级ID（不填则统计全部） |

### 8.2 每次考试均高于某分的学生

```
GET /statistics/score_over
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| num | Query | int | 否 | 70 | 分数阈值 |

### 8.3 不及格次数筛选

```
GET /statistics/score_lower60
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| n | Query | int | 否 | 2 | 最少不及格次数 |

### 8.4 班级各科平均分

```
GET /statistics/class_avg_score
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| exam_order | Query | int | 否 | 考试次序（不填则全部） |

### 8.5 班级人数与性别分布

```
GET /statistics/stu_count/{class_id}
```

### 8.6 就业薪资排序

```
GET /statistics/salary_rank
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| rank | Query | string | 否 | "desc" | 排序方向（desc/asc） |
| ranking | Query | int | 否 | None | 前N名 |

### 8.7 就业时长查询

```
GET /statistics/emp_time
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| stu_id | Query | int | 否 | None | 学生ID |
| class_id | Query | int | 否 | None | 班级ID |
| rank | Query | string | 否 | "desc" | 排序方向 |
| ranking | Query | int | 否 | None | 前N名 |

### 8.8 班级平均就业时长

```
GET /statistics/class_emp_time
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| class_id | Query | int | 否 | 班级ID |

---

## 9. 统一 AI 对话入口 — `/ai` ★ v2.0 新增

路由前缀：`/ai` | 鉴权：`require_auth_or_api_key`（教学助手要求 `require_teacher`）

### 9.1 统一 AI 对话（JSON）

```
POST /ai/chat
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| message | Body | string | 是 | — | 用户输入 |
| agent_type | Body | string | 否 | "lin" | Agent 类型：lin / teaching / rag |
| session_id | Body | string | 否 | None | 会话ID |
| persona | Body | string | 否 | None | 角色（仅 agent_type=lin 有效） |
| kb_id | Body | string | 否 | None | 知识库ID（仅 agent_type=rag 有效） |

**请求示例**：
```json
{
    "message": "三年级二班数学平均分多少？",
    "agent_type": "teaching",
    "session_id": "teaching_zhangsan"
}
```

**响应按 agent_type 自适应**：
- `lin`：`{"code": 200, "content": "...", "emotion": "难过", "images": [...]}`
- `teaching`：`{"code": 200, "content": "...", "tool_calls": [...], "download_files": [...], "images": [...]}`
- `rag`：`{"code": 200, "content": "...", "references": [...], "session_id": "..."}`

### 9.2 统一 AI 对话（文件上传）

```
POST /ai/chat/media
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| message | Form | string | 否 | "" | 用户输入 |
| agent_type | Form | string | 否 | "lin" | Agent 类型 |
| session_id | Form | string | 否 | None | 会话ID |
| persona | Form | string | 否 | None | 角色（仅 lin 有效） |
| kb_id | Form | string | 否 | None | 知识库ID（仅 rag 有效） |
| files | Form | file[] | 否 | [] | 上传文件 |

**响应**：与纯文本相同，增加 `parsed_files` 字段。

> **旧端点兼容**：以下旧端点继续保留，内部已委托给统一管道：`/ai/student-assistant/chat`、`/ai/lin-daiyu`、`/ai/teaching/chat`、`/ai/rag/ask/v2` 等。

---

## 10. 学生助手 Agent 模块 — `/ai`

路由前缀：`/ai` | 鉴权：`require_auth_or_api_key`

### 10.1 学生助手文本聊天

```
GET /ai/student-assistant/chat
GET /ai/lin-daiyu   （旧路径，向后兼容）
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| message | Query | string | 是 | — | 用户输入 |
| session_id | Query | string | 否 | None | 会话ID |
| persona | Query | string | 否 | "lin_daiyu" | 角色（lin_daiyu/gentle_sister） |

**响应**：
```json
{
    "code": 200,
    "content": "想来这位同学心中定是不好受的...",
    "emotion": "难过",
    "images": [{"url": "http://host/static/...", "prompt": "..."}]
}
```

### 9.2 学生助手多媒体聊天

```
POST /ai/student-assistant/chat-with-media
POST /ai/lin-daiyu/chat-with-media   （旧路径）
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| message | Form | string | 是 | 用户输入 |
| session_id | Form | string | 否 | 会话ID |
| persona | Form | string | 否 | 角色 |
| files | Form | file[] | 否 | 上传文件（图片/视频/音频/文档） |

**支持文件**：
| 类型 | 扩展名 | 最大 |
|------|--------|------|
| 图片 | jpg/jpeg/png/gif/bmp/webp | 10MB |
| 视频 | mp4/avi/mov/mkv | 100MB |
| 音频 | mp3/wav/m4a/ogg | 50MB |
| 文档 | txt/pdf/doc/docx/md | 20MB |

### 9.3 获取可用角色列表

```
GET /ai/student-assistant/personas
```

**响应**：
```json
{
    "code": 200,
    "personas": [
        {"key": "lin_daiyu", "name": "林黛玉", "avatar": "...", "welcome": "...", "placeholder": "..."},
        {"key": "gentle_sister", "name": "温柔大姐姐", ...}
    ]
}
```

---

## 11. 教学助手 Agent 模块 — `/ai`

路由前缀：`/ai` | 鉴权：`require_teacher`（仅教师）

### 10.1 教学助手文本聊天

```
GET /ai/teaching/chat
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| message | Query | string | 是 | 用户输入（支持自然语言描述教学需求） |
| session_id | Query | string | 否 | 会话ID |

**响应**：
```json
{
    "code": 200,
    "content": "# 二次函数教学设计\n\n## 一、教学目标\n...",
    "tool_calls": ["资源生成"],
    "download_files": [
        {"file_id": "f_001", "filename": "二次函数教案.docx", "file_type": "docx", "download_url": "/api/files/download/f_001"}
    ]
}
```

### 10.2 教学助手多媒体聊天

```
POST /ai/teaching/chat-with-media
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| message | Form | string | 是 | 用户输入 |
| session_id | Form | string | 否 | 会话ID |
| files | Form | file[] | 否 | 上传文件（支持Excel/CSV表格解析） |

**响应**：增加 `parsed_files` 字段，包含表格预览信息：
```json
{
    "code": 200,
    "content": "已解析表格，共 35 条学生记录...",
    "tool_calls": ["批量导入学生"],
    "parsed_files": [
        {"filename": "students.xlsx", "type": "table", "success": true, "columns": ["姓名","班级",...], "total_rows": 35, "preview_md": "|..."}
    ],
    "download_files": []
}
```

---

## 12. RAG 知识库问答模块 — `/ai`

路由前缀：`/ai` | 鉴权：`require_auth_or_api_key`

### 11.1 RAG 问答（密集向量）

```
POST /ai/rag/ask
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| question | Body | string | 是 | — | 问题 |
| top_k_chunks | Body | int | 否 | 3 | 返回Top-K文档切片 |
| top_k_qa | Body | int | 否 | 2 | 返回Top-K QA对 |

### 11.2 RAG 问答（混合向量）

```
POST /ai/rag/ask/hybrid
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| question | Body | string | 是 | — | 问题 |
| documents | Body | string | 否 | — | 文档名过滤 |
| qa_pairs | Body | string | 否 | — | QA过滤 |
| top_k_chunks | Body | int | 否 | 3 | Top-K |
| top_k_qa | Body | int | 否 | 2 | Top-K |
| alpha | Body | float | 否 | 0.7 | Dense权重（0-1） |

### 11.3 RAG 问答 V2（多KB/记忆/重排/改写）

```
POST /ai/rag/ask/v2
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| question | Body | string | 是 | — | 问题 |
| kb_id | Body | string | 否 | None | 知识库ID（不填自动选择） |
| session_id | Body | string | 否 | None | 对话会话ID |
| top_k_chunks | Body | int | 否 | 3 | Top-K |
| top_k_qa | Body | int | 否 | 2 | Top-K |
| enable_rerank | Body | bool | 否 | true | 启用重排序 |
| enable_query_rewriting | Body | bool | 否 | true | 启用查询改写 |

**响应**：
```json
{
    "question": "...",
    "answer": "...",
    "references": [{"type": "document", "title": "...", "content": "...", "score": 0.92, "doc_id": "..."}],
    "chunks_count": 5,
    "qa_pairs_count": 3,
    "data": {"session_id": "sess_456"}
}
```

### 11.4 RAG 混合问答 V2

```
POST /ai/rag/ask/hybrid/v2
```

参数同 V2 + alpha。

### 11.5 RAG 健康检查

```
GET /ai/rag/health
```

---

## 13. 知识库管理模块 — `/ai`

路由前缀：`/ai` | 鉴权：`require_auth_or_api_key`

### 12.1 知识库 CRUD

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/ai/rag/knowledge-bases` | 创建知识库 |
| GET | `/ai/rag/knowledge-bases` | 列出知识库 |
| GET | `/ai/rag/knowledge-bases/{kb_id}` | 获取知识库详情 |
| PUT | `/ai/rag/knowledge-bases/{kb_id}` | 更新知识库 |
| DELETE | `/ai/rag/knowledge-bases/{kb_id}` | 删除知识库 |
| GET | `/ai/rag/knowledge-bases/{kb_id}/stats` | 知识库统计 |

**创建知识库请求**：
```json
{
    "name": "校规校纪库",
    "domain": "学校规章制度",
    "description": "沃林学校校园管理相关规定",
    "chunk_size": 1200,
    "chunk_overlap": 120,
    "chunk_method": "recursive",
    "enable_hybrid": true
}
```

### 12.2 文档管理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/ai/rag/knowledge-bases/{kb_id}/documents` | 上传文档（后台异步处理） |
| GET | `/ai/rag/knowledge-bases/{kb_id}/documents` | 列出文档 |
| GET | `/ai/rag/knowledge-bases/{kb_id}/documents/{doc_id}` | 文档处理状态 |
| DELETE | `/ai/rag/knowledge-bases/{kb_id}/documents/{doc_id}` | 删除文档 |

**上传文档参数**：

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| file | Form | file | 是 | — | 文档文件（pdf/docx/md/txt） |
| chunk_method | Form | string | 否 | "recursive" | 切片方法 |
| chunk_size | Form | int | 否 | 1200 | 切片大小 |
| chunk_overlap | Form | int | 否 | 120 | 重叠长度 |

**文档状态值**：`uploaded` → `parsing` → `chunking` → `embedding` → `completed` / `failed`

### 12.3 QA 对管理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/ai/rag/knowledge-bases/{kb_id}/qa-pairs` | 批量添加QA对 |

**请求体**：
```json
{
    "qa_pairs": [
        {"question": "什么是...", "answer": "这是...", "reasoning": ""},
        {"question": "如何...", "answer": "可以...", "reasoning": ""}
    ]
}
```

### 12.4 对话会话管理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/ai/rag/sessions` | 创建对话会话 |
| GET | `/ai/rag/sessions` | 列出用户会话 |
| GET | `/ai/rag/sessions/{session_id}` | 获取会话消息（最近50条） |
| DELETE | `/ai/rag/sessions/{session_id}` | 删除会话 |

### 12.5 用户偏好

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/ai/rag/preferences` | 获取用户RAG偏好 |
| PUT | `/ai/rag/preferences` | 更新用户RAG偏好 |

**偏好字段**：
```json
{
    "default_kb_id": "kb_abc123",
    "preferred_kbs": ["kb_abc123", "kb_def456"],
    "search_top_k": 5,
    "search_alpha": 0.7,
    "enable_rerank": true,
    "enable_query_rewriting": true,
    "enable_memory": true
}
```

---

## 14. 文件管理模块 — `/api/files`

路由前缀：`/api/files` | 鉴权：`require_auth_or_api_key`

### 13.1 上传文件

```
POST /api/files/upload
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| file | Form | file | 是 | 上传文件 |

### 13.2 批量上传文件

```
POST /api/files/upload-multiple
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| files | Form | file[] | 是 | 多个文件 |

### 13.3 获取文件列表

```
GET /api/files/list
```

| 参数 | 位置 | 类型 | 必填 | 说明 |
|------|------|------|------|------|
| file_type | Query | string | 否 | 过滤类型（image/video/audio/document） |

### 13.4 下载文件

```
GET /api/files/download/{file_id}
```

### 13.5 删除文件

```
DELETE /api/files/{file_id}
```

### 13.6 解析文件内容

```
POST /api/files/parse/{file_id}
```

### 13.7 解析实时语音

```
POST /api/files/parse-realtime-audio
```

| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|------|--------|------|
| audio_data | Form | string | 是 | — | Base64编码的音频数据 |
| format | Form | string | 否 | "wav" | 音频格式 |

---

## 15. 其他接口

### 14.1 根路径

```
GET /
```
返回 `{"message": "Hello World"}`

### 14.2 健康检查

```
GET /health   （如有实现）
```

### 14.3 Text2SQL 查询

```
POST /ai/text2sql   （通过 ai_sql_router）
```

### 14.4 前端页面

| 路径 | 说明 |
|------|------|
| `/frontend` | 重定向到 `/frontend/v2` |
| `/frontend/v2` | Vue 3 前端首页 |
| `/frontend/v2/js/{file}` | 前端JS资源 |
| `/static/avatars/{file}` | 静态头像资源 |
| `/docs` | Swagger API 文档 |
| `/redoc` | ReDoc API 文档 |

---

## 16. 错误码汇总

| code | 含义 |
|------|------|
| 200 | 请求成功 |
| 400 | 请求参数错误 / 业务逻辑错误 |
| 401 | 未认证（缺少或无效 Token/API Key） |
| 403 | 权限不足（学生访问教师专属接口） |
| 404 | 资源不存在 |
| 422 | 请求参数验证失败（Pydantic 校验） |
| 423 | 账户已锁定 |
| 500 | 服务器内部错误 |

---

## 17. API 端点汇总表

| 序号 | 方法 | 完整路径 | 鉴权 | 所属模块 |
|------|------|---------|------|---------|
| 1 | POST | `/login/login` | 公开 | 认证 |
| 2 | POST | `/login/register` | 公开 | 认证 |
| 3 | POST | `/students/stu_query` | auth_or_api_key | 学生管理 |
| 4 | GET | `/students/{stu_id}` | auth_or_api_key | 学生管理 |
| 5 | POST | `/students/stu_add` | teacher | 学生管理 |
| 6 | PUT | `/students/stu_update` | teacher | 学生管理 |
| 7 | DELETE | `/students/stu_del` | teacher | 学生管理 |
| 8 | PUT | `/students/batch-assign-class` | teacher | 学生管理 |
| 9 | DELETE | `/students/batch-delete` | teacher | 学生管理 |
| 10 | GET | `/classes/cls_query` | auth_or_api_key | 班级管理 |
| 11 | GET | `/classes/{class_id}` | auth_or_api_key | 班级管理 |
| 12 | POST | `/classes/cls_add` | teacher | 班级管理 |
| 13 | PUT | `/classes/cls_update/{class_id}` | teacher | 班级管理 |
| 14 | DELETE | `/classes/cls_del/{class_id}` | teacher | 班级管理 |
| 15 | GET | `/teachers/tc_query` | auth_or_api_key | 教师管理 |
| 16 | GET | `/teachers/{teacher_id}` | auth_or_api_key | 教师管理 |
| 17 | POST | `/teachers/tc_add` | teacher | 教师管理 |
| 18 | PUT | `/teachers/tc_update/{teacher_id}` | teacher | 教师管理 |
| 19 | DELETE | `/teachers/tc_del/{teacher_id}` | teacher | 教师管理 |
| 20 | GET | `/scores/{stu_id}` | auth_or_api_key | 成绩管理 |
| 21 | POST | `/scores/score_add` | teacher | 成绩管理 |
| 22 | PUT | `/scores/score_update` | teacher | 成绩管理 |
| 23 | DELETE | `/scores/score_del` | teacher | 成绩管理 |
| 24 | DELETE | `/scores/batch-delete` | teacher | 成绩管理 |
| 25 | GET | `/employment/emp_info` | auth_or_api_key | 就业管理 |
| 26 | POST | `/employment/emp_add` | teacher | 就业管理 |
| 27 | PUT | `/employment/emp_update` | teacher | 就业管理 |
| 28 | DELETE | `/employment/emp_del` | teacher | 就业管理 |
| 29 | POST | `/employment/emp_restore` | teacher | 就业管理 |
| 30 | GET | `/statistics/age_obove18` | teacher | 统计分析 |
| 31 | GET | `/statistics/score_over` | teacher | 统计分析 |
| 32 | GET | `/statistics/score_lower60` | teacher | 统计分析 |
| 33 | GET | `/statistics/class_avg_score` | teacher | 统计分析 |
| 34 | GET | `/statistics/stu_count/{class_id}` | teacher | 统计分析 |
| 35 | GET | `/statistics/salary_rank` | teacher | 统计分析 |
| 36 | GET | `/statistics/emp_time` | teacher | 统计分析 |
| 37 | GET | `/statistics/class_emp_time` | teacher | 统计分析 |
| 38 | POST | `/ai/chat` | auth_or_api_key | 统一AI入口 ★ |
| 39 | POST | `/ai/chat/media` | auth_or_api_key | 统一AI入口 ★ |
| 40 | GET | `/ai/student-assistant/chat` | auth_or_api_key | 学生助手 |
| 41 | POST | `/ai/student-assistant/chat-with-media` | auth_or_api_key | 学生助手 |
| 42 | GET | `/ai/student-assistant/personas` | auth_or_api_key | 学生助手 |
| 43 | GET | `/ai/teaching/chat` | teacher | 教学助手 |
| 44 | POST | `/ai/teaching/chat-with-media` | teacher | 教学助手 |
| 45 | POST | `/ai/rag/ask` | auth_or_api_key | RAG问答 |
| 46 | POST | `/ai/rag/ask/hybrid` | auth_or_api_key | RAG问答 |
| 47 | POST | `/ai/rag/ask/v2` | auth_or_api_key | RAG问答 |
| 48 | POST | `/ai/rag/ask/hybrid/v2` | auth_or_api_key | RAG问答 |
| 49 | GET | `/ai/rag/health` | auth_or_api_key | RAG问答 |
| 50 | POST | `/ai/rag/knowledge-bases` | auth_or_api_key | 知识库管理 |
| 51 | GET | `/ai/rag/knowledge-bases` | auth_or_api_key | 知识库管理 |
| 52 | GET | `/ai/rag/knowledge-bases/{kb_id}` | auth_or_api_key | 知识库管理 |
| 53 | PUT | `/ai/rag/knowledge-bases/{kb_id}` | auth_or_api_key | 知识库管理 |
| 54 | DELETE | `/ai/rag/knowledge-bases/{kb_id}` | auth_or_api_key | 知识库管理 |
| 55 | GET | `/ai/rag/knowledge-bases/{kb_id}/stats` | auth_or_api_key | 知识库管理 |
| 56 | POST | `/ai/rag/knowledge-bases/{kb_id}/documents` | auth_or_api_key | 知识库管理 |
| 57 | GET | `/ai/rag/knowledge-bases/{kb_id}/documents` | auth_or_api_key | 知识库管理 |
| 58 | GET | `/ai/rag/knowledge-bases/{kb_id}/documents/{doc_id}` | auth_or_api_key | 知识库管理 |
| 59 | DELETE | `/ai/rag/knowledge-bases/{kb_id}/documents/{doc_id}` | auth_or_api_key | 知识库管理 |
| 60 | POST | `/ai/rag/knowledge-bases/{kb_id}/qa-pairs` | auth_or_api_key | 知识库管理 |
| 61 | POST | `/ai/rag/sessions` | auth_or_api_key | 知识库管理 |
| 62 | GET | `/ai/rag/sessions` | auth_or_api_key | 知识库管理 |
| 63 | GET | `/ai/rag/sessions/{session_id}` | auth_or_api_key | 知识库管理 |
| 64 | DELETE | `/ai/rag/sessions/{session_id}` | auth_or_api_key | 知识库管理 |
| 65 | GET | `/ai/rag/preferences` | auth_or_api_key | 知识库管理 |
| 66 | PUT | `/ai/rag/preferences` | auth_or_api_key | 知识库管理 |
| 67 | POST | `/api/files/upload` | auth_or_api_key | 文件管理 |
| 68 | POST | `/api/files/upload-multiple` | auth_or_api_key | 文件管理 |
| 69 | GET | `/api/files/list` | auth_or_api_key | 文件管理 |
| 70 | GET | `/api/files/download/{file_id}` | auth_or_api_key | 文件管理 |
| 71 | DELETE | `/api/files/{file_id}` | auth_or_api_key | 文件管理 |
| 72 | POST | `/api/files/parse/{file_id}` | auth_or_api_key | 文件管理 |
| 73 | POST | `/api/files/parse-realtime-audio` | auth_or_api_key | 文件管理 |

---

*文档版本：v2.0*
*更新日期：2026-05-12*
*新增统一 AI 入口端点 (POST /ai/chat, /ai/chat/media)*
