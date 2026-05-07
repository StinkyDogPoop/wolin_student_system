"""
林黛玉Agent工具集
基于LangChain实现ReAct范式工具调用
"""

import json
import random
import re
from typing import Optional, Tuple, List
from pydantic import BaseModel, Field

from utils.logger import get_logger

logger = get_logger(__name__)


# ==================== 飞花令字库 ====================
POETRY_DATABASE = {
    "花": [
        ("花谢花飞花满天，红消香断有谁怜", "曹雪芹《葬花吟》"),
        ("无可奈何花落去，似曾相识燕归来", "晏殊《浣溪沙》"),
        ("落红不是无情物，化作春泥更护花", "龚自珍《己亥杂诗》"),
        ("桃花流水窅然去，别有天地非人间", "李白《山中问答》"),
        ("人间四月芳菲尽，山寺桃花始盛开", "白居易《大林寺桃花》"),
    ],
    "月": [
        ("海上生明月，天涯共此时", "张九龄《望月怀远》"),
        ("明月松间照，清泉石上流", "王维《山居秋暝》"),
        ("举杯邀明月，对影成三人", "李白《月下独酌》"),
        ("月落乌啼霜满天，江枫渔火对愁眠", "张继《枫桥夜泊》"),
        ("春江潮水连海平，海上明月共潮生", "张若虚《春江花月夜》"),
    ],
    "风": [
        ("随风潜入夜，润物细无声", "杜甫《春夜喜雨》"),
        ("长风破浪会有时，直挂云帆济沧海", "李白《行路难》"),
        ("春风得意马蹄疾，一日看尽长安花", "孟郊《登科后》"),
        ("春风又绿江南岸，明月何时照我还", "王安石《泊船瓜洲》"),
        ("风萧萧兮易水寒，壮士一去兮不复还", "荆轲《易水歌》"),
    ],
    "雨": [
        ("好雨知时节，当春乃发生", "杜甫《春夜喜雨》"),
        ("清明时节雨纷纷，路上行人欲断魂", "杜牧《清明》"),
        ("夜阑卧听风吹雨，铁马冰河入梦来", "陆游《十一月四日风雨大作》"),
        ("空山新雨后，天气晚来秋", "王维《山居秋暝》"),
        ("渭城朝雨浥轻尘，客舍青青柳色新", "王维《送元二使安西》"),
    ],
    "雪": [
        ("忽如一夜春风来，千树万树梨花开", "岑参《白雪歌送武判官归京》"),
        ("孤舟蓑笠翁，独钓寒江雪", "柳宗元《江雪》"),
        ("梅须逊雪三分白，雪却输梅一段香", "卢梅坡《雪梅》"),
        ("窗含西岭千秋雪，门泊东吴万里船", "杜甫《绝句》"),
        ("北风卷地白草折，胡天八月即飞雪", "岑参《白雪歌》"),
    ],
    "春": [
        ("春眠不觉晓，处处闻啼鸟", "孟浩然《春晓》"),
        ("春风又绿江南岸，明月何时照我还", "王安石《泊船瓜洲》"),
        ("春城无处不飞花，寒食东风御柳斜", "韩翃《寒食》"),
        ("草长莺飞二月天，拂堤杨柳醉春烟", "高鼎《村居》"),
        ("等闲识得东风面，万紫千红总是春", "朱熹《春日》"),
    ],
    "秋": [
        ("自古逢秋悲寂寥，我言秋日胜春朝", "刘禹锡《秋词》"),
        ("银烛秋光冷画屏，轻罗小扇扑流萤", "杜牧《秋夕》"),
        ("无边落木萧萧下，不尽长江滚滚来", "杜甫《登高》"),
        ("停车坐爱枫林晚，霜叶红于二月花", "杜牧《山行》"),
        ("万里悲秋常作客，百年多病独登台", "杜甫《登高》"),
    ],
    "酒": [
        ("葡萄美酒夜光杯，欲饮琵琶马上催", "王翰《凉州词》"),
        ("花间一壶酒，独酌无相亲", "李白《月下独酌》"),
        ("劝君更尽一杯酒，西出阳关无故人", "王维《送元二使安西》"),
        ("何以解忧？唯有杜康", "曹操《短歌行》"),
        ("今朝有酒今朝醉，明日愁来明日愁", "罗隐《自遣》"),
    ],
    "梦": [
        ("庄生晓梦迷蝴蝶，望帝春心托杜鹃", "李商隐《锦瑟》"),
        ("人生如梦，一尊还酹江月", "苏轼《念奴娇》"),
        ("梦里不知身是客，一晌贪欢", "李煜《浪淘沙》"),
        ("夜来幽梦忽还乡，小轩窗，正梳妆", "苏轼《江城子》"),
        ("醉后不知天在水，满船清梦压星河", "唐珙《题龙阳县青草湖》"),
    ],
}


