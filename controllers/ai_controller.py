import os
import json
from datetime import datetime
from fastapi import APIRouter, Query, HTTPException, Depends
from database import get_db
from fastapi.responses import StreamingResponse
from openai import OpenAI
from utils.logger import get_logger
from dtos.token import CurrentUser
from security import require_auth_or_api_key
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.messages import SystemMessage, HumanMessage, AIMessage
from repositories.envent_repository import add_envent


ai_router = APIRouter()
logger = get_logger(__name__)


@ai_router.get('/chat', summary='AI问答(流式)')
async def ai_chat(
    message: str = Query(..., description='请问你想知道的'),
    model: str = Query('deepseek-chat', description='模型选择: deepseek-chat / qwen-plus'),
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """
    AI问答对话接口 - 流式响应
    学生和老师都可以使用
    """
    try:
        if model == 'qwen-plus':
            client = OpenAI(
                api_key=os.getenv('DASHSCOPE_API_KEY'),
                base_url='https://dashscope.aliyuncs.com/compatible-mode/v1'
            )
            model_name = 'qwen-plus'
        else:
            client = OpenAI(
                api_key=os.environ.get('DEEPSEEK_API_KEY'),
                base_url='https://api.deepseek.com/v1'
            )
            model_name = 'deepseek-chat'

        if not os.environ.get('DEEPSEEK_API_KEY') and not os.environ.get('DASHSCOPE_API_KEY'):
            raise HTTPException(status_code=400, detail='API密钥未配置')

        async def generate():
            try:
                response = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {'role': 'system', 'content': '你是一个有用的助手，可以帮助用户解决问题，并提供有用的建议。'},
                        {'role': 'user', 'content': message}
                    ],
                    stream=True
                )

                reasoning_started = False
                content_started = False

                for chunk in response:
                    if chunk.choices and chunk.choices[0].delta:
                        delta = chunk.choices[0].delta

                        # 思考过程 (reasoning_content)
                        reasoning = getattr(delta, 'reasoning_content', None) or ''
                        if reasoning:
                            reasoning_started = True
                            yield f"data: {json.dumps({'type': 'reasoning', 'content': reasoning}, ensure_ascii=False)}\n\n"

                        # 最终回复 (content)
                        content = getattr(delta, 'content', None) or ''
                        if content:
                            # 如果刚开始输出content，说明思考过程结束
                            if reasoning_started and not content_started:
                                yield f"data: {json.dumps({'type': 'reasoning_end'}, ensure_ascii=False)}\n\n"
                                content_started = True
                            yield f"data: {json.dumps({'type': 'content', 'content': content}, ensure_ascii=False)}\n\n"

                yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"
            except Exception as e:
                logger.error(f"AI流式输出错误: {str(e)}")
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            generate(),
            media_type='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
                'X-Accel-Buffering': 'no'
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI聊天错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f'查询失败: {str(e)}')



@ai_router.post('/agent', summary='AI智能体')
async def ai_agent(
    prompt: str = Query(..., description='请说出你想做的事情'),
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db=Depends(get_db)
):
    """
    AI智能体接口 - 流式响应
    返回纯文本回复，不再展示中间的Python对象信息
    """
    model = ChatOllama(model='Qwen3.5:4b')
    
    @tool('日程管理', description='管理日程')
    def add_event(event: str, time: str):
        result = add_envent(db=db, envent_content=event, envent_time=time)
        if result:
            return {
                'message': '添加成功',
                'data': {
                    'envent_id': result.id,
                    'envent_content': result.envent_content,
                    'envent_time': result.envent_time
                }
            }
        else:
            return {'message': '添加失败'}
    
    @tool('查询时间', description='查询时间')
    def get_current_time():
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return current_time
    
    tools = [add_event, get_current_time]
    system_prompt = (
        "你是一个智能助手，能够通过推理和工具调用来回答用户的问题。\n"
        "请遵循 ReAct 模式：\n"
        "1. 先思考(Thought)：分析问题，判断需要什么信息\n"
        "2. 再行动(Action)：调用合适的工具获取信息\n"
        "3. 后观察(Observation)：根据工具返回的结果继续推理\n"
        "4. 重复以上步骤直到可以给出最终答案\n\n"
        "注意：对于需要实时数据的问题（如天气、时间），务必调用工具获取；"
        "对于数学计算，请使用计算器工具。"
    )
    agent = create_agent(tools=tools, model=model, system_prompt=system_prompt)
    messages = [HumanMessage(content=prompt)]

    async def generate():
        try:
            # 调用 Agent（非流式）
            response = agent.invoke({"messages": messages})
            
            # 提取纯文本回复
            final_text = ""
            
            if hasattr(response, 'messages'):
                # 遍历所有消息，找到最终的 AI 回复
                for msg in response.messages:
                    msg_type = getattr(msg, 'type', '')
                    
                    # 处理 AI 消息
                    if msg_type == 'ai':
                        content = getattr(msg, 'content', '')
                        tool_calls = getattr(msg, 'tool_calls', []) or []
                        
                        # 文本内容
                        if content:
                            final_text = content
                        
                        # 工具调用信息（不发送给前端，只记录日志）
                        if tool_calls:
                            for tc in tool_calls:
                                tc_name = tc.get("name", "unknown") if isinstance(tc, dict) else getattr(tc, "name", "unknown")
                                logger.info(f"[AI Agent] 工具调用: {tc_name}")
                    
                    # 处理工具返回结果（不发送给前端）
                    elif msg_type == 'tool':
                        tool_result = getattr(msg, 'content', '')
                        logger.info(f"[AI Agent] 工具返回: {str(tool_result)[:100]}...")
            else:
                # 降级处理
                final_text = str(response)
            
            # 流式发送最终文本（每次10个字符）
            for i in range(0, len(final_text), 10):
                chunk = final_text[i:i+10]
                yield f"data: {json.dumps({'type': 'content', 'content': chunk}, ensure_ascii=False)}\n\n"
            
            # 发送完成信号
            yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"
            
        except Exception as e:
            logger.error(f"AI Agent错误: {str(e)}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no'
        }
    )