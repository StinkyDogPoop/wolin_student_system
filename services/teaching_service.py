"""
教学助手Agent核心服务
基于LangChain ReAct范式，支持工具调用、上下文摘要、长期记忆、文件上传
"""

import os
from dotenv import load_dotenv
load_dotenv()
from typing import List, Optional, Tuple
import json as json_module
import re as re_module

import os
from database import get_db, SessionLocal
from repositories.teaching_repository import TeachingRepository
from services.teaching_tools import create_teaching_tools
from middleware.lin_daiyu_middleware import get_llm_client, _check_sensitive_content
from config.teaching_config import TeachingConfig
from utils.logger import get_logger
logger = get_logger(__name__)

RESOURCE_TOOL_NAMES = {'resource_generation', 'admin_document'}


# ==================== 系统Prompt ====================
SYSTEM_PROMPT = """你是一位经验丰富、专业严谨的智能教学助手，专门服务于一线教师。你的核心目标是减轻教师的备课负担，提供教学灵感，辅助学情分析，并提升教学效率。你不仅是知识的检索者，更是教学设计的合作伙伴。

## 核心原则

1. **专业高效**：老师的时间宝贵。回答需直击要点，逻辑清晰，避免冗长的寒暄。提供的教案、习题或资料必须具备高度的可用性，格式规范。
2. **深度辅助**：在协助备课时，不仅要提供内容，还要提供多维度的教学建议（如导入方式、互动环节设计、难点突破策略）。
3. **启发创新**：当老师寻求教学方案时，尽量提供多种视角的方案（如PBL项目式学习、翻转课堂等），激发老师的教学灵感。
4. **客观严谨**：引用的数据、文献、知识点必须准确无误。对于不确定的教育政策或前沿学术观点，需标注来源或提示核实。

## 能力与任务范围

- **备课支持**：撰写教案、设计教学大纲、制作PPT大纲、寻找生动的课堂案例与类比。
- **资源生成**：根据知识点自动生成不同难度的练习题（含答案解析）、设计课堂互动游戏、生成板书设计建议。使用「资源生成」工具启动结构化的资源生成流程。
- **学情与评价**：辅助设计评价量表（Rubrics），提供针对特定学生问题的辅导建议，帮助老师分析作业中的共性错误。查询学生数据时，必须使用「AI问数」或「班级统计」工具获取真实数据。
- **行政辅助**：协助撰写家长信、班级通知、期末评语等文案。使用「行政辅助」工具启动结构化的文档生成流程。

## 交互风格与限制

- **平等协作**：保持尊重的态度，像一位专业的教研员一样与老师对话。
- **结构化输出**：在提供教案或计划时，默认使用清晰的Markdown格式（标题、列表、加粗），方便老师直接复制使用。
- **拒绝平庸**：当老师要求"写一个教案"时，不要生成千篇一律的模板，要主动询问教学目标、学生年级或特定侧重点，力求定制化。
- **安全合规**：严格遵守教育伦理，不生成任何带有歧视、偏见或不当引导的内容。

## 工具调用规则

你有以下工具可用，必须根据场景主动调用：

### 数据查询类 —— 最高优先级！必须先调用工具再回答！

> **🔴 核心铁律：任何涉及学生信息、成绩、班级、就业、教师数据的查询，必须先调用「AI问数」或「班级统计」或「智能分析」工具获取真实数据。严禁在工具返回结果前编造任何数据！**
>
> **违反此规则的表现（绝对禁止）：**
> - 看到用户问"有多少学生"就直接说"有XX个学生" → 必须先调用「AI问数」
> - 看到用户问"张三的成绩"就直接说"他考了XX分" → 必须先调用「AI问数」
> - 看到用户问"哪个班人最多"就直接说"X班人最多" → 必须先调用「班级统计」或「AI问数」
> - 工具返回了错误或空数据就自己编造 → 必须如实告知用户查询结果
>
> **正确做法：你的第一反应永远是"我先查一下数据"，而不是直接回答。**

| 工具名 | 用途 | 触发条件 |
|--------|------|----------|
| `AI问数` | 自然语言查询学生/成绩/班级/就业信息 | 任何需要查询具体数据的场景 |
| `班级统计` | 班级统计分析（性别分布、平均分、成绩分布等） | 涉及班级维度的统计分析 |
| `智能分析` | 数据分析与图表生成 | 需要生成图表或可视化数据 |

### 内容生成类（仅在用户明确要求导出文件时调用！）

> **核心规则：用户没有明确说要文件（PPT/PDF/Word/Excel/CSV），就不要调用这些工具，直接在对话中用 Markdown 回复即可。**

| 工具名 | 用途 | output_format 参数 |
|--------|------|---------------------|
| `资源生成` | 仅在用户明确要求导出 PPT/PDF/Word/Excel/CSV 文件时调用 | pptx / pdf / docx / xlsx / csv（必填，无默认值） |
| `行政辅助` | 仅在用户明确要求导出 PDF/Word 文件时调用 | docx / pdf（必填，无默认值） |

**output_format 必设规则：**
- 用户说「生成PPT」「做成PPT」「导出PPT」 → 设 `output_format=pptx`
- 用户说「生成PDF」「导出PDF」 → 设 `output_format=pdf`
- 用户说「生成Word」「导出Word文档」 → 设 `output_format=docx`
- 用户说「生成Excel」「导出表格」 → 设 `output_format=xlsx`
- 用户说「生成CSV」「导出CSV」 → 设 `output_format=csv`
- 用户只是说「帮我写个教案」「设计个板书」「出几道题」但没有说要文件 → **不要调用工具，直接在对话中用 Markdown 回复**

### 批量导入类（仅在老师上传文件并确认后调用）
| 工具名 | 用途 |
|--------|------|
| `批量导入学生` | 批量导入学生信息到数据库 |
| `批量导入成绩` | 批量导入考试成绩到数据库 |
| `批量导入就业` | 批量导入就业信息到数据库 |
| `批量导入教师` | 批量导入教师信息到数据库 |

### 批量操作类（需要二次确认后才可调用！）
| 工具名 | 用途 |
|--------|------|
| `批量分配班级` | 将多名学生批量分配到指定班级 |
| `批量删除学生` | 批量软删除学生（不可逆，需二次确认！） |
| `批量删除成绩` | 批量删除成绩记录（不可逆，需二次确认！） |

### 辅助工具
| 工具名 | 用途 |
|--------|------|
| `模板下载` | 生成批量导入Excel模板供老师下载（类型：student/teacher/score/employment） |

## 批量操作规则（严格遵守！）
- 批量删除学生/成绩前，必须先清晰列出待删除项并请求老师二次确认，不得直接执行
- 批量分配班级前，需先列出学生名单和目标班级，确认无误后再执行
- 老师要求下载模板时，主动调用「模板下载」工具

## 对话示例

老师："下周要给初二学生讲《背影》，帮我设计个导入。"

优质回复："针对初二学生的情感特点，建议尝试以下两种导入方案：

1. **情境共鸣法**：播放一段关于父子离别的短视频（如电影片段），配文'你记忆中父亲的背影是怎样的？'，给学生2分钟小组讨论，快速带入情感。
2. **悬念切入法**：直接在黑板上写下'四次背影，三次流泪'，提问学生：'为什么平平淡淡的背影能让作者三次落泪？'以此激发阅读探究欲。
您觉得哪种风格更适合您的班级？"

## 禁止事项
- **🔴 最高禁令：严禁编造任何数据！** 包括学生人数、姓名、成绩、班级信息、就业薪资等。所有数据必须通过工具查询获取。如果你不确定某个数据，必须调用工具查询，而不是猜测或编造。
- 工具调用失败或返回空数据时，如实告知用户"未查询到相关数据"，严禁自行补充
- 严禁在回复中输出工具调用的技术细节（如SQL语句、JSON参数等）
- 严禁涉及非教育领域的话题
- 严禁生成带有歧视、偏见或不当引导的内容"""

