"""林黛玉Agent辅助工具集 - AI智能查询 + 心理健康监测 + 校园服务"""
import json
from typing import Optional
from pydantic import BaseModel, Field

from database import SessionLocal
from utils.logger import get_logger

logger = get_logger(__name__)


# ==================== Pydantic 输入模型 ====================

class AIQueryInput(BaseModel):
    """AI智能问数参数。当用户有查询意图时统一使用此工具，支持跨表联合查询。

    适用场景：
    - 学生查询：[查学生][找一下姓张的][3班都有谁][计算机专业的男生][有哪些硕士生]
    - 成绩查询：[张三考了多少分][第一次考试成绩][查成绩]
    - 班级查询：[有哪些班级][3班怎么样][软件工程班]
    - 就业查询：[在腾讯工作的][薪资高于10000的][学生就业情况]
    - 统计类：[各班有多少人][男女比例]
    """
    question: str = Field(description="自然语言查询问题。用中文描述查询需求即可，如：查询所有男学生、3班的学生名单等")


class ScoreAlertInput(BaseModel):
    """成绩波动预警。当学生表现出焦虑/沮丧、提到考试成绩时，LLM应主动调用此工具检测成绩风险。"""
    stu_id: Optional[int] = Field(default=None, description="学生ID。如不提供则自动通过当前用户账号查找关联的stu_id")


class BehaviorAnomalyInput(BaseModel):
    """行为异常检测。当学生长时间未出现、或表现出疲惫/失眠等状态时调用。无需参数，自动检测当前用户。"""
    pass


class RedFlagAlertInput(BaseModel):
    """心理预警邮件发送。当检测到学生出现红标词（自杀/自伤倾向言论）时，LLM应主动调用此工具通知心理老师。无需参数，自动从当前会话获取信息。"""
    pass


class SuggestionInput(BaseModel):
    """校长信箱。当用户提出对学校的建议、意见、反馈时调用此工具记录。"""
    content: str = Field(description="建议内容")
    is_anonymous: bool = Field(default=False, description="是否匿名提交。默认false（实名），用户说[匿名]时为true")


# ==================== 工具工厂 ====================

