"""林黛玉Agent 智能分析与图表工具集——数据获取统一走Text2SQL管道"""
import json
from collections import defaultdict
from typing import Optional
from pydantic import BaseModel, Field

from database import SessionLocal
from utils.logger import get_logger

logger = get_logger(__name__)


def _query_via_text2sql(db, question: str, page_size: int = 10000) -> list:
    """通过Text2SQL查询数据，返回数据列表。所有分析功能的数据获取统一走此管道。"""
    from services.text2sql_service import text2sql_service
    sql = text2sql_service.generate_sql(question)
    result = text2sql_service.execute_query(db, sql, page_size=page_size)
    return result['data']


class AnalysisInput(BaseModel):
    """智能分析输入。

    根据用户意图选择 analysis_type：
    - 用户说[男女比例][男生女生][性别分布] → gender_distribution
    - 用户说[各班级平均分][哪个班成绩好][班级成绩对比] → class_score_avg
    - 用户说[成绩分布][分数段][成绩统计] → score_distribution
    - 用户说[薪资排名][工资排行][谁工资最高] → salary_ranking
    - 用户说[年龄分布][年龄段] → age_distribution
    - 用户说[各班人数][班级人数统计] → class_student_count
    """
    analysis_type: str = Field(
        description="分析类型。可选: gender_distribution(性别分布饼图), class_score_avg(班级平均分柱状图), "
                    "score_distribution(成绩分布直方图), salary_ranking(薪资排名条形图), "
                    "age_distribution(年龄分布直方图), class_student_count(班级人数柱状图)"
    )
    class_id: Optional[int] = Field(default=None, description="班级ID。如用户说[3班的男女比例]则class_id=3")
    exam_order: Optional[int] = Field(default=None, description="考试次序。1=第一次/期中, 2=第二次/期末。如用户说[期中成绩分布]则exam_order=1")
    top_n: Optional[int] = Field(default=10, description="排名前N，默认10。如用户说[薪资前5]则top_n=5")


def create_analysis_tools(user_role: str = "student"):
    from langchain_core.tools import tool

    def _get_db():
        db = SessionLocal()
        try:
            return db
        except Exception:
            db.close()
            raise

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

    # ---- 各分析子函数 ----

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

        scope = f"班级{class_id}" if class_id else "全校"
        question = (
            f"查询{class_id}班所有学生的就业信息，包括学生姓名、薪资、公司名称、班级名称"
            if class_id else
            "查询所有就业信息，包括学生姓名、薪资、公司名称、班级名称（通过stu_id关联student表，class_id关联class_info表），按薪资从高到低排序，排除薪资为空的记录"
        )
        data = _query_via_text2sql(db, question)

        if not data:
            return json.dumps({"error": f"未找到{scope}的就业数据"}, ensure_ascii=False)

        valid = [d for d in data if d.get('salary') is not None]
        valid.sort(key=lambda d: d.get('salary', 0), reverse=True)
        valid = valid[:top_n]

        if not valid:
            return json.dumps({"error": f"未找到{scope}符合条件的就业数据"}, ensure_ascii=False)

        categories = [f"{d.get('name', '?')}({d.get('class_name', '?')})" for d in valid]
        values = [d['salary'] for d in valid]
        title = f"{scope}就业薪资排名 TOP{len(valid)}"

        chart = generate_bar_chart(categories, values, title,
                                   xlabel="学生", ylabel="薪资(元/月)",
                                   horizontal=True, color='#FF6B6B')

        return json.dumps({
            "analysis": {
                "type": "薪资排名",
                "scope": scope,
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

    return [intelligent_analysis_tool]