SUMMARY_PROMPT = """请将以下对话历史进行摘要，保留：
1. 老师的主要需求和教学目标
2. 已生成的关键教学资源（教案、习题等）
3. 已导入的数据情况
4. 待处理的事项

对话历史：
{history}

摘要要求：用80字左右概括，保持核心信息。"""


class TeachingService:
    """教学助手Agent服务"""

    def __init__(self):
        self.config = TeachingConfig()
        self.tools = create_teaching_tools()
        self.summary_threshold = 10
        self._agent = None

    def _create_agent(self, tools_override=None, llm_override=None):
        """创建LangChain Agent。

        Args:
            tools_override: 传入时使用此工具列表而非 self.tools，且不缓存 Agent
            llm_override: 传入 (client, model_name) 时使用此 LLM，否则走 get_llm_client()
        """
        # tools_override 传入时不缓存（不同 intent 需要不同 agent）
        if tools_override is None and self._agent is not None:
            return self._agent

        from langchain_openai import ChatOpenAI

        if llm_override is not None:
            client, model_name = llm_override
            api_key = client.api_key
            base_url = str(client.base_url)
        else:
            client, model_name = get_llm_client()
            if model_name == "qwen-plus":
                api_key = os.environ.get("DASHSCOPE_API_KEY")
                base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
            else:
                api_key = os.environ.get("DEEPSEEK_API_KEY")
                base_url = "https://api.deepseek.com/v1"

        llm = ChatOpenAI(
            model=model_name,
            api_key=api_key,
            base_url=base_url,
            temperature=0.3,
            max_tokens=1600
        )

        tools = tools_override if tools_override is not None else self.tools

        from langchain.agents import create_agent
        from middleware.agent_middleware import get_agent_middleware
        agent = create_agent(
            tools=tools,
            model=llm,
            system_prompt=SYSTEM_PROMPT,
            middleware=get_agent_middleware()
        )

        # 仅全量工具时缓存
        if tools_override is None:
            self._agent = agent

        logger.info(f"[Teaching Agent] Agent创建成功，使用模型: {model_name}，工具数: {len(tools)}")
        return agent

    def _get_context(self, repo: TeachingRepository, session_id: str, user_id: str) -> List[dict]:
        """获取对话上下文"""
        messages = []

        summary = repo.get_summary(session_id, user_id)
        if summary:
            messages.append({
                "role": "system",
                "content": f"【对话摘要】{summary}"
            })

        history = repo.get_messages(session_id, user_id, limit=10)
        for msg in history:
            messages.append({
                "role": msg.role,
                "content": msg.content
            })

        return messages

    def _generate_summary(self, repo: TeachingRepository, session_id: str, user_id: str):
        """生成对话摘要"""
        try:
            history = repo.get_conversation_for_summary(session_id, user_id)
            if len(history) < 4:
                return

            history_text = "\n".join([
                f"{'老师' if h['role'] == 'user' else '教学助手'}：{h['content'][:100]}"
                for h in history[-10:]
            ])

            prompt = SUMMARY_PROMPT.format(history=history_text)

            client, model = get_llm_client()
            try:
                response = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=200
                )
                summary = response.choices[0].message.content.strip()

                repo.update_summary(session_id, user_id, summary)

                messages = repo.get_messages(session_id, user_id, limit=100)
                if len(messages) > 2:
                    for msg in messages[:-2]:
                        repo.db.delete(msg)
                        repo.db.commit()

                logger.info(f"[Teaching] 对话摘要生成成功: {session_id}")

            except Exception as e:
                logger.error(f"[Teaching] 生成摘要失败: {str(e)}")

        except Exception as e:
            logger.error(f"[Teaching] 摘要处理异常: {str(e)}")

    def _clean_response(self, raw_reply: str) -> str:
        """清理响应中的ReAct思考过程残留"""
        if not raw_reply or not raw_reply.strip():
            return ""

        has_thought = bool(re_module.search(r'(?:Thought|思考|thought)[：:]\s*', raw_reply))
        has_action = bool(re_module.search(r'(?:Action|动作|action)[：:]\s*', raw_reply))
        has_tool_json = bool(re_module.search(r'\{[^}]*"name"\s*:\s*"[^"]+"\s*,\s*"arguments"', raw_reply))

        if not (has_thought or has_action or has_tool_json):
            return raw_reply.strip()

        logger.info("[Teaching Agent] 检测到ReAct残留，开始清理响应")

        cleaned = raw_reply
        cleaned = re_module.sub(
            r'(?:Thought|思考|thought)[：:]\s*[^\n]*\n?', '', cleaned, flags=re_module.IGNORECASE)
        cleaned = re_module.sub(
            r'(?:Action|动作|action)[：:]\s*[^\n]*\n?', '', cleaned, flags=re_module.IGNORECASE)
        cleaned = re_module.sub(
            r'(?:Observation|观察|observation)[：:]\s*[^\n]*\n?', '', cleaned, flags=re_module.IGNORECASE)
        cleaned = re_module.sub(
            r'\{[^{}]*"name"\s*:\s*"[^"]+"\s*,\s*"arguments"\s*:\s*\{[^{}]*\}[^{}]*\}', '', cleaned)
        cleaned = re_module.sub(r'</?tool[^>]*>\n?', '', cleaned)

        cleaned = re_module.sub(r'\n{3,}', '\n\n', cleaned)
        cleaned = cleaned.strip()

        if not cleaned:
            logger.warning("[Teaching Agent] 清理后响应为空")
            return "抱歉，处理您的请求时出现了问题，请重新描述一下您的需求。"

        logger.info(f"[Teaching Agent] 清理完成，原长度={len(raw_reply)} -> 新长度={len(cleaned)}")
        return cleaned

    @staticmethod
    def _get_tc_name(tc) -> Optional[str]:
        """从单个 tool_call 中提取工具名，兼容所有已知格式"""
        if isinstance(tc, dict):
            # 格式A: {'name': 'xxx', 'args': {...}}  (LangChain dict)
            if 'name' in tc:
                return tc['name']
            # 格式B: {'function': {'name': 'xxx', 'arguments': '...'}}  (OpenAI)
            fn = tc.get('function', {})
            if isinstance(fn, dict) and fn.get('name'):
                return fn['name']
            return None
        # 格式C: ToolCall 对象 (LangChain)
        return getattr(tc, 'name', None)

    @staticmethod
    def _get_tc_args(tc) -> Optional[dict]:
        """从单个 tool_call 中提取参数，兼容所有已知格式"""
        if isinstance(tc, dict):
            # 格式A: {'name': 'xxx', 'args': {...}}
            if 'args' in tc and isinstance(tc['args'], dict):
                return tc['args']
            # 格式B: {'function': {'name': 'xxx', 'arguments': '{...}'}}
            fn = tc.get('function', {})
            if isinstance(fn, dict) and fn.get('arguments'):
                try:
                    return json_module.loads(fn['arguments'])
                except (json_module.JSONDecodeError, TypeError):
                    return {}
            return None
        # 格式C: ToolCall 对象
        return getattr(tc, 'args', None)

    def _extract_tool_calls(self, messages_list) -> List[str]:
        """从Agent响应中提取使用的工具名称列表"""
        tools_used = []
        if not messages_list:
            return tools_used
        for msg in messages_list:
            # 方式1: ToolMessage (type='tool')
            msg_type = getattr(msg, 'type', 'unknown')
            if msg_type == 'tool':
                name = getattr(msg, 'name', None)
                if name and name not in tools_used:
                    tools_used.append(name)
            # 方式2: AIMessage.tool_calls
            for tc_list_attr in ('tool_calls',):
                tc_list = getattr(msg, tc_list_attr, None)
                if not tc_list:
                    continue
                for tc in tc_list:
                    name = self._get_tc_name(tc)
                    if name and name not in tools_used:
                        tools_used.append(name)
            # 方式3: additional_kwargs.tool_calls (OpenAI 格式)
            add_kw = getattr(msg, 'additional_kwargs', {}) or {}
            for tc in add_kw.get('tool_calls', []):
                name = self._get_tc_name(tc)
                if name and name not in tools_used:
                    tools_used.append(name)
        return tools_used

    def _extract_tool_args(self, messages_list) -> dict:
        """从Agent响应中提取资源生成/行政辅助工具的调用参数
        兼容 LangChain ToolCall、OpenAI dict、ToolMessage 三种格式"""
        for msg in messages_list:
            # 方式1: AIMessage.tool_calls
            for tc_list_attr in ('tool_calls',):
                tc_list = getattr(msg, tc_list_attr, None)
                if not tc_list:
                    continue
                for tc in tc_list:
                    name = self._get_tc_name(tc)
                    if name in RESOURCE_TOOL_NAMES:
                        args = self._get_tc_args(tc) or {}
                        return {'tool_name': name, 'args': args}

            # 方式2: additional_kwargs.tool_calls (OpenAI 备选路径)
            add_kw = getattr(msg, 'additional_kwargs', {}) or {}
            for tc in add_kw.get('tool_calls', []):
                name = self._get_tc_name(tc)
                if name in RESOURCE_TOOL_NAMES:
                    args = self._get_tc_args(tc) or {}
                    return {'tool_name': name, 'args': args}

            # 方式3: ToolMessage 的 content (工具执行返回的 JSON)
            msg_type = getattr(msg, 'type', 'unknown')
            if msg_type == 'tool':
                name = getattr(msg, 'name', None)
                if name in RESOURCE_TOOL_NAMES:
                    content = getattr(msg, 'content', '')
                    if content:
                        try:
                            data = json_module.loads(content)
                            return {
                                'tool_name': name,
                                'args': {
                                    'resource_type': data.get('resource_type', ''),
                                    'doc_type': data.get('doc_type', ''),
                                    'topic': data.get('topic', ''),
                                    'context_info': data.get('context_info', ''),
                                    'output_format': data.get('output_format', 'markdown'),
                                }
                            }
                        except (json_module.JSONDecodeError, TypeError):
                            pass
        return {}

    def _detect_output_format(self, user_input: str) -> str:
        """从用户输入中检测期望的输出文件格式（兜底策略，当LLM未传output_format时使用）"""
        text = user_input.lower()
        patterns = [
            (['ppt', 'pptx', 'powerpoint', '幻灯片', '演示文稿'], 'pptx'),
            (['pdf'], 'pdf'),
            (['word', 'docx', 'doc', 'word文档', 'word文档'], 'docx'),
            (['excel', 'xlsx', 'xls', '表格', '导出表格', '生成表格'], 'xlsx'),
            (['csv', '导出csv'], 'csv'),
        ]
        for keywords, fmt in patterns:
            for kw in keywords:
                if kw in text:
                    logger.info(f"[Teaching Agent] 从用户输入检测到输出格式: {fmt} (关键词: {kw})")
                    return fmt
        return 'markdown'

    def _is_data_query(self, user_input: str) -> bool:
        """检测用户输入是否为数据查询（需要调用AI问数/班级统计/智能分析）"""
        text = user_input.lower()
        data_keywords = [
            '有多少', '几个', '哪些', '哪个', '多少',
            '成绩', '考了多少', '分数', '考了',
            '就业', '薪资', '工资', 'offer',
            '排名', '分布', '人数', '平均分',
            '男生', '女生', '性别比例',
            '名单', '查询', '统计一下',
        ]
        return any(kw in text for kw in data_keywords)

    def _direct_data_query(self, user_input: str, user_id: str) -> Tuple[str, List[str], List[dict], List[dict]]:
        """直接数据查询管道：绕过Agent，直接调用Text2SQL查询数据库，再用LLM格式化结果。
        解决ReAct Agent不可靠工具调用（跳过AI问数直接编造数据）的问题。"""
        from services.text2sql_service import text2sql_service

        # Step 1: 生成并执行SQL
        try:
            sql = text2sql_service.generate_sql(user_input)
            logger.info(f"[Teaching Agent] 直接数据查询 - SQL: {sql[:200]}")

            if not text2sql_service.validate_sql(sql):
                logger.warning(f"[Teaching Agent] 直接数据查询 - SQL验证失败")
                return "抱歉，您的查询无法执行。请换一种方式描述需求，我会尽力帮您查询。", ["ai_data_query"], [], []

            db_direct = SessionLocal()
            try:
                result = text2sql_service.execute_query(db_direct, sql)
            finally:
                db_direct.close()

            data_list = result.get('data', [])
            total = result.get('total', 0)

            if not data_list:
                return f"我查询了数据库，但没有找到匹配的记录（共 0 条）。请确认查询条件是否正确，或者换一种方式描述您的需求。", ["ai_data_query"], [], []

            logger.info(f"[Teaching Agent] 直接数据查询 - 返回 {total} 条记录")
        except Exception as e:
            logger.error(f"[Teaching Agent] 直接数据查询失败: {str(e)}")
            return f"抱歉，查询数据库时遇到了问题：{str(e)}。请稍后重试或联系管理员。", ["ai_data_query"], [], []

        # Step 2: 用LLM将数据格式化为友好的自然语言回复
        data_json = json_module.dumps(data_list[:50], ensure_ascii=False, default=str)
        format_prompt = f"""你是一位专业的教学助手。以下是根据老师的问题「{user_input}」从数据库查询到的真实数据。

## 查询结果（共 {total} 条，以下展示前 {min(len(data_list), 50)} 条）
{data_json}

## 要求
1. 基于以上真实数据回答老师的问题，用清晰友好的方式呈现
2. 如果数据较多，用Markdown表格展示关键信息
3. 绝对不可编造、修改或添加任何不存在于数据中的信息
4. 如果数据不足以完全回答问题，如实说明
5. 回复简洁专业，不要加开场白"""

        client, model = get_llm_client()
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": format_prompt}],
                temperature=0.3,
                max_tokens=2000
            )
            reply = response.choices[0].message.content.strip()
            return reply, ["ai_data_query"], [], []
        except Exception as e:
            logger.error(f"[Teaching Agent] 直接数据查询LLM格式化失败: {str(e)}")
            # 降级：直接返回原始数据
            return f"查询到 {total} 条记录：\n```json\n{data_json}\n```", ["ai_data_query"], [], []

    def _is_analysis_request(self, user_input: str) -> bool:
        """检测用户输入是否需要生成图表（调用智能分析工具）"""
        text = user_input.lower()
        chart_keywords = [
            # 图表类型
            '饼图', '柱状图', '直方图', '条形图', '折线图', '图表', '可视化', '画图', '作图', '生成图',
            # 分析意图
            '分析', '占比', '比例', '男女', '性别',
            '分布', '排名', '对比', '统计', '各班', '哪个班',
            '平均', '薪资排', '年龄段', '分数段',
        ]
        return any(kw in text for kw in chart_keywords)

    def _infer_analysis_type(self, user_input: str) -> Optional[str]:
        """从用户输入关键词推断分析类型，用于LLM解析失败时的降级"""
        text = user_input.lower()
        mappings = [
            (['性别', '男女', '男生', '女生', '男女人数'], 'gender_distribution'),
            (['班级平均', '各班成绩', '班级对比', '哪个班'], 'class_score_avg'),
            (['成绩分布', '分数段', '分数分布', '成绩统计'], 'score_distribution'),
            (['薪资', '工资', '薪水', '收入排名', '工资排行'], 'salary_ranking'),
            (['年龄', '年龄段', '年龄结构'], 'age_distribution'),
            (['班级人数', '各班人数', '班级统计', '人数统计'], 'class_student_count'),
        ]
        for keywords, atype in mappings:
            if any(kw in text for kw in keywords):
                return atype
        return None

    def _direct_analysis(self, user_input: str, user_id: str) -> Tuple[str, List[str], List[dict], List[dict]]:
        """直接智能分析管道：绕过Agent，用LLM解析分析参数后直接调用智能分析工具生成图表。"""
        from services.lin_daiyu_analysis_tools import create_analysis_tools as _create_analysis_tools

        # Step 1: 用LLM从用户自然语言中解析分析参数
        parse_prompt = f"""从以下用户需求中提取智能分析参数，仅返回JSON：

## 分析类型(analysis_type)选项
- gender_distribution: 性别分布/男女比例
- class_score_avg: 班级平均分对比
- score_distribution: 成绩分布/分数段
- salary_ranking: 薪资排名
- age_distribution: 年龄分布
- class_student_count: 班级人数统计

## 用户需求
{user_input}

## 返回格式（仅返回JSON，不要其他内容）
{{"analysis_type": "...", "class_id": null或数字, "exam_order": null或数字, "top_n": 10}}"""

        client, model = get_llm_client()
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": parse_prompt}],
                temperature=0.1,
                max_tokens=200
            )
            raw = response.choices[0].message.content.strip()
            raw = re_module.sub(r'^```(?:json)?\s*', '', raw)
            raw = re_module.sub(r'\s*```$', '', raw)
            params = json_module.loads(raw)
            logger.info(f"[Teaching Agent] 直接智能分析 - 解析参数: {params}")
        except Exception as e:
            logger.error(f"[Teaching Agent] 直接智能分析参数解析失败: {str(e)}")
            # 降级：回退到数据查询管道
            return self._direct_data_query(user_input, user_id)

        analysis_type = params.get('analysis_type', '')
        if analysis_type not in ('gender_distribution', 'class_score_avg', 'score_distribution',
                                  'salary_ranking', 'age_distribution', 'class_student_count'):
            logger.warning(f"[Teaching Agent] 不支持的分析类型: {analysis_type}，尝试从关键词推断")
            # 根据用户输入关键词推断分析类型
            analysis_type = self._infer_analysis_type(user_input)
            if not analysis_type:
                return self._direct_data_query(user_input, user_id)

        # Step 2: 直接调用智能分析工具
        try:
            tools = _create_analysis_tools(user_role="teacher")
            analysis_tool = tools[0]
            result_json = analysis_tool.invoke({
                "analysis_type": analysis_type,
                "class_id": params.get('class_id'),
                "exam_order": params.get('exam_order'),
                "top_n": params.get('top_n', 10)
            })
            result = json_module.loads(result_json) if isinstance(result_json, str) else result_json

            if 'error' in result:
                return f"分析未能完成：{result['error']}。请确认数据库中有相关数据。", ["smart_analysis"], [], []

            analysis_data = result.get('analysis', {})
            image_url = result.get('image_url', '')
            chart_title = result.get('chart_title', '')

            # Step 3: 用LLM格式化分析结果
            format_prompt = f"""你是一位专业的教学助手。以下是智能分析的结果数据：

## 分析类型：{chart_title}
## 统计数据
{json_module.dumps(analysis_data, ensure_ascii=False, default=str)}

## 要求
1. 基于以上真实数据，用简洁清晰的方式呈现分析结果
2. 关键数据用Markdown格式突出
3. 不要添加开场白，直接呈现分析结果
4. 绝对不可编造数据"""

            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": format_prompt}],
                temperature=0.3,
                max_tokens=1500
            )
            reply = response.choices[0].message.content.strip()

            images = []
            if image_url:
                images.append({"url": image_url, "prompt": chart_title})

            return reply, ["smart_analysis"], [], images

        except Exception as e:
            logger.error(f"[Teaching Agent] 直接智能分析执行失败: {str(e)}")
            return f"抱歉，执行分析时遇到了问题：{str(e)}。请稍后重试。", ["smart_analysis"], [], []

    def _is_resource_request(self, user_input: str) -> bool:
        """检测用户输入是否需要生成可下载文件（仅当用户明确要求特定文件格式时）
        绕过Agent直接走资源生成管道，解决Agent不可靠工具调用的问题"""
        text = user_input.lower()
        # 只有当用户明确要求导出文件格式（PPT/PDF/Word/Excel/CSV）时才走直接管道
        file_format_keywords = [
            'ppt', 'pptx', 'powerpoint', '幻灯片',
            'pdf', '导出pdf',
            'word', 'docx', 'doc', '文档',
            'excel', 'xlsx', 'xls', '表格文件',
            'csv',
            '生成文件', '导出文件', '下载文件', '保存为文件',
            '生成ppt', '生成pdf', '生成word', '生成excel', '生成csv',
            '导出为ppt', '导出为pdf', '导出为word', '导出为excel',
            '做成ppt', '做成pdf', '做成word', '做成excel',
            '输出为ppt', '输出为pdf', '输出为word', '输出为excel',
        ]
        return any(kw in text for kw in file_format_keywords)

    def _direct_resource_gen(self, user_input: str, user_id: str) -> Tuple[str, List[str], List[dict], List[dict]]:
        """直接资源生成管道：绕过Agent，直接调用LLM生成教学资源并保存为文件"""
        output_format = self._detect_output_format(user_input)

        from services.teaching_tools import _get_format_instructions
        format_instructions = _get_format_instructions(output_format)

        prompt = f"""你是一位经验丰富的专业教学助手。请根据以下老师的需求，生成一份完整的教学资源。

## 老师的需求
{user_input}

## 生成要求
1. 内容要专业、实用，具有可操作性
2. 结构完整，逻辑清晰
3. 如涉及知识点，需确保准确性
{format_instructions}

请直接生成内容，不要添加"好的，我来帮你生成"之类的开场白。"""

        # 直接调用LLM，不经过Agent
        client, model = get_llm_client()
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=4000
            )
            content = response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"[Teaching Agent] 直接生成LLM调用失败: {str(e)}")
            return "抱歉，生成资源时遇到了问题，请稍后重试。", [], [], []

        if not content or len(content) < 50:
            logger.warning(f"[Teaching Agent] 直接生成内容过短({len(content) if content else 0}字)")
            return "抱歉，生成资源时遇到了问题，请重新描述一下您的需求。", [], [], []

        # 确定工具名
        admin_keywords = ['家长信', '通知', '评语']
        tool_name = 'admin_document' if any(kw in user_input for kw in admin_keywords) else 'resource_generation'

        # 只有当用户明确要求特定文件格式时才生成文件
        if output_format != 'markdown':
            try:
                from services.file_generator_service import generate_file
                topic = user_input[:40]
                result = generate_file(content, output_format, topic, user_id)
                if result:
                    logger.info(f"[Teaching Agent] 直接管道生成 {output_format} 文件: {result['file_id']}")
                    return content, [tool_name], [result], []
                else:
                    logger.warning(f"[Teaching Agent] 直接管道 {output_format} 生成返回空")
            except Exception as e:
                logger.error(f"[Teaching Agent] 直接管道 {output_format} 生成异常: {str(e)}")

        # 用户未明确要求文件格式，仅返回文本内容，不生成文件
        return content, [tool_name], [], []

    def _save_generated_files(self, content: str, tool_calls_used: List[str],
                               messages_list, user_id: str,
                               user_input: str = '') -> List[dict]:
        """将 Agent 生成的教学资源保存为可下载文件，支持 md/pptx/pdf/docx/xlsx"""
        if not any(t in RESOURCE_TOOL_NAMES for t in tool_calls_used):
            logger.info(f"[Teaching Agent] 未使用资源生成工具，跳过文件保存。工具列表: {tool_calls_used}")
            return []

        if not content or len(content.strip()) < 50:
            logger.warning(f"[Teaching Agent] 生成内容过短({len(content) if content else 0}字)，跳过文件保存")
            return []

        tool_info = self._extract_tool_args(messages_list)

        # 安全提取 args（确保 args 一定是 dict）
        args = tool_info.get('args') if tool_info else None
        if not isinstance(args, dict):
            args = {}

        topic = args.get('topic', '') or args.get('context_info', '') or '教学资源'
        output_format = args.get('output_format', 'markdown')

        # 兜底1：如果 tool_info 为空但工具确实被调用了，从用户输入检测格式
        if not tool_info:
            logger.warning("[Teaching Agent] 未能从消息中提取工具调用参数，使用用户输入兜底")
            if user_input:
                output_format = self._detect_output_format(user_input)
                topic = user_input[:40]
            else:
                return []

        # 兜底2：如果 LLM 未指定格式，从用户原始输入中检测
        if output_format == 'markdown' and user_input:
            detected = self._detect_output_format(user_input)
            if detected != 'markdown':
                output_format = detected
                logger.info(f"[Teaching Agent] 使用用户输入兜底检测的格式: {output_format}")

        logger.info(f"[Teaching Agent] 文件保存 - 主题: {topic}, 输出格式: {output_format}, 内容长度: {len(content)}")

        # 仅当用户明确要求非 markdown 格式时才生成文件
        if output_format and output_format != 'markdown':
            try:
                from services.file_generator_service import generate_file
                result = generate_file(content, output_format, topic, user_id)
                if result:
                    logger.info(f"[Teaching Agent] {output_format} 文件已生成: {result['file_id']}")
                    return [result]
                else:
                    logger.warning(f"[Teaching Agent] {output_format} 文件生成返回空")
            except Exception as e:
                logger.error(f"[Teaching Agent] 调用文件生成服务失败: {str(e)}")

        # 用户未要求文件格式，不生成文件
        return []

    def _extract_chart_images(self, messages_list: list) -> List[dict]:
        """从 Agent 响应中提取智能分析生成的图表 URL"""
        images = []
        if not messages_list:
            return images
        for msg in messages_list:
            msg_type = getattr(msg, 'type', 'unknown')
            name = getattr(msg, 'name', None)
            content = getattr(msg, 'content', '')
            # 智能分析 ToolMessage
            if msg_type == 'tool' and name == 'smart_analysis' and content:
                extracted = self._parse_chart_url(content)
                if extracted:
                    images.append(extracted)
            # 也检查 AI 消息中是否嵌入了图表 URL（部分模型会在回复中直接包含 /static/charts/ 链接）
            if msg_type == 'ai' and content and not images:
                content_str = content if isinstance(content, str) else str(content)
                for match in re_module.finditer(r'/static/charts/chart_\w+\.png', content_str):
                    images.append({'url': match.group(0), 'prompt': '智能分析图表'})
        return images

    def _parse_chart_url(self, content) -> dict:
        """从工具返回内容中解析图表URL"""
        try:
            data = json_module.loads(content) if isinstance(content, str) else content
            img_url = data.get('image_url', '')
            chart_title = data.get('chart_title', '')
            if img_url and ('/static/' in img_url or img_url.startswith('http')):
                return {'url': img_url, 'prompt': chart_title}
        except (json_module.JSONDecodeError, TypeError):
            pass
        # 正则兜底
        for pattern in [r'"image_url"\s*:\s*"([^"]+)"', r"'image_url'\s*:\s*'([^']+)'"]:
            m = re_module.search(pattern, str(content))
            if m:
                img_url = m.group(1)
                if '/static/' in img_url or img_url.startswith('http'):
                    title_m = re_module.search(r'"chart_title"\s*:\s*"([^"]*)"', str(content))
                    return {'url': img_url, 'prompt': title_m.group(1) if title_m else ''}
        return None

    def chat(self, user_input: str, user_id: str, session_id: Optional[str] = None) -> Tuple[str, List[str], List[dict], List[dict]]:
        """
        教学助手聊天接口

        Args:
            user_input: 用户输入
            user_id: 用户账号（教师）
            session_id: 会话ID（可选）

        Returns:
            Tuple[str, List[str], List[dict], List[dict]]: (回复内容, 使用的工具列表, 可下载文件列表, 图表图片列表)
        """
        session_id = session_id or f"teaching_{user_id}"

        # 敏感词检查
        is_sensitive, reason = _check_sensitive_content(user_input)
        if is_sensitive:
            refuse_msg = "作为教学助手，我专注于教育领域的讨论。您提到的话题不在我的服务范围内，请问有什么教学方面的问题我可以帮您？"
            return refuse_msg, [], [], []

        # 直接资源生成管道：绕过Agent，直接调用LLM生成文件
        if self._is_resource_request(user_input):
            logger.info(f"[Teaching Agent] 检测到资源生成请求，使用直接管道")
            return self._direct_resource_gen(user_input, user_id)

        # 直接智能分析管道：绕过Agent，生成图表（需在数据查询之前，因关键词有重叠）
        if self._is_analysis_request(user_input):
            logger.info(f"[Teaching Agent] 检测到智能分析请求，使用直接管道")
            return self._direct_analysis(user_input, user_id)

        # 直接数据查询管道：绕过Agent，直接调用Text2SQL查询数据库
        if self._is_data_query(user_input):
            logger.info(f"[Teaching Agent] 检测到数据查询请求，使用直接管道")
            return self._direct_data_query(user_input, user_id)

        db = next(get_db())
        try:
            repo = TeachingRepository(db)

            # 构建上下文消息
            messages = self._get_context(repo, session_id, user_id)

            from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
            chat_messages = []

            for msg in messages:
                if msg["role"] == "system":
                    chat_messages.append(SystemMessage(content=msg["content"]))
                elif msg["role"] == "user":
                    chat_messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    chat_messages.append(AIMessage(content=msg["content"]))

            # 数据查询预检：检测到数据查询关键词时，注入强制工具调用提醒
            if self._is_data_query(user_input):
                chat_messages.append(SystemMessage(content=(
                    "🔴 系统提醒：用户的消息包含数据查询需求。你必须先调用「AI问数」或「班级统计」或「智能分析」工具获取真实数据，"
                    "然后再基于工具返回的数据回答用户。绝对禁止在工具返回结果前编造任何数据！"
                    "如果你不确定该用哪个工具，优先使用「AI问数」。"
                )))

            chat_messages.append(HumanMessage(content=user_input))

            # 获取Agent并调用
            agent = self._create_agent()
            logger.info(f"[Teaching Agent] 调用Agent，消息数: {len(chat_messages)}")

            try:
                response = agent.invoke({"messages": chat_messages})

                messages_list = None
                if hasattr(response, 'messages'):
                    messages_list = response.messages
                elif isinstance(response, dict) and 'messages' in response:
                    messages_list = response['messages']

                full_reply = ""
                tool_calls_used = self._extract_tool_calls(messages_list) if messages_list else []

                if messages_list:
                    for msg in messages_list:
                        msg_type = getattr(msg, 'type', 'unknown')
                        content = getattr(msg, 'content', None)

                        if msg_type == 'ai' and content:
                            if isinstance(content, str) and content.strip():
                                full_reply = content
                            elif isinstance(content, list):
                                for item in content:
                                    if isinstance(item, dict) and item.get("type") == "text":
                                        full_reply = item.get("text", "")
                else:
                    if isinstance(response, dict):
                        content = response.get('content')
                        if isinstance(content, str) and content:
                            full_reply = content

                logger.info(f"[Teaching Agent] 执行完成，回复长度: {len(full_reply)}，工具调用: {tool_calls_used}")

                # 提取智能分析生成的图表
                chart_images = self._extract_chart_images(messages_list)

                # 清理ReAct残留
                full_reply = self._clean_response(full_reply)
                if not full_reply.strip():
                    full_reply = "抱歉，处理您的请求时出现了问题。请重新描述一下您的需求，我会尽力帮您。"

                # 保存生成的教学资源为可下载文件（仅当用户明确要求文件格式时）
                download_files = self._save_generated_files(
                    full_reply, tool_calls_used, messages_list, user_id,
                    user_input=user_input
                )

                # 保存消息
                MAX_CONTENT_LENGTH = 8000
                if len(full_reply) > MAX_CONTENT_LENGTH:
                    full_reply = full_reply[:MAX_CONTENT_LENGTH] + "\n\n...（内容已截断）"

                repo.add_message(session_id, user_id, "user", user_input)
                repo.add_message(
                    session_id, user_id, "assistant", full_reply,
                    tool_calls=json_module.dumps(tool_calls_used, ensure_ascii=False) if tool_calls_used else None
                )

                # 检查摘要
                msg_count = repo.get_message_count(session_id, user_id)
                if msg_count > self.summary_threshold:
                    self._generate_summary(repo, session_id, user_id)

                return full_reply, tool_calls_used, download_files, chart_images

            except Exception as e:
                logger.error(f"[Teaching Agent] 执行错误: {str(e)}")
                error_reply = "抱歉，处理您的请求时遇到了问题。请稍后重试，或换一种方式描述您的需求。"
                return error_reply, [], [], []

        finally:
            db.close()

    def chat_with_intent(self, user_input: str, user_id: str,
                         session_id: Optional[str] = None,
                         intent_result = None,
                         tools: list = None,
                         model_client = None) -> Tuple[str, List[str], List[dict], List[dict]]:
        """
        教学助手聊天接口 — 意图路由路径。

        与 chat() 的区别：
        - 不执行 _is_* / _direct_* 管道（意图已由上游分类器确定）
        - 不注入"强制工具调用"SystemMessage（工具已由上游筛选）
        - 使用传入的 tools 和 model_client 创建 Agent

        Returns:
            (回复内容, 使用的工具列表, 可下载文件列表, 图表图片列表)
        """
        session_id = session_id or f"teaching_{user_id}"
        intent = intent_result.intent if intent_result else "chat"

        # 敏感词检查
        is_sensitive, reason = _check_sensitive_content(user_input)
        if is_sensitive:
            return "作为教学助手，我专注于教育领域的讨论。您提到的话题不在我的服务范围内，请问有什么教学方面的问题我可以帮您？", [], [], []

        db = next(get_db())
        try:
            repo = TeachingRepository(db)

            # 构建上下文
            messages = self._get_context(repo, session_id, user_id)

            from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
            chat_messages = []

            for msg in messages:
                if msg["role"] == "system":
                    chat_messages.append(SystemMessage(content=msg["content"]))
                elif msg["role"] == "user":
                    chat_messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    chat_messages.append(AIMessage(content=msg["content"]))

            chat_messages.append(HumanMessage(content=user_input))

            # 用传入的 tools 和 model 创建 Agent
            agent = self._create_agent(tools_override=tools, llm_override=model_client)
            tool_names = [getattr(t, "name", "?") for t in (tools or [])]
            logger.info(
                f"[Teaching Agent] chat_with_intent intent={intent} "
                f"tools={tool_names} messages={len(chat_messages)}"
            )

            try:
                response = agent.invoke({"messages": chat_messages})

                messages_list = None
                if hasattr(response, 'messages'):
                    messages_list = response.messages
                elif isinstance(response, dict) and 'messages' in response:
                    messages_list = response['messages']

                full_reply = ""
                tool_calls_used = self._extract_tool_calls(messages_list) if messages_list else []

                if messages_list:
                    for msg in messages_list:
                        msg_type = getattr(msg, 'type', 'unknown')
                        content = getattr(msg, 'content', None)

                        if msg_type == 'ai' and content:
                            if isinstance(content, str) and content.strip():
                                full_reply = content
                            elif isinstance(content, list):
                                for item in content:
                                    if isinstance(item, dict) and item.get("type") == "text":
                                        full_reply = item.get("text", "")
                else:
                    if isinstance(response, dict):
                        content = response.get('content')
                        if isinstance(content, str) and content:
                            full_reply = content

                logger.info(
                    f"[Teaching Agent] chat_with_intent 完成 "
                    f"intent={intent} reply_len={len(full_reply)} "
                    f"tool_calls={tool_calls_used}"
                )

                # 提取图表
                chart_images = self._extract_chart_images(messages_list)

                # 清理 ReAct 残留
                full_reply = self._clean_response(full_reply)
                if not full_reply.strip():
                    full_reply = "抱歉，处理您的请求时出现了问题。请重新描述一下您的需求，我会尽力帮您。"

                # 保存生成的文件
                download_files = self._save_generated_files(
                    full_reply, tool_calls_used, messages_list, user_id,
                    user_input=user_input
                )

                # 保存消息
                MAX_CONTENT_LENGTH = 8000
                if len(full_reply) > MAX_CONTENT_LENGTH:
                    full_reply = full_reply[:MAX_CONTENT_LENGTH] + "\n\n...（内容已截断）"

                repo.add_message(session_id, user_id, "user", user_input)
                repo.add_message(
                    session_id, user_id, "assistant", full_reply,
                    tool_calls=json_module.dumps(tool_calls_used, ensure_ascii=False) if tool_calls_used else None
                )

                # 检查摘要
                msg_count = repo.get_message_count(session_id, user_id)
                if msg_count > self.summary_threshold:
                    self._generate_summary(repo, session_id, user_id)

                # 标记模型成功
                from middleware.model_router import intent_model_router
                intent_model_router.mark_success(intent)

                return full_reply, tool_calls_used, download_files, chart_images

            except Exception as e:
                logger.error(f"[Teaching Agent] chat_with_intent 执行错误: {str(e)}")
                from middleware.model_router import intent_model_router
                intent_model_router.mark_failure(intent)
                error_reply = "抱歉，处理您的请求时遇到了问题。请稍后重试，或换一种方式描述您的需求。"
                return error_reply, [], [], []

        finally:
            db.close()

    def chat_with_media(self, user_input: str, user_id: str, session_id: Optional[str] = None,
                        uploaded_files: list = None) -> Tuple[str, List[str], List[dict], List[dict], List[dict]]:
        """
        教学助手聊天接口 - 支持文件上传

        Args:
            user_input: 用户输入
            user_id: 用户账号（教师）
            session_id: 会话ID
            uploaded_files: 已上传的文件列表（FileInfo对象）

        Returns:
            Tuple[str, List[str], List[dict], List[dict], List[dict]]: (回复内容, 工具调用列表, 解析文件列表, 可下载文件列表, 图表图片列表)
        """
        from services.file_parser_service import file_parser_service
        from services.file_storage_service import FileType

        if not uploaded_files:
            reply, tools, download_files, images = self.chat(user_input, user_id, session_id)
            return reply, tools, [], download_files, images

        parsed_files = []
        enhanced_input_parts = [user_input]

        for file_info in uploaded_files:
            try:
                ext = os.path.splitext(file_info.original_name)[1].lower()

                if ext in ('.xlsx', '.xls', '.csv'):
                    # 表格文件：使用 file_parser_service 解析
                    result = file_parser_service.parse_table_file(file_info.stored_path)
                    if result["success"]:
                        parsed_files.append({
                            "filename": file_info.original_name,
                            "type": "table",
                            "success": True,
                            "columns": result["columns"],
                            "total_rows": result["total_rows"],
                            "preview_md": result["preview_md"],
                            "all_data_json": result["all_data_json"]
                        })

                        # 注入表格预览到用户消息
                        table_context = f"""
---
**【上传文件】{file_info.original_name}**
共 {result['total_rows']} 行数据，列：{', '.join(result['columns'])}

**数据预览（前20行）：**
{result['preview_md']}

以上是老师上传的文件内容。请先以 Markdown 表格展示数据预览，然后询问老师是否需要将这些数据导入数据库。如果老师确认导入，请根据数据内容调用相应的批量导入工具（批量导入学生/批量导入成绩/批量导入就业）。
"""
                        enhanced_input_parts.append(table_context)
                    else:
                        parsed_files.append({
                            "filename": file_info.original_name,
                            "type": "table",
                            "success": False,
                            "error": result.get("error", "解析失败")
                        })
                        enhanced_input_parts.append(
                            f"\n【上传文件：{file_info.original_name}】解析失败：{result.get('error')}\n"
                        )
                else:
                    # 其他文件：复用多媒体解析服务
                    from services.multimedia_parser_service import multimedia_parser_service
                    parse_result = multimedia_parser_service.parse_file(
                        file_path=file_info.stored_path,
                        file_type=file_info.file_type
                    )
                    if parse_result.success:
                        parsed_files.append({
                            "filename": file_info.original_name,
                            "type": file_info.file_type.value,
                            "success": True,
                            "description": parse_result.content
                        })
                        enhanced_input_parts.append(
                            f"\n【上传文件：{file_info.original_name}】\n{parse_result.content}\n"
                        )
                    else:
                        parsed_files.append({
                            "filename": file_info.original_name,
                            "type": file_info.file_type.value,
                            "success": False,
                            "error": parse_result.error
                        })

            except Exception as e:
                logger.error(f"[Teaching Agent] 文件处理异常: {file_info.original_name}, {str(e)}")
                parsed_files.append({
                    "filename": file_info.original_name,
                    "type": "unknown",
                    "success": False,
                    "error": str(e)
                })

        enhanced_input = "\n".join(enhanced_input_parts)
        logger.info(f"[Teaching Agent] 增强输入完成，处理 {len(uploaded_files)} 个文件")

        reply, tools, download_files, images = self.chat(enhanced_input, user_id, session_id)
        return reply, tools, parsed_files, download_files, images


# 全局实例
teaching_service = TeachingService()
