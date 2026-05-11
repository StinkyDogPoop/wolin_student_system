"""
邮件发送服务模块
支持系统错误报告和心理预警邮件发送
SMTP配置从.env环境变量读取
"""
import os
import smtplib
from email.mime.text import MIMEText
from email.header import Header
from utils.logger import get_logger

logger = get_logger(__name__)


def _get_smtp_config() -> dict:
    """从环境变量读取SMTP配置，未配置时使用默认值"""
    return {
        "host": os.getenv("SMTP_HOST", "smtp.163.com"),
        "port": int(os.getenv("SMTP_PORT", "25")),
        "user": os.getenv("SMTP_USER", ""),
        "password": os.getenv("SMTP_PASS", ""),
        "use_tls": os.getenv("SMTP_USE_TLS", "false").lower() == "true",
        "sender": os.getenv("SMTP_USER", ""),
        "admin_email": os.getenv("ADMIN_EMAIL", "duyikuan666@foxmail.com"),
    }


def _create_smtp_connection(config: dict) -> smtplib.SMTP:
    """根据配置创建SMTP连接（支持TLS/SSL和普通模式）"""
    if config["use_tls"]:
        smtp = smtplib.SMTP_SSL(config["host"], config["port"])
    else:
        smtp = smtplib.SMTP()
        smtp.connect(config["host"], config["port"])
    if config["user"] and config["password"]:
        smtp.login(config["user"], config["password"])
    return smtp


def send_email(to_address: str, subject: str, content: str) -> bool:
    """
    发送邮件（支持逗号分隔多个收件人）

    Args:
        to_address: 收件人地址（多个地址用逗号分隔）
        subject: 邮件主题
        content: 邮件内容

    Returns:
        bool: 发送是否成功
    """
    cfg = _get_smtp_config()
    if not cfg["sender"]:
        logger.error("SMTP_USER 未配置，无法发送邮件")
        return False

    receivers = [addr.strip() for addr in to_address.split(",") if addr.strip()]
    if not receivers:
        logger.error("无有效收件人地址")
        return False

    message = MIMEText(content, "plain", "utf-8")
    message["From"] = cfg["sender"]
    message["To"] = ",".join(receivers)
    message["Subject"] = Header(subject, "utf-8")

    try:
        smtp = _create_smtp_connection(cfg)
        smtp.sendmail(cfg["sender"], receivers, message.as_string())
        smtp.quit()
        logger.info(f"邮件发送成功: {to_address}, 主题: {subject}")
        return True
    except smtplib.SMTPException as e:
        logger.error(f"邮件发送失败: {to_address}, 错误: {e}")
        return False


def send_error_report(error_message: str, traceback_info: str = "") -> bool:
    """
    发送错误报告给管理员

    Args:
        error_message: 错误信息
        traceback_info: 堆栈跟踪信息

    Returns:
        bool: 发送是否成功
    """
    from datetime import datetime
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cfg = _get_smtp_config()
    subject = f"【系统错误报告】{current_time}"
    content = f"""
尊敬的管理员您好,

系统检测到以下错误:

========== 错误信息 ==========
时间: {current_time}
错误详情: {str(error_message)}

========== 堆栈跟踪 ==========
{traceback_info if traceback_info else '无堆栈信息'}

请及时处理。

此致
学生管理系统
"""
    return send_email(cfg["admin_email"], subject, content)


# ==================== 心理预警邮件 ====================

def send_red_flag_alert(
    to_email: str,
    student_name: str,
    stu_id: int | None,
    class_name: str | None,
    phone: str,
    red_flag_words: str,
    conversation_text: str,
    detection_time: str,
    session_id: str,
) -> bool:
    """
    发送心理危机预警邮件给心理老师

    Args:
        to_email: 收件人邮箱（多个地址用逗号分隔）
        student_name: 学生姓名
        stu_id: 学号（可能为None）
        class_name: 班级名称（可能为None）
        phone: 联系电话
        red_flag_words: 检测到的红标词内容
        conversation_text: 最近10轮对话记录（已格式化）
        detection_time: 检测时间
        session_id: 会话ID

    Returns:
        bool: 发送是否成功
    """
    subject = f"[心理预警] 学生{student_name}出现危机言论，请关注"

    stu_id_str = str(stu_id) if stu_id else "未关联"
    class_str = class_name if class_name else "未关联"

    content = f"""
========================================
       心理危机预警通知
========================================

学生姓名: {student_name}
学　　号: {stu_id_str}
班　　级: {class_str}
联系电话: {phone}
红标词内容: {red_flag_words}
检测时间: {detection_time}
会话ID: {session_id}

----------------------------------------
最近对话记录:
----------------------------------------

{conversation_text}

----------------------------------------
此邮件由学生助手Agent心理健康预警系统自动发送
请心理老师及时与学生取得联系
========================================
"""
    return send_email(to_email, subject, content)


# ==================== 校长信箱每日汇总 ====================

def send_daily_suggestions(suggestions, summary_date: str) -> bool:
    """
    发送每日建议汇总邮件给校长

    Args:
        suggestions: Suggestion ORM 对象列表
        summary_date: 日期字符串，如 "2026-05-08"

    Returns:
        bool: 发送是否成功
    """
    if not suggestions:
        return False

    cfg = _get_smtp_config()
    subject = f"[校长信箱] {summary_date} 意见建议日报"

    # 逐条格式化建议
    items = []
    for i, s in enumerate(suggestions, 1):
        submit_time = s.create_time.strftime("%H:%M") if s.create_time else "未知"
        if s.is_anonymous:
            identity = f"匿名{'学生' if s.user_role == 'student' else '老师'}"
        else:
            identity = f"{s.user_name} ({'学生' if s.user_role == 'student' else '老师'})"

        items.append(f"----------------------------------------\n"
                     f"第{i}条 | {submit_time} | {identity}\n"
                     f"----------------------------------------\n"
                     f"{s.content}\n")

    items_text = "\n".join(items)

    content = f"""
========================================
       校长信箱 — 意见建议日报
       日期: {summary_date}
========================================

今日共收到 {len(suggestions)} 条建议，汇总如下：

{items_text}

========================================
此邮件由学生助手Agent校长信箱系统自动发送
========================================
"""
    return send_email(cfg["admin_email"], subject, content)
