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
from database import get_db
from repositories.teaching_repository import TeachingRepository
from services.teaching_tools import create_teaching_tools
from middleware.lin_daiyu_middleware import get_llm_client, _check_sensitive_content
from config.teaching_config import TeachingConfig
from utils.logger import get_logger
logger = get_logger(__name__)

RESOURCE_TOOL_NAMES = {'资源生成', '行政辅助'}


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

### 数据查询类（必须使用工具获取真实数据，严禁编造！）
| 工具名 | 用途 |
|--------|------|
| `AI问数` | 自然语言查询学生/成绩/班级/就业信息 |
| `班级统计` | 班级统计分析（性别分布、平均分、成绩分布等） |
| `智能分析` | 数据分析与图表生成（性别比例饼图、班级平均分柱状图、成绩分布直方图、薪资排名、年龄分布、班级人数统计） |

### 内容生成类（调用工具获取结构化提示词，再生成内容）

| 工具名 | 用途 | output_format 参数 |
|--------|------|---------------------|
| `资源生成` | 生成教案、PPT大纲、练习题、板书设计、课堂活动等 | markdown(默认) / pptx / pdf / docx / xlsx / csv |
| `行政辅助` | 生成家长信、班级通知、期末评语等 | markdown(默认) / docx / pdf |

