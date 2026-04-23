import os
import json
from fastapi import APIRouter, Query, HTTPException, Depends
from fastapi.responses import StreamingResponse
from openai import OpenAI
from utils.logger import get_logger
from dtos.token import CurrentUser, get_current_user_with_api_key

ai_router = APIRouter()
logger = get_logger(__name__)


@ai_router.get('/chat', summary='AI问答(流式)')
async def ai_chat(
    message: str = Query(..., description='请问你想知道的'),
    model: str = Query('deepseek-chat', description='模型选择: deepseek-chat / qwen-plus'),
    current_user: CurrentUser = Depends(get_current_user_with_api_key)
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


@ai_router.post('/image', summary='AI图像生成')
def ai_image(
    prompt: str = Query(..., description='请描述你想得到的照片'),
    current_user: CurrentUser = Depends(get_current_user_with_api_key)
):
    """
    通义万相图像生成接口
    学生和老师都可以使用
    """
    try:
        from dashscope import ImageSynthesis

        api_key = os.getenv('DASHSCOPE_API_KEY')
        logger.info(f"DASHSCOPE_API_KEY 是否存在: {bool(api_key)}")

        if not api_key:
            raise HTTPException(status_code=500, detail="DASHSCOPE_API_KEY 环境变量未配置，请联系管理员配置")

        logger.info(f"开始生成图片，prompt: {prompt[:50]}...")

        response = ImageSynthesis.call(
            model='wanx-v1',
            prompt=prompt,
            api_key=api_key,
            n=1,
            size='1024*1024'
        )

        logger.info(f"图片生成响应状态码: {response.status_code}")

        if response.status_code == 200:
            results = response.output.results
            if results and len(results) > 0:
                image_url = results[0].url
                logger.info(f"图片生成成功: {image_url}")
                return {
                    'code': 200,
                    'message': '生成成功',
                    'data': {
                        'image_url': image_url,
                        'prompt': prompt
                    }
                }
            else:
                logger.error(f"图片生成失败，未返回结果: {response}")
                raise HTTPException(status_code=500, detail="图片生成失败，未返回结果")
        else:
            logger.error(f"图片生成API错误: {response.code} - {response.message}")
            raise HTTPException(status_code=500, detail=f"生成失败: {response.message}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"图片生成异常: {str(e)}")
        raise HTTPException(status_code=500, detail=f"调用失败: {str(e)}")