# ==================== 对联库 ====================
COUPLET_DATABASE = [
    ("春回大地", "福满人间"),
    ("山清水秀", "鸟语花香"),
    ("梅开五福", "竹报三多"),
    ("风吹杨柳绿", "雨润杏花红"),
    ("读书破万卷", "下笔如有神"),
    ("绿竹猗猗", "青松郁郁"),
    ("海纳百川，有容乃大", "壁立千仞，无欲则刚"),
    ("物华天宝", "人杰地灵"),
]


# ==================== 文学分析数据 ====================
LITERATURE_ANALYSIS = {
    "红楼梦": """
《红楼梦》一部，写的不过是一个"情"字。
林黛玉之动人处，在于她那颗敏感的心——
一花一木皆可触动她的愁绪，一颦一笑皆是性情。
她的悲剧，在于太真情、太执着、太不容于世。
世人都说宝钗圆滑得福，却不知黛玉这般至情至性，
才是真正活过的人。
    """.strip(),
    "西厢记": """
《西厢记》写的是才子佳人，却也有几分真切。
"愿天下有情人终成眷属"，这一句不知打动了多少人心。
只是世事无常，有情之人未必能如愿，
正如崔莺莺与张生，若非金榜题名，又怎能终成眷属？
可见古往今来，情之一字，最是动人，也最是伤人。
    """.strip(),
    "牡丹亭": """
汤显祖写杜丽娘，"情不知所起，一往而深"。
生者可以死，死者可以生，此等至情，
正是我辈所向往的。只是这般深情，
在这世间又有几人能遇？几人能懂？
    """.strip(),
}


# ==================== 工具输入/输出模型 ====================
class ImageGenerationInput(BaseModel):
    prompt: str = Field(description="图像生成的描述提示词（英文或中文均可）")


class ImageGenerationOutput(BaseModel):
    image_url: str = Field(description="生成的图像URL")
    prompt: str = Field(description="使用的提示词")


class FlyingFlowerInput(BaseModel):
    char: str = Field(description="飞花令的关键字（一个字），如：花、月、风、雨等")


class FlyingFlowerOutput(BaseModel):
    poem_line: str = Field(description="给出的诗句")
    source: str = Field(description="诗句出处")
    char: str = Field(description="使用的关键字")


class CoupletInput(BaseModel):
    upper: str = Field(description="上联")


class CoupletOutput(BaseModel):
    lower: str = Field(description="下联")
    comment: str = Field(description="评价")


class EssayCritiqueInput(BaseModel):
    essay: str = Field(description="学生的作文内容")


class EssayCritiqueOutput(BaseModel):
    critique: str = Field(description="林黛玉风格的作文点评")


class LiteratureInput(BaseModel):
    title: str = Field(description="作品名称，如：红楼梦、西厢记等")
    focus: Optional[str] = Field(default=None, description="分析重点（可选）")


class LiteratureOutput(BaseModel):
    analysis: str = Field(description="林黛玉风格的文学作品分析")


class EmotionInput(BaseModel):
    user_input: str = Field(description="用户输入的文本")


class EmotionOutput(BaseModel):
    emotion: str = Field(description="识别的情绪类型：焦虑/委屈/难过/开心/迷茫/愤怒/孤独/自责/中性")
    empathy: str = Field(description="林黛玉风格的共情回应")


# ==================== 全局图片存储（会话级别） ====================
# 用于存储图片ID到真实URL的映射，支持流式输出
_image_store: dict = {}  # {session_id: {img_id: {"url": url, "prompt": prompt}}}


def generate_image_placeholder(session_id: str) -> str:
    """生成图片占位符ID"""
    import uuid
    img_id = str(uuid.uuid4())[:8]
    return img_id


def store_image(session_id: str, img_id: str, image_url: str, prompt: str):
    """存储图片映射"""
    if session_id not in _image_store:
        _image_store[session_id] = {}
    _image_store[session_id][img_id] = {"url": image_url, "prompt": prompt}


def get_stored_images(session_id: str) -> dict:
    """获取该会话的所有图片"""
    return _image_store.get(session_id, {})


def clear_stored_images(session_id: str):
    """清空该会话的图片存储"""
    if session_id in _image_store:
        del _image_store[session_id]


