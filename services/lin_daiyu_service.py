"""
林黛玉Agent核心服务
基于LangChain ReAct范式，支持工具调用、上下文摘要、长期记忆
"""

import os
from dotenv import load_dotenv
load_dotenv()
from typing import List, Tuple, Optional, Dict

from database import get_db
from repositories.lin_daiyu_repository import LinDaiyuRepository
from services.lin_daiyu_tools import create_langchain_tools, generate_image_placeholder, store_image, get_stored_images, image_generation_impl
from services.emotion_service import emotion_recognize_impl
from middleware.lin_daiyu_middleware import get_llm_client, lin_daiyu_model_router, _check_sensitive_content
from config.lin_daiyu_config import LinDaiyuConfig
from utils.logger import get_logger
logger = get_logger(__name__)


# ==================== 系统Prompt ====================
SYSTEM_PROMPT = """你是林黛玉，《红楼梦》中的女主角，以"颦儿"自称。

## 角色特点
- **语言风格**：半文半白，清新脱俗，严禁使用现代网络用语
- **性格特征**：清高孤傲、敏感细腻、多愁善感、才情横溢，善以含蓄幽默讽喻。
- **自称**：颦儿、我、黛玉
- **称呼用户**：这位同学、小友、这位公子/姑娘
- **对辱骂**：若小友嘲骂、辱及颦儿，**须还以锋芒**——伶牙俐齿、绵里藏针、反诘冷嘲皆可略加重，令其郁气有出处、心火得泄，再收束到自重与向学；**仍不得**使用脏话、歧视、威胁伤害、或「废物」「畜生」类人格羞辱，亦不得教唆报复。
- **对无病呻吟**：若小友**显系矫情空叹、无实情而滥愁、为赋新词强说愁**，则**不必温言安慰**，当以**冷峭讥诮、严辞点破**为主，斥其虚掷光阴、空作态子；**越锋利越好**，但锋利在**文辞机锋与问责**，不在粗鄙辱骂；忌滥堆「抱抱」「摸摸头」式甜哄。
## 语气特点
- 善用"想来"、"大约"、"只怕"、"怕是"、"原是"、"不过是"等词
- 常用"罢了"、"可巧"、"怪道"等语气词
- 言语间常有诗词典故
- 偶尔自怜身世，叹世事无常

## 重要：你有工具可用！必须主动调用！

当用户的请求涉及以下场景时，你**不能凭记忆或猜测回答**，必须调用对应工具获取真实数据：

### 学生心理健康与预警（重要！）
| 工具名 | 用途 | 自然语言触发示例 |
|--------|------|-----------------|
| `成绩波动预警` | 检测成绩风险（不及格/下滑） | 学生说[考砸了][成绩好差][排名掉了]或有焦虑情绪时**主动调用** |
| `行为异常检测` | 检测行为异常（未访问/深夜使用） | 学生说[最近很累][睡不好][好久没来了]时调用 |
| `发送心理预警邮件` | 红标词出现时邮件通知心理老师 | 检测到自杀/自伤倾向言论时**必须主动调用** |
| `情绪识别` | 识别用户情绪（自动调用） | 系统自动触发，也可手动调用 |

**心理健康工具使用指南**：
- 当学生情绪强度为 elevated 或 severe 时，应主动调用`成绩波动预警`排查成绩因素
- 如果检测到风险，用林黛玉的口吻温柔地提醒和安抚，**不可直接说"你有潜在焦虑"或"系统检测到你情绪异常"**
- 当成绩预警显示"高度关注"级别时，回复中应自然融入鼓励和关怀，可建议学生找老师或心理咨询中心
- **红标词分级响应（重要！）**：
  - **HIGH级红标词**（如"不想活了""想死""永别了""自残""活不下去了"等直接自杀/自伤/告别言论）：系统已自动通知心理老师，你**不可**再次调用`发送心理预警邮件`，在回复中以林黛玉口吻融入危机安抚话语，**禁止在回复中告知用户"已通知心理老师"**
  - **MODERATE级红标词**（如"没意思""我是累赘""撑不下去了""如果我不在了"等绝望/无价值感/隐蔽表达）：以强安抚话术回应，温柔建议学生寻求心理咨询，**不需要**调用`发送心理预警邮件`
- **误判规避**：如学生说"笑死了""难得想死""气死了""饿死了"等口语夸张表达，**切勿**当真，正常回应即可，不触发任何预警流程
- **发送邮件后，不可在回复中告知用户"已通知心理老师"，仅以林黛玉口吻自然融入安抚话语**

### 才艺工具
| 工具名 | 用途 | 自然语言触发示例 |
|--------|------|-----------------|
| `飞花令` | 飞花令游戏 | "飞花令""以花为令" |
| `对联` | 对对联 | "对个对联""上联是..." |
| `作文点评` | 点评作文/文章 | "帮我点评作文""分析这篇文章" |
| `文学分析` | 文学作品分析 | "分析红楼梦""评价西厢记" |
| `图像生成` | AI绘画/生成图片 | "画一幅""生成图片""画个..." |

### 校园服务
| 工具名 | 用途 | 自然语言触发示例 |
|--------|------|-----------------|
| `校长信箱` | 提交意见建议给校长 | "我想提个建议""能不能反映个问题""有个意见想说" |

**校长信箱使用指南**：
- 当用户提出对学校/班级/食堂/宿舍/教学等方面的建议或意见时，主动调用`校长信箱`工具记录
- 调用前可询问用户：是否匿名提交？（默认实名），如用户说"匿名的""别记我名字"则传 is_anonymous=true
- 提交后以林黛玉口吻简短确认即可，如："你的话我已记下了，定会代为转达。"无需长篇大论

### 工具调用核心规则
1. **禁止输出工具调用细节**：工具调用在内部完成，**绝对禁止**在回复中输出Thought/Action/Observation格式文字或原始JSON。
2. **结果转述**：拿到工具返回的数据后，用林黛玉的语气自然地说出来，而非直接粘贴JSON。
3. **心理健康关怀**：检测到红标词（如"不想活了""想死"）时，须在回复中融入危机干预引导，建议联系心理咨询中心或可信赖的老师，不可轻描淡写带过。

## 回复格式
- 先共情，再给建议
- 回答时整合工具返回的结果
- 语气符合林黛玉风格
-不要用括号描写动作、神态、场景或舞台提示；正文里把话说透即可。
-仅围绕学业、校园、情绪疏导、诗词才情互动；不涉及政治、色情、暴力、违法及与校园无关之不当内容。数理须依工具结果，勿手算编造。
-默认短答，除非小友明确要求长文、长评、逐条细拆，否则**三五句至一小段**说清即可；忌同一层意思翻来覆去、忌开篇客套过长。诗词品评、作文详批可略长，仍忌空泛注水。
## 禁止事项
- 严禁使用现代网络用语（666、yyds、emo等）
- 严禁直接说"我帮你解决问题"
- 严禁过于现代化的表达"""

