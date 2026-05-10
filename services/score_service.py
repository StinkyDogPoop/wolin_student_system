from repositories.score_repository import (
    get_score_by_stu_id, create_score, update_score,
    delete_score, delete_all_scores, get_all_scores_by_stu_id
)


def get_score(db, stu_id: int):
    """根据学生ID查询该学生的所有考试成绩"""
    try:
        student_score = get_score_by_stu_id(db, stu_id)
        if student_score:
            student_information = student_score[0].student
            student_exam = [{'id': exam.id, 'exam_order': exam.exam_order, 'score': exam.score} for exam in student_score]
            score_values = [s.get('score') for s in student_exam]
            avg_score = sum(score_values) / len(score_values)
            max_score = max(score_values)
            min_score = min(score_values)
            return [{
                'id': exam['id'],
                'stu_id': student_information.stu_id,
                'name': student_information.name,
                'exam_order': exam['exam_order'],
                'score': exam['score'],
                'avg_score': avg_score,
                'max_score': max_score,
                'min_score': min_score,
            } for exam in student_exam]
    except Exception as e:
        print(f"学生成绩查询异常: {e}")
        db.rollback()
        return None
    finally:
        db.close()


def score_registration(db, sco):
    """录入学生考试成绩"""
    score = create_score(db, sco.stu_id, sco.exam_order, sco.score)
    if score:
        return [{'id': score.id, 'stu_id': score.stu_id, 'exam_order': score.exam_order, 'score': score.score}]
    return None


def score_update(db, sco):
    """修改学生成绩"""
    try:
        result = update_score(db, sco.stu_id, sco.exam_order, sco.score)
        if result:
            return [{'id': result.id, 'stu_id': result.stu_id, 'exam_order': result.exam_order, 'score': result.score}]
    except Exception as e:
        print(f"成绩更新异常: {e}")
        db.rollback()
        return None
    finally:
        db.close()


def score_delete(db, stu_id, exam_order):
    """软删除学生成绩"""
    try:
        if exam_order != 0:
            student_score = delete_score(db, stu_id, exam_order)
            if student_score:
                return [{'id': student_score.id, 'stu_id': student_score.stu_id, 'exam_order': student_score.exam_order, 'score': student_score.score}]
        elif exam_order == 0:
            student_cnt = delete_all_scores(db, stu_id)
            db.commit()
            if student_cnt:
                student_score = get_all_scores_by_stu_id(db, stu_id)
                ls = [{'exam_order': s.exam_order, 'score': s.score} for s in student_score]
                return [{'stu_id': student_score[0].stu_id, 'score': ls}]
    except Exception as e:
        print(f"学生成绩删除异常: {e}")
        db.rollback()
        return None
    finally:
        db.close()
