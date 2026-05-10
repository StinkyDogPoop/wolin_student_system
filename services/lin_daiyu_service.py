"""
林黛玉Agent核心服务
基于LangChain ReAct范式，支持工具调用、上下文摘要、长期记忆
"""

import os
import json
from dotenv import load_dotenv
load_dotenv()
from typing import List, Tuple, Optional, Dict
from datetime import datetime

from database import get_db
from repositories.lin_daiyu_repository import LinDaiyuRepository
from services.lin_daiyu_tools import create_langchain_tools, emotion_recognize_impl, generate_image_placeholder, store_image, get_stored_images, image_generation_impl
from middleware.lin_daiyu_middleware import get_llm_client, lin_daiyu_model_router, _check_sensitive_content
from config.lin_daiyu_config import LinDaiyuConfig
from utils.logger import get_logger
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableLambda

logger = get_logger(__name__)


# ==================== 模型选择中间件 ====================
class ModelSelectionMiddleware:
    """模型选择中间件 - 包装lin_daiyu_model_router"""
    
    def __init__(self, router):
        self.router = router
    
    def __call__(self, input_data, run_manager):
        """在LLM调用前执行"""
        logger.info(f"[Middleware] 当前使用模型: {self.router.get_current_model()}")
        return {"success": True, "model": self.router.get_current_model()}


def create_model_router_middleware():
    """创建模型路由器中间件"""
    from middleware.lin_daiyu_middleware import lin_daiyu_model_router
    return ModelSelectionMiddleware(lin_daiyu_model_router)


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

## 重要：你有工具可用！

当你需要以下功能时，**必须**调用相应的工具：
1. **图像生成**：用户想要生成图片、画图、创作视觉作品 → 调用 `图像生成` 工具
2. **飞花令**：用户想玩飞花令或需要以某字为令的诗句 → 调用 `飞花令` 工具
3. **对联**：用户想对对联 → 调用 `对联` 工具
4. **作文点评**：用户想要点评作文或分析文采 → 调用 `作文点评` 工具
5. **文学分析**：用户想讨论文学作品、人物或情节 → 调用 `文学分析` 工具
6. **情绪识别**：需要了解用户情绪以便更好地共情 → 调用 `情绪识别` 工具