**output_format 必设规则（重要！）：**
- 用户说「生成PPT」「做成PPT」「输出为PPT」「导出PPT」 → 必须设 `output_format=pptx`
- 用户说「生成PDF」「导出PDF」「输出PDF」 → 必须设 `output_format=pdf`
- 用户说「生成Word」「导出Word」「输出为Word文档」「做成doc」 → 必须设 `output_format=docx`
- 用户说「生成Excel」「导出Excel」「做成表格」「导出表格」 → 必须设 `output_format=xlsx`
- 用户说「练习题」且要求导出Excel → 推荐使用 `output_format=xlsx`
- 用户未指定输出格式 → `output_format=markdown`（默认）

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
- 严禁编造学生数据或成绩信息，所有数据查询必须通过工具获取
- 严禁在回复中输出工具调用的技术细节（如JSON参数）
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

    def _create_agent(self):
        """创建LangChain Agent（延迟初始化）"""
        if self._agent is not None:
            return self._agent

        client, model_name = get_llm_client()

        from langchain_openai import ChatOpenAI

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

        from langchain.agents import create_agent
        self._agent = create_agent(
            tools=self.tools,
            model=llm,
            system_prompt=SYSTEM_PROMPT
        )

        logger.info(f"[Teaching Agent] Agent创建成功，使用模型: {model_name}")
        return self._agent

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

    def _is_resource_request(self, user_input: str) -> bool:
        """检测用户输入是否为资源生成请求（教案/PPT/练习题/家长信等）
        绕过Agent直接走资源生成管道，解决Agent不可靠工具调用的问题"""
        text = user_input.lower()
        strong_resource = [
            '教案', 'ppt', '幻灯片', '课件', '练习题', '习题', '出题',
            '板书', '家长信', '班级通知', '期末评语', '课堂活动', '互动游戏',
            '互动活动', '课堂设计', '教学计划', '教学大纲',
            '帮我生成', '帮我做', '帮我设计', '帮我写',
            '生成一份', '生成一个', '设计一份', '设计一个',
            '写一份', '写一个', '做一个', '出一个',
            '制作', '备课', '出一份',
        ]
        return any(kw in text for kw in strong_resource)

    def _direct_resource_gen(self, user_input: str, user_id: str) -> Tuple[str, List[str], List[dict]]:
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
            return "抱歉，生成资源时遇到了问题，请稍后重试。", [], []

        if not content or len(content) < 50:
            logger.warning(f"[Teaching Agent] 直接生成内容过短({len(content) if content else 0}字)")
            return "抱歉，生成资源时遇到了问题，请重新描述一下您的需求。", [], []

        # 确定工具名
        admin_keywords = ['家长信', '通知', '评语']
        tool_name = '行政辅助' if any(kw in user_input for kw in admin_keywords) else '资源生成'

        # 生成对应格式文件
        if output_format != 'markdown':
            try:
                from services.file_generator_service import generate_file
                topic = user_input[:40]
                result = generate_file(content, output_format, topic, user_id)
                if result:
                    logger.info(f"[Teaching Agent] 直接管道生成 {output_format} 文件: {result['file_id']}")
                    return content, [tool_name], [result]
                else:
                    logger.warning(f"[Teaching Agent] 直接管道 {output_format} 生成返回空，回退到 .md")
            except Exception as e:
                logger.error(f"[Teaching Agent] 直接管道 {output_format} 生成异常: {str(e)}")

        # 保存为 .md 文件
        try:
            from services.file_storage_service import file_storage_service
            safe_name = re_module.sub(r'[\\/:*?"<>|\s]', '_', user_input[:40])[:40]
            filename = f"{safe_name}.md"
            file_info = file_storage_service.save_file(
                content.encode('utf-8'), filename, user_id
            )
            download_files = [{
                'file_id': file_info.file_id,
                'filename': filename,
                'label': '教学资源'
            }]
            logger.info(f"[Teaching Agent] 直接管道保存 .md 文件: {file_info.file_id}")
            return content, [tool_name], download_files
        except Exception as e:
            logger.error(f"[Teaching Agent] 直接管道保存 .md 失败: {str(e)}")
            return content, [tool_name], []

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

        # 如果用户指定了非 markdown 格式，调用文件生成服务
        if output_format and output_format != 'markdown':
            try:
                from services.file_generator_service import generate_file
                result = generate_file(content, output_format, topic, user_id)
                if result:
                    logger.info(f"[Teaching Agent] {output_format} 文件已生成: {result['file_id']}")
                    return [result]
                else:
                    logger.warning(f"[Teaching Agent] {output_format} 文件生成返回空，回退到 .md 保存")
            except Exception as e:
                logger.error(f"[Teaching Agent] 调用文件生成服务失败: {str(e)}，回退到 .md 保存")

        # 默认保存为 .md 文件
        safe_topic = re_module.sub(r'[\\/:*?"<>|\s]', '_', topic)[:40]
        rtype = args.get('resource_type', '') or args.get('doc_type', '') or 'document'
        filename = f"{safe_topic}_{rtype}.md"

        try:
            from services.file_storage_service import file_storage_service
            file_content = content.encode('utf-8')
            file_info = file_storage_service.save_file(
                file_content=file_content,
                original_filename=filename,
                user_id=user_id
            )
            logger.info(f"[Teaching Agent] 生成文件已保存: {file_info.file_id} -> {filename}")
            return [{
                'file_id': file_info.file_id,
                'filename': filename,
                'label': tool_info.get('tool_name', '') if tool_info else ''
            }]
        except Exception as e:
            logger.error(f"[Teaching Agent] 保存生成文件失败: {str(e)}")
            return []

    def chat(self, user_input: str, user_id: str, session_id: Optional[str] = None) -> Tuple[str, List[str], List[dict]]:
        """
        教学助手聊天接口

        Args:
            user_input: 用户输入
            user_id: 用户账号（教师）
            session_id: 会话ID（可选）

        Returns:
            Tuple[str, List[str], List[dict]]: (回复内容, 使用的工具列表, 可下载文件列表)
        """
        session_id = session_id or f"teaching_{user_id}"

        # 敏感词检查
        is_sensitive, reason = _check_sensitive_content(user_input)
        if is_sensitive:
            refuse_msg = "作为教学助手，我专注于教育领域的讨论。您提到的话题不在我的服务范围内，请问有什么教学方面的问题我可以帮您？"
            return refuse_msg, [], []

        # 直接资源生成管道：绕过Agent，直接调用LLM生成文件
        if self._is_resource_request(user_input):
            logger.info(f"[Teaching Agent] 检测到资源生成请求，使用直接管道")
            return self._direct_resource_gen(user_input, user_id)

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

                # 清理ReAct残留
                full_reply = self._clean_response(full_reply)
                if not full_reply.strip():
                    full_reply = "抱歉，处理您的请求时出现了问题。请重新描述一下您的需求，我会尽力帮您。"

                # 保存生成的教学资源为可下载文件
                download_files = self._save_generated_files(
                    full_reply, tool_calls_used, messages_list, user_id,
                    user_input=user_input
                )

                # 兜底机制：如果工具流程未生成文件，直接从 Agent 回复内容生成文件
                if not download_files and full_reply and len(full_reply.strip()) >= 50:
                    detected_format = self._detect_output_format(user_input)
                    topic = user_input[:40]
                    if detected_format != 'markdown':
                        try:
                            from services.file_generator_service import generate_file
                            result = generate_file(full_reply, detected_format, topic, user_id)
                            if result:
                                download_files = [result]
                                logger.info(f"[Teaching Agent] 兜底生成 {detected_format} 文件: {result['file_id']}")
                        except Exception as e:
                            logger.error(f"[Teaching Agent] 兜底文件生成失败: {str(e)}")
                    # 即使没检测到特定格式，也保存为 .md 方便下载
                    if not download_files:
                        try:
                            from services.file_storage_service import file_storage_service
                            safe_name = re_module.sub(r'[\\/:*?"<>|\s]', '_', topic)[:40]
                            filename = f"{safe_name}.md"
                            file_info = file_storage_service.save_file(
                                full_reply.encode('utf-8'), filename, user_id
                            )
                            download_files = [{
                                'file_id': file_info.file_id,
                                'filename': filename,
                                'label': '对话内容'
                            }]
                            logger.info(f"[Teaching Agent] 兜底保存 .md 文件: {file_info.file_id}")
                        except Exception as e:
                            logger.error(f"[Teaching Agent] 兜底 .md 保存失败: {str(e)}")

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

                return full_reply, tool_calls_used, download_files

            except Exception as e:
                logger.error(f"[Teaching Agent] 执行错误: {str(e)}")
                error_reply = "抱歉，处理您的请求时遇到了问题。请稍后重试，或换一种方式描述您的需求。"
                return error_reply, [], []

        finally:
            db.close()

    def chat_with_media(self, user_input: str, user_id: str, session_id: Optional[str] = None,
                        uploaded_files: list = None) -> Tuple[str, List[str], List[dict], List[dict]]:
        """
        教学助手聊天接口 - 支持文件上传

        Args:
            user_input: 用户输入
            user_id: 用户账号（教师）
            session_id: 会话ID
            uploaded_files: 已上传的文件列表（FileInfo对象）

        Returns:
            Tuple[str, List[str], List[dict], List[dict]]: (回复内容, 工具调用列表, 解析文件列表, 可下载文件列表)
        """
        from services.file_parser_service import file_parser_service
        from services.file_storage_service import FileType

        if not uploaded_files:
            reply, tools, download_files = self.chat(user_input, user_id, session_id)
            return reply, tools, [], download_files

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

        reply, tools, download_files = self.chat(enhanced_input, user_id, session_id)
        return reply, tools, parsed_files, download_files


# 全局实例
teaching_service = TeachingService()
