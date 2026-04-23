"""
日志模块 - 统一日志格式，支持多级别日志记录、颜色输出、错误追踪和邮件通知
"""
import logging
import os
import sys
import traceback
from datetime import datetime
from pathlib import Path
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from typing import Optional
from functools import wraps

# ==================== 颜色格式化器 ====================
class ColorFormatter(logging.Formatter):
    """带颜色的日志格式化器"""
    COLORS = {
        'DEBUG': '\033[34m',    # 蓝色
        'INFO': '\033[32m',     # 绿色
        'WARNING': '\033[33m',  # 黄色
        'ERROR': '\033[31m',    # 红色
        'CRITICAL': '\033[35m', # 紫色
    }
    RESET = '\033[0m'

    def __init__(self, fmt=None, datefmt=None, use_colors=True):
        super().__init__(fmt, datefmt)
        self.use_colors = use_colors

    def format(self, record):
        log_message = super().format(record)
        if self.use_colors and hasattr(record, 'levelname'):
            levelname = record.levelname
            color = self.COLORS.get(levelname, '')
            if color:
                log_message = f'{color}{log_message}{self.RESET}'
        return log_message


# ==================== 日志级别获取 ====================
def get_log_level_from_env():
    """从环境变量获取日志级别"""
    log_level_str = os.environ.get('LOG_LEVEL', 'INFO')
    log_levels = {
        'DEBUG': logging.DEBUG,
        'INFO': logging.INFO,
        'WARNING': logging.WARNING,
        'ERROR': logging.ERROR,
        'CRITICAL': logging.CRITICAL
    }
    return log_levels.get(log_level_str, logging.INFO)


# ==================== 日志格式 ====================
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
DATE_FORMAT = '%Y-%m-%d %H:%M:%S'
DETAILED_ERROR_FORMAT = '''
========================================
时间: %(asctime)s
模块: %(name)s
级别: %(levelname)s
文件: %(filename)s:%(lineno)d
函数: %(funcName)s
-----------------------------------
错误信息:
%(message)s
========================================
'''

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / 'logs'

# 确保日志目录存在
if not LOG_DIR.exists():
    LOG_DIR.mkdir(exist_ok=True)


# ==================== 日志文件路径 ====================
LOG_FILE = LOG_DIR / 'app.log'
ERROR_LOG_FILE = LOG_DIR / 'error.log'


