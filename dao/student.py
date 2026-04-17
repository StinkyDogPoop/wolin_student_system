from models.student import Student
from sqlalchemy import and_, or_, not_, DATETIME
from fastapi import Depends, Query,HTTPException
from models.class_ import ClassInfo
from typing import Optional



# 1.获取学生个人信息的方法 已完成
def get_stu_info(db, stu_id):
    result = db.query(Student). \
        filter(and_(Student.stu_id == stu_id, Student.is_deleted == 0)).first()
    if result:
        return result
    else:
        return "未能找到相关信息"


# 2.增加新学员数据          已完成
# def stu_add(
#         class_id,
#         name,
#         origin,
#         graduate_school,
#         major,
#         enroll_time,
#         graduate_time,
#         education,
#         advisor_id,
#         age,
#         gender,
#         db
# ):
#     try:
#         if age in ("string", "0", "", None):
#             age = None
#         if advisor_id in ("string", "0", "", None):
#             advisor_id = None
#         if enroll_time in ("string", "0", "", None):
#             enroll_time = None
#         if graduate_time in ("string", "0", "", None):
#             graduate_time = None
#         print("肯德基疯狂星期四")
#         new_stu = Student(
#             class_id=class_id
#             , name=name
#             , origin=origin or None
#             , graduate_school=graduate_school or None
#             , major=major or None
#             , enroll_time=enroll_time or None
#             , graduate_time=graduate_time or None
#             , education=education or None
#             , advisor_id=advisor_id or None
#             , age=age or None
#             , gender=gender or None
#             , is_deleted=0
#         )
#         print("V我50")
#         db.add(new_stu)
#         db.commit()
#         db.refresh(new_stu)
#
#     except Exception as e:
#         print(e)
#         db.rollback()
#         return {
#             "Code": 400,
#             "message": "添加失败",
#             "stu_id": None
#         }
#     else:
#         return {
#             "Code": 200,
#             "message": "数据导入完成",
#             "stu_id": new_stu
#         }


# 3.修改学生信息       #已完成
def stu_alter(
        db,
        class_id,
        name,
        origin,
        graduate_school,
        major,
        enroll_time,
        graduate_time,
        education,
        advisor_id,
        age,
        gender,
        stu_id
):

    try:
        if enroll_time in ("string", "0", ""):
            enroll_time = None
        if graduate_time in ("string", "0", ""):
            graduate_time = None

        # 要更新的字段（打开class_id和is_deleted）
        dic = {
            "class_id": class_id or None,  # 打开
            "name": name,
            "origin": origin,
            "graduate_school": graduate_school,
            "major": major,
            "enroll_time": enroll_time,
            "graduate_time": graduate_time,
            "education": education,
            "advisor_id": advisor_id,
            "age": age,
            "gender": gender  # 打开
        }

        result = db.query(Student). \
            filter(and_(Student.stu_id == stu_id, Student.is_deleted == 0)).first()

        if advisor_id == 0:
            dic["advisor_id"] = None
        if not result:
            return {"Code": 400, "message": "学生不存在"}

        for key, value in dic.items():
            if value is not None and value != "" and value != 0:
                setattr(result, key, value)

        db.commit()
        db.refresh(result)

    except :
        raise HTTPException(status_code=400,detail="参数错误")
    else:
        return {"Code": 200, "message": "信息变更完成","data": result}


# 4.逻辑删学生信息 已完成
def stu_del(db, stu_id):
    try:
        print("尝试连接数据库")
        result = db.query(Student). \
            filter(and_(Student.stu_id == stu_id, Student.is_deleted == 0)).first()
        result.is_deleted = 1
        db.commit()

    except:
        return {"Code": 400, "message": "信息删除失败"}
    else:
        return {"Code": 200, "message": "信息删除成功"}


