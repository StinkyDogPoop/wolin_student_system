"""
教学助手Agent工具集
包含查询分析、内容生成、批量数据导入三大类 7 个工具
"""

import json
from collections import defaultdict
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field

from database import SessionLocal
from utils.logger import get_logger

logger = get_logger(__name__)


# ==================== Pydantic 输入模型 ====================

class AIQueryInput(BaseModel):
    """AI智能问数。用自然语言查询学生/成绩/班级/就业等信息。"""
    question: str = Field(description="自然语言查询问题，如：查询3班所有学生、成绩大于85的学生名单、在腾讯工作的学生等")


class ClassStatsInput(BaseModel):
    """班级统计分析。支持多种分析类型，返回数据+图表。"""
    analysis_type: str = Field(description="分析类型：gender_distribution(性别分布) / class_score_avg(班级平均分) / score_distribution(成绩分布) / salary_ranking(薪资排名) / age_distribution(年龄分布) / class_student_count(班级人数)")
    class_id: Optional[int] = Field(default=None, description="班级ID，不填则分析所有班级")
    exam_order: Optional[int] = Field(default=None, description="考试次序，仅成绩相关分析需要")
    top_n: int = Field(default=10, description="返回前N条（排名类分析使用）")


class ResourceGenInput(BaseModel):
    """教学资源生成。根据资源类型生成对应的教学材料，支持输出为 PPT/PDF/Word/Excel 文件。"""
    resource_type: str = Field(description="资源类型：lesson_plan(教案) / ppt_outline(PPT大纲) / classroom_activity(课堂活动) / exercise_set(练习题) / board_design(板书设计) / interactive_game(互动游戏)")
    topic: str = Field(description="教学主题/课题名称，如：二次函数、细胞分裂、《背影》课文分析")
    grade_level: Optional[str] = Field(default=None, description="适用年级，如：初二、高一、小学三年级")
    focus: Optional[str] = Field(default=None, description="侧重方向，如：探究式学习、应试强化、趣味导入")
    output_format: str = Field(default="markdown", description="输出文件格式：markdown(默认) / pptx / pdf / docx / xlsx / csv")


class AdminDocInput(BaseModel):
    """行政文档生成。为老师生成各类行政文案，支持输出为 Word/PDF 文件。"""
    doc_type: str = Field(description="文档类型：parent_letter(家长信) / class_notice(班级通知) / final_evaluation(期末评语)")
    context_info: str = Field(description="文档的背景信息，如：期中考试后的家长信、关于春游的班级通知、给某学生的期末评语")
    additional_notes: Optional[str] = Field(default=None, description="补充说明或特殊要求")
    output_format: str = Field(default="markdown", description="输出文件格式：markdown(默认) / docx / pdf")


class BatchStudentInput(BaseModel):
    """批量导入学生。接收从Excel/CSV解析的结构化学生数据。"""
    students: str = Field(description="JSON格式的学生列表，每条包含：name(必填), class_id(必填), gender, age, origin, education, major, graduate_school, advisor_id, phone 等字段")


class BatchScoreInput(BaseModel):
    """批量导入成绩。接收从Excel/CSV解析的结构化成绩数据。"""
    scores: str = Field(description="JSON格式的成绩列表，每条包含：stu_id(必填), exam_order(必填), score(必填) 字段")


class AnalysisInput(BaseModel):
    """智能分析输入。支持数据统计与图表生成。

    根据用户意图选择 analysis_type：
    - 用户说[男女比例][男生女生][性别分布] → gender_distribution
    - 用户说[各班级平均分][哪个班成绩好][班级成绩对比] → class_score_avg
    - 用户说[成绩分布][分数段][成绩统计] → score_distribution
    - 用户说[薪资排名][工资排行][谁工资最高] → salary_ranking
    - 用户说[年龄分布][年龄段] → age_distribution
    - 用户说[各班人数][班级人数统计] → class_student_count
    """
    analysis_type: str = Field(
        description="分析类型。可选: gender_distribution, class_score_avg, score_distribution, salary_ranking, age_distribution, class_student_count"
    )
    class_id: Optional[int] = Field(default=None, description="班级ID。如用户说[3班的男女比例]则class_id=3")
    exam_order: Optional[int] = Field(default=None, description="考试次序。1=第一次/期中, 2=第二次/期末")
    top_n: Optional[int] = Field(default=10, description="排名前N，默认10。如用户说[薪资前5]则top_n=5")


class BatchEmploymentInput(BaseModel):
    """批量导入就业信息。接收从Excel/CSV解析的结构化就业数据。"""
    employment: str = Field(description="JSON格式的就业信息列表，每条包含：stu_id(必填), company, salary, employ_open_time, offer_time, position 等字段")


class BatchTeacherInput(BaseModel):
    """批量导入教师。接收从Excel/CSV解析的结构化教师数据。"""
    teachers: str = Field(description="JSON格式的教师列表，每条包含：name(必填), gender, phone, position(必填, 班主任/授课老师/咨询顾问) 等字段")


class BatchAssignClassInput(BaseModel):
    """批量分配班级。将多个学生分配到同一个班级。"""
    stu_ids: str = Field(description="JSON格式的学生ID列表，如 [1, 2, 3, 5, 8]")
    class_id: int = Field(description="目标班级ID")


class BatchDeleteStudentsInput(BaseModel):
    """批量删除学生。软删除多名学生。"""
    stu_ids: str = Field(description="JSON格式的学生ID列表，如 [1, 2, 3]")


class BatchDeleteScoresInput(BaseModel):
    """批量删除成绩。删除指定考试轮次的所有成绩或指定成绩ID列表。"""
    score_ids: str = Field(default="[]", description="JSON格式的成绩ID列表，如 [1, 2, 3]。如果为空则需配合 exam_order 使用")
    exam_order: int = Field(default=None, description="考试次序，如果指定则删除该次考试的全部成绩。与 score_ids 互斥")


class TemplateDownloadInput(BaseModel):
    """下载批量导入模板。生成标准Excel模板文件供老师下载和填写。"""
    template_type: str = Field(description="模板类型：student(学生导入模板) / teacher(教师导入模板) / score(成绩导入模板) / employment(就业导入模板)")


# ==================== 辅助函数 ====================