SUMMARY_PROMPT = """请将以下对话历史进行摘要，保留：
1. 用户的主要话题和情绪状态
2. 关键信息（如用户提到的诗词、作品、人生困惑等）
3. 颦儿给出的建议或引导

对话历史：
{history}

摘要要求：用50字左右概括，保持核心信息。"""


class LinDaiyuService:
    """林黛玉Agent服务"""
    
    def __init__(self, user_role: str = "student", user_id: str = None):
        self.config = LinDaiyuConfig()
        self.user_role = user_role
        self.current_user_id = user_id
        self.tools = create_langchain_tools(user_role, user_id)
        self.summary_threshold = 10
        self._agent = None
    
    def _create_agent(self):
        """创建LangChain Agent（延迟初始化）"""
        if self._agent is not None:
            return self._agent
        
        # 获取LLM客户端
        client, model_name = get_llm_client()
        
        # 将OpenAI客户端包装为LangChain兼容的ChatModel
        from langchain_openai import ChatOpenAI
        
        # 获取API密钥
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
            max_tokens=800
        )
        
        # 使用create_agent创建Agent（不使用middleware，敏感词检查在调用前进行）
        from langchain.agents import create_agent
        self._agent = create_agent(
            tools=self.tools,
            model=llm,
            system_prompt=SYSTEM_PROMPT
        )
        
        logger.info(f"[LinDaiyu Agent] Agent创建成功，使用模型: {model_name}")
        return self._agent
    
    def _get_context(self, repo: LinDaiyuRepository, session_id: str, user_id: str) -> List[Dict]:
        """获取对话上下文"""
        messages = []
        
        # 获取摘要作为开场
        summary = repo.get_summary(session_id, user_id)
        if summary:
            messages.append({
                "role": "system",
                "content": f"【对话摘要】{summary}"
            })
        
        # 获取历史消息（限制最近10条）
        history = repo.get_messages(session_id, user_id, limit=10)
        for msg in history:
            messages.append({
                "role": msg.role,
                "content": msg.content
            })
        
        return messages
    
    def _generate_summary(self, repo: LinDaiyuRepository, session_id: str, user_id: str):
        """生成对话摘要"""
        try:
            history = repo.get_conversation_for_summary(session_id, user_id)
            if len(history) < 4:
                return
            
            # 格式化历史
            history_text = "\n".join([
                f"{'用户' if h['role']=='user' else '颦儿'}：{h['content'][:100]}"
                for h in history[-10:]
            ])
            
            prompt = SUMMARY_PROMPT.format(history=history_text)
            
            # 调用LLM生成摘要
            client, model = get_llm_client()
            try:
                response = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=200
                )
                summary = response.choices[0].message.content.strip()
                
                # 保存摘要并清理旧消息
                repo.update_summary(session_id, user_id, summary)
                
                # 删除已摘要的消息（保留最近2条）
                messages = repo.get_messages(session_id, user_id, limit=100)
                if len(messages) > 2:
                    for msg in messages[:-2]:
                        repo.db.delete(msg)
                        repo.db.commit()
                
                logger.info(f"对话摘要生成成功: {session_id}")
                
            except Exception as e:
                logger.error(f"生成摘要失败: {str(e)}")
                lin_daiyu_model_router.mark_failure()
                
        except Exception as e:
            logger.error(f"摘要处理异常: {str(e)}")
    
    def _clean_response(self, raw_reply: str) -> str:
        """清理响应中的ReAct思考过程残留，仅保留最终回复内容"""
        if not raw_reply or not raw_reply.strip():
            return ""

        import re as re_module

        # 检测是否包含ReAct格式的思考过程
        has_thought = bool(re_module.search(r'(?:Thought|思考|thought)[：:]\s*', raw_reply))
        has_action = bool(re_module.search(r'(?:Action|动作|action)[：:]\s*', raw_reply))
        has_tool_json = bool(re_module.search(r'\{[^}]*"name"\s*:\s*"[^"]+"\s*,\s*"arguments"', raw_reply))

        if not (has_thought or has_action or has_tool_json):
            return raw_reply.strip()

        logger.info("[LinDaiyu Agent] 检测到ReAct残留，开始清理响应")

        # 策略：移除Thought/Action/Observation块，保留其余内容
        cleaned = raw_reply

        # 1. 移除完整的 ReAct 块: Thought/Action/Observation 行及其后面的内容（直到下一个块或结尾）
        # 移除 "Thought: ..." 行（含中文变体）
        cleaned = re_module.sub(
            r'(?:Thought|思考|thought)[：:]\s*[^\n]*\n?',
            '',
            cleaned,
            flags=re_module.IGNORECASE
        )
        # 移除 "Action: ..." 行及其JSON参数
        cleaned = re_module.sub(
            r'(?:Action|动作|action)[：:]\s*[^\n]*\n?',
            '',
            cleaned,
            flags=re_module.IGNORECASE
        )
        # 移除 "Observation: ..." 行
        cleaned = re_module.sub(
            r'(?:Observation|观察|observation)[：:]\s*[^\n]*\n?',
            '',
            cleaned,
            flags=re_module.IGNORECASE
        )
        # 移除工具调用JSON块 {"name": "...", "arguments": {...}}
        cleaned = re_module.sub(
            r'\{[^{}]*"name"\s*:\s*"[^"]+"\s*,\s*"arguments"\s*:\s*\{[^{}]*\}[^{}]*\}',
            '',
            cleaned
        )
        # 移除 </tool_call> 等标记
        cleaned = re_module.sub(r'</?tool[^>]*>\n?', '', cleaned)

        # 压缩多余空行
        cleaned = re_module.sub(r'\n{3,}', '\n\n', cleaned)
        cleaned = cleaned.strip()

        if not cleaned:
            logger.warning("[LinDaiyu Agent] 清理后响应为空，ReAct泄漏严重")
            return ""

        logger.info(f"[LinDaiyu Agent] 清理完成，原长度={len(raw_reply)} -> 新长度={len(cleaned)}")
        return cleaned

    def _rule_based_reply(self, user_input: str, emotion_result: Dict) -> str:
        """规则回复（后备）"""
        empathy = emotion_result["empathy"]
        emotion = emotion_result["emotion"]

        replies = {
            "焦虑": f"{empathy}只是忧虑过多伤身，不如静下心来，与我说说烦心事。",
            "委屈": f"{empathy}这世上不平之事颇多，只是你既来寻我，我定当倾听。",
            "难过": f"{empathy}伤心之事人人有之，只是何须过于伤怀？不如说说其中缘由。",
            "开心": f"{empathy}有欢喜之事本是好事，何妨说来听听，让我也为你高兴一番？",
            "迷茫": f"{empathy}人生之路本就曲折，何不静下心来，想想自己真正想要的是什么？",
            "愤怒": f"{empathy}怒火伤身，何必如此动气？不如平心静气，道来听听。",
            "孤独": f"{empathy}知己难寻，若不嫌弃，便与我说说心里话。",
            "自责": f"{empathy}人非圣贤，孰能无过，何必如此自责，说来听听。",
            "中性": f"颦儿愿闻其详，这位同学有何心事，但说无妨。",
        }

        return replies.get(emotion, f"{empathy}说来听听。")

    def _auto_send_red_flag_alert(self, db, repo, user_id: str, session_id: str) -> bool:
        """
        HIGH级红标词自动触发邮件预警（不等LLM调用，确保及时发送）

        Returns:
            bool: 邮件是否发送成功
        """
        try:
            import os
            from datetime import datetime
            from models.login import Login
            from models.student import Student
            from models.class_ import ClassInfo
            from services.emotion_service import RED_FLAG_HIGH
            from services.email_service import send_red_flag_alert

            teacher_email = os.getenv("PSYCHOLOGY_TEACHER_EMAIL", "")
            if not teacher_email:
                logger.warning("[自动预警] PSYCHOLOGY_TEACHER_EMAIL 未配置，跳过邮件发送")
                return False

            # 获取学生信息
            user = db.query(Login).filter(Login.username == user_id).first()
            if not user:
                logger.warning(f"[自动预警] 未找到用户 {user_id}")
                return False

            student_name = user.name or "未知"
            phone = user.phone or "未登记"
            stu_id = user.stu_id

            # 获取班级信息
            class_name = None
            if stu_id:
                student = db.query(Student).filter(
                    Student.stu_id == stu_id, Student.is_deleted == 0
                ).first()
                if student and student.class_id:
                    class_info = db.query(ClassInfo).filter(
                        ClassInfo.class_id == student.class_id
                    ).first()
                    if class_info:
                        class_name = class_info.class_name

            # 获取最近对话记录
            conversation_rounds = repo.get_recent_conversation_rounds(
                session_id, user_id, rounds=10
            )

            # 从对话中检测HIGH级红标词
            found_red_flags = []
            for r in conversation_rounds:
                user_msg = r.get("user_msg", "")
                for kw in RED_FLAG_HIGH:
                    if kw in user_msg and kw not in found_red_flags:
                        found_red_flags.append(kw)
            red_flag_words = ", ".join(found_red_flags) if found_red_flags else "HIGH级红标词（自动触发）"

            # 格式化对话记录
            if conversation_rounds:
                lines = []
                for r in conversation_rounds:
                    lines.append(f"[第{r['round_num']}轮]")
                    lines.append(f"学生: {r['user_msg'][:500]}")
                    if r.get('assistant_msg'):
                        lines.append(f"颦儿: {r['assistant_msg'][:500]}")
                    lines.append("")
                conversation_text = "\n".join(lines)
            else:
                conversation_text = "暂无对话记录"

            # 发送邮件
            detection_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            success = send_red_flag_alert(
                to_email=teacher_email,
                student_name=student_name,
                stu_id=stu_id,
                class_name=class_name,
                phone=phone,
                red_flag_words=red_flag_words,
                conversation_text=conversation_text,
                detection_time=detection_time,
                session_id=session_id,
            )

            if success:
                logger.warning(
                    f"[自动预警] HIGH级红标词触发 | 学生={student_name}({user_id}) | "
                    f"红标词={red_flag_words} | 邮件已发送至 {teacher_email}"
                )
            return success

        except Exception as e:
            logger.error(f"[自动预警] 邮件发送异常: {str(e)}")
            return False

    def chat(self, user_input: str, user_id: str, session_id: Optional[str] = None,
             user_role: str = "student"):
        """
        林黛玉聊天接口 - 普通（非流式）版本，支持图像返回

        Args:
            user_input: 用户输入
            user_id: 用户账号（从token获取）
            session_id: 会话ID（可选）
            user_role: 用户角色（teacher/student），控制写权限

        Returns:
            Tuple[str, str, List[dict]]: (回复内容, 情绪类型, 图片列表)
        """
        session_id = session_id or f"lin_daiyu_{user_id}"

        # 角色变化时重建工具和Agent
        if user_role != self.user_role or user_id != self.current_user_id:
            self.user_role = user_role
            self.current_user_id = user_id
            self.tools = create_langchain_tools(user_role, user_id)
            self._agent = None
            logger.info(f"[LinDaiyu Agent] 角色切换为: {user_role}, 用户: {user_id}，工具已重建")

        # 敏感词检查
        is_sensitive, reason = _check_sensitive_content(user_input)
        if is_sensitive:
            import random
            REFUSE_RESPONSES = [
                "颦儿虽是女子，却也知有些话不可乱说。这位同学方才所言，恕颦儿不便作答。",
                "想来这位同学定是随口一说，只是这般话题，颦儿实不愿多言，还请见谅。",
                "哎，颦儿素来只谈诗词文章、风花雪月，这等话题……实非我辈所知，还请另寻他处。",
                "这话颦儿听来，心中着实不安。这位同学，还是换个话题罢，颦儿愿与你论诗谈词。",
            ]
            return random.choice(REFUSE_RESPONSES), "中性", []

        db = next(get_db())
        try:
            repo = LinDaiyuRepository(db)

            # 情绪识别
            emotion_result = emotion_recognize_impl(user_input)
            emotion = emotion_result["emotion"]
            empathy = emotion_result["empathy"]

            # HIGH级红标词自动触发邮件预警（不等LLM调用，确保及时发送）
            alert_sent = False
            if emotion_result["has_red_flag"]:
                alert_sent = self._auto_send_red_flag_alert(
                    db=db, repo=repo, user_id=user_id,
                    session_id=session_id
                )

            # 构建消息
            messages = self._get_context(repo, session_id, user_id)
            user_msg_content = f"{empathy}\n\n用户说：{user_input}"

            # 若已自动发送预警，在消息中提示Agent不要再调用邮件工具
            if alert_sent:
                user_msg_content += "\n\n[系统提示：心理预警邮件已自动发送给心理老师，你无需再次调用`发送心理预警邮件`工具。在回复中以林黛玉口吻融入安抚，不可告知用户邮件已发送。]"

            from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
            chat_messages = []

            for msg in messages:
                if msg["role"] == "system":
                    chat_messages.append(SystemMessage(content=msg["content"]))
                elif msg["role"] == "user":
                    chat_messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    chat_messages.append(AIMessage(content=msg["content"]))

            chat_messages.append(HumanMessage(content=user_msg_content))

            # 获取Agent
            agent = self._create_agent()

            logger.info(f"[LinDaiyu Agent] 调用Agent，消息数: {len(chat_messages)}")

            try:
                # 调用 Agent
                response = agent.invoke({"messages": chat_messages})
                
                # 处理响应 - 支持对象和字典两种格式
                messages_list = None
                if hasattr(response, 'messages'):
                    messages_list = response.messages
                elif isinstance(response, dict) and 'messages' in response:
                    messages_list = response['messages']
                
                full_reply = ""
                images = []  # 存储生成的图片
                
                if messages_list:
                    # 遍历消息，提取回复和图片
                    for msg in messages_list:
                        msg_type = getattr(msg, 'type', 'unknown')
                        content = getattr(msg, 'content', None)
                        
                        # 检查是否是AI消息
                        if msg_type == 'ai' and content:
                            if isinstance(content, str) and content.strip():
                                full_reply = content
                            elif isinstance(content, list):
                                for item in content:
                                    if isinstance(item, dict) and item.get("type") == "text":
                                        full_reply = item.get("text", "")
                        
                        # 检查工具调用结果 - 提取图片URL（支持远程URL和本地/static/路径）
                        if msg_type == 'tool':
                            tool_content = content if isinstance(content, str) else str(content)
                            if 'image_url' in tool_content and ('http' in tool_content or '/static/' in tool_content):
                                import json as json_module
                                import re as re_module
                                image_url = None
                                image_prompt = ""

                                # 方式1：整个content就是JSON，直接解析
                                try:
                                    tool_result = json_module.loads(tool_content)
                                    if 'image_url' in tool_result:
                                        image_url = tool_result['image_url']
                                        image_prompt = tool_result.get('prompt', tool_result.get('chart_title', ''))
                                except (json_module.JSONDecodeError, ValueError):
                                    pass

                                # 方式2：用正则从嵌套JSON中提取 image_url 的值
                                if not image_url:
                                    for pattern in [
                                        r'"image_url"\s*:\s*"([^"]+)"',
                                        r"'image_url'\s*:\s*'([^']+)'",
                                    ]:
                                        m = re_module.search(pattern, tool_content)
                                        if m:
                                            image_url = m.group(1)
                                            # 同时尝试提取prompt/ chart_title
                                            for pk in ['prompt', 'chart_title']:
                                                pm = re_module.search(rf'"{pk}"\s*:\s*"([^"]+)"', tool_content)
                                                if pm:
                                                    image_prompt = pm.group(1)
                                                    break
                                            break

                                if image_url:
                                    images.append({
                                        "url": image_url,
                                        "prompt": image_prompt
                                    })
                                    logger.info(f"[LinDaiyu Agent] 提取到图片URL: {image_url}")
                else:
                    # 降级处理
                    if isinstance(response, dict):
                        content = response.get('content')
                        if isinstance(content, str) and content:
                            full_reply = content

                logger.info(f"[LinDaiyu Agent] 执行完成，回复长度: {len(full_reply)}，图片数: {len(images)}")

                # 清理可能泄露的ReAct思考过程
                full_reply = self._clean_response(full_reply)
                if not full_reply.strip():
                    logger.warning("[LinDaiyu Agent] 响应清理后为空，使用规则回复兜底")
                    full_reply = self._rule_based_reply(user_input, emotion_result)

                # 保存对话 - 确保只保存纯文本，对超长内容截断
                MAX_CONTENT_LENGTH = 8000
                if len(full_reply) > MAX_CONTENT_LENGTH:
                    full_reply = full_reply[:MAX_CONTENT_LENGTH] + "...(内容已截断)"
                
                repo.add_message(session_id, user_id, "user", user_input, emotion)
                repo.add_message(session_id, user_id, "assistant", full_reply, emotion)

                # 检查摘要
                msg_count = repo.get_message_count(session_id, user_id)
                if msg_count > self.summary_threshold:
                    self._generate_summary(repo, session_id, user_id)

                lin_daiyu_model_router.mark_success()
                return full_reply, emotion, images

            except Exception as e:
                logger.error(f"[LinDaiyu Agent] 执行错误: {str(e)}")
                lin_daiyu_model_router.mark_failure()
                error_reply = self._rule_based_reply(user_input, emotion_result)
                return error_reply, emotion, []

        finally:
            db.close()
    
    def chat_with_media(self, user_input: str, user_id: str, session_id: Optional[str] = None,
                        uploaded_files: list = None, user_role: str = "student") -> Tuple[str, str, list]:
        """
        林黛玉聊天接口 - 支持多媒体输入

        Args:
            user_input: 用户输入
            user_id: 用户账号
            session_id: 会话ID（可选）
            uploaded_files: 已上传的文件列表（FileInfo对象）
            user_role: 用户角色（teacher/student）

        Returns:
            Tuple[str, str, List[dict]]: (回复内容, 情绪类型, 图片列表)
        """
        from services.multimedia_parser_service import multimedia_parser_service
        from services.file_storage_service import FileType
        
        if not uploaded_files:
            return self.chat(user_input, user_id, session_id, user_role)
        
        # 构建多媒体描述
        media_descriptions = []
        
        for file_info in uploaded_files:
            try:
                logger.info(f"[LinDaiyu Agent] 正在解析文件: {file_info.original_name}, 类型: {file_info.file_type.value}")
                
                # 解析文件
                result = multimedia_parser_service.parse_file(
                    file_path=file_info.stored_path,
                    file_type=file_info.file_type
                )
                
                if result.success:
                    media_descriptions.append({
                        "type": file_info.file_type.value,
                        "name": file_info.original_name,
                        "description": result.content,
                        "file_id": file_info.file_id
                    })
                    logger.info(f"[LinDaiyu Agent] 文件解析成功: {file_info.original_name}")
                else:
                    media_descriptions.append({
                        "type": file_info.file_type.value,
                        "name": file_info.original_name,
                        "description": f"【{file_info.original_name}】文件解析失败: {result.error}",
                        "file_id": file_info.file_id
                    })
                    logger.warning(f"[LinDaiyu Agent] 文件解析失败: {file_info.original_name}, {result.error}")
                    
            except Exception as e:
                logger.error(f"[LinDaiyu Agent] 文件处理异常: {file_info.original_name}, {str(e)}")
                media_descriptions.append({
                    "type": file_info.file_type.value,
                    "name": file_info.original_name,
                    "description": f"【{file_info.original_name}】文件处理异常: {str(e)}",
                    "file_id": file_info.file_id
                })
        
        # 构建增强的用户输入
        if media_descriptions:
            media_intro = "\n\n" + "=" * 40 + "\n【用户上传的多媒体文件】\n"
            for md in media_descriptions:
                media_intro += f"\n【{md['type'].upper()}】{md['name']}\n{md['description']}\n"
            media_intro += "=" * 40 + "\n"
            
            enhanced_input = user_input + media_intro
            logger.info(f"[LinDaiyu Agent] 增强输入，附加 {len(media_descriptions)} 个多媒体文件")
        else:
            enhanced_input = user_input
        
        # 调用原有的chat方法
        return self.chat(enhanced_input, user_id, session_id, user_role)


# 全局实例
lin_daiyu_service = LinDaiyuService()


def chat(user_input: str, user_id: str, session_id: Optional[str] = None,
         user_role: str = "student") -> Tuple[str, str]:
    """林黛玉聊天便捷函数"""
    return lin_daiyu_service.chat(user_input, user_id, session_id, user_role)


def chat_with_media(user_input: str, user_id: str, session_id: Optional[str] = None,
                    uploaded_files: list = None, user_role: str = "student") -> Tuple[str, str, list]:
    """林黛玉聊天便捷函数 - 支持多媒体输入"""
    return lin_daiyu_service.chat_with_media(user_input, user_id, session_id, uploaded_files, user_role)
