"""
数据库连接和初始化操作
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

SQL_URL = "mysql+pymysql://root:123456@localhost/student_management"

# 创建引擎
engine = create_engine(SQL_URL)

# 得到Base基类
Base = declarative_base()

SessionLocal = sessionmaker(bind=engine)
Base.metadata.create_all(bind=engine)


def get_db():
    """生成数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
