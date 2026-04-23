"""
邮件发送服务模块
"""
import smtplib
from email.mime.text import MIMEText
from email.header import Header
from utils.logger import get_logger

logger = get_logger(__name__)

# 邮件配置
MAIL_HOST = 'smtp.163.com'
MAIL_USER = '13673197302@163.com'
MAIL_PASS = 'WLnN45kBzYrEFdYS'
MAIL_PORT = 25
SENDER = MAIL_USER

# 管理员邮箱
ADMIN_EMAIL = 'duyikuan666@foxmail.com'


def send_email(to_address: str, subject: str, content: str) -> bool:
    """
    发送邮件

    Args:
        to_address: 收件人地址
        subject: 邮件主题
        content: 邮件内容

    Returns:
        bool: 发送是否成功
    """
    receivers = [to_address]
    message = MIMEText(content, 'plain', 'utf-8')
    message['From'] = SENDER
    message['To'] = ','.join(receivers)
    message['Subject'] = Header(subject, 'utf-8')

    try:
        smtpObj = smtplib.SMTP()
        smtpObj.connect(MAIL_HOST, MAIL_PORT)
        smtpObj.login(MAIL_USER, MAIL_PASS)
        smtpObj.sendmail(SENDER, receivers, message.as_string())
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
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    subject = f"【系统错误报告】{current_time}"

    content = f"""
    尊敬的管理员您好,

    系统检测到以下错误:

    ========== 错误信息 ==========
    时间: {current_time}
    错误类型: {type(error_message).__name__ if hasattr(error_message, '__class__') else 'Unknown'}
    错误详情: {str(error_message)}

    ========== 堆栈跟踪 ==========
    {traceback_info if traceback_info else '无堆栈信息'}

    请及时处理。

    此致
    学生管理系统
    """

    return send_email(ADMIN_EMAIL, subject, content)
