from repositories.teacher_repository import (
    check_teacher_exists, check_phone_exists,
    check_bound_as_teacher, check_bound_as_head_teacher,
    check_bound_as_advisor, get_teachers, create_teacher,
    get_teacher_by_id, update_teacher, delete_teacher
)


def check_teacher_bound_to_class(db, teacher_id):
    """检查老师是否绑定班级（授课老师或班主任）"""
    as_teacher = check_bound_as_teacher(db, teacher_id)
    as_head_teacher = check_bound_as_head_teacher(db, teacher_id)
    return as_teacher or as_head_teacher


def check_teacher_bound_to_student(db, teacher_id):
    """检查老师是否绑定学生（咨询顾问）"""
    return check_bound_as_advisor(db, teacher_id)


def check_teacher_can_change_position(db, teacher_id):
    """检查老师是否可以修改职位"""
    as_teacher = check_bound_as_teacher(db, teacher_id)
    if as_teacher:
        return False, "已经绑定班级（授课老师），无法修改职位"

    as_head_teacher = check_bound_as_head_teacher(db, teacher_id)
    if as_head_teacher:
        return False, "已经绑定班级（班主任），无法修改职位"

    as_advisor = check_bound_as_advisor(db, teacher_id)
    if as_advisor:
        return False, "已经绑定学生（咨询顾问），无法修改职位"

    return True, ""