# ==================== 日志管理器 ====================
class LogManager:
    """日志管理器 - 单例模式"""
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
        self.logger.setLevel(get_log_level_from_env())

        # 清除已有的处理器
        if self.logger.handlers:
            self.logger.handlers.clear()

        # 创建普通日志格式化器
        formatter = logging.Formatter(LOG_FORMAT, DATE_FORMAT)
        detailed_formatter = logging.Formatter(DETAILED_ERROR_FORMAT, DATE_FORMAT)

        # 1. 控制台处理器 - 带颜色
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(ColorFormatter(LOG_FORMAT, DATE_FORMAT, use_colors=True))
        self.logger.addHandler(console_handler)

        # 2. 文件处理器 - 按日期滚动保存所有日志
        file_handler = TimedRotatingFileHandler(
            filename=LOG_FILE,
            when='midnight',
            interval=1,
            encoding='utf-8',
            backupCount=30
        )
        file_handler.suffix = "%Y-%m-%d"
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)

        # 3. 错误日志处理器 - 单独记录ERROR及以上级别，保留详细堆栈信息
        error_handler = RotatingFileHandler(
            filename=ERROR_LOG_FILE,
            maxBytes=10 * 1024 * 1024,  # 10MB
            encoding='utf-8',
            backupCount=30
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(detailed_formatter)
        self.logger.addHandler(error_handler)

        # 记录初始化信息
        log_level_name = logging.getLevelName(self.logger.level)
        self.logger.info(f'日志记录器已启动，日志级别: {log_level_name}')
        self.logger.info(f'常规日志文件: {LOG_FILE}')
        self.logger.info(f'错误日志文件: {ERROR_LOG_FILE}')

    def get_logger(self, name: str = None) -> logging.Logger:
        """获取指定模块的日志记录器"""
        if name:
            return logging.getLogger(f'student_management.{name}')
        return self.logger


# 全局日志实例
_log_manager = LogManager()


def get_logger(name: str = None) -> logging.Logger:
    """
    获取日志记录器的便捷函数

    Args:
        name: 模块名称，如 'student', 'teacher', 'ai'

    Returns:
        logging.Logger: 日志记录器实例
    """
    return _log_manager.get_logger(name)


# ==================== 错误追踪装饰器 ====================
def log_error_with_trace(func):
    """
    装饰器：捕获函数执行中的异常，记录详细错误信息到日志

    使用方式:
        @log_error_with_trace
        def some_function():
            ...
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)

        # 获取函数签名信息
        func_sig = f"{func.__module__}.{func.__qualname__}"

        try:
            return func(*args, **kwargs)
        except Exception as e:
            exc_type = type(e).__name__
            exc_message = str(e)
            tb = traceback.format_exc()

            # 构建详细的错误信息
            error_details = f"""
{'='*50}
错误类型: {exc_type}
错误模块: {func_sig}
错误信息: {exc_message}
{'='*50}
完整堆栈跟踪:
{tb}
{'='*50}
"""
            logger.error(error_details)

            # 尝试发送错误邮件
            try:
                from services.email_service import send_error_report
                send_error_report(
                    f"[{exc_type}] {func_sig}: {exc_message}",
                    tb
                )
            except Exception as email_err:
                logger.error(f"发送错误邮件失败: {str(email_err)}")

            raise

    return wrapper


def log_async_error_with_trace(func):
    """
    装饰器：捕获异步函数执行中的异常，记录详细错误信息到日志
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        func_sig = f"{func.__module__}.{func.__qualname__}"

        try:
            return await func(*args, **kwargs)
        except Exception as e:
            exc_type = type(e).__name__
            exc_message = str(e)
            tb = traceback.format_exc()

            error_details = f"""
{'='*50}
错误类型: {exc_type}
错误模块: {func_sig}
错误信息: {exc_message}
{'='*50}
完整堆栈跟踪:
{tb}
{'='*50}
"""
            logger.error(error_details)

            try:
                from services.email_service import send_error_report
                send_error_report(
                    f"[{exc_type}] {func_sig}: {exc_message}",
                    tb
                )
            except Exception as email_err:
                logger.error(f"发送错误邮件失败: {str(email_err)}")

            raise

    return wrapper


# ==================== 请求日志记录器 ====================
class RequestLogger:
    """请求日志记录辅助类"""

    @staticmethod
    def log_request(request_info: dict, response_info: dict = None):
        """
        记录请求日志

        Args:
            request_info: 请求信息字典
            response_info: 响应信息字典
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

    @staticmethod
    def log_error(request_info: dict, error: Exception, extra_info: str = None):
        """
        记录请求错误日志，包含详细的错误堆栈信息

        Args:
            request_info: 请求信息字典
            error: 异常对象
            extra_info: 额外信息
        """
        logger = get_logger('request')

        error_type = type(error).__name__
        error_msg = str(error)
        tb = traceback.format_exc()

        error_details = f"""
{'='*50}
请求错误
{'='*50}
请求方法: {request_info.get('method')}
请求路径: {request_info.get('path')}
客户端IP: {request_info.get('client_ip')}
用户: {request_info.get('user', '匿名')}
错误类型: {error_type}
错误信息: {error_msg}
{extra_info if extra_info else ''}
{'='*50}
完整堆栈跟踪:
{tb}
{'='*50}
"""
        logger.error(error_details)


# ==================== 快捷日志函数 ====================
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


# ==================== 设置日志级别 ====================
def set_log_level(level: str):
    """
    设置日志级别

    Args:
        level: 日志级别字符串 ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL')
    """
    levels = {
        'DEBUG': logging.DEBUG,
        'INFO': logging.INFO,
        'WARNING': logging.WARNING,
        'ERROR': logging.ERROR,
        'CRITICAL': logging.CRITICAL
    }
    if level.upper() in levels:
        _log_manager.logger.setLevel(levels[level.upper()])


# ==================== 导出 ====================
__all__ = [
    'get_logger',
    'log_error_with_trace',
    'log_async_error_with_trace',
    'RequestLogger',
    'set_log_level',
    'debug',
    'info',
    'warning',
    'error',
    'critical'
]