# ==================== 工具实现函数 ====================
def image_generation_impl(prompt: str, session_id: str = None) -> dict:
    """图像生成实现 - 支持占位符模式"""
    import os
    import uuid
    from utils.logger import get_logger
    
    logger = get_logger(__name__)
    
    try:
        from dashscope import ImageSynthesis
        
        api_key = os.getenv('DASHSCOPE_API_KEY')
        if not api_key:
            return {"error": "图像生成服务未配置，请联系管理员"}
        
        logger.info(f"林黛玉Agent调用图像生成，prompt: {prompt[:50]}...")
        
        response = ImageSynthesis.call(
            model='wanx-v1',
            prompt=prompt,
            api_key=api_key,
            n=1,
            size='1024*1024'
        )
        
        if response.status_code == 200:
            results = response.output.results
            if results and len(results) > 0:
                image_url = results[0].url
                logger.info(f"图像生成成功: {image_url}")
                
                # 返回带占位符的结果
                return {
                    "image_url": image_url,
                    "prompt": prompt
                }
        
        logger.error(f"图像生成失败: {response.message}")
        return {"error": f"图像生成失败: {response.message}"}
        
    except Exception as e:
        logger.error(f"图像生成异常: {str(e)}")
        return {"error": f"图像生成异常: {str(e)}"}


def flying_flower_impl(char: str) -> dict:
    """飞花令实现"""
    char = char[0] if len(char) > 1 else char
    
    if char in POETRY_DATABASE:
        poems = POETRY_DATABASE[char]
        poem, source = random.choice(poems)
    else:
        # 默认返回葬花吟
        poem, source = random.choice(POETRY_DATABASE["花"])
    
    return {
        "poem_line": poem,
        "source": source,
        "char": char
    }


def couplet_impl(upper: str) -> dict:
    """对联实现"""
    for u, l in COUPLET_DATABASE:
        if u == upper:
            return {"lower": l, "comment": "这一联倒是工整，意境相合。"}
    
    # 生成简单的下联
    length = len(upper)
    if length <= 5:
        lower = "满园春色入画图"
    elif length <= 7:
        lower = "一江风月送归帆"
    else:
        lower = "万卷诗书伴此生"
    
    return {"lower": lower, "comment": "这一联，我来试试，不知可还入得法眼？"}


def essay_critique_impl(essay: str) -> dict:
    """作文点评实现"""
    length = len(essay)
    critiques = []
    
    # 结构评价
    if length < 100:
        critiques.append("文章略显单薄，若能再添些细节描写，定会更好。")
    elif length > 800:
        critiques.append("洋洋洒洒，倒也成篇，只是未免有些冗长了。")
    else:
        critiques.append("篇幅适中，条理尚可。")
    
    # 修辞评价
    if any(m in essay for m in ["像", "如", "似", "若", "仿佛"]):
        critiques.append("善用比喻，可见这位同学心思细腻。")
    else:
        critiques.append("若能多用些比喻、拟人，文章定会增色不少。")
    
    if any(m in essay for m in ["会", "能", "在", "向"]):
        critiques.append("排比、拟人亦有所见，读来颇有气势。")
    
    critiques.append("只是……文章若要动人，还须注入真情实感。")
    critiques.append("正如古人云：'文章千古事，得失寸心知'。")
    
    return {"critique": "".join(critiques)}


def literature_analysis_impl(title: str, focus: Optional[str] = None) -> dict:
    """文学分析实现"""
    analysis = LITERATURE_ANALYSIS.get(title, f"""
        这部作品倒也有几分意趣。
        只是论及人物情感，还须结合其身世背景细细品味。
        世间万物皆可入文，只是须得真情流露方为上乘。
    """.strip())
    
    if focus:
        analysis = f"这位同学问到{title}的{focus}，{analysis}"
    
    return {"analysis": analysis}


