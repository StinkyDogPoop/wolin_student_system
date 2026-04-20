"""
日志模块 - 统一日志格式，支持多级别日志记录和错误邮件通知
"""
import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from typing import Optional
from functools import wraps
import traceback

# 项目根目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(BASE_DIR, 'logs')

# 确保日志目录存在
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

# 日志格式
LOG_FORMAT = '[%(asctime)s] [%(levelname)s] [%(name)s] [%(filename)s:%(lineno)d] - %(message)s'
DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

# 日志文件名
LOG_FILE = os.path.join(LOG_DIR, f'app_{datetime.now().strftime("%Y%m%d")}.log')
ERROR_LOG_FILE = os.path.join(LOG_DIR, f'error_{datetime.now().strftime("%Y%m%d")}.log')


class LogManager:
    """日志管理器"""

    _instance: Optional['LogManager'] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        # 创建根日志记录器
        self.logger = logging.getLogger('student_management')
        self.logger.setLevel(logging.DEBUG)

        # 清除已有的处理器
        self.logger.handlers.clear()

        # 设置日志格式
        formatter = logging.Formatter(LOG_FORMAT, DATE_FORMAT)

        # 1. 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)

        # 2. 文件处理器 - 按日期滚动保存所有日志
        file_handler = TimedRotatingFileHandler(
            LOG_FILE,
            when='midnight',
            interval=1,
            encoding='utf-8',
            backupCount=30  # 保留30天日志
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)

        # 3. 错误日志处理器 - 单独记录ERROR及以上级别
        error_handler = RotatingFileHandler(
            ERROR_LOG_FILE,
            maxBytes=10 * 1024 * 1024,  # 10MB
            encoding='utf-8',
            backupCount=30
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(formatter)
        self.logger.addHandler(error_handler)

    def get_logger(self, name: str = None) -> logging.Logger:
        """获取日志记录器"""
        if name:
            return logging.getLogger(f'student_management.{name}')
        return self.logger


# 全局日志实例
_log_manager = LogManager()


def get_logger(name: str = None) -> logging.Logger:
    """
    获取日志记录器的便捷函数

    Args:
        name: 模块名称，如 'student', 'teacher'

    Returns:
        logging.Logger: 日志记录器实例
    """
    return _log_manager.get_logger(name)


def log_error_with_email(func):
    """
    装饰器：记录错误日志并发送邮件通知

    使用方式:
        @log_error_with_email
        def some_function():
            ...
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        try:
            return func(*args, **kwargs)
        except Exception as e:
            tb = traceback.format_exc()
            logger.error(f"函数 {func.__name__} 执行失败: {str(e)}\n{tb}")

            # 发送错误邮件
            try:
                from services.email_service import send_error_report
                send_error_report(str(e), tb)
            except Exception as email_err:
                logger.error(f"发送错误邮件失败: {str(email_err)}")

            raise

    return wrapper


class RequestLogger:
    """请求日志记录中间件辅助类"""

    @staticmethod
    def log_request(request_info: dict, response_info: dict = None):
        """
        记录请求日志

        Args:
            request_info: 请求信息字典，包含 method, path, client_ip 等
            response_info: 响应信息字典，包含 status_code, duration 等
        """
        logger = get_logger('request')

        log_msg = f"请求: {request_info.get('method')} {request_info.get('path')}"
        log_msg += f" | 客户端: {request_info.get('client_ip')}"
        log_msg += f" | 用户: {request_info.get('user', '匿名')}"

        if response_info:
            log_msg += f" | 状态: {response_info.get('status_code')}"
            log_msg += f" | 耗时: {response_info.get('duration', 0):.2f}ms"

            status_code = response_info.get('status_code', 200)
            if status_code >= 500:
                logger.error(log_msg)
            elif status_code >= 400:
                logger.warning(log_msg)
            else:
                logger.info(log_msg)
        else:
            logger.info(log_msg)


# 快捷日志函数
def debug(message: str, name: str = None):
    get_logger(name).debug(message)


def info(message: str, name: str = None):
    get_logger(name).info(message)


def warning(message: str, name: str = None):
    get_logger(name).warning(message)


def error(message: str, name: str = None):
    get_logger(name).error(message)


def critical(message: str, name: str = None):
    get_logger(name).critical(message)
