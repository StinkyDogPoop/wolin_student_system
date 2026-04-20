from models.score import Score
from models.student import Student
from models.class_ import ClassInfo
from sqlalchemy.orm import Session


def get_score_by_stu_id(db: Session, stu_id: int):
    """根据学生ID查询该学生的所有考试成绩"""
    return db.query(Score).filter(Score.stu_id == stu_id, Score.is_deleted == 0).all()


def create_score(db: Session, stu_id: int, exam_order: int, score_value: float):
    """录入学生考试成绩"""
    score = Score(stu_id=stu_id, exam_order=exam_order, score=score_value)
    db.add(score)
    db.commit()
    return score


def update_score(db: Session, stu_id: int, exam_order: int, score_value: float):
    """修改学生成绩"""
    student_score = db.query(Score).filter(
        Score.stu_id == stu_id, Score.exam_order == exam_order
    ).first()
    if student_score:
        student_score.score = score_value
        db.commit()
    return student_score


def delete_score(db: Session, stu_id: int, exam_order: int):
    """软删除指定场次的成绩"""
    student_score = db.query(Score).filter(
        Score.stu_id == stu_id,
        Score.exam_order == exam_order,
        Score.is_deleted != 1
    ).first()
    if student_score:
        student_score.is_deleted = 1
        db.commit()
    return student_score


def delete_all_scores(db: Session, stu_id: int):
    """软删除学生所有成绩"""
    return db.query(Score).filter(Score.stu_id == stu_id).update({"is_deleted": 1})


def get_all_scores_by_stu_id(db: Session, stu_id: int):
    """查询学生所有成绩（含已删除）"""
    return db.query(Score).filter(Score.stu_id == stu_id).all()
