# from fastapi import APIRouter, Depends, HTTPException, status
# from sqlalchemy.orm import Session
# from database import get_db
# from models.account import Account
# from schemas.middleware import create_access_token
# from pydantic import BaseModel
#
# auth_router = APIRouter(prefix='/api/auth', tags=["认证模块"])
#
# class UserRegister(BaseModel):
#     username: str
#     password: str
#
# class UserLogin(BaseModel):
#     username: str
#     password: str
#
# @auth_router.post("/register")
# def register(user: UserRegister, db: Session = Depends(get_db)):
#     # 检查用户名是否已存在
#     existing_user = db.query(Account).filter(Account.username == user.username).first()
#     if existing_user:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail="Username already registered"
#         )
#
#     # 创建新用户
#     new_user = Account(
#         username=user.username,
#         password=user.password  # 注意：实际应用中应该对密码进行哈希处理
#     )
#     db.add(new_user)
#     db.commit()
#     db.refresh(new_user)
#
#     return {"message": "User registered successfully"}
#
# @auth_router.post("/login")
# def login(user: UserLogin, db: Session = Depends(get_db)):
#     # 检查用户是否存在
#     db_user = db.query(Account).filter(Account.username == user.username).first()
#     if not db_user:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Incorrect username or password",
#             headers={"WWW-Authenticate": "Bearer"},
#         )
#
#     # 检查密码是否正确
#     if db_user.password != user.password:  # 注意：实际应用中应该对密码进行哈希处理后再比较
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Incorrect username or password",
#             headers={"WWW-Authenticate": "Bearer"},
#         )
#
#     # 创建访问令牌
#     access_token = create_access_token(data={"sub": db_user.username})
#
#     return {"access_token": access_token, "token_type": "bearer"}
