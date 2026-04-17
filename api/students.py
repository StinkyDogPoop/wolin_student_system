from fastapi import APIRouter,Depends,Form,Body,Path,Query
from dao.student import get_stu_info,stu_add,stu_del,stu_alter,stu_query#,stu_reg,stu_login
from sqlalchemy.orm import Session
from database import get_db
from typing import Optional
from fastapi.security import HTTPAuthorizationCredentials
from schemas.Token import security
import uvicorn
stu_router=APIRouter()
#1.获取学生个人信息的接口
#获取特定学生信息
@stu_router.get("/{stu_id}",summary='学生ID查询')   #已完成
def get_student_info(stu_id:int=Path(...,description='学生ID')
                     ,db : Session = Depends(get_db),token: HTTPAuthorizationCredentials = Depends(security)):
    real_token = token.credentials
    return {'code':200,'message':'查找成功','data':get_stu_info(db, stu_id)}


@stu_router.post("/stu_add",summary='学生添加')
def student_add(
    class_id: int = Form(..., description="班级编号")
    ,name: str = Form(..., description="学生姓名")
    ,origin: Optional[str] = Form('', description="籍贯")
    ,graduate_school: Optional[str] = Form('', description="毕业院校")
    ,major: Optional[str] = Form('', description="专业")
    ,enroll_time: Optional[str] = Form(None, description="入学时间")
    ,graduate_time: Optional[str] = Form(None, description="毕业时间")
    ,education: Optional[str] = Form('', description="学历")
    ,advisor_id: Optional[int] = Form(..., description="顾问ID")
    ,age: Optional[int] = Form(None, description="年龄")
    ,gender: Optional[str] = Form(None, pattern="^$|^[男女]$", description="性别")
    ,db: Session = Depends(get_db)
    ,token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    return stu_add(
        class_id=class_id
        ,name=name
        ,origin=origin
        ,graduate_school=graduate_school
        ,major=major
        ,enroll_time=enroll_time
        ,graduate_time=graduate_time
        ,education=education
        ,advisor_id=advisor_id
        ,age=age
        ,gender=gender
        ,db=db
    )
"""
# def student_add(student_info : stu_info_add,db: Session = Depends(get_db)):
#     return stu_add(
#         class_id=student_info.class_id
#         ,name=student_info.name
#         ,origin=student_info.origin
#         ,graduate_school=student_info.graduate_school
#         ,major=student_info.major
#         ,enroll_time=student_info.enroll_time
#         ,graduate_time=student_info.graduate_time
#         ,education=student_info.education
#         ,advisor_id=student_info.advisor_id
#         ,db=db
#     )
"""
@stu_router.put("/stu_update",summary='学生修改')  #已完成
def student_alter(
    stu_id: int=Form(..., description='学生ID')
    # 所有字段都设为可选，不传就不修改
    ,class_id: int = Form(None, description="班级编号")
    ,name: str = Form('', description="学生姓名")
    ,origin: str = Form('', description="籍贯")
    ,graduate_school: str = Form('', description="毕业院校")
    ,major: str = Form('', description="专业")
    ,enroll_time: str = Form('',description="入学时间")
    ,graduate_time: str = Form('', description="毕业时间")
    ,education: str = Form('', description="学历")
    ,advisor_id: Optional[int] = Form(None, description="顾问ID")
    ,age: int = Form(None, description="年龄")
    ,gender: str = Form('', pattern ="^$|^[男女]$", description="性别")
    ,db: Session = Depends(get_db)
    ,token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    if enroll_time in ("string", "0", ""):
        enroll_time = None
    if graduate_time in ("string", "0", ""):
        graduate_time = None

    return stu_alter(
        db=db
        ,class_id=class_id
        ,name=name
        ,origin=origin
        ,graduate_school=graduate_school
        ,major=major
        ,enroll_time=enroll_time
        ,graduate_time=graduate_time
        ,education=education
        ,advisor_id=advisor_id
        ,age=age
        ,gender=gender
        ,stu_id=stu_id
    )
@stu_router.delete("/stu_del",summary='学生删除')   #已完成
def student_del(stu_id:int=Query(...,description='学生ID'),
                db : Session = Depends(get_db),token: HTTPAuthorizationCredentials = Depends(security)):
    real_token = token.credentials
    return stu_del(db, stu_id)

# @stu_router.get("/api/students/stu_query")
# def get_stu_query(
#
# ):

#5.多条件筛选学生数据
@stu_router.post("/stu_query",summary='多条件查询学生')
def student_query(

    stu_id: int = Form(None, description="学生编号"),
    class_id: int = Form(None, description="班级编号"),  # 改为 None
    name: str = Form('', description="学生姓名"),
    origin: str = Form('', description="籍贯"),
    graduate_school: str = Form('', description="毕业院校"),
    major: str = Form('', description="专业"),
    enroll_time: str = Form('', description="入学时间"),
    graduate_time: str = Form('', description="毕业时间"),
    education: str = Form('', description="学历"),
    advisor_id: int = Form(None, description="顾问ID"),
    max_age: int = Form(120, description="最大年龄"),
    min_age: int = Form(0, description="最小年龄"),
    gender: str = Form('', pattern="^$|^[男女]$",description="性别"),
    is_deleted: int = Form(0, description="是否删除,0:已删除,1:未删除"),  # 改为 None
    page: int = Form(1, description="页码"),
    limit: int = Form(10, description="每页数量"),
    db: Session = Depends(get_db),
    token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials

    if enroll_time in ("string", "0", ""):
        enroll_time = None
    if graduate_time in ("string", "0", ""):
        graduate_time = None

    return stu_query(
        db=db,

        class_id=class_id,
        name=name,
        origin=origin,
        graduate_school=graduate_school,
        major=major,
        enroll_time=enroll_time,
        graduate_time=graduate_time,
        education=education,
        advisor_id=advisor_id,
        max_age=max_age,
        min_age=min_age,
        gender=gender,
        is_deleted=is_deleted,
        stu_id=stu_id,
        page=page,
        limit=limit,
    )

#6.注册接口
#与添加接口的区别
#需要额外增加一组用户名与密码作为参数，并且将用户名，密码，与用户ID生成到一个账号存储表amount（用户名字段设置唯一字段）用户ID设置外键连接主表student

# @stu_router.post("/api/students/stu_reg")   #注册接口待定  与茂芯确认是否制作
# def student_reg(user_name,password,stu_id,db : Session = Depends(get_db)):
#     return stu_reg(user_name,password,stu_id,db)

#7.登入接口
#登入时首先，判断用户名是否存在于amount表中，若存在，判断密码是否与用户名密码一致
"""
@stu_router.post("/api/students/stu_login")   #登入接口待定  与茂芯确认是否制作
def student_login(user_name,password,db : Session = Depends(get_db)):
    return stu_login(user_name,password,db)
"""

#8.为登入接口赋予相关权限  #特别重点 涉及多个模块之间的互动功能，根据小组各板块进度已经衔接难度确认是否制作



# @stu_router.post("/api/students/stu_add")
# def student_add(
#     class_id: str = Form(...),
#     name: str = Form(...),
#     origin: str = Form(''),
#     graduate_school: str = Form(''),
#     major: str = Form(''),
#     enroll_time: str = Form(''),
#     graduate_time: str = Form(''),
#     education: str = Form(''),
#     advisor_id: str = Form(''),
#     age: str = Form(''),
#     gender: str = Form(''),
#     db: Session = Depends(get_db)
# ):
#     # 清洗函数：空字符串/无效值全部转 None
#     def clean(value):
#         if value in ("", "None", "null", "option", "string", "0"):
#             return None
#         return value
#
#     def clean_int(value):
#         value = clean(value)
#         if value is None:
#             return None
#         try:
#             return int(value)
#         except:
#             return None
#
#     # 清洗所有数字字段
#     class_id = clean_int(class_id)
#     advisor_id = clean_int(advisor_id)
#     age = clean_int(age)
#
#     # 调用函数
#     return stu_add(
#         class_id=class_id,
#         name=name,
#         origin=origin,
#         graduate_school=graduate_school,
#         major=major,
#         enroll_time=enroll_time,
#         graduate_time=graduate_time,
#         education=education,
#         advisor_id=advisor_id,
#         age=age,
#         gender=gender,
#         db=db
#     )