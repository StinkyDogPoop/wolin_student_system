from models.student import Student
from models.score import Score
from models.class_ import ClassInfo
from models.employment import Employment
# from models.score import Score
# from models.teacher import Teacher
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_,not_,func,text
from sqlalchemy.orm import joinedload


# 超过18岁学生统计
def get_over18_students(db:Session,class_id=None):
    if class_id:
        res=db.query(Student).filter(Student.class_id == class_id, Student.age > 18, Student.is_deleted == 0).all()
        if res:
            return res
        else:
            return []
    else:
        res=db.query(Student).filter(Student.age > 18,Student.is_deleted == 0).all()
        return res

#统计每个班级的⼈数以及男⽣⼥⽣的⼈数
def get_count_by_class_gender(db:Session,class_id=None):
    if class_id:
        res= db.query(
            Student.class_id,  # 班级ID
            func.count(Student.stu_id).label('total_count'),  # 使用COUNT统计总人数
            func.sum(func.if_(Student.gender == '男', 1, 0)).label('male_count'),  # 条件求和：性别为男则计1，否则计0
            func.sum(func.if_(Student.gender == '女', 1, 0)).label('female_count')  # 条件求和：性别为女则计1，否则计0
        ).filter(Student.class_id == class_id, Student.is_deleted == 0).group_by(Student.class_id).first()  # 按班级分组，取第一条记录
    else:
        # 否则统计所有班级的性别分布
        res = db.query(
            Student.class_id,
            func.count(Student.stu_id).label('total_count'),
            func.sum(func.if_(Student.gender == '男', 1, 0)).label('male_count'),
            func.sum(func.if_(Student.gender == '女', 1, 0)).label('female_count')
        ).group_by(Student.class_id).all()  # 按班级分组，获取所有记录
    if class_id:
        if res:# 将查询结果转换为字典格式返回
            return {
                'class_id': res[0],
                '总人数': int(res[1]),
                '男生人数': int(res[2]),
                '女生人数': int(res[3])
            }
        return None # 如果没有数据，返回None
    else:# 如果查询的是所有班级，返回列表格式的字典
        return [
            {
                'class_id': a[0],
                '总人数': int(a[1]),
                '男生人数': int(a[2]),
                '女生人数': int(a[3])
            }
            for a in res
        ]
# 查询每次考试都高于80分以上的学生id学生姓名，成绩
def get_students_all_exams_above(db:Session,num):
    # 找出所有考试分数都大于num的学生ID
    student_ids = db.query(Score.stu_id).filter(Score.is_deleted == 0).group_by(Score.stu_id).having(func.min(Score.score) > num).all()
    #确保该学生的最低分也大于num，即所有考试都达标
    # 提取学生ID列表
    ids = [sid[0] for sid in student_ids]
    # 根据学生ID列表,查询这些学生的详细信息
    students = db.query(Student).filter(Student.stu_id.in_(ids)).all()
    result = []
    for stu in students:
        # 获取该学生的所有成绩
        scores = db.query(Score).filter(Score.stu_id == stu.stu_id).all()
        # 组装该学生的所有考试成绩列表
        score_list = [
            {
                'exam_order': s.exam_order,
                'score': s.score
            }
            for s in scores# 遍历该学生的所有成绩记录
        ]
        result.append({
            'stu_id': stu.stu_id,
            'name': stu.name,
            'scores': score_list
        })
    return result

