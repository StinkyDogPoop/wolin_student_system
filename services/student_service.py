from repositories.student_repository import (
    get_student_by_id, create_student, update_student,
    delete_student, query_students
)
from models.student import Student
from fastapi import HTTPException
from utils.logger import get_logger

logger = get_logger(__name__)


def get_stu_info(db, stu_id):
    """获取学生个人信息"""
    result = get_student_by_id(db, stu_id)
    if result:
        return result
    return "未能找到相关信息"


def stu_add(class_id, name, origin, graduate_school, major,
            enroll_time, graduate_time, education, advisor_id,
            age, gender, db):
    """添加学生"""
    try:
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
        result = create_student(db, new_stu)
        return {
            "code": 200,
            "message": "添加成功",
            "stu_id": result.stu_id
        }
    except Exception as e:
        db.rollback()
        return {
            "code": 400,
            "message": f"失败：{str(e)}",
            "stu_id": None
        }


def stu_alter(db, class_id, name, origin, graduate_school, major,
              enroll_time, graduate_time, education, advisor_id,
              age, gender, stu_id):
    """修改学生信息"""
    try:
        if enroll_time in ("string", "0", ""):
            enroll_time = None
        if graduate_time in ("string", "0", ""):
            graduate_time = None

        dic = {
            "class_id": class_id or None,
            "name": name,
            "origin": origin,
            "graduate_school": graduate_school,
            "major": major,
            "enroll_time": enroll_time,
            "graduate_time": graduate_time,
            "education": education,
            "advisor_id": advisor_id,
            "age": age,
            "gender": gender
        }

        if advisor_id == 0:
            dic["advisor_id"] = None

        result = update_student(db, stu_id, dic)
        if not result:
            return {"code": 400, "message": "学生不存在"}
        return {"code": 200, "message": "信息变更完成", "data": result}
    except Exception:
        raise HTTPException(status_code=400, detail="参数错误")


def stu_del(db, stu_id):
    """逻辑删除学生"""
    result = delete_student(db, stu_id)
    if result:
        return {"code": 200, "message": "信息删除成功"}
    return {"code": 400, "message": "信息删除失败"}


def stu_query(db, class_id, name, origin, graduate_school, major,
              enroll_time, graduate_time, education, advisor_id,
              max_age, min_age, gender, is_deleted, stu_id, page, limit):
    """多条件筛选学生信息"""
    try:
        if enroll_time in ("string", "0", ""):
            enroll_time = None
        if graduate_time in ("string", "0", ""):
            graduate_time = None

        filters = {
            'class_id': class_id,
            'name': name,
            'origin': origin,
            'graduate_school': graduate_school,
            'major': major,
            'enroll_time': enroll_time,
            'graduate_time': graduate_time,
            'education': education,
            'advisor_id': advisor_id,
            'max_age': max_age,
            'min_age': min_age,
            'gender': gender,
            'is_deleted': is_deleted,
            'stu_id': stu_id,
        }
        result = query_students(db, filters, page, limit)
        if result:
            return {"code": 200, "message": "已找到学员信息", "total-value": len(result), "如下": result}
        return {"code": 200, "message": "未找到符合条件的学员信息", "total-value": len(result), "如下": result}
    except Exception as e:
        logger.error(f'学生查询错误：{e}')
        return {"code": 400, "message": "搜索过程中出现错误，请重试"}
