from database import Base
from sqlalchemy import Column, Integer,String
class Login(Base):
    __tablename__ = 'user_info'
    id = Column(Integer, primary_key=True, autoincrement=True)
    username=Column(String(50),nullable=False)
    password=Column(String(100),nullable=False)
    phone=Column(String(50),nullable=False)
    def __repr__(self):
        return f'Login(username={self.username}, password={self.password})'