# 查询有n以上不及格的学⽣的姓名，班级名字和不及格成绩
def get_lower60_students(db:Session,n):
    failed_stu = db.query(Student.stu_id,Student.name,Student.class_id).join(Score, Student.stu_id == Score.stu_id).filter(
        Score.score < 60,Score.is_deleted==0).group_by(Student.stu_id,Student.name,Student.class_id).having(func.count(Score.score) == n).all()
    #筛选出不及格次数恰好为n次的学生
    if not failed_stu:
        return []
    res=[]
    for stu in failed_stu:# 查询该学生的所有不及格成绩记录
        fail_score=db.query(Score).filter(Score.stu_id==stu.stu_id,Score.score<60) .all()
        class_name=db.query(ClassInfo.class_name).filter(ClassInfo.class_id==stu.class_id).first()# 根据班级ID查询班级名称
        res.append({   # 组装学生信息
            'name': stu.name,
            'class_name': class_name.class_name,
            'fail_score': [
                {
                    'exam_order': score.exam_order,
                    'score': score.score
                }
                for score in fail_score# 遍历所有不及格记录
            ]
        })
    return res


#统计每次考试每个班级的平均分，按照从⾼到低排序
def get_avg_everyscore_by_class(db:Session,order=0):#统计每次考试每个班级的平均分，支持查询指定考试次序或所有考试
    avg_everyscore=db.query(Score.exam_order,Student.class_id,ClassInfo.class_name,func.avg(Score.score).label('avg_score')).join(
        Score, Student.stu_id == Score.stu_id).join(ClassInfo,ClassInfo.class_id == Student.class_id).group_by(Score.exam_order,Student.class_id,ClassInfo.class_name).order_by(func.avg(Score.score)).all()
    # 第一次查询：获取所有考试、所有班级的平均分（用于后续else分支的数据匹配）
    exam_order=db.query(Score.exam_order).group_by(Score.exam_order).all()
    # 查询所有不重复的考试次序
    res=[]
    if order: # 如果指定了考试次序，只查询该次考试的班级平均分
        avg_everyscore = db.query( Student.class_id,ClassInfo.class_name, func.avg(Score.score).label('avg_score')).join(
            Score, Student.stu_id == Score.stu_id).join(ClassInfo,ClassInfo.class_id == Student.class_id).filter(Score.exam_order == order,Score.is_deleted==0).group_by(Student.class_id,ClassInfo.class_name).order_by(
            func.avg(Score.score)).all()
        res.append({
            'exam_order': order,
            'class_info': [{'class_id': a.class_id, 'class_name': a.class_name, 'avg_score': a.avg_score}
                           for a in avg_everyscore]}
        )
    else:# 如果没有指定考试次序，返回所有考试的班级平均分
        for s in exam_order:
            res.append({
                'exam_order': s.exam_order,
                'class_info':[{'class_id':a.class_id,'class_name':a.class_name,'avg_score':a.avg_score}
                              for a in avg_everyscore if a.exam_order==s.exam_order]# 筛选当前考试次序的班级数据

                }
            )
    return res



