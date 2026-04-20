from models.student import Student
from models.score import Score
from models.class_ import ClassInfo
from models.employment import Employment
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, and_, not_, func, text


def get_over18_students(db: Session, class_id=None):
    """超过18岁学生统计"""
    if class_id:
        res = db.query(Student).filter(
            Student.class_id == class_id, Student.age > 18, Student.is_deleted == 0
        ).all()
        return res if res else []
    else:
        return db.query(Student).filter(Student.age > 18, Student.is_deleted == 0).all()


def get_count_by_class_gender(db: Session, class_id=None):
    """统计每个班级的人数及男女生人数"""
    if class_id:
        res = db.query(
            Student.class_id,
            func.count(Student.stu_id).label('total_count'),
            func.sum(func.if_(Student.gender == '男', 1, 0)).label('male_count'),
            func.sum(func.if_(Student.gender == '女', 1, 0)).label('female_count')
        ).filter(Student.class_id == class_id, Student.is_deleted == 0).group_by(Student.class_id).first()
    else:
        res = db.query(
            Student.class_id,
            func.count(Student.stu_id).label('total_count'),
            func.sum(func.if_(Student.gender == '男', 1, 0)).label('male_count'),
            func.sum(func.if_(Student.gender == '女', 1, 0)).label('female_count')
        ).group_by(Student.class_id).all()

    if class_id:
        if res:
            return {
                'class_id': res[0],
                '总人数': int(res[1]),
                '男生人数': int(res[2]),
                '女生人数': int(res[3])
            }
        return None
    else:
        return [
            {
                'class_id': a[0],
                '总人数': int(a[1]),
                '男生人数': int(a[2]),
                '女生人数': int(a[3])
            }
            for a in res
        ]


def get_students_all_exams_above(db: Session, num):
    """查询每次考试都高于某分的学生"""
    student_ids = db.query(Score.stu_id).filter(
        Score.is_deleted == 0
    ).group_by(Score.stu_id).having(func.min(Score.score) > num).all()
    ids = [sid[0] for sid in student_ids]
    students = db.query(Student).filter(Student.stu_id.in_(ids)).all()
    result = []
    for stu in students:
        scores = db.query(Score).filter(Score.stu_id == stu.stu_id).all()
        score_list = [{'exam_order': s.exam_order, 'score': s.score} for s in scores]
        result.append({'stu_id': stu.stu_id, 'name': stu.name, 'scores': score_list})
    return result


def get_lower60_students(db: Session, n):
    """查询有n次以上不及格的学生"""
    failed_stu = db.query(
        Student.stu_id, Student.name, Student.class_id
    ).join(Score, Student.stu_id == Score.stu_id).filter(
        Score.score < 60, Score.is_deleted == 0
    ).group_by(Student.stu_id, Student.name, Student.class_id).having(func.count(Score.score) == n).all()

    if not failed_stu:
        return []
    res = []
    for stu in failed_stu:
        fail_score = db.query(Score).filter(Score.stu_id == stu.stu_id, Score.score < 60).all()
        class_name = db.query(ClassInfo.class_name).filter(ClassInfo.class_id == stu.class_id).first()
        res.append({
            'name': stu.name,
            'class_name': class_name.class_name,
            'fail_score': [{'exam_order': score.exam_order, 'score': score.score} for score in fail_score]
        })
    return res


def get_avg_everyscore_by_class(db: Session, order=0):
    """统计每次考试每个班级的平均分"""
    avg_everyscore = db.query(
        Score.exam_order, Student.class_id, ClassInfo.class_name,
        func.avg(Score.score).label('avg_score')
    ).join(Score, Student.stu_id == Score.stu_id).join(
        ClassInfo, ClassInfo.class_id == Student.class_id
    ).group_by(Score.exam_order, Student.class_id, ClassInfo.class_name).order_by(func.avg(Score.score)).all()

    exam_order = db.query(Score.exam_order).group_by(Score.exam_order).all()
    res = []
    if order:
        avg_everyscore = db.query(
            Student.class_id, ClassInfo.class_name, func.avg(Score.score).label('avg_score')
        ).join(Score, Student.stu_id == Score.stu_id).join(
            ClassInfo, ClassInfo.class_id == Student.class_id
        ).filter(Score.exam_order == order, Score.is_deleted == 0).group_by(
            Student.class_id, ClassInfo.class_name
        ).order_by(func.avg(Score.score)).all()
        res.append({
            'exam_order': order,
            'class_info': [{'class_id': a.class_id, 'class_name': a.class_name, 'avg_score': a.avg_score}
                           for a in avg_everyscore]
        })
    else:
        for s in exam_order:
            res.append({
                'exam_order': s.exam_order,
                'class_info': [{'class_id': a.class_id, 'class_name': a.class_name, 'avg_score': a.avg_score}
                               for a in avg_everyscore if a.exam_order == s.exam_order]
            })
    return res


