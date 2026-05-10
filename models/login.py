from database import Base
from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime


class Login(Base):
    __tablename__ = 'user_info'
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), nullable=False, unique=True)
    password = Column(String(100), nullable=False)
    name = Column(String(20), nullable=False, comment="真实姓名")
    phone = Column(String(50), nullable=False)
    role = Column(String(20), nullable=False, default='student', comment="身份: teacher/student")
    stu_id = Column(Integer, nullable=True, comment="关联的学生ID（可选，不建外键约束）")
    api_key = Column(String(100), nullable=True, comment="API Key")
    failed_login_attempts = Column(Integer, default=0, comment="连续登录失败次数")
    locked_until = Column(DateTime, nullable=True, comment="账户锁定截止时间")
    last_failed_login = Column(DateTime, nullable=True, comment="最近一次登录失败时间")
    create_time = Column(DateTime, default=datetime.now, comment="创建时间")
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    def __repr__(self):
        return f'Login(username={self.username}, role={self.role})'
