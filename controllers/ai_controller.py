import os
import logging
from fastapi import APIRouter, Query, HTTPException
from openai import OpenAI

ai_router = APIRouter()
logger = logging.getLogger(__name__)


@ai_router.get('/chat', summary='AI问答')
def ai_chat(
    message: str = Query(..., description='请问你想知道的'),
    model: str = Query('deepseek-chat', description='模型选择: deepseek-chat / qwen-plus')
):
    """
    AI问答对话接口

    Args:
        message: 用户输入的问题或指令
        model: AI模型选择，默认使用 DeepSeek

    Returns:
        返回AI模型的回复内容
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

        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {'role': 'system', 'content': '你是一个有用的助手，可以帮助用户解决问题，并提供有用的建议。'},
                {'role': 'user', 'content': message}
            ],
            stream=False
        )

        if response.choices[0].message.content:
            return {'code': 200, 'message': '查询成功', 'data': response.choices[0].message.content}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI聊天错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f'查询失败: {str(e)}')


@ai_router.post('/image', summary='AI图像生成')
def ai_image(
    prompt: str = Query(..., description='请描述你想得到的照片')
):
    """
    通义万相图像生成接口

    Args:
        prompt: 图像描述文本

    Returns:
        返回生成的图像URL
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