#根据就业薪资查询
def employment_information(db, rank, ranking):
    """
    根据薪资排序方式，查询就业薪资排名信息（支持截取前N条）
    :param db: 数据库会话对象
    :param rank: 排序方式 desc降序 / asc升序（按薪资排序）
    :param ranking: 截取前N条数据，为0则查询全部数据
    :return: 学生就业薪资信息列表，无数据/异常则返回None
    """
    try:
        # 判断排序方式：desc 薪资从高到低 降序
        if rank == 'desc':
            # 如果 ranking 不等于0，截取前 ranking 条数据
            if ranking != 0:
                salary_rank = db.query(Employment).order_by(Employment.salary.desc()).offset(0).limit(ranking).all()
            # 如果 ranking 等于0，不截取，返回所有数据
            else:
                salary_rank = db.query(Employment).order_by(Employment.salary.desc()).all()

        # 判断排序方式：asc 薪资从低到高 升序
        elif rank == 'asc':
            if ranking != 0:
                salary_rank = db.query(Employment).order_by(Employment.salary.asc()).offset(0).limit(ranking).all()
            else:
                salary_rank = db.query(Employment).order_by(Employment.salary.asc()).all()

        # 既不是desc也不是asc，直接返回None
        else:
            return None

        # 定义空列表，用于存放组装后的就业信息
        employment_ls = []

        # 遍历查询到的就业数据对象
        for employment in salary_rank:
            # 组装单条就业信息字典
            # 通过关联关系获取：就业表 → 班级信息 → 班主任/任课老师
            result_dict = {
                'stu_id':employment.stu_id,
                'name': employment.student.name if employment.student else None ,  # 学生姓名
                'salary': employment.salary,  # 就业薪资
                'class_name': employment.student.class_info.class_name if employment.student.class_info else None,  # 班级名称
                'head_teacher': employment.student.class_info.head_teacher.name if employment.student.class_info.head_teacher else None,  # 班主任姓名
                'teacher':  employment.student.class_info.teacher.name if employment.student.class_info.teacher else None,  # 任课老师姓名
                'offer_time': employment.offer_time,  # offer发放时间
                'company': employment.company  # 就业公司
            }
            # 将单条数据加入结果列表
            employment_ls.append(result_dict)

        # 如果结果列表有数据，返回列表；否则会走到异常/返回None
        if employment_ls:
            return employment_ls

    # 捕获所有异常，打印错误信息，数据库事务回滚
    except Exception as e:
        print(f"就业信息查询异常: {e}")
        db.rollback()
        return None

    # 无论是否异常，最终都会关闭数据库连接
    finally:
        db.close()

# 统计学生的就业时长（offer 下发时间 - 就业开放时间）
def stu_employ_time(db, stu_id, class_id, rank, ranking):
    """
    学生就业时长查询 + 排序 + 并列排名 + 筛选接口
    :param db: 数据库会话对象
    :param stu_id: 学生ID（可选）
    :param class_id: 班级ID（可选）
    :param rank: 排序方式 desc降序 / asc升序
    :param ranking: 取前几名（如 10 → 取前10名，支持并列）
    :return: 学生就业信息列表 / 空列表 / None（异常）
    """
    try:
        # 1. 构建基础查询：查询就业表，并一次性关联加载对应的学生信息
        query = db.query(Employment).options(joinedload(Employment.student))

            # 2. 动态条件1：如果传入学生ID，则只查询该学生
        if stu_id:
            query = query.filter(Employment.stu_id == stu_id)

            # 3. 动态条件2：如果传入班级ID，则只查询该班级的学生就业数据
        if class_id:
            query = query.filter(Employment.student.has(class_id=class_id))

            # 4. 计算就业时长 = 录用时间 - 招聘开始时间
        time_diff = Employment.offer_time - Employment.employ_open_time

            # 5. 根据排序参数，设置升序/降序
        if rank == 'desc':
                # 降序：就业时间越长越靠前
            query = query.order_by(time_diff.desc())
        else:
                # 升序：就业时间越短越靠前
            query = query.order_by(time_diff.asc())

            # 6. 执行数据库查询，获取所有符合条件的就业记录
        employment_rank = query.all()

        employment_ls = []
            # 7. 遍历查询结果，组装成需要的字典格式
        for employment in employment_rank:
                # 计算就业时长（天数）
            employ_time = (employment.offer_time - employment.employ_open_time).days
                # 组装每条学生就业信息
            employment_ls.append({
                    'stu_id': employment.stu_id,  # 学生ID
                    'name': employment.student.name if employment.student else None,  # 学生姓名
                    'class_id': employment.student.class_id if employment.student else None,  # 班级ID
                    'company': employment.company,  # 就业公司
                    'employ_time': employ_time  # 就业时长（天）
                })

            # 8. 如果没有查询到数据，直接返回空列表
        if not employment_ls:
            return []

            # 9. 按就业时长从小到大排序（用于排名）
        employment_ls.sort(key=lambda x: x['employ_time'])

            # 10. 开始生成并列排名（相同天数名次相同）
        current_rank = 1  # 初始名次
        employment_ls[0]['rank'] = current_rank  # 第一条数据默认第1名

            # 11. 从第二条开始循环生成排名
        for i in range(1, len(employment_ls)):
                # 如果当前学生和上一个学生就业天数相同 → 并列排名
            if employment_ls[i]['employ_time'] == employment_ls[i-1]['employ_time']:
                employment_ls[i]['rank'] = current_rank
            else:
                    # 就业天数不同 → 名次更新为当前位置（i+1）
                current_rank = i + 1
                employment_ls[i]['rank'] = current_rank

            # 12. 如果传入了ranking，只返回前N名的数据
        if ranking is not None:
            result_ls = [item for item in employment_ls if item['rank'] <= ranking]
            return result_ls

            # 13. 没有传ranking则返回全部数据
        return employment_ls

    # 异常处理：数据库出错时打印错误信息并回滚事务
    except Exception as e:
        print(f"就业时长信息查询异常: {e}")
        db.rollback()
        return None