# 5.范围筛选学生信息
def stu_query(
        db,
        class_id,
        name,
        origin,
        graduate_school,
        major,
        enroll_time,
        graduate_time,
        education,
        advisor_id,
        max_age,
        min_age,
        gender,
        is_deleted,
        stu_id,
        page,
        limit
):
    try:

        if is_deleted == 0 or is_deleted is None:
            query = db.query(Student).filter(Student.is_deleted == 0)
        elif is_deleted == 1:
            query = db.query(Student).filter(Student.is_deleted == 1)
        else:
            return {"Code": 200, "message": "未找到学员信息"}

        if enroll_time in ("string", "0", ""):
            enroll_time = None
        if graduate_time in ("string", "0", ""):
            graduate_time = None
        if stu_id:
            result = query.filter(Student.stu_id == stu_id).all()
            if result:
                return {"Code": 200, "message": "已找到学员信息", "total-value": len(result), "如下": result}

            else:
                return {"Code": 200, "message": "未找到学员信息", "total-value": len(result), "如下": result}
        if class_id:
            query = query.filter(Student.class_id == class_id)
        if name:
            query = query.filter(Student.name.like(f"%{name}%"))
        if origin:
            query = query.filter(Student.origin.like(f"%{origin}%"))
        if major:
            query = query.filter(Student.major == major)
        if graduate_school:
            query = query.filter(Student.graduate_school.like(f"%{graduate_school}%"))
        if education:
            query = query.filter(Student.education == education)
        if advisor_id:
            query = query.filter(Student.advisor_id == advisor_id)
        if gender:
            query = query.filter(Student.gender == gender)
        if max_age:
            query = query.filter(Student.age <= max_age)
        if min_age:
            query = query.filter(Student.age >= min_age)
        result = query.offset((page-1)*limit).limit(limit).all()

        if result:
            return {"Code": 200, "message": "已找到学员信息", "total-value": len(result), "如下": result}
        else:
            return {"Code": 200, "message": "未找到符合条件的学员信息", "total-value": len(result), "如下": result}
    except Exception as e:
        print(e)
        return {"Code": 400, "message": "搜索过程中出现错误，请重试"}



#6.学员注册  #制作待定 与茂芯确认
# def stu_reg(user_name,password,stu_id,db):
#     exist_student = db.query(Student).filter(Student.stu_id == stu_id).first()
#     if not exist_student and exist_student.is_deleted != 0:
#         return "注册失败，该学员不存在"
#     exist_repeat_user = db.query(Account).filter(Account.stu_id == stu_id).first()
#     if exist_repeat_user:
#         return "注册失败，该学员信息已注册"
#     exist_user_name=db.query(Account.user_name).filter(Account.user_name==user_name).first()
#     if  exist_user_name:
#         return "注册失败，用户名已存在。"
#     new_user=Account(user_name=user_name,password=password,stu_id=stu_id)
#     try:
#         db.add(new_user)
#         db.commit()
#     except Exception as e:
#         print(e)
#         db.rollback()
#         return "注册时出现错误，请稍后重新尝试"



"""
#7.学员登入  #待定， 与茂芯确认后决定
def stu_login(user_name,password,db):
    user_name_exist=db.query(Account).filter(Account.user_name==user_name).first()
    if user_name_exist and user_name_exist.password==password:
        return f"登入成功，欢迎您{user_name_exist.user_name}"
    else:
        return "账号或者密码有误，请重新尝试"
"""


# 过程代码      #已停用
def stu_add(
    class_id, name, origin, graduate_school, major,
    enroll_time, graduate_time, education, advisor_id, age, gender, db
):
    try:
        # 强制打印所有传入参数（你就能看到到底传了啥）
        print("===== 最终传入的值 =====")
        print(locals())

        # 时间清洗
        def clean_time(v):
            if v in ("", "option", "string", None):
                return None
            return v

        enroll_time = clean_time(enroll_time)
        graduate_time = clean_time(graduate_time)

        new_stu = Student(
            class_id=class_id,
            name=name,
            origin=origin,
            graduate_school=graduate_school,
            major=major,
            enroll_time=enroll_time,
            graduate_time=graduate_time,
            education=education,
            advisor_id=advisor_id,
            age=age,
            gender=gender,
            is_deleted=0
        )

        db.add(new_stu)
        db.commit()
        db.refresh(new_stu)

        print("✅ 添加成功，ID =", new_stu.stu_id)
        return {
            "Code": 200,
            "message": "添加成功",
            "stu_id": new_stu.stu_id
        }

    except Exception as e:
        # 强制打印完整错误
        import traceback
        print("===== 真实错误 =====")
        traceback.print_exc()

        db.rollback()
        return {
            "Code": 400,
            "message": f"失败：{str(e)}",
            "stu_id": None
        }
