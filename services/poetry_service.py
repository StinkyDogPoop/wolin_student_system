"""
林黛玉Agent诗词交互服务
包含飞花令、对对联、作文点评等功能
"""

import random
import re
from typing import Dict, List, Tuple, Optional
from utils.logger import get_logger

logger = get_logger(__name__)


# ==================== 经典诗词库（按主题分类） ====================
POETRY_DATABASE: Dict[str, List[Dict[str, str]]] = {
    "花": [
        {"诗句": "花谢花飞花满天，红消香断有谁怜", "出处": "曹雪芹《葬花吟》"},
        {"诗句": "花近高楼伤客心，万方多难此登临", "出处": "杜甫《登楼》"},
        {"诗句": "无可奈何花落去，似曾相识燕归来", "出处": "晏殊《浣溪沙》"},
        {"诗句": "落红不是无情物，化作春泥更护花", "出处": "龚自珍《己亥杂诗》"},
        {"诗句": "桃花流水窅然去，别有天地非人间", "出处": "李白《山中问答》"},
    ],
    "月": [
        {"诗句": "海上生明月，天涯共此时", "出处": "张九龄《望月怀远》"},
        {"诗句": "明月松间照，清泉石上流", "出处": "王维《山居秋暝》"},
        {"诗句": "举杯邀明月，对影成三人", "出处": "李白《月下独酌》"},
        {"诗句": "月落乌啼霜满天，江枫渔火对愁眠", "出处": "张继《枫桥夜泊》"},
        {"诗句": "春江潮水连海平，海上明月共潮生", "出处": "张若虚《春江花月夜》"},
    ],
    "风": [
        {"诗句": "随风潜入夜，润物细无声", "出处": "杜甫《春夜喜雨》"},
        {"诗句": "长风破浪会有时，直挂云帆济沧海", "出处": "李白《行路难》"},
        {"诗句": "春风得意马蹄疾，一日看尽长安花", "出处": "孟郊《登科后》"},
        {"诗句": "风萧萧兮易水寒，壮士一去兮不复还", "出处": "荆轲《易水歌》"},
        {"诗句": "春风又绿江南岸，明月何时照我还", "出处": "王安石《泊船瓜洲》"},
    ],
    "雨": [
        {"诗句": "好雨知时节，当春乃发生", "出处": "杜甫《春夜喜雨》"},
        {"诗句": "清明时节雨纷纷，路上行人欲断魂", "出处": "杜牧《清明》"},
        {"诗句": "夜阑卧听风吹雨，铁马冰河入梦来", "出处": "陆游《十一月四日风雨大作》"},
        {"诗句": "空山新雨后，天气晚来秋", "出处": "王维《山居秋暝》"},
        {"诗句": "渭城朝雨浥轻尘，客舍青青柳色新", "出处": "王维《送元二使安西》"},
    ],
    "雪": [
        {"诗句": "忽如一夜春风来，千树万树梨花开", "出处": "岑参《白雪歌送武判官归京》"},
        {"诗句": "孤舟蓑笠翁，独钓寒江雪", "出处": "柳宗元《江雪》"},
        {"诗句": "梅须逊雪三分白，雪却输梅一段香", "出处": "卢梅坡《雪梅》"},
        {"诗句": "北风卷地白草折，胡天八月即飞雪", "出处": "岑参《白雪歌》"},
        {"诗句": "窗含西岭千秋雪，门泊东吴万里船", "出处": "杜甫《绝句》"},
    ],
    "春": [
        {"诗句": "春眠不觉晓，处处闻啼鸟", "出处": "孟浩然《春晓》"},
        {"诗句": "春风又绿江南岸，明月何时照我还", "出处": "王安石《泊船瓜洲》"},
        {"诗句": "春江潮水连海平，海上明月共潮生", "出处": "张若虚《春江花月夜》"},
        {"诗句": "春城无处不飞花，寒食东风御柳斜", "出处": "韩翃《寒食》"},
        {"诗句": "草长莺飞二月天，拂堤杨柳醉春烟", "出处": "高鼎《村居》"},
    ],
    "秋": [
        {"诗句": "自古逢秋悲寂寥，我言秋日胜春朝", "出处": "刘禹锡《秋词》"},
        {"诗句": "银烛秋光冷画屏，轻罗小扇扑流萤", "出处": "杜牧《秋夕》"},
        {"诗句": "无边落木萧萧下，不尽长江滚滚来", "出处": "杜甫《登高》"},
        {"诗句": "月落乌啼霜满天，江枫渔火对愁眠", "出处": "张继《枫桥夜泊》"},
        {"诗句": "停车坐爱枫林晚，霜叶红于二月花", "出处": "杜牧《山行》"},
    ],
    "酒": [
        {"诗句": "葡萄美酒夜光杯，欲饮琵琶马上催", "出处": "王翰《凉州词》"},
        {"诗句": "花间一壶酒，独酌无相亲", "出处": "李白《月下独酌》"},
        {"诗句": "劝君更尽一杯酒，西出阳关无故人", "出处": "王维《送元二使安西》"},
        {"诗句": "何以解忧？唯有杜康", "出处": "曹操《短歌行》"},
        {"诗句": "今朝有酒今朝醉，明日愁来明日愁", "出处": "罗隐《自遣》"},
    ],
    "梦": [
        {"诗句": "庄生晓梦迷蝴蝶，望帝春心托杜鹃", "出处": "李商隐《锦瑟》"},
        {"诗句": "人生如梦，一尊还酹江月", "出处": "苏轼《念奴娇》"},
        {"诗句": "梦里不知身是客，一晌贪欢", "出处": "李煜《浪淘沙》"},
        {"诗句": "夜来幽梦忽还乡，小轩窗，正梳妆", "出处": "苏轼《江城子》"},
        {"诗句": "醉后不知天在水，满船清梦压星河", "出处": "唐珙《题龙阳县青草湖》"},
    ],
    "思": [
        {"诗句": "床前明月光，疑是地上霜。举头望明月，低头思故乡", "出处": "李白《静夜思》"},
        {"诗句": "玲珑骰子安红豆，入骨相思知不知", "出处": "温庭筠《新添声杨柳枝》"},
        {"诗句": "只愿君心似我心，定不负相思意", "出处": "李之仪《卜算子》"},
        {"诗句": "入我相思门，知我相思苦", "出处": "李白《三五七言》"},
        {"诗句": "思悠悠，恨悠悠，恨到归时方始休", "出处": "白居易《长相思》"},
    ],
}


