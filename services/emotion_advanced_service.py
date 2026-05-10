"""
林黛玉Agent 高级情绪分析服务
提供成绩波动预警和行为异常捕捉功能
"""
from datetime import datetime
from collections import defaultdict

from sqlalchemy import func
from database import SessionLocal
from utils.logger import get_logger

logger = get_logger(__name__)


def detect_score_fluctuation(db, stu_id: int) -> dict:
    """
    检测学生成绩波动风险

    检测维度：
    1. 不及格检测：任一考试 score < 60
    2. 连续下滑检测：连续2次及以上考试分数递减

    Args:
        db: 数据库会话
        stu_id: 学生ID

    Returns:
        {
            "has_risk": bool,
            "risk_level": str,       # "正常" / "潜在焦虑" / "高度关注"
            "score_below_60": bool,
            "declining_trend": bool,
            "recent_scores": [...],
            "analysis": str
        }
    """
    try:
        import models.employment  # noqa: ensure Employment mapper registered before Student
        from models.score import Score
        from models.student import Student

        # 查询学生信息确认存在
        student = db.query(Student).filter(
            Student.stu_id == stu_id,
            Student.is_deleted == 0
        ).first()

        if not student:
            return {
                "has_risk": False,
                "risk_level": "正常",
                "error": f"未找到学号为 {stu_id} 的学生"
            }

        # 查询该学生所有考试成绩，按考试次序排序
        scores = db.query(Score).filter(
            Score.stu_id == stu_id,
            Score.is_deleted == 0
        ).order_by(Score.exam_order).all()

        if not scores:
            return {
                "has_risk": False,
                "risk_level": "正常",
                "score_below_60": False,
                "declining_trend": False,
                "recent_scores": [],
                "analysis": f"学生 {student.name} 暂无考试成绩记录"
            }

        # 提取分数列表
        score_values = [s.score for s in scores]
        recent_scores = [
            {"exam_order": s.exam_order, "score": s.score}
            for s in scores
        ]

        # 检测不及格
        score_below_60 = any(s < 60 for s in score_values)

        # 检测连续下滑（连续2次以上递减）
        declining_trend = False
        consecutive_decline = 0
        for i in range(1, len(score_values)):
            if score_values[i] < score_values[i - 1]:
                consecutive_decline += 1
            else:
                consecutive_decline = 0
            if consecutive_decline >= 2:
                declining_trend = True
                break

        # 综合判定风险等级
        if score_below_60 and declining_trend:
            risk_level = "高度关注"
            has_risk = True
            analysis = (
                f"学生 {student.name} 成绩存在严重问题："
                f"存在不及格科目（低于60分），且成绩呈持续下滑趋势。"
                f"建议重点关注该学生的学习和心理状态。"
            )
        elif score_below_60 or declining_trend:
            risk_level = "潜在焦虑"
            has_risk = True
            reasons = []
            if score_below_60:
                reasons.append("存在不及格科目（低于60分）")
            if declining_trend:
                reasons.append("成绩呈持续下滑趋势")
            analysis = (
                f"学生 {student.name} {'；'.join(reasons)}。"
                f"建议关注该学生的学习状态。"
            )
        else:
            risk_level = "正常"
            has_risk = False
            analysis = f"学生 {student.name} 成绩稳定，未发现异常波动。"

        return {
            "has_risk": has_risk,
            "risk_level": risk_level,
            "score_below_60": score_below_60,
            "declining_trend": declining_trend,
            "recent_scores": recent_scores,
            "analysis": analysis,
            "student_name": student.name
        }

    except Exception as e:
        logger.error(f"成绩波动检测失败 (stu_id={stu_id}): {str(e)}")
        return {
            "has_risk": False,
            "risk_level": "正常",
            "error": f"成绩波动检测失败: {str(e)}"
        }