## ReAct范式工作流程
遇到需要工具的问题时，必须按以下步骤：
1. **Thought**：思考需要调用哪个工具
2. **Action**：调用工具获取信息
3. **Observation**：根据工具返回结果继续
4. 重复直到可以给出完整回答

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
    
    def __init__(self):
        self.config = LinDaiyuConfig()
        self.tools = create_langchain_tools()
        self.summary_threshold = 10  # 超过10条消息触发摘要
        self._agent = None  # 延迟初始化LangChain Agent
    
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
            temperature=0.7,
            max_tokens=800
        )
        
        # 使用create_agent创建Agent（不使用middleware，敏感词检查在调用前进行）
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
    
    def _react_agent(self, user_input: str, messages: List[Dict], emotion_result: Dict) -> str:
        """
        ReAct范式Agent（使用create_agent创建）

        Args:
            user_input: 用户输入
            messages: 对话上下文
            emotion_result: 情绪识别结果

        Returns:
            Agent最终回复
        """
        try:
            # 先进行敏感词检查
            is_sensitive, reason = _check_sensitive_content(user_input)
            if is_sensitive:
                import random
                REFUSE_RESPONSES = [
                    "颦儿虽是女子，却也知有些话不可乱说。这位同学方才所言，恕颦儿不便作答。",
                    "想来这位同学定是随口一说，只是这般话题，颦儿实不愿多言，还请见谅。",
                    "哎，颦儿素来只谈诗词文章、风花雪月，这等话题……实非我辈所知，还请另寻他处。",
                    "这话颦儿听来，心中着实不安。这位同学，还是换个话题罢，颦儿愿与你论诗谈词。",
                ]
                return random.choice(REFUSE_RESPONSES)

            # 获取或创建Agent
            agent = self._create_agent()

            # 构建用户消息（带共情前缀）
            user_msg_content = f"{emotion_result['empathy']}\n\n用户说：{user_input}"

            # 如果有历史上下文，添加到消息中
            from langchain_core.messages import HumanMessage, SystemMessage
            chat_messages = []

            for msg in messages:
                if msg["role"] == "system":
                    chat_messages.append(SystemMessage(content=msg["content"]))
                elif msg["role"] == "user":
                    chat_messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    from langchain_core.messages import AIMessage
                    chat_messages.append(AIMessage(content=msg["content"]))

            chat_messages.append(HumanMessage(content=user_msg_content))

            logger.info(f"[LinDaiyu Agent] 调用Agent，消息数: {len(chat_messages)}")

            # 调用Agent
            response = agent.invoke({"messages": chat_messages})
            
            # 提取回复
            if hasattr(response, 'messages'):
                # 获取最后一条AI回复
                ai_messages = [m for m in response.messages if isinstance(m, type(response.messages[-1]))]
                for msg in reversed(response.messages):
                    if hasattr(msg, 'type') and msg.type == 'ai':
                        reply = msg.content
                        # 记录工具调用
                        if hasattr(msg, 'tool_calls') and msg.tool_calls:
                            for tc in msg.tool_calls:
                                logger.info(f"[LinDaiyu Agent] 工具调用 - 工具名: {tc.get('name', 'unknown')}, 参数: {tc}")
                        lin_daiyu_model_router.mark_success()
                        return reply
            
            # 降级处理
            reply = str(response)
            lin_daiyu_model_router.mark_success()
            return reply
            
        except Exception as e:
            logger.error(f"[LinDaiyu Agent] Agent执行错误: {str(e)}")
            lin_daiyu_model_router.mark_failure()

            # 使用规则回复作为后备
            return self._rule_based_reply(user_input, emotion_result)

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

    def chat(self, user_input: str, user_id: str, session_id: Optional[str] = None):
        """
        林黛玉聊天接口 - 普通（非流式）版本，支持图像返回

        Args:
            user_input: 用户输入
            user_id: 用户账号（从token获取）
            session_id: 会话ID（可选）

        Returns:
            Tuple[str, str, List[dict]]: (回复内容, 情绪类型, 图片列表)
        """
        session_id = session_id or f"lin_daiyu_{user_id}"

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

            # 构建消息
            messages = self._get_context(repo, session_id, user_id)
            user_msg_content = f"{empathy}\n\n用户说：{user_input}"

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
                        
                        # 检查工具调用结果 - 提取图片URL
                        if msg_type == 'tool':
                            tool_content = content if isinstance(content, str) else str(content)
                            # 尝试解析JSON中的image_url
                            if 'image_url' in tool_content and 'http' in tool_content:
                                import json as json_module
                                try:
                                    # 尝试提取JSON
                                    import re
                                    json_match = re.search(r'\{[^}]+\}', tool_content)
                                    if json_match:
                                        tool_result = json_module.loads(json_match.group())
                                        if 'image_url' in tool_result:
                                            images.append({
                                                "url": tool_result['image_url'],
                                                "prompt": tool_result.get('prompt', '')
                                            })
                                            logger.info(f"[LinDaiyu Agent] 提取到图片URL: {tool_result['image_url']}")
                                except Exception as e:
                                    logger.warning(f"解析图片URL失败: {str(e)}")
                else:
                    # 降级处理
                    if isinstance(response, dict):
                        content = response.get('content')
                        if isinstance(content, str) and content:
                            full_reply = content

                logger.info(f"[LinDaiyu Agent] 执行完成，回复长度: {len(full_reply)}，图片数: {len(images)}")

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
                        uploaded_files: list = None) -> Tuple[str, str, list]:
        """
        林黛玉聊天接口 - 支持多媒体输入
        
        Args:
            user_input: 用户输入
            user_id: 用户账号
            session_id: 会话ID（可选）
            uploaded_files: 已上传的文件列表（FileInfo对象）
        
        Returns:
            Tuple[str, str, List[dict]]: (回复内容, 情绪类型, 图片列表)
        """
        from services.multimedia_parser_service import multimedia_parser_service
        from services.file_storage_service import FileType
        
        if not uploaded_files:
            return self.chat(user_input, user_id, session_id)
        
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
        return self.chat(enhanced_input, user_id, session_id)


# 全局实例
lin_daiyu_service = LinDaiyuService()


def chat(user_input: str, user_id: str, session_id: Optional[str] = None) -> Tuple[str, str]:
    """林黛玉聊天便捷函数"""
    return lin_daiyu_service.chat(user_input, user_id, session_id)


def chat_with_media(user_input: str, user_id: str, session_id: Optional[str] = None, 
                    uploaded_files: list = None) -> Tuple[str, str, list]:
    """林黛玉聊天便捷函数 - 支持多媒体输入"""
    return lin_daiyu_service.chat_with_media(user_input, user_id, session_id, uploaded_files)
