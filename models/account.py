from sqlalchemy import Column, Integer, String, DATETIME
from database import Base

class Account(Base):
    __tablename__="account"
    id = Column(Integer, primary_key = True, autoincrement=True , comment="账户ID")
    username = Column(String(50), nullable = False, unique=True , comment="用户名")
    password = Column(String(255), nullable = False , comment="密码")
    create_time = Column(DATETIME, default=None , comment="创建时间")
    update_time = Column(DATETIME, default=None , comment="更新时间")
    def __repr__(self):
        return f"用户名 : {self.username}"