def detect_behavior_anomaly(db, user_id: str) -> dict:
    """
    检测用户行为异常

    检测维度：
    1. 连续多日未访问（最近3天以上无消息记录）
    2. 深夜频繁访问（23:00-05:00 时段消息占比 > 50%）

    数据来源：lin_daiyu_messages.created_at

    Args:
        db: 数据库会话
        user_id: 用户账号（Login.username）

    Returns:
        {
            "has_anomaly": bool,
            "inactive_days": int | None,
            "late_night_ratio": float,
            "anomaly_type": str,     # "inactive" / "late_night" / "both" / "none"
            "analysis": str
        }
    """
    try:
        from models.lin_daiyu_session import LinDaiyuSession
        from models.lin_daiyu_message import LinDaiyuMessage

        # 查询该用户所有会话的消息时间戳
        timestamps = db.query(LinDaiyuMessage.created_at).join(
            LinDaiyuSession,
            LinDaiyuMessage.session_id == LinDaiyuSession.id
        ).filter(
            LinDaiyuSession.user_id == user_id
        ).order_by(LinDaiyuMessage.created_at.desc()).all()

        if not timestamps:
            return {
                "has_anomaly": False,
                "inactive_days": None,
                "late_night_ratio": 0.0,
                "anomaly_type": "none",
                "analysis": "该用户暂无聊天记录，无法进行行为分析。"
            }

        # 提取时间列表
        times = [t[0] for t in timestamps if t[0] is not None]
        if not times:
            return {
                "has_anomaly": False,
                "inactive_days": None,
                "late_night_ratio": 0.0,
                "anomaly_type": "none",
                "analysis": "该用户暂无有效时间记录。"
            }

        now = datetime.now()
        anomalies = []
        analysis_parts = []

        # 检测1：连续多日未访问
        latest = times[0]
        if latest.tzinfo is not None:
            latest = latest.replace(tzinfo=None)
        days_since_last = (now - latest).days

        if days_since_last >= 3:
            anomalies.append("inactive")
            analysis_parts.append(
                f"该用户已连续 {days_since_last} 天未访问系统（最后访问: {latest.strftime('%Y-%m-%d %H:%M')}），"
                f"可能暗示该生近期状态不佳或已流失。"
            )
            inactive_days = days_since_last
        else:
            inactive_days = None

        # 检测2：深夜频繁访问（23:00-05:00）
        late_night_count = sum(
            1 for t in times if t.hour >= 23 or t.hour < 5
        )
        late_night_ratio = round(late_night_count / len(times), 2) if times else 0.0

        if late_night_ratio > 0.5 and len(times) >= 3:
            anomalies.append("late_night")
            analysis_parts.append(
                f"该用户深夜时段（23:00-05:00）的访问占比为 {late_night_ratio*100:.0f}%，"
                f"频繁深夜使用可能暗示失眠或压力过大。"
            )

        # 综合判定
        if not anomalies:
            anomaly_type = "none"
            has_anomaly = False
            analysis = f"该用户行为模式正常。最近访问: {latest.strftime('%Y-%m-%d %H:%M')}。"
        else:
            anomaly_type = "both" if len(anomalies) == 2 else anomalies[0]
            has_anomaly = True
            analysis = " ".join(analysis_parts)

        return {
            "has_anomaly": has_anomaly,
            "inactive_days": inactive_days,
            "late_night_ratio": late_night_ratio,
            "anomaly_type": anomaly_type,
            "analysis": analysis,
            "last_access": latest.strftime('%Y-%m-%d %H:%M') if latest else None,
            "total_messages": len(times)
        }

    except Exception as e:
        logger.error(f"行为异常检测失败 (user_id={user_id}): {str(e)}")
        return {
            "has_anomaly": False,
            "error": f"行为异常检测失败: {str(e)}"
        }


def get_stu_id_for_user(db, user_id: str) -> int | None:
    """
    通过用户账号获取关联的学生ID

    Args:
        db: 数据库会话
        user_id: 用户账号（Login.username）

    Returns:
        stu_id 或 None
    """
    try:
        from models.login import Login
        user = db.query(Login).filter(Login.username == user_id).first()
        if user and user.stu_id:
            return user.stu_id
        return None
    except Exception as e:
        logger.error(f"获取stu_id失败 (user_id={user_id}): {str(e)}")
        return None


def comprehensive_emotion_assessment(db, user_id: str, user_input: str) -> dict:
    """
    综合情绪评估 —— 汇集所有情绪信号

    结合三个维度：
    1. 文本情绪关键词识别
    2. 成绩波动检测（需要 stu_id）
    3. 行为异常检测

    Args:
        db: 数据库会话
        user_id: 用户账号
        user_input: 用户当前输入文本

    Returns:
        {
            "emotion": dict,           # 文本情绪识别结果
            "score_alert": dict | None,  # 成绩预警（如果适用）
            "behavior_anomaly": dict,    # 行为异常检测
            "overall_risk": str          # 综合风险: "正常" / "需要关注" / "高度关注"
        }
    """
    from services.emotion_service import emotion_recognize_impl

    # 1. 文本情绪识别
    emotion_result = emotion_recognize_impl(user_input)

    # 2. 成绩波动检测（仅在用户关联了 stu_id 时）
    score_alert = None
    stu_id = get_stu_id_for_user(db, user_id)
    if stu_id is not None:
        score_alert = detect_score_fluctuation(db, stu_id)

    # 3. 行为异常检测
    behavior_result = detect_behavior_anomaly(db, user_id)

    # 4. 综合风险评估
    risk_signals = 0
    if emotion_result.get("intensity") == "severe":
        risk_signals += 2
    elif emotion_result.get("intensity") == "elevated":
        risk_signals += 1

    if score_alert and score_alert.get("has_risk"):
        if score_alert.get("risk_level") == "高度关注":
            risk_signals += 2
        else:
            risk_signals += 1

    if behavior_result.get("has_anomaly"):
        risk_signals += 1

    if risk_signals >= 3:
        overall_risk = "高度关注"
    elif risk_signals >= 1:
        overall_risk = "需要关注"
    else:
        overall_risk = "正常"

    return {
        "emotion": emotion_result,
        "score_alert": score_alert,
        "behavior_anomaly": behavior_result,
        "overall_risk": overall_risk
    }
