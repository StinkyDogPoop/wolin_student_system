"""
此文件主要做数据库连接和初始化的操作
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

SQL_URL = "mysql+pymysql://root:123456@localhost/student_management"
# 创建引擎
engine = create_engine(SQL_URL)

# 得到Base基类
Base = declarative_base()

Session_local = sessionmaker(bind=engine)
Base.metadata.create_all(bind=engine)
# 写一个函数专用来造会话
def get_db():
    db = Session_local()
    try:
        yield db
    finally:
        db.close()