def _orm_to_json(obj):
    """递归转换ORM对象为JSON可序列化格式"""
    import datetime as dt
    if hasattr(obj, 'to_dict'):
        return _orm_to_json(obj.to_dict())
    elif hasattr(obj, '__dict__') and hasattr(obj, '__tablename__'):
        result = {}
        for col in obj.__table__.columns:
            val = getattr(obj, col.name)
            if isinstance(val, (dt.datetime, dt.date)):
                val = str(val)
            result[col.name] = val
        return result
    elif isinstance(obj, dict):
        return {k: _orm_to_json(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [_orm_to_json(i) for i in obj]
    elif isinstance(obj, (dt.datetime, dt.date)):
        return str(obj)
    return obj


def _get_db():
    db = SessionLocal()
    try:
        return db
    except Exception:
        db.close()
        raise


# ==================== 辅助查询函数 ====================

def _query_via_text2sql(db, question: str, page_size: int = 10000) -> list:
    """通过Text2SQL查询数据，返回数据列表。所有分析功能的数据获取统一走此管道。"""
    from services.text2sql_service import text2sql_service
    sql = text2sql_service.generate_sql(question)
    result = text2sql_service.execute_query(db, sql, page_size=page_size)
    return result['data']


# ==================== 格式指令 ====================

def _get_format_instructions(output_format: str) -> str:
    """根据输出格式返回 LLM 必须严格遵循的结构化输出指令"""

    # 通用规则（所有格式共享）
    common_rules = """## 输出规则（严格遵守！违反将导致文件转换失败）
1. 直接输出内容，禁止任何开场白、结束语、客套话（如"好的，我来帮你生成..."）
2. 禁止输出 JSON、代码块标记（```）、或任何元数据
3. 不要使用 emoji 表情符号
4. 全文使用中文标点（。，、：）而非英文标点
"""

    instructions = {
        "pptx": common_rules + """
## PPT 输出格式 —— 必须严格按此结构！

每张幻灯片以 `## Slide N: 标题` 开头，内容用 `- ` 列表呈现。

必须输出 6~10 张幻灯片，按以下模板：

```
## Slide 1: 课程标题与目标
- 课题名称
- 本节课的核心教学目标
- 重点与难点概述

## Slide 2: 导入环节
- 情境引入或问题导入的具体内容
- 激发学生兴趣的关键提问
- 与本课知识的连接点

## Slide 3: 知识点讲解（一）
- 核心概念定义
- 关键公式或原理
- 典型示例说明

## Slide 4: 知识点讲解（二）
- 延伸知识点
- 常见误区辨析
- 与其他知识的关联

## Slide 5: 例题精讲
- 典型例题题目
- 分步解题思路
- 解题关键技巧

## Slide 6: 互动练习
- 课堂练习题
- 小组讨论题目
- 即时反馈方式

## Slide 7: 拓展延伸
- 知识在实际生活中的应用
- 高难度挑战题（选学）
- 课后探究建议

## Slide 8: 课堂小结
- 本节课知识框架梳理
- 学生需掌握的核心要点
- 下节课预告
```

每张幻灯片 3~6 个要点，标题不超过 15 字。
禁止大段文字，优先使用简洁的列表形式。
关键词用 **粗体** 强调。""",

        "pdf": common_rules + """
## PDF 输出格式

使用标准 Markdown 排版，适合打印阅读：

```
# 文档标题

## 一、章节标题
正文内容段落。段落之间空一行。

## 二、章节标题
1. 编号列表项
2. 编号列表项

### 2.1 子章节
- 要点一：具体说明
- 要点二：具体说明

## 三、总结
核心结论的概括性段落。
```

规则：
- # 一级标题 = 文档标题（整个文档只有一个）
- ## 二级标题 = 章节分界
- 段落之间必须空一行
- 重要概念用 **粗体** 标注
- 可用有序列表(1. 2.)和无序列表(- )
- 如有数据对比，使用 Markdown 表格""",

        "docx": common_rules + """
## Word 输出格式

使用标准 Markdown，适合编辑和打印：

```
# 文档标题

## 一、章节标题

正文段落。正文段落的具体内容描述，包含详细说明。

- 要点说明条目
- 要点说明条目

## 二、章节标题

1. 首先，操作步骤描述
2. 其次，操作步骤描述

### 重点提示
重要的注意事项或补充信息。

## 三、总结

总结性段落文字，建议包含行动建议。
```

规则：
- 标题层级：`#` > `##` > `###`
- 段落之间空一行
- 关键词和重点用 **粗体** 标注
- 适合打印的排版，留白充足
- 如有数据对比，使用 Markdown 表格（`| 列 | 列 |`）""",

        "xlsx": common_rules + """
## Excel 输出格式 —— 必须输出 Markdown 表格！

表格将被直接转换为 Excel 工作表，因此必须严格按以下格式：

```
| 列名A | 列名B | 列名C | 列名D |
|-------|-------|-------|-------|
| 数据1 | 数据2 | 数据3 | 数据4 |
| 数据1 | 数据2 | 数据3 | 数据4 |
```

强制规则：
1. 第一行 = 表头（列名），必须完整、清晰
2. 第二行 = 分隔符（`|---|---|`），列数必须与表头一致
3. 后续行 = 数据，每行列数必须与表头一致
4. 每个单元格的内容不能为空
5. 表格前后不要加其他文字，纯表格输出即可
6. 答案、解析、备注等列必须填满

示例（练习题的正确输出）：
```
| 题号 | 题目 | 答案 | 解析 |
|------|------|------|------|
| 1 | 二次函数 y=x² 的对称轴是？ | y轴（x=0） | 标准形式 y=ax²+bx+c 中，对称轴 x=-b/2a，此处 b=0 |
| 2 | 抛物线 y=-(x-1)²+2 的顶点坐标是？ | (1,2) | 顶点式 y=a(x-h)²+k，顶点为 (h,k) |
```""",

        "csv": common_rules + """
## CSV 输出格式 —— 必须输出 Markdown 表格！

```
| 列名A | 列名B | 列名C |
|-------|-------|-------|
| 数据1 | 数据2 | 数据3 |
| 数据1 | 数据2 | 数据3 |
```

规则与 Excel 相同：表头、分隔符、数据，每行列数一致。""",
    }
    return instructions.get(output_format, "")


# ==================== 工具工厂函数 ====================

def create_teaching_tools():
    """创建教学助手工具列表（所有工具仅教师可用）"""
    from langchain_core.tools import tool

    # ==================== 1. AI问数 ====================
    @tool("ai_data_query", args_schema=AIQueryInput)
    def ai_data_query_tool(question: str) -> str:
        """AI智能数据查询工具。用自然语言查询学生、成绩、班级、就业等信息。

        触发场景（以下任一情况必须先调用此工具，不可直接回答）：
        - 查学生：查询3班所有学生、找姓张的同学、计算机专业的男生、学生人数
        - 查成绩：张三考了多少分、第一次考试成绩、分数段
        - 查班级：有哪些班级、3班怎么样、班级人数
        - 查就业：在腾讯工作的、薪资高于10000的、就业率
        - 查教师：有哪些老师、班主任是谁
        """
        db = _get_db()
        try:
            from services.text2sql_service import text2sql_service

            sql = text2sql_service.generate_sql(question)

            if not text2sql_service.validate_sql(sql):
                return json.dumps({
                    "code": 400,
                    "instruction": "SQL安全验证未通过。请如实告知用户：查询无法执行，请换一种方式描述需求。绝对不可编造数据替代查询结果。",
                    "data": None
                }, ensure_ascii=False)

            result = text2sql_service.execute_query(db, sql)
            data_list = result.get('data', [])
            total = result.get('total', 0)

            if not data_list:
                return json.dumps({
                    "code": 200,
                    "instruction": f"查询成功，但数据库中没有匹配的记录（共0条）。请如实告知用户：未查询到相关数据。绝对不可编造数据！",
                    "data": result,
                    "count": 0
                }, ensure_ascii=False)

            return json.dumps(_orm_to_json({
                "code": 200,
                "instruction": f"查询成功，共返回 {total} 条记录。请基于以下真实数据回答用户的问题，用友好清晰的方式呈现。不可编造、修改或添加任何不存在于数据中的信息。",
                "data": result,
                "count": total
            }), ensure_ascii=False)
        except Exception as e:
            logger.error(f"[Teaching] AI问数失败: {str(e)}")
            return json.dumps({
                "code": 400,
                "instruction": f"查询执行失败: {str(e)}。请如实告知用户查询出错，并建议用户检查查询条件或换一种方式描述。绝对不可编造任何数据来替代查询结果！",
                "data": None
            }, ensure_ascii=False)
        finally:
            db.close()

    # ==================== 2. 班级统计 ====================
    @tool("class_stats", args_schema=ClassStatsInput)
    def class_stats_tool(analysis_type: str, class_id: Optional[int] = None,
                         exam_order: Optional[int] = None, top_n: int = 10) -> str:
        """班级统计分析工具。支持性别分布、班级平均分、成绩分布、薪资排名、年龄分布、班级人数统计。

        触发场景（以下任一情况必须先调用此工具，不可直接回答）：
        - 各班级的平均分对比
        - 查看班级性别比例
        - 成绩分数段分布
        - 哪个班级人数最多、各班人数统计
        """
        db = _get_db()
        try:
            from services.text2sql_service import text2sql_service

            analysis_prompts = {
                "gender_distribution": "查询每个班级的男生和女生人数",
                "class_score_avg": f"查询{'所有班级' if class_id is None else f'班级{class_id}'}的第{exam_order or 1}次考试平均分",
                "score_distribution": f"查询{'所有班级' if class_id is None else f'班级{class_id}'}的第{exam_order or 1}次考试成绩分数分布",
                "salary_ranking": f"查询就业薪资排名前{top_n}的学生，按薪资降序",
                "age_distribution": "查询各年龄段学生人数分布",
                "class_student_count": "查询每个班级的学生人数，按人数降序排列"
            }

            question = analysis_prompts.get(analysis_type, analysis_type)
            sql = text2sql_service.generate_sql(question)

            if not text2sql_service.validate_sql(sql):
                return json.dumps({
                    "code": 400,
                    "instruction": "SQL安全验证未通过。请如实告知用户：统计无法执行。绝对不可编造统计数据替代。",
                    "data": None
                }, ensure_ascii=False)

            result = text2sql_service.execute_query(db, sql)
            data_list = result.get('data', [])
            total = result.get('total', 0)

            if not data_list:
                return json.dumps({
                    "code": 200,
                    "instruction": "查询成功，但数据库中没有匹配的数据。请如实告知用户：未查询到相关统计数据。绝对不可编造数据！",
                    "data": result,
                    "count": 0
                }, ensure_ascii=False)

            return json.dumps(_orm_to_json({
                "code": 200,
                "instruction": f"查询成功，共返回 {total} 条记录。请基于以下真实数据进行分析和呈现，用友好清晰的格式展示。不可编造、修改或添加任何不存在于数据中的信息。",
                "analysis_type": analysis_type,
                "data": result,
                "count": total
            }), ensure_ascii=False)
        except Exception as e:
            logger.error(f"[Teaching] 班级统计失败: {str(e)}")
            return json.dumps({
                "code": 400,
                "instruction": f"统计执行失败: {str(e)}。请如实告知用户查询出错。绝对不可编造任何统计数据来替代！",
                "data": None
            }, ensure_ascii=False)
        finally:
            db.close()

    # ==================== 3. 资源生成 ====================
    @tool("resource_generation", args_schema=ResourceGenInput)
    def resource_gen_tool(resource_type: str, topic: str,
                          grade_level: Optional[str] = None,
                          focus: Optional[str] = None,
                          output_format: str = "markdown") -> str:
        """教学资源生成工具。为老师生成教案、PPT演示文档、课堂活动、练习题、板书设计、互动游戏等教学材料，支持输出为 PPT/PDF/Word/Excel 文件。

        触发场景：
        - 帮我设计一份教案
        - 制作PPT演示文档
        - 设计课堂互动活动
        - 出几道练习题
        - 板书怎么写
        - 用户说输出为PPT/PDF/Word/Excel时，设置对应的 output_format
        """
        resource_labels = {
            "lesson_plan": "教案",
            "ppt_outline": "PPT大纲",
            "classroom_activity": "课堂活动/案例",
            "exercise_set": "练习题（含答案）",
            "board_design": "板书设计",
            "interactive_game": "课堂互动游戏"
        }

        label = resource_labels.get(resource_type, resource_type)

        # 根据输出格式添加特定的生成指令
        format_instructions = _get_format_instructions(output_format)

        prompt = f"""请为老师生成一份完整的【{label}】。

## 基本信息
- **课题**：{topic}
- **适用年级**：{grade_level or '请根据内容推荐'}
- **侧重方向**：{focus or '请根据课题特点确定'}
- **输出格式**：{output_format}

## 生成要求
1. 内容要专业、实用，具有可操作性
2. 提供多种视角或方案供老师选择
3. 如涉及知识点，需确保准确性
4. 结构完整，逻辑清晰
{format_instructions}

请直接生成内容，不要添加"好的，我来帮你生成"之类的开场白。"""

        return json.dumps({
            "code": 200,
            "resource_type": resource_type,
            "label": label,
            "output_format": output_format,
            "prompt": prompt
        }, ensure_ascii=False)

    # ==================== 4. 行政辅助 ====================
    @tool("admin_document", args_schema=AdminDocInput)
    def admin_doc_tool(doc_type: str, context_info: str,
                       additional_notes: Optional[str] = None,
                       output_format: str = "markdown") -> str:
        """行政文档生成工具。为老师生成家长信、班级通知、期末评语等行政文案，支持输出为 Word/PDF 文件。

        触发场景：
        - 帮我写一封家长信
        - 起草班级通知
        - 写期末评语
        - 用户说输出为Word/PDF时，设置对应的 output_format
        """
        doc_labels = {
            "parent_letter": "家长信",
            "class_notice": "班级通知",
            "final_evaluation": "期末评语"
        }

        label = doc_labels.get(doc_type, doc_type)
        format_instructions = _get_format_instructions(output_format)

        prompt = f"""请为老师撰写一份【{label}】。

## 背景信息
{context_info}

## 补充说明
{additional_notes or '无'}

## 撰写要求
1. 语言得体、专业，符合教育场景
2. 使用清晰的 Markdown 格式
3. 根据文档类型采用合适的语气（家长信→亲切诚恳，班级通知→简洁明确，期末评语→个性化鼓励）
4. 如适用，提供可替换的模板变量（如[学生姓名]、[日期]等）
{format_instructions}

请直接生成内容，不要添加"好的，我来帮你写"之类的开场白。"""

        return json.dumps({
            "code": 200,
            "doc_type": doc_type,
            "label": label,
            "output_format": output_format,
            "prompt": prompt
        }, ensure_ascii=False)

    # ==================== 5. 智能分析 ====================
    @tool("smart_analysis", args_schema=AnalysisInput)
    def intelligent_analysis_tool(analysis_type: str, class_id: int = None,
                                  exam_order: int = None, top_n: int = 10) -> str:
        """数据分析与图表生成工具。当用户想要统计分析、数据可视化、生成图表时必须调用此工具。

        触发词：分析、统计、图表、比例、分布、排名、对比、平均、饼图、柱状图、直方图

        常见自然语言 → 参数映射：
        - [3班男生多还是女生多][男女比例] → analysis_type=gender_distribution, class_id=3
        - [各班级平均成绩对比][哪个班考得最好] → analysis_type=class_score_avg
        - [成绩分布情况][分数在哪个区间的人最多] → analysis_type=score_distribution
        - [谁工资最高][薪资排名前5] → analysis_type=salary_ranking, top_n=5
        - [学生年龄分布][哪个年龄段最多] → analysis_type=age_distribution
        - [各班有多少人][班级人数统计] → analysis_type=class_student_count

        返回包含分析结果（含统计数据）和图表URL的JSON。
        """
        db = _get_db()
        try:
            if analysis_type == "gender_distribution":
                return _analyze_gender(db, class_id)
            elif analysis_type == "class_score_avg":
                return _analyze_class_score_avg(db, exam_order)
            elif analysis_type == "score_distribution":
                return _analyze_score_distribution(db, class_id, exam_order)
            elif analysis_type == "salary_ranking":
                return _analyze_salary_ranking(db, top_n, class_id)
            elif analysis_type == "age_distribution":
                return _analyze_age_distribution(db, class_id)
            elif analysis_type == "class_student_count":
                return _analyze_class_student_count(db)
            else:
                return json.dumps({
                    "error": f"不支持的分析类型: {analysis_type}。"
                             f"可选: gender_distribution, class_score_avg, score_distribution, "
                             f"salary_ranking, age_distribution, class_student_count"
                }, ensure_ascii=False)
        except Exception as e:
            logger.error(f"智能分析失败: {str(e)}")
            return json.dumps({"error": f"分析失败: {str(e)}"}, ensure_ascii=False)
        finally:
            db.close()

    # ---- 智能分析子函数 ----

    def _analyze_gender(db, class_id) -> str:
        from services.chart_service import generate_pie_chart

        question = f"查询班级{class_id}所有学生的性别列表" if class_id else "查询所有学生的性别列表"
        data = _query_via_text2sql(db, question)

        if not data:
            scope = f"班级{class_id}" if class_id else "全校"
            return json.dumps({"error": f"未找到{scope}的学生数据"}, ensure_ascii=False)

        males = sum(1 for d in data if d.get('gender') == '男')
        females = sum(1 for d in data if d.get('gender') == '女')
        total = males + females
        title = f"班级{class_id} 性别分布" if class_id else "全校性别分布"

        chart = generate_pie_chart(['男生', '女生'], [males, females], title)
        return json.dumps({
            "analysis": {
                "type": "性别分布",
                "total": total,
                "male": males, "female": females,
                "male_ratio": f"{males/total*100:.1f}%" if total > 0 else "0%",
                "female_ratio": f"{females/total*100:.1f}%" if total > 0 else "0%"
            },
            "image_url": chart["image_url"],
            "chart_title": title
        }, ensure_ascii=False)

    def _analyze_class_score_avg(db, exam_order) -> str:
        from services.chart_service import generate_bar_chart

        if exam_order:
            question = f"查询第{exam_order}次考试每个学生的班级名称和成绩"
        else:
            question = "查询所有考试每个学生的班级名称和成绩"

        data = _query_via_text2sql(db, question)
        if not data:
            return json.dumps({"error": "未找到成绩数据"}, ensure_ascii=False)

        class_scores = defaultdict(list)
        for d in data:
            class_name = d.get('class_name', '未知班级')
            score = d.get('score')
            if score is not None:
                class_scores[class_name].append(score)

        if not class_scores:
            return json.dumps({"error": "未找到有效的成绩数据"}, ensure_ascii=False)

        categories = []
        values = []
        for class_name in sorted(class_scores.keys()):
            scores = class_scores[class_name]
            categories.append(class_name)
            values.append(round(sum(scores) / len(scores), 1))

        title = f"各班级平均成绩对比{' (第' + str(exam_order) + '次考试)' if exam_order else ''}"
        chart = generate_bar_chart(categories, values, title, xlabel="班级", ylabel="平均分")

        return json.dumps({
            "analysis": {
                "type": "班级平均分",
                "exam_order": exam_order,
                "details": [{"class": c, "avg_score": v} for c, v in zip(categories, values)]
            },
            "image_url": chart["image_url"],
            "chart_title": title
        }, ensure_ascii=False)

    def _analyze_score_distribution(db, class_id, exam_order) -> str:
        from services.chart_service import generate_histogram

        parts = []
        if class_id:
            parts.append(f"班级{class_id}")
        if exam_order:
            parts.append(f"第{exam_order}次考试")
        scope_desc = "".join(parts) if parts else "全校所有"
        question = f"查询{scope_desc}的考试成绩分数"

        data = _query_via_text2sql(db, question)
        if not data:
            return json.dumps({"error": "未找到成绩数据"}, ensure_ascii=False)

        scores = [d['score'] for d in data if d.get('score') is not None]
        if not scores:
            return json.dumps({"error": "未找到有效的成绩数据"}, ensure_ascii=False)

        scope = f"班级{class_id}" if class_id else "全校"
        title = f"成绩分布（{scope}）"
        chart = generate_histogram(scores, bins=10, title=title, xlabel="成绩")

        return json.dumps({
            "analysis": {
                "type": "成绩分布",
                "count": len(scores),
                "avg": round(sum(scores)/len(scores), 1),
                "max": max(scores),
                "min": min(scores)
            },
            "image_url": chart["image_url"],
            "chart_title": title
        }, ensure_ascii=False)

    def _analyze_salary_ranking(db, top_n, class_id) -> str:
        from services.chart_service import generate_bar_chart

        question = "查询就业信息，包括学生姓名、薪资、公司名称、班级名称（通过stu_id关联student表，class_id关联class_info表），按薪资从高到低排序，排除薪资为空的记录"
        data = _query_via_text2sql(db, question)

        if not data:
            return json.dumps({"error": "未找到就业数据"}, ensure_ascii=False)

        valid = [d for d in data if d.get('salary') is not None]
        if class_id:
            valid = [d for d in valid if d.get('class_id') == class_id]
        valid.sort(key=lambda d: d.get('salary', 0), reverse=True)
        valid = valid[:top_n]

        if not valid:
            return json.dumps({"error": "未找到符合条件的就业数据"}, ensure_ascii=False)

        categories = [f"{d.get('name', '?')}({d.get('class_name', '?')})" for d in valid]
        values = [d['salary'] for d in valid]
        title = f"就业薪资排名 TOP{len(valid)}"

        chart = generate_bar_chart(categories, values, title,
                                   xlabel="学生", ylabel="薪资(元/月)",
                                   horizontal=True, color='#FF6B6B')

        return json.dumps({
            "analysis": {
                "type": "薪资排名",
                "top_n": len(valid),
                "details": [{"name": d.get('name', ''), "salary": d['salary'],
                            "company": d.get('company', '')} for d in valid]
            },
            "image_url": chart["image_url"],
            "chart_title": title
        }, ensure_ascii=False)

    def _analyze_age_distribution(db, class_id) -> str:
        from services.chart_service import generate_histogram

        question = f"查询班级{class_id}所有学生的年龄" if class_id else "查询所有学生的年龄"
        data = _query_via_text2sql(db, question)

        if not data:
            return json.dumps({"error": "未找到年龄数据"}, ensure_ascii=False)

        ages = [d['age'] for d in data if d.get('age') is not None]
        if not ages:
            return json.dumps({"error": "未找到有效的年龄数据"}, ensure_ascii=False)

        scope = f"班级{class_id}" if class_id else "全校"
        title = f"学生年龄分布（{scope}）"
        chart = generate_histogram(ages, bins=8, title=title, xlabel="年龄", color='#96CEB4')

        return json.dumps({
            "analysis": {
                "type": "年龄分布",
                "count": len(ages),
                "avg_age": round(sum(ages)/len(ages), 1),
                "min_age": min(ages),
                "max_age": max(ages)
            },
            "image_url": chart["image_url"],
            "chart_title": title
        }, ensure_ascii=False)

    def _analyze_class_student_count(db) -> str:
        from services.chart_service import generate_bar_chart

        question = "查询所有学生的班级ID和性别"
        data = _query_via_text2sql(db, question)

        if not data:
            return json.dumps({"error": "未找到学生数据"}, ensure_ascii=False)

        class_gender = defaultdict(lambda: {'男': 0, '女': 0})
        for d in data:
            cid = d.get('class_id')
            gender = d.get('gender', '')
            if cid is not None:
                if gender == '男':
                    class_gender[cid]['男'] += 1
                elif gender == '女':
                    class_gender[cid]['女'] += 1

        if not class_gender:
            return json.dumps({"error": "未找到有效的班级数据"}, ensure_ascii=False)

        categories = [f"班级{cid}" for cid in sorted(class_gender.keys())]
        values = [class_gender[cid]['男'] + class_gender[cid]['女'] for cid in sorted(class_gender.keys())]
        title = "各班级人数统计"

        chart = generate_bar_chart(categories, values, title, xlabel="班级", ylabel="人数", color='#45B7D1')

        details = []
        for cid in sorted(class_gender.keys()):
            details.append({
                "class_id": cid,
                "total": class_gender[cid]['男'] + class_gender[cid]['女'],
                "male": class_gender[cid]['男'],
                "female": class_gender[cid]['女']
            })

        return json.dumps({
            "analysis": {
                "type": "班级人数",
                "details": details
            },
            "image_url": chart["image_url"],
            "chart_title": title
        }, ensure_ascii=False)

    # ==================== 6. 批量导入学生 ====================
    @tool("batch_import_students", args_schema=BatchStudentInput)
    def batch_import_students_tool(students: str) -> str:
        """批量导入学生信息到数据库。

        触发场景：
        - 老师上传了学生信息Excel/CSV文件并确认导入
        - 老师要求将解析后的学生数据写入数据库

        每条学生数据应包含：name(必填), class_id(必填), gender, age, origin, education, major, graduate_school, advisor_id, phone
        """
        db = _get_db()
        try:
            from models.student import Student

            data = json.loads(students)
            if not isinstance(data, list):
                return json.dumps({"code": 400, "message": "数据格式错误，应为JSON数组"}, ensure_ascii=False)

            success_count = 0
            fail_count = 0
            errors = []

            for i, record in enumerate(data):
                try:
                    name = record.get("name", "").strip()
                    class_id = record.get("class_id")

                    if not name:
                        errors.append({"row": i + 1, "reason": "缺少姓名字段(name)"})
                        fail_count += 1
                        continue

                    if class_id is None or str(class_id).strip() == "":
                        errors.append({"row": i + 1, "reason": f"学生 {name} 缺少班级ID(class_id)"})
                        fail_count += 1
                        continue

                    def _clean_time(v):
                        if v in ("", None):
                            return None
                        return v

                    student = Student(
                        name=name,
                        class_id=int(class_id),
                        gender=record.get("gender"),
                        age=int(record.get("age")) if record.get("age") and str(record.get("age")).strip() else None,
                        origin=record.get("origin"),
                        education=record.get("education"),
                        major=record.get("major"),
                        graduate_school=record.get("graduate_school"),
                        advisor_id=int(record.get("advisor_id")) if record.get("advisor_id") and str(record.get("advisor_id")).strip() else None,
                        graduate_time=_clean_time(record.get("graduate_time")),
                        enroll_time=datetime.now(),
                        create_time=datetime.now(),
                        update_time=datetime.now()
                    )
                    db.add(student)
                    success_count += 1
                except Exception as e:
                    errors.append({"row": i + 1, "reason": str(e)})
                    fail_count += 1

            db.commit()
            logger.info(f"[Teaching] 批量导入学生: 成功{success_count}, 失败{fail_count}")

            return json.dumps({
                "code": 200,
                "message": f"批量导入完成：成功 {success_count} 条，失败 {fail_count} 条",
                "success_count": success_count,
                "fail_count": fail_count,
                "errors": errors[:10]
            }, ensure_ascii=False)
        except json.JSONDecodeError:
            return json.dumps({"code": 400, "message": "数据JSON格式解析失败"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            logger.error(f"[Teaching] 批量导入学生失败: {str(e)}")
            return json.dumps({"code": 400, "message": f"批量导入失败: {str(e)}"}, ensure_ascii=False)
        finally:
            db.close()

    # ==================== 7. 批量导入成绩 ====================
    @tool("batch_import_scores", args_schema=BatchScoreInput)
    def batch_import_scores_tool(scores: str) -> str:
        """批量导入考试成绩到数据库。

        触发场景：
        - 老师上传了成绩Excel/CSV文件并确认导入
        - 老师要求将解析后的成绩数据写入数据库

        每条成绩数据应包含：stu_id(必填), exam_order(必填), score(必填)
        """
        db = _get_db()
        try:
            from models.score import Score

            data = json.loads(scores)
            if not isinstance(data, list):
                return json.dumps({"code": 400, "message": "数据格式错误，应为JSON数组"}, ensure_ascii=False)

            success_count = 0
            fail_count = 0
            errors = []

            for i, record in enumerate(data):
                try:
                    stu_id = record.get("stu_id")
                    exam_order = record.get("exam_order")
                    score_val = record.get("score")

                    if stu_id is None or str(stu_id).strip() == "":
                        errors.append({"row": i + 1, "reason": "缺少学生ID(stu_id)"})
                        fail_count += 1
                        continue
                    if exam_order is None or str(exam_order).strip() == "":
                        errors.append({"row": i + 1, "reason": "缺少考试次序(exam_order)"})
                        fail_count += 1
                        continue
                    if score_val is None or str(score_val).strip() == "":
                        errors.append({"row": i + 1, "reason": "缺少成绩(score)"})
                        fail_count += 1
                        continue

                    score_record = Score(
                        stu_id=int(stu_id),
                        exam_order=int(exam_order),
                        score=float(score_val)
                    )
                    db.add(score_record)
                    success_count += 1
                except (ValueError, TypeError) as e:
                    errors.append({"row": i + 1, "reason": f"数据类型错误: {str(e)}"})
                    fail_count += 1
                except Exception as e:
                    errors.append({"row": i + 1, "reason": str(e)})
                    fail_count += 1

            db.commit()
            logger.info(f"[Teaching] 批量导入成绩: 成功{success_count}, 失败{fail_count}")

            return json.dumps({
                "code": 200,
                "message": f"批量导入完成：成功 {success_count} 条，失败 {fail_count} 条",
                "success_count": success_count,
                "fail_count": fail_count,
                "errors": errors[:10]
            }, ensure_ascii=False)
        except json.JSONDecodeError:
            return json.dumps({"code": 400, "message": "数据JSON格式解析失败"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            logger.error(f"[Teaching] 批量导入成绩失败: {str(e)}")
            return json.dumps({"code": 400, "message": f"批量导入失败: {str(e)}"}, ensure_ascii=False)
        finally:
            db.close()

    # ==================== 8. 批量导入就业 ====================
    @tool("batch_import_employment", args_schema=BatchEmploymentInput)
    def batch_import_employment_tool(employment: str) -> str:
        """批量导入就业信息到数据库。

        触发场景：
        - 老师上传了就业信息Excel/CSV文件并确认导入
        - 老师要求将解析后的就业数据写入数据库

        每条就业数据应包含：stu_id(必填), company, salary, employ_open_time, offer_time, position
        """
        db = _get_db()
        try:
            from models.employment import Employment

            data = json.loads(employment)
            if not isinstance(data, list):
                return json.dumps({"code": 400, "message": "数据格式错误，应为JSON数组"}, ensure_ascii=False)

            success_count = 0
            fail_count = 0
            errors = []

            for i, record in enumerate(data):
                try:
                    stu_id = record.get("stu_id")
                    if stu_id is None or str(stu_id).strip() == "":
                        errors.append({"row": i + 1, "reason": "缺少学生ID(stu_id)"})
                        fail_count += 1
                        continue

                    def _parse_datetime(val):
                        if val is None or str(val).strip() == "":
                            return datetime.now()
                        val_str = str(val).strip()
                        formats = [
                            "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y/%m/%d",
                            "%Y-%m-%d %H:%M", "%Y年%m月%d日"
                        ]
                        for fmt in formats:
                            try:
                                return datetime.strptime(val_str, fmt)
                            except ValueError:
                                continue
                        return datetime.now()

                    emp = Employment(
                        stu_id=int(stu_id),
                        company=record.get("company"),
                        salary=int(record.get("salary")) if record.get("salary") and str(record.get("salary")).strip() else None,
                        employ_open_time=_parse_datetime(record.get("employ_open_time")),
                        offer_time=_parse_datetime(record.get("offer_time")),
                        create_time=datetime.now(),
                        update_time=datetime.now()
                    )
                    db.add(emp)
                    success_count += 1
                except (ValueError, TypeError) as e:
                    errors.append({"row": i + 1, "reason": f"数据类型错误: {str(e)}"})
                    fail_count += 1
                except Exception as e:
                    errors.append({"row": i + 1, "reason": str(e)})
                    fail_count += 1

            db.commit()
            logger.info(f"[Teaching] 批量导入就业: 成功{success_count}, 失败{fail_count}")

            return json.dumps({
                "code": 200,
                "message": f"批量导入完成：成功 {success_count} 条，失败 {fail_count} 条",
                "success_count": success_count,
                "fail_count": fail_count,
                "errors": errors[:10]
            }, ensure_ascii=False)
        except json.JSONDecodeError:
            return json.dumps({"code": 400, "message": "数据JSON格式解析失败"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            logger.error(f"[Teaching] 批量导入就业失败: {str(e)}")
            return json.dumps({"code": 400, "message": f"批量导入失败: {str(e)}"}, ensure_ascii=False)
        finally:
            db.close()

    # ==================== 9. 批量导入教师 ====================
    @tool("batch_import_teachers", args_schema=BatchTeacherInput)
    def batch_import_teachers_tool(teachers: str) -> str:
        """批量导入教师信息到数据库。

        触发场景：
        - 老师上传了教师信息Excel/CSV文件并确认导入
        - 老师要求将解析后的教师数据写入数据库

        每条教师数据应包含：name(必填), position(必填), gender, phone
        position 可选值：班主任 / 授课老师 / 咨询顾问
        """
        db = _get_db()
        try:
            from models.teacher import Teacher

            data = json.loads(teachers)
            if not isinstance(data, list):
                return json.dumps({"code": 400, "message": "数据格式错误，应为JSON数组"}, ensure_ascii=False)

            success_count = 0
            fail_count = 0
            errors = []

            for i, record in enumerate(data):
                try:
                    name = record.get("name", "").strip()
                    position = record.get("position", "").strip()

                    if not name:
                        errors.append({"row": i + 1, "reason": "缺少姓名字段(name)"})
                        fail_count += 1
                        continue

                    if not position:
                        errors.append({"row": i + 1, "reason": f"教师 {name} 缺少职位字段(position)"})
                        fail_count += 1
                        continue

                    if position not in ("班主任", "授课老师", "咨询顾问"):
                        errors.append({"row": i + 1, "reason": f"教师 {name} 职位无效: {position}，可选: 班主任/授课老师/咨询顾问"})
                        fail_count += 1
                        continue

                    teacher = Teacher(
                        name=name,
                        position=position,
                        gender=record.get("gender"),
                        phone=record.get("phone"),
                        create_time=datetime.now(),
                        update_time=datetime.now()
                    )
                    db.add(teacher)
                    success_count += 1
                except Exception as e:
                    errors.append({"row": i + 1, "reason": str(e)})
                    fail_count += 1

            db.commit()
            logger.info(f"[Teaching] 批量导入教师: 成功{success_count}, 失败{fail_count}")

            return json.dumps({
                "code": 200,
                "message": f"批量导入完成：成功 {success_count} 条，失败 {fail_count} 条",
                "success_count": success_count,
                "fail_count": fail_count,
                "errors": errors[:10]
            }, ensure_ascii=False)
        except json.JSONDecodeError:
            return json.dumps({"code": 400, "message": "数据JSON格式解析失败"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            logger.error(f"[Teaching] 批量导入教师失败: {str(e)}")
            return json.dumps({"code": 400, "message": f"批量导入失败: {str(e)}"}, ensure_ascii=False)
        finally:
            db.close()

    # ==================== 10. 批量分配班级 ====================
    @tool("batch_assign_class", args_schema=BatchAssignClassInput)
    def batch_assign_class_tool(stu_ids: str, class_id: int) -> str:
        """将多名学生批量分配到指定班级。

        触发场景：
        - 老师要求将某些学生转到某班
        - 老师要求学生批量调班
        """
        db = _get_db()
        try:
            from models.student import Student

            ids = json.loads(stu_ids)
            if not isinstance(ids, list):
                return json.dumps({"code": 400, "message": "stu_ids 应为JSON数组"}, ensure_ascii=False)

            updated = 0
            not_found = []
            for sid in ids:
                student = db.query(Student).filter(Student.stu_id == int(sid), Student.is_deleted == False).first()
                if student:
                    student.class_id = class_id
                    student.update_time = datetime.now()
                    updated += 1
                else:
                    not_found.append(sid)

            db.commit()
            logger.info(f"[Teaching] 批量分配班级: 更新{updated}人, 未找到{len(not_found)}人, 目标班级{class_id}")

            return json.dumps({
                "code": 200,
                "message": f"成功将 {updated} 名学生分配到班级{class_id}",
                "updated_count": updated,
                "not_found": not_found[:10]
            }, ensure_ascii=False)
        except json.JSONDecodeError:
            return json.dumps({"code": 400, "message": "stu_ids JSON格式解析失败"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            logger.error(f"[Teaching] 批量分配班级失败: {str(e)}")
            return json.dumps({"code": 400, "message": f"批量分配失败: {str(e)}"}, ensure_ascii=False)
        finally:
            db.close()

    # ==================== 11. 批量删除学生 ====================
    @tool("batch_delete_students", args_schema=BatchDeleteStudentsInput)
    def batch_delete_students_tool(stu_ids: str) -> str:
        """批量软删除学生（不会真正删除数据，仅标记为已删除）。

        触发场景：
        - 老师要求批量删除多名学生
        - 老师在对话中确认了要删除的学生列表
        """
        db = _get_db()
        try:
            from models.student import Student

            ids = json.loads(stu_ids)
            if not isinstance(ids, list):
                return json.dumps({"code": 400, "message": "stu_ids 应为JSON数组"}, ensure_ascii=False)

            deleted = 0
            not_found = []
            for sid in ids:
                student = db.query(Student).filter(Student.stu_id == int(sid), Student.is_deleted == False).first()
                if student:
                    student.is_deleted = True
                    student.update_time = datetime.now()
                    deleted += 1
                else:
                    not_found.append(sid)

            db.commit()
            logger.info(f"[Teaching] 批量删除学生: {deleted}人")

            return json.dumps({
                "code": 200,
                "message": f"成功删除 {deleted} 名学生",
                "deleted_count": deleted,
                "not_found": not_found[:10]
            }, ensure_ascii=False)
        except json.JSONDecodeError:
            return json.dumps({"code": 400, "message": "stu_ids JSON格式解析失败"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            logger.error(f"[Teaching] 批量删除学生失败: {str(e)}")
            return json.dumps({"code": 400, "message": f"批量删除失败: {str(e)}"}, ensure_ascii=False)
        finally:
            db.close()

    # ==================== 12. 批量删除成绩 ====================
    @tool("batch_delete_scores", args_schema=BatchDeleteScoresInput)
    def batch_delete_scores_tool(score_ids: str = "[]", exam_order: int = None) -> str:
        """批量删除成绩记录。

        触发场景：
        - 老师要求批量删除某些成绩记录
        - 老师要求删除某次考试的全部成绩
        """
        db = _get_db()
        try:
            from models.score import Score

            if exam_order is not None:
                deleted = db.query(Score).filter(Score.exam_order == exam_order, Score.is_deleted == False).delete(synchronize_session=False)
                db.commit()
                logger.info(f"[Teaching] 批量删除成绩: 第{exam_order}次考试, 删除{deleted}条")
                return json.dumps({
                    "code": 200,
                    "message": f"成功删除第{exam_order}次考试的全部 {deleted} 条成绩记录",
                    "deleted_count": deleted
                }, ensure_ascii=False)

            ids = json.loads(score_ids)
            if not isinstance(ids, list) or len(ids) == 0:
                return json.dumps({"code": 400, "message": "请提供 score_ids 列表或 exam_order"}, ensure_ascii=False)

            deleted = 0
            not_found = []
            for sid in ids:
                score = db.query(Score).filter(Score.id == int(sid), Score.is_deleted == False).first()
                if score:
                    score.is_deleted = True
                    deleted += 1
                else:
                    not_found.append(sid)

            db.commit()
            logger.info(f"[Teaching] 批量删除成绩: {deleted}条")

            return json.dumps({
                "code": 200,
                "message": f"成功删除 {deleted} 条成绩记录",
                "deleted_count": deleted,
                "not_found": not_found[:10]
            }, ensure_ascii=False)
        except json.JSONDecodeError:
            return json.dumps({"code": 400, "message": "score_ids JSON格式解析失败"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            logger.error(f"[Teaching] 批量删除成绩失败: {str(e)}")
            return json.dumps({"code": 400, "message": f"批量删除失败: {str(e)}"}, ensure_ascii=False)
        finally:
            db.close()

    # ==================== 13. 模板下载 ====================
    @tool("template_download", args_schema=TemplateDownloadInput)
    def template_download_tool(template_type: str) -> str:
        """生成并返回批量导入模板的下载链接。老师下载填写后通过上传Excel即可批量导入数据。

        触发场景：
        - 老师问"有没有导入模板"
        - 老师要求"给我一个学生导入模板"
        - 老师不知道如何准备批量导入的Excel文件
        """
        try:
            from services.file_generator_service import generate_file

            templates = {
                "student": {
                    "name": "学生批量导入模板",
                    "headers": ["姓名(name)*", "班级ID(class_id)*", "性别(gender)", "年龄(age)", "籍贯(origin)",
                                "学历(education)", "专业(major)", "毕业学校(graduate_school)", "导师ID(advisor_id)"],
                    "example": ["张三", "1", "男", "20", "北京", "本科", "计算机科学", "清华大学", "1"],
                },
                "teacher": {
                    "name": "教师批量导入模板",
                    "headers": ["姓名(name)*", "职位(position)*", "性别(gender)", "电话(phone)"],
                    "example": ["李四", "班主任", "女", "13800138000"],
                },
                "score": {
                    "name": "成绩批量导入模板",
                    "headers": ["学生ID(stu_id)*", "考试次序(exam_order)*", "成绩(score)*"],
                    "example": ["1", "1", "85.5"],
                },
                "employment": {
                    "name": "就业批量导入模板",
                    "headers": ["学生ID(stu_id)*", "公司(company)", "薪资(salary)", "求职开始时间(employ_open_time)", "入职时间(offer_time)"],
                    "example": ["1", "腾讯科技", "15000", "2025-09-01", "2025-10-15"],
                },
            }

            if template_type not in templates:
                return json.dumps({
                    "code": 400,
                    "message": f"不支持的模板类型: {template_type}，可选: student / teacher / score / employment"
                }, ensure_ascii=False)

            tmpl = templates[template_type]

            # 生成 Markdown 内容（含表格）
            md_lines = [f"# {tmpl['name']}", "",
                        "> 说明：请按以下格式填写数据，\* 号为必填字段。日期格式建议：YYYY-MM-DD。",
                        "> 填写完成后在教务助手对话框上传文件，系统会自动解析并确认导入。",
                        ""]
            md_lines.append("| " + " | ".join(tmpl["headers"]) + " |")
            md_lines.append("| " + " | ".join(["---"] * len(tmpl["headers"])) + " |")
            md_lines.append("| " + " | ".join(tmpl["example"]) + " |")
            md_lines.append("| " + " | ".join(["(请填写更多数据...)"] * len(tmpl["headers"])) + " |")
            md_content = "\n".join(md_lines)

            # 生成 Excel 文件
            file_result = generate_file(md_content, "xlsx", tmpl["name"], "system")
            if file_result:
                return json.dumps({
                    "code": 200,
                    "message": f"{tmpl['name']}已生成",
                    "template_type": template_type,
                    "template_name": tmpl["name"],
                    "headers": tmpl["headers"],
                    "example_row": tmpl["example"],
                    "download_file": {
                        "file_id": file_result["file_id"],
                        "filename": file_result.get("filename", f"{tmpl['name']}.xlsx"),
                        "label": f"下载{tmpl['name']}"
                    }
                }, ensure_ascii=False)
            else:
                return json.dumps({
                    "code": 200,
                    "message": f"模板信息如下，请按格式创建Excel文件",
                    "template_type": template_type,
                    "template_name": tmpl["name"],
                    "headers": tmpl["headers"],
                    "example_row": tmpl["example"],
                    "format_md": md_content
                }, ensure_ascii=False)

        except Exception as e:
            logger.error(f"[Teaching] 模板生成失败: {str(e)}")
            return json.dumps({"code": 400, "message": f"模板生成失败: {str(e)}"}, ensure_ascii=False)

    return [
        ai_data_query_tool,
        class_stats_tool,
        resource_gen_tool,
        admin_doc_tool,
        intelligent_analysis_tool,
        batch_import_students_tool,
        batch_import_scores_tool,
        batch_import_employment_tool,
        batch_import_teachers_tool,
        batch_assign_class_tool,
        batch_delete_students_tool,
        batch_delete_scores_tool,
        template_download_tool,
    ]