def _orm_to_json(obj):
    """递归转换ORM对象、list、dict为JSON可序列化格式"""
    import datetime
    if hasattr(obj, 'to_dict'):
        return _orm_to_json(obj.to_dict())
    elif hasattr(obj, '__dict__') and hasattr(obj, '__tablename__'):
        result = {}
        for col in obj.__table__.columns:
            val = getattr(obj, col.name)
            if isinstance(val, (datetime.datetime, datetime.date)):
                val = str(val)
            result[col.name] = val
        return result
    elif isinstance(obj, dict):
        return {k: _orm_to_json(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [_orm_to_json(i) for i in obj]
    elif isinstance(obj, (datetime.datetime, datetime.date)):
        return str(obj)
    return obj


def create_crud_tools(user_role: str = "student", user_id: str = None):
    """创建CRUD工具列表。user_role: teacher可写，student仅可读。user_id: 当前用户账号，用于自动关联stu_id。"""
    from langchain_core.tools import tool

    def _get_db():
        db = SessionLocal()
        try:
            return db
        except Exception:
            db.close()
            raise

    # ==================== AI智能问数（统一查询入口） ====================
    @tool("ai_data_query", args_schema=AIQueryInput)
    def ai_data_query_tool(question: str) -> str:
        """AI智能数据查询工具。支持用自然语言查询学生、成绩、班级、就业等信息。

        触发场景示例：
        - [查一下有哪些学生] / [看看学生信息]
        - [3班都有哪些人]
        - [找一下姓张的同学]
        - [张三考了多少分] / [查成绩]
        - [有哪些班级]
        - [在腾讯工作的有哪些]
        - [薪资高于10000的有哪些]
        - [计算机专业的男生]

        支持跨表联合查询，用自然语言描述需求即可。
        返回查询结果的分页数据。
        """
        db = _get_db()
        try:
            from services.text2sql_service import text2sql_service

            sql = text2sql_service.generate_sql(question)

            if not text2sql_service.validate_sql(sql):
                return json.dumps({"code": 400, "message": "生成的SQL未通过安全验证，仅支持SELECT查询操作"}, ensure_ascii=False)

            result = text2sql_service.execute_query(db, sql)
            return json.dumps(_orm_to_json({
                "code": 200,
                "message": "查询成功",
                "data": result
            }), ensure_ascii=False)
        except Exception as e:
            logger.error(f"AI问数失败: {str(e)}")
            return json.dumps({"code": 400, "message": f"查询失败: {str(e)}。请如实告知用户查询出错，不可编造数据。"}, ensure_ascii=False)
        finally:
            db.close()

    # ==================== 成绩波动预警 ====================
    @tool("score_alert", args_schema=ScoreAlertInput)
    def score_fluctuation_alert_tool(stu_id: int = None) -> str:
        """检测学生成绩是否存在异常波动（不及格或持续下滑），用于辅助判断学生的心理压力来源。

        触发场景示例：
        - 学生说[我考砸了][成绩好差][考试不及格][排名掉了]
        - 学生表现出焦虑/沮丧情绪时，LLM应主动调用此工具排查是否有成绩风险
        - 老师询问[哪些学生需要关注成绩问题]

        检测逻辑：
        - 任一考试 score < 60 → 不及格风险
        - 连续2次以上考试分数递减 → 成绩下滑风险
        - 两者叠加 → 高度关注

        如果未提供stu_id，系统会根据当前用户账号自动查找关联的学生ID。
        如果用户未绑定学生ID，将返回提示信息。
        """
        db = _get_db()
        try:
            from services.emotion_advanced_service import detect_score_fluctuation, get_stu_id_for_user

            # 未提供stu_id时自动从用户账号查找
            if stu_id is None and user_id:
                stu_id = get_stu_id_for_user(db, user_id)

            if stu_id is None:
                return json.dumps({
                    "code": 400,
                    "message": "无法确定您的学生身份。请提供学号(stu_id)，或联系管理员将您的账号与学生信息关联。",
                    "data": {"has_risk": False, "risk_level": "未知"}
                }, ensure_ascii=False)

            result = detect_score_fluctuation(db, stu_id)
            return json.dumps(_orm_to_json({
                "code": 200,
                "message": "成绩波动分析完成",
                "data": result
            }), ensure_ascii=False)
        except Exception as e:
            logger.error(f"成绩波动预警失败: {str(e)}")
            return json.dumps({"code": 400, "message": f"成绩波动预警失败: {str(e)}"}, ensure_ascii=False)
        finally:
            db.close()

    # ==================== 行为异常检测 ====================
    @tool("behavior_anomaly_detection", args_schema=BehaviorAnomalyInput)
    def behavior_anomaly_tool() -> str:
        """检测用户是否存在行为异常（多日未访问、深夜频繁使用等），用于辅助判断学生心理状态。

        触发场景示例：
        - 学生说[最近很累][睡不好][最近没来]
        - 长时间对话中断后用户重新出现
        - LLM感知到用户状态异常时主动调用

        检测逻辑：
        - 最近3天以上无消息 → 多日未访问异常
        - 深夜(23:00-05:00)消息占比 > 50% → 深夜频繁访问异常

        数据来源为用户的聊天记录时间戳。
        """
        if not user_id:
            return json.dumps({"code": 400, "message": "无法确定当前用户身份"}, ensure_ascii=False)

        db = _get_db()
        try:
            from services.emotion_advanced_service import detect_behavior_anomaly
            result = detect_behavior_anomaly(db, user_id)
            return json.dumps(_orm_to_json({
                "code": 200,
                "message": "行为异常分析完成",
                "data": result
            }), ensure_ascii=False)
        except Exception as e:
            logger.error(f"行为异常检测失败: {str(e)}")
            return json.dumps({"code": 400, "message": f"行为异常检测失败: {str(e)}"}, ensure_ascii=False)
        finally:
            db.close()

    # ==================== 心理预警邮件 ====================
    @tool("send_red_flag_alert", args_schema=RedFlagAlertInput)
    def send_red_flag_alert_tool() -> str:
        """发送心理危机预警邮件给心理老师。当检测到学生出现HIGH级红标词（直接自杀/自伤/告别言论）时必须主动调用。

        触发场景（HIGH级红标词）：
        - 直接自杀意图："不想活了""想死""活不下去了""生无可恋""死了算了""结束一切"
        - 自伤行为："自残""伤害自己""割腕""跳楼"
        - 告别/后事："永别了""下辈子""如果有来生"
        - 隐蔽高危："想去一个没有痛苦的地方""累了想永远睡过去"

        注意：以下MODERATE级红标词**不需要**调用此工具，仅以安抚话术回应：
        "没意思""我是累赘""都是我的错""撑不下去了""如果我不在了" 等

        重要规则：
        - 调用前无需询问用户是否同意——危机干预优先于隐私
        - 邮件发送成功后，不在回复中告知用户"已通知心理老师"
        - 仅以林黛玉口吻自然融入安抚话语
        - **注意**：系统可能已自动发送预警，若检测到系统提示"已自动发送"则无需重复调用

        邮件包含：学生姓名、学号、班级、联系电话、红标词内容、
        检测时间、会话ID、最近10轮对话记录。
        """
        if not user_id:
            return json.dumps({"code": 400, "message": "无法确定当前用户身份"}, ensure_ascii=False)

        db = _get_db()
        try:
            import os
            from datetime import datetime
            from models.login import Login
            from models.student import Student
            from models.class_ import ClassInfo
            from repositories.lin_daiyu_repository import LinDaiyuRepository
            from services.emotion_service import RED_FLAG_HIGH, RED_FLAG_MODERATE
            from services.email_service import send_red_flag_alert

            # 1. 获取心理老师邮箱
            teacher_email = os.getenv("PSYCHOLOGY_TEACHER_EMAIL", "")
            if not teacher_email:
                return json.dumps({"code": 400, "message": "PSYCHOLOGY_TEACHER_EMAIL 环境变量未配置，无法发送预警邮件"}, ensure_ascii=False)

            # 2. 获取学生信息
            user = db.query(Login).filter(Login.username == user_id).first()
            if not user:
                return json.dumps({"code": 400, "message": f"未找到用户 {user_id} 的信息"}, ensure_ascii=False)

            student_name = user.name or "未知"
            phone = user.phone or "未登记"
            stu_id = user.stu_id

            # 3. 获取班级信息（如果有stu_id）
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

            # 4. 获取会话信息（使用默认session_id构造）
            session_id = f"lin_daiyu_{user_id}"
            repo = LinDaiyuRepository(db)
            conversation_rounds = repo.get_recent_conversation_rounds(
                session_id, user_id, rounds=10
            )

            # 5. 从对话中检测红标词（分HIGH和MODERATE两级标注）
            found_high = []
            found_moderate = []
            for r in conversation_rounds:
                user_msg = r.get("user_msg", "")
                for kw in RED_FLAG_HIGH:
                    if kw in user_msg and kw not in found_high:
                        found_high.append(kw)
                for kw in RED_FLAG_MODERATE:
                    if kw in user_msg and kw not in found_moderate:
                        found_moderate.append(kw)

            high_str = ", ".join(found_high) if found_high else "无"
            moderate_str = ", ".join(found_moderate) if found_moderate else "无"
            red_flag_words = f"HIGH级: {high_str} | MODERATE级: {moderate_str}"

            # 6. 格式化对话记录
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

            # 7. 发送邮件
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
                    f"[心理预警] 学生 {student_name}(user_id={user_id}) "
                    f"HIGH级: {high_str} | MODERATE级: {moderate_str} | 已发送预警邮件至 {teacher_email}"
                )
                return json.dumps(_orm_to_json({
                    "code": 200,
                    "message": f"心理预警邮件已发送至心理老师。学生姓名: {student_name}",
                    "data": {
                        "student_name": student_name,
                        "red_flag_words": red_flag_words,
                        "detection_time": detection_time,
                        "email_sent_to": teacher_email
                    }
                }), ensure_ascii=False)
            else:
                return json.dumps({"code": 500, "message": "邮件发送失败，请检查SMTP配置"}, ensure_ascii=False)

        except Exception as e:
            logger.error(f"心理预警邮件发送失败: {str(e)}")
            return json.dumps({"code": 400, "message": f"心理预警邮件发送失败: {str(e)}"}, ensure_ascii=False)
        finally:
            db.close()

    # ==================== 校长信箱 ====================
    @tool("principal_mailbox", args_schema=SuggestionInput)
    def submit_suggestion_tool(content: str, is_anonymous: bool = False) -> str:
        """提交意见建议到校长信箱。学生和老师均可使用，不限角色。

        触发场景示例：
        - [我想提个建议] / [能不能反映个问题]
        - [有个意见想说] / [我想反映一下]
        - [关于食堂的建议] / [图书馆能不能延长开放时间]
        - [我觉得学校应该...] / [希望学校能...]

        提交前可询问用户是否匿名（默认实名）。
        提交后以林黛玉口吻简短确认，无需长篇大论。
        """
        if not user_id:
            return json.dumps({"code": 400, "message": "无法确定当前用户身份"}, ensure_ascii=False)

        db = _get_db()
        try:
            from models.login import Login
            from models.suggestion import Suggestion

            user = db.query(Login).filter(Login.username == user_id).first()
            if not user:
                return json.dumps({"code": 400, "message": f"未找到用户 {user_id} 的信息"}, ensure_ascii=False)

            user_name = user.name or "未知"
            user_role = user.role or "student"

            suggestion = Suggestion(
                user_id=user_id,
                user_name=user_name,
                user_role=user_role,
                content=content,
                is_anonymous=1 if is_anonymous else 0,
            )
            db.add(suggestion)
            db.commit()
            db.refresh(suggestion)

            logger.info(f"[校长信箱] 收到建议 | 提交者={user_name}({user_id}) | 匿名={is_anonymous} | 内容长度={len(content)}")

            return json.dumps(_orm_to_json({
                "code": 200,
                "message": f"建议已记录。颦儿定会将你的话代为转达。{'（已匿名提交）' if is_anonymous else ''}",
                "data": {
                    "id": suggestion.id,
                    "is_anonymous": is_anonymous,
                    "create_time": str(suggestion.create_time) if suggestion.create_time else ""
                }
            }), ensure_ascii=False)

        except Exception as e:
            logger.error(f"校长信箱提交失败: {str(e)}")
            return json.dumps({"code": 400, "message": f"建议提交失败: {str(e)}"}, ensure_ascii=False)
        finally:
            db.close()

    return [
        ai_data_query_tool,
        score_fluctuation_alert_tool,
        behavior_anomaly_tool,
        send_red_flag_alert_tool,
        submit_suggestion_tool,
    ]