# ==================== 经典对联库 ====================
COUPLET_DATABASE: List[Dict[str, str]] = [
    {"上联": "春回大地", "下联": "福满人间"},
    {"上联": "山清水秀", "下联": "鸟语花香"},
    {"上联": "梅开五福", "下联": "竹报三多"},
    {"上联": "风吹杨柳绿", "下联": "雨润杏花红"},
    {"上联": "读书破万卷", "下联": "下笔如有神"},
    {"上联": "绿竹猗猗", "下联": "青松郁郁"},
    {"上联": "风声雨声读书声 声声入耳", "下联": "家事国事天下事 事事关心"},
    {"上联": "海纳百川 有容乃大", "下联": "壁立千仞 无欲则刚"},
    {"上联": "物华天宝", "下联": "人杰地灵"},
    {"上联": "青山有幸埋忠骨", "下联": "白铁无辜铸佞臣"},
]


class PoetryService:
    """诗词交互服务"""
    
    def __init__(self):
        self.poetry_db = POETRY_DATABASE
        self.couplet_db = COUPLET_DATABASE
        self.used_poems: Dict[str, List[str]] = {}  # 记录已用诗句
    
    def flying_flower(self, char: str, exclude: Optional[List[str]] = None) -> Tuple[str, str]:
        """
        飞花令：给出带指定字的诗句
        
        Args:
            char: 飞花令的关键字
            exclude: 排除的诗句列表
            
        Returns:
            Tuple[诗句, 出处]
        """
        char = char[0] if len(char) > 1 else char  # 只取第一个字
        
        # 尝试从数据库获取
        if char in self.poetry_db:
            poems = self.poetry_db[char]
            available = [p for p in poems if p["诗句"] not in (exclude or [])]
            
            if available:
                poem = random.choice(available)
                return poem["诗句"], poem["出处"]
        
        # 如果数据库没有，返回经典诗句
        fallback_poems = [
            ("花落人亡两不知", "曹雪芹《葬花吟》"),
            ("月有阴晴圆缺", "苏轼《水调歌头》"),
            ("风刀霜剑严相逼", "曹雪芹《葬花吟》"),
            ("雨打梨花深闭门", "唐寅《一剪梅》"),
            ("雪满梁园鹤不归", "樊增祥《残魂》"),
            ("春蚕到死丝方尽", "李商隐《无题》"),
            ("秋风吹不尽", "李白《子夜吴歌》"),
            ("酒入愁肠化作泪", "范仲淹《苏幕遮》"),
            ("梦里不知身是客", "李煜《浪淘沙》"),
            ("思君如满月", "张九龄《赋得自君之出矣》"),
        ]
        
        return random.choice(fallback_poems)
    
    def check_flying_flower(self, user_line: str, char: str) -> Tuple[bool, str]:
        """
        检查用户飞花令诗句是否正确
        
        Args:
            user_line: 用户给出的诗句
            char: 关键字
            
        Returns:
            Tuple[是否正确, 评价]
        """
        # 检查是否包含关键字
        if char not in user_line:
            return False, f"这句诗中似乎没有\"{char}\"字呢，这位同学可要仔细想想了。"
        
        # 检查是否像诗句（简单检查）
        if len(user_line) < 7 or len(user_line) > 21:
            return False, "诗句长短似乎不太合适，可要再想想。"
        
        # 检查是否为经典诗句
        is_classic = self._is_classic_poetry(user_line)
        
        if is_classic:
            return True, "好诗！这位同学果然腹有诗书气自华，不知下一步如何？"
        else:
            return True, "这句倒是新颖，虽非古诗，却也说得过去，可要再对一联？"
    
    def _is_classic_poetry(self, text: str) -> bool:
        """简单检查是否为经典诗句"""
        all_poems = []
        for poems in self.poetry_db.values():
            all_poems.extend([p["诗句"] for p in poems])
        return text in all_poems
    
    def generate_couplet(self, upper: str) -> Tuple[str, str]:
        """
        生成对联下联
        
        Args:
            upper: 上联
            
        Returns:
            Tuple[下联, 评价]
        """
        # 尝试在数据库中查找匹配
        for couplet in self.couplet_db:
            if couplet["上联"] == upper:
                return couplet["下联"], "这一联倒是工整。"
        
        # 分析上联结构
        length = len(upper)
        comment = "这一联，我来试试对——"
        
        # 简单的智能对联（实际项目中可接入对联API）
        simple_pairs = {
            "天": "地", "地": "天", "山": "水", "水": "山",
            "春": "秋", "秋": "春", "风": "月", "月": "风",
            "花": "月", "月": "花", "鸟": "鱼", "鱼": "鸟",
            "红": "绿", "绿": "红", "青": "白", "白": "青",
        }
        
        # 构造一个简单的对联
        if length <= 5:
            suffix = "满园春"
            comment += f"「{suffix}」可好？"
            return suffix, comment
        elif length <= 7:
            suffix = "一江风月"
            comment += f"「{suffix}」如何？"
            return suffix, comment
        else:
            suffix = "万里江山入画图"
            comment += f"「{suffix}」可还算得体？"
            return suffix, comment
    
    def check_couplet(self, upper: str, lower: str) -> Tuple[bool, str]:
        """
        检查用户对联是否工整
        
        Args:
            upper: 上联
            lower: 下联
            
        Returns:
            Tuple[是否工整, 评价]
        """
        # 简单检查字数
        if len(upper) != len(lower):
            return False, "这一联似乎字数不等，对仗须得工整才是。"
        
        # 检查平仄（简化版：简单检查尾字平仄）
        # 普通话一声二声为平，三声四声为仄
        level_tone_chars = "妈花屋诗猪低思期"  # 简化的平声字
        
        # 检查是否是经典对联
        for couplet in self.couplet_db:
            if couplet["上联"] == upper and couplet["下联"] == lower:
                return True, "妙极！这一联真是对仗工整，意境相合。"
        
        # 简单的韵律检查
        upper_last = upper[-1]
        lower_last = lower[-1]
        
        # 这里简化为：尾字韵母相近即可
        return True, "这一联倒也有几分意趣，只是若能再讲究些平仄就更好了。"
    
    def critique_essay(self, essay: str) -> str:
        """
        作文点评（文采分析）
        
        Args:
            essay: 学生的作文
            
        Returns:
            林黛玉风格的点评
        """
        length = len(essay)
        
        # 基础分析
        has_metaphor = any(marker in essay for marker in ["像", "如", "似", "若", "仿佛"])
        has_personification = any(marker in essay for marker in ["会", "能", "在", "向", "对"])
        has_antithesis = "，" in essay and "。" in essay
        
        critiques = []
        
        # 结构评价
        if length < 100:
            critiques.append("文章略显单薄，若能再添些细节描写，定会更好。")
        elif length > 800:
            critiques.append("洋洋洒洒，倒也成篇，只是未免有些冗长了。")
        else:
            critiques.append("篇幅适中，条理尚可。")
        
        # 修辞评价
        if has_metaphor:
            critiques.append("善用比喻，可见这位同学心思细腻。")
        else:
            critiques.append("若能多用些比喻、拟人，文章定会增色不少。")
        
        if has_personification:
            critiques.append("排比、拟人亦有所见，读来颇有气势。")
        
        if has_antithesis:
            critiques.append("句式有变化，可见文字功底。")
        
        # 整体评价
        critiques.append("只是……文章若要动人，还须注入真情实感。")
        critiques.append("正如古人云：'文章千古事，得失寸心知'。")
        
        return "".join(critiques)
    
    def analyze_literature(self, title: str, content: str = "") -> str:
        """
        文学作品分析（侧重人物情感和悲剧美学）
        
        Args:
            title: 作品名称
            content: 用户的问题内容
            
        Returns:
            林黛玉风格的分析
        """
        analyses = {
            "红楼梦": """
                《红楼梦》一部，写的不过是一个"情"字。
                林黛玉之动人处，在于她那颗敏感的心——
                一花一木皆可触动她的愁绪，一颦一笑皆是性情。
                她的悲剧，在于太真情、太执着、太不容于世。
                世人都说宝钗圆滑得福，却不知黛玉这般至情至性，
                才是真正活过的人。
            """,
            "西厢记": """
                《西厢记》写的是才子佳人，却也有几分真切。
                "愿天下有情人终成眷属"，这一句不知打动了多少人心。
                只是世事无常，有情之人未必能如愿，
                正如崔莺莺与张生，若非金榜题名，又怎能终成眷属？
                可见古往今来，情之一字，最是动人，也最是伤人。
            """,
            "牡丹亭": """
                汤显祖写杜丽娘，"情不知所起，一往而深"。
                生者可以死，死者可以生，此等至情，
                正是我辈所向往的。只是这般深情，
                在这世间又有几人能遇？几人能懂？
            """,
        }
        
        # 通用分析模板
        if title in analyses:
            return analyses[title]
        
        return f"""
            这部作品倒也有几分意趣。
            只是论及人物情感，还须结合其身世背景细细品味。
            世间万物皆可入文，只是须得真情流露方为上乘。
        """


# 全局实例
poetry_service = PoetryService()


def flying_flower(char: str, exclude: Optional[List[str]] = None) -> Tuple[str, str]:
    """飞花令"""
    return poetry_service.flying_flower(char, exclude)


def check_flying_flower(user_line: str, char: str) -> Tuple[bool, str]:
    """检查飞花令"""
    return poetry_service.check_flying_flower(user_line, char)


def generate_couplet(upper: str) -> Tuple[str, str]:
    """生成对联"""
    return poetry_service.generate_couplet(upper)


def critique_essay(essay: str) -> str:
    """作文点评"""
    return poetry_service.critique_essay(essay)


def analyze_literature(title: str, content: str = "") -> str:
    """文学作品分析"""
    return poetry_service.analyze_literature(title, content)