def get_employment_salary_rank(db, rank, ranking):
    """根据就业薪资排序查询"""
    if rank == 'desc':
        if ranking:
            salary_rank = db.query(Employment).order_by(Employment.salary.desc()).offset(0).limit(ranking).all()
        else:
            salary_rank = db.query(Employment).order_by(Employment.salary.desc()).all()
    elif rank == 'asc':
        if ranking:
            salary_rank = db.query(Employment).order_by(Employment.salary.asc()).offset(0).limit(ranking).all()
        else:
            salary_rank = db.query(Employment).order_by(Employment.salary.asc()).all()
    else:
        return None

    employment_ls = []
    for employment in salary_rank:
        result_dict = {
            'stu_id': employment.stu_id,
            'name': employment.student.name if employment.student else None,
            'salary': employment.salary,
            'class_name': employment.student.class_info.class_name if employment.student.class_info else None,
            'head_teacher': employment.student.class_info.head_teacher.name if employment.student.class_info.head_teacher else None,
            'teacher': employment.student.class_info.teacher.name if employment.student.class_info.teacher else None,
            'offer_time': employment.offer_time,
            'company': employment.company
        }
        employment_ls.append(result_dict)
    if employment_ls:
        return employment_ls
    return None


def get_stu_employ_time(db, stu_id, class_id, rank, ranking):
    """统计学生的就业时长"""
    query = db.query(Employment).options(joinedload(Employment.student))
    if stu_id:
        query = query.filter(Employment.stu_id == stu_id)
    if class_id:
        query = query.filter(Employment.student.has(class_id=class_id))

    time_diff = Employment.offer_time - Employment.employ_open_time
    if rank == 'desc':
        query = query.order_by(time_diff.desc())
    else:
        query = query.order_by(time_diff.asc())

    employment_rank = query.all()
    employment_ls = []
    for employment in employment_rank:
        employ_time = (employment.offer_time - employment.employ_open_time).days
        employment_ls.append({
            'stu_id': employment.stu_id,
            'name': employment.student.name if employment.student else None,
            'class_id': employment.student.class_id if employment.student else None,
            'company': employment.company,
            'employ_time': employ_time
        })

    if not employment_ls:
        return []

    employment_ls.sort(key=lambda x: x['employ_time'])
    current_rank = 1
    employment_ls[0]['rank'] = current_rank
    for i in range(1, len(employment_ls)):
        if employment_ls[i]['employ_time'] == employment_ls[i - 1]['employ_time']:
            employment_ls[i]['rank'] = current_rank
        else:
            current_rank = i + 1
            employment_ls[i]['rank'] = current_rank

    if ranking is not None:
        result_ls = [item for item in employment_ls if item['rank'] <= ranking]
        return result_ls
    return employment_ls


def get_class_employment(db, class_id):
    """统计班级平均就业时长"""
    employment_class = None
    avg_employment_class = None
    if class_id:
        time_diff = func.timestampdiff(
            text('DAY'),
            Employment.employ_open_time,
            Employment.offer_time
        ).label('employ_days')

        employment_class = (db.query(Employment)
                            .options(joinedload(Employment.student))
                            .filter(
                                Employment.student.has(class_id=class_id),
                                Employment.employ_open_time.isnot(None),
                                Employment.offer_time.isnot(None)
                            )
                            .first())

        avg_employment_class = (db.query(func.round(func.avg(time_diff), 1))
                                .join(Employment.student)
                                .filter(
                                    Student.class_id == class_id,
                                    Employment.employ_open_time.isnot(None),
                                    Employment.offer_time.isnot(None)
                                )
                                .scalar())

    if employment_class and avg_employment_class is not None:
        result_dict = {
            'class_id': employment_class.student.class_id,
            'class_name': employment_class.student.class_info.class_name,
            'avg_employment_time': avg_employment_class,
            'head_teacher': employment_class.student.class_info.head_teacher.name if employment_class.student.class_info.head_teacher else None,
            'teacher': employment_class.student.class_info.teacher.name if employment_class.student.class_info.teacher else None
        }
        return result_dict
    return None
