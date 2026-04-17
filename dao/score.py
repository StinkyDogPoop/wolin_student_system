from models.score import Score
from models.student import Student
from models.class_ import ClassInfo
#通过id查询学生成绩
def get_score(db, stu_id: int):
    """
    根据学生ID查询该学生的所有考试成绩、个人信息及成绩统计（平均分、最高分、最低分）
    :param db: 数据库会话对象
    :param stu_id: 学生ID（整型）
    :return: 包含学生信息+所有考试成绩+统计数据的列表，无数据/异常返回空列表
    """
    try:
        # 1. 根据学生ID查询该学生**未删除**的所有考试成绩，返回成绩对象列表
        student_score = db.query(Score).filter(Score.stu_id == stu_id, Score.is_deleted == 0).all()

        # 2. 判断是否查询到成绩数据
        if student_score:
            # 3. 从第一条成绩对象中，通过关联关系获取学生的基本信息
            student_information = student_score[0].student

            # 4. 遍历所有成绩对象，组装每次考试的成绩字典
            student_exam = []
            for exam in student_score:
                # 组装单场考试信息：考试序号 + 考试分数
                exam_dict = {'exam_order': exam.exam_order, 'score': exam.score}
                student_exam.append(exam_dict)

            # 5. 提取所有分数，用于计算统计数据
            score = []
            for s in student_exam:
                score.append(s.get('score'))  # 把分数单独存入列表

            # 6. 计算成绩统计：平均分、最高分、最低分
            avg_score = sum(score) / len(score)  # 平均分 = 总分 / 考试次数
            max_score = max(score)  # 最高分
            min_score = min(score)  # 最低分

            # 7. 组装最终返回数据：学生信息 + 所有考试成绩 + 成绩统计
            student_score_ls = [{
                'stu_id': student_information.stu_id,  # 学生ID
                'stu_name': student_information.name,  # 学生姓名
                'stu_score': student_exam,  # 所有考试成绩列表
                'avg_score': avg_score,  # 平均成绩
                'max_score': max_score,  # 最高成绩
                'min_score': min_score  # 最低成绩
            }]

            # 返回最终组装好的学生成绩信息
            return student_score_ls

    # 异常捕获：打印异常信息，数据库事务回滚
    except Exception as e:
        print(f"学生成绩查询异常: {e}")
        db.rollback()
        return None  # 异常返回空列表

    # 无论是否异常，最终都会关闭数据库连接
    finally:
        db.close()
#录入学生考试成绩
def score_registration(db, sco):
    """
    学生成绩录入函数：将学生考试成绩保存到数据库
    :param db: 数据库会话对象
    :param sco: 成绩数据对象（包含stu_id、exam_order、score字段）
    :return: 录入成功返回成绩信息列表，失败返回None
    """
    # 1. 创建Score数据库模型对象，封装要录入的成绩数据
    score = Score(stu_id=sco.stu_id,  # 学生ID
                  exam_order=sco.exam_order,  # 考试序号
                  score=sco.score)  # 考试分数

    try:
        # 2. 将成绩对象添加到数据库会话
        db.add(score)
        # 3. 提交事务，真正把数据写入数据库
        db.commit()

        # 4. 录入成功，返回封装好的成绩信息
        return [{'stu_id': score.stu_id,
                 'exam_order': score.exam_order,
                 'score': score.score}]

    # 异常处理：录入失败时执行
    except Exception as e:
        # 打印异常信息
        print(f"成绩录入异常: {e}")
        # 数据库事务回滚，取消本次操作
        db.rollback()
        # 返回None表示录入失败
        return None

    # 无论成功失败，最后都会执行：关闭数据库连接
    finally:
        db.close()
#修改学生成绩
def score_update(db, sco):
    """
    根据学生ID和考试序号，更新学生的考试成绩
    :param db: 数据库会话对象
    :param sco: 前端传入的成绩更新对象（包含stu_id、exam_order、score）
    :return: 更新成功返回更新后的成绩信息，失败/无数据返回None
    """
    try:
        # 1. 根据 学生ID + 考试序号 查询对应的成绩记录（查询单条）
        student_score = db.query(Score).filter(
            Score.stu_id == sco.stu_id,       # 匹配学生ID
            Score.exam_order == sco.exam_order  # 匹配考试序号
        ).first()

        # 2. 判断是否查询到该学生的该场考试成绩
        if student_score:
            # 3. 将新分数赋值给原成绩记录（更新分数）
            student_score.score = sco.score
            # 4. 提交数据库事务，保存更新
            db.commit()

            # 5. 更新成功，返回更新后的成绩信息
            return [{'stu_id': student_score.stu_id,
                     'exam_order': student_score.exam_order,
                     'score': student_score.score}]

    # 异常捕获：更新失败时打印异常并回滚事务
    except Exception as e:
        print(f"成绩更新异常: {e}")
        db.rollback()
        return None

    # 无论成功失败，最终关闭数据库连接
    finally:
        db.close()


#删除指定学生，指定考试次数的考试记录
def score_delete(db, stu_id, exam_order):
    """
    学生成绩删除（软删除）：根据学生ID和考试序号删除成绩，exam_order=0时删除该学生所有成绩
    :param db: 数据库会话对象
    :param stu_id: 学生ID
    :param exam_order: 考试序号，为0表示删除该学生所有成绩
    :return: 删除成功返回删除信息，异常/无数据返回空列表
    """
    try:
        # 1. 考试序号不为0 → 删除【单场】考试成绩
        if exam_order != 0:
            # 查询该学生 未被删除 的指定场次成绩记录
            student_score = db.query(Score).filter(
                Score.stu_id == stu_id,
                Score.exam_order == exam_order,
                Score.is_deleted != 1  # 只查未删除的数据
            ).first()

            # 如果查询到成绩记录
            if student_score:
                # 软删除：将删除标记置为1（不真正删除数据库记录）
                student_score.is_deleted = 1
                # 提交事务，保存删除状态
                db.commit()
                # 返回被删除的成绩信息
                return [{'stu_id': student_score.stu_id,
                         'exam_order': student_score.exam_order,
                         'score': student_score.score}]

        # 2. 考试序号为0 → 删除【该学生所有】考试成绩
        elif exam_order == 0:
            # 批量更新：将该学生所有成绩记录的删除标记置为1
            student_cnt = db.query(Score).filter(Score.stu_id == stu_id).update({"is_deleted": 1})
            db.commit()

            # 如果有数据被删除
            if student_cnt:
                # 查询该学生所有已删除的成绩
                student_score = db.query(Score).filter(Score.stu_id == stu_id).all()
                # 组装每场考试的序号和分数
                ls = [{'exam_order': s.exam_order, 'score': s.score} for s in student_score]
                # 返回学生ID + 所有被删除的成绩列表
                return [{'stu_id': student_score[0].stu_id, 'score': ls}]

    # 异常捕获：打印异常信息，数据库事务回滚
    except Exception as e:
        print(f"学生成绩删除异常: {e}")
        db.rollback()
        return None

    # 无论成功失败，最终都会关闭数据库连接
    finally:
        db.close()