#统计班级结业时常平均值
def class_employment(db, class_id):
    """
    根据班级ID查询该班级的平均就业时长及相关讲师、班主任信息
    :param db: 数据库会话对象
    :param class_id: 班级ID（用于筛选对应班级）
    :return: 包含班级ID、班级名称、平均就业时长、班主任、讲师的字典，无数据返回None
    """
    try:
        employment_class = None
        avg_employment_class = None
        # 判断：如果传入了有效的班级ID，才执行查询
        if class_id:
            # 计算【就业开放时间 → 录用通知时间】的天数差，别名为 employ_days
            time_diff = func.timestampdiff(
                text('DAY'),          # 时间单位：天
                Employment.employ_open_time,  # 起始：就业开放时间
                Employment.offer_time        # 结束：发放录用通知时间
            ).label('employ_days')

            # 1. 查询该班级的第一条有效就业数据
            # 有效条件：班级匹配 + 两个时间字段都不为空
            employment_class = (db.query(Employment)
                                .options(joinedload(Employment.student))  # 联表加载学生信息
                                .filter(
                                    Employment.student.has(class_id=class_id),  # 学生所在班级 = 传入的班级ID
                                    Employment.employ_open_time.isnot(None),    # 就业开放时间不为空
                                    Employment.offer_time.isnot(None)          # 录用通知时间不为空
                                )
                                .first())  # 只取第一条（用于拿班级、老师关联数据）

            # 2. 计算该班级所有有效就业数据的【平均就业天数】，保留1位小数
            avg_employment_class = (db.query(func.round(func.avg(time_diff), 1))
                                    .join(Employment.student)  # 关联学生表
                                    .filter(
                                        Student.class_id == class_id,  # 按班级ID筛选
                                        Employment.employ_open_time.isnot(None),
                                        Employment.offer_time.isnot(None)
                                    )
                                    .scalar())  # scalar()：只返回单个数值（平均值）

        # 判断：是否成功查询到 就业数据 + 平均时长
        if employment_class and avg_employment_class is not None:
            # 从查询结果中取出 班级、班主任、讲师 信息
            result_dict = {
                'class_id': employment_class.student.class_id,  # 班级ID
                'class_name': employment_class.student.class_info.class_name,  # 班级名称
                'avg_employment_time': avg_employment_class,  # 平均就业时长（天）
                # 班主任姓名（从班级→班主任关联对象获取）
                'head_teacher': employment_class.student.class_info.head_teacher.name if employment_class.student.class_info.head_teacher else None,
                # 主讲讲师姓名（从班级→讲师关联对象获取）
                'teacher': employment_class.student.class_info.teacher.name if employment_class.student.class_info.teacher else None
            }
            return result_dict
        else:
            # 无有效就业数据时，返回 None
            return None

    # 异常捕获：数据库报错、关联关系错误等
    except Exception as e:
        print(f"班级就业信息查询异常: {e}")
        db.rollback()  # 事务回滚
        return None