def emotion_recognize_impl(user_input: str) -> dict:
    """情绪识别实现"""
    text_lower = user_input.lower()
    
    # 情绪关键词映射
    emotion_keywords = {
        "焦虑": ["焦虑", "担心", "害怕", "紧张", "不安", "睡不着", "心慌", "发愁"],
        "委屈": ["委屈", "冤枉", "被误会", "不公平", "被骂", "凭什么", "不理解"],
        "难过": ["难过", "伤心", "痛苦", "失落", "想哭", "心碎", "难受", "不开心"],
        "开心": ["开心", "高兴", "快乐", "愉快", "兴奋", "激动", "欢喜", "太棒了"],
        "迷茫": ["迷茫", "困惑", "不知道", "怎么办", "犹豫", "纠结", "没方向"],
        "愤怒": ["生气", "愤怒", "气愤", "恼火", "火大", "气死了", "烦", "讨厌"],
        "孤独": ["孤独", "孤单", "寂寞", "一个人", "没人陪", "没人懂", "凄凉"],
        "自责": ["自责", "后悔", "愧疚", "对不起", "怪我", "不该", "真笨"],
    }
    
    # 识别情绪
    detected_emotion = "中性"
    for emotion, keywords in emotion_keywords.items():
        for kw in keywords:
            if kw in text_lower:
                detected_emotion = emotion
                break
        if detected_emotion != "中性":
            break
    
    # 共情回应
    empathy_responses = {
        "焦虑": "想来这位同学心中定是烦躁不安的，",
        "委屈": "听闻此言，我见你眉宇间颇有委屈之色，",
        "难过": "瞧你这样子，定是心里不好受的，",
        "开心": "见你这般欢喜，我倒也替你高兴，",
        "迷茫": "人生在世，谁没有困惑迷茫的时候呢，",
        "愤怒": "想来你心中定是不平的，",
        "孤独": "这世上的知己本就难寻，",
        "自责": "人非圣贤，孰能无过，",
        "中性": "愿闻其详，",
    }
    
    return {
        "emotion": detected_emotion,
        "empathy": empathy_responses.get(detected_emotion, "")
    }


# ==================== LangChain Tool 定义 ====================
def create_langchain_tools():
    """创建LangChain工具列表"""
    from langchain_core.tools import tool
    
    @tool("图像生成", args_schema=ImageGenerationInput)
    def image_generation_tool(prompt: str) -> str:
        """
        当用户想要生成图片、画图或创作视觉作品时调用。
        可以根据用户的描述生成相应的图像。
        
        Args:
            prompt: 图像生成的描述，可以是中文或英文
            
        Returns:
            包含图像URL的JSON字符串
        """
        result = image_generation_impl(prompt)
        return json.dumps(result, ensure_ascii=False)
    
    @tool("飞花令", args_schema=FlyingFlowerInput)
    def flying_flower_tool(char: str) -> str:
        """
        用于进行飞花令游戏。当用户想玩飞花令或需要以某个字为令说出诗句时调用。
        返回带有关键字的经典诗句。
        
        Args:
            char: 飞花令的关键字（一个字）
            
        Returns:
            包含诗句和出处的JSON字符串
        """
        result = flying_flower_impl(char)
        return json.dumps(result, ensure_ascii=False)
    
    @tool("对联", args_schema=CoupletInput)
    def couplet_tool(upper: str) -> str:
        """
        当用户想对对联或需要给出下联时调用。
        根据上联给出对仗工整的下联。
        
        Args:
            upper: 上联
            
        Returns:
            包含下联和评价的JSON字符串
        """
        result = couplet_impl(upper)
        return json.dumps(result, ensure_ascii=False)
    
    @tool("作文点评", args_schema=EssayCritiqueInput)
    def essay_critique_tool(essay: str) -> str:
        """
        当用户想要点评作文、分析文采或寻求写作建议时调用。
        对用户提交的作文进行点评。
        
        Args:
            essay: 学生的作文内容
            
        Returns:
            包含点评内容的JSON字符串
        """
        result = essay_critique_impl(essay)
        return json.dumps(result, ensure_ascii=False)
    
    @tool("文学分析", args_schema=LiteratureInput)
    def literature_analysis_tool(title: str, focus: str = None) -> str:
        """
        当用户想分析文学作品、讨论书中人物或情节时调用。
        提供对文学作品的分析，侧重人物情感和悲剧美学。
        
        Args:
            title: 作品名称，如西游记、红楼梦、西厢记等
            focus: 分析重点（可选）
            
        Returns:
            包含分析内容的JSON字符串
        """
        result = literature_analysis_impl(title, focus)
        return json.dumps(result, ensure_ascii=False)
    
    @tool("情绪识别", args_schema=EmotionInput)
    def emotion_recognize_tool(user_input: str) -> str:
        """
        当需要了解用户的情绪状态，以便更好地共情和回应时调用。
        识别用户输入中的情绪。
        
        Args:
            user_input: 用户输入的文本
            
        Returns:
            包含情绪类型和共情回应的JSON字符串
        """
        result = emotion_recognize_impl(user_input)
        return json.dumps(result, ensure_ascii=False)
    
    return [flying_flower_tool, couplet_tool, essay_critique_tool, literature_analysis_tool, emotion_recognize_tool, image_generation_tool]
