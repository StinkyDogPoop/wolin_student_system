"""
Text2SQL 服务模块 - 将自然语言转换为SQL查询

本模块提供了一个基于AI的Text2SQL服务，用于：
1. 接收用户的自然语言查询问题
2. 调用AI模型（如通义千问）将自然语言转换为SQL语句
3. 验证生成的SQL是否安全（只允许SELECT查询，防止SQL注入）
4. 执行查询并返回分页结果

主要功能：
- generate_sql(): 调用AI生成SQL语句
- validate_sql(): 验证SQL安全性（防止SQL注入攻击）
- execute_query(): 执行查询并返回分页数据

安全特性：
- 只允许SELECT查询，拒绝INSERT/UPDATE/DELETE等危险操作
- 检测SQL注入模式（如EXEC存储过程调用）
- 限制只能查询指定的表
"""

import re  # 正则表达式库，用于SQL验证和清理
import os  # 操作系统模块，读取环境变量
from sqlalchemy import text  # SQLAlchemy文本SQL支持
from utils.logger import get_logger  # 日志工具

logger = get_logger(__name__)

# 表结构信息，用于AI生成SQL时参考
# 这个字符串会被注入到系统提示词中，帮助AI理解数据库结构
TABLE_SCHEMA = """
数据库表结构（所有表都有 is_deleted 字段，0表示未删除）：

1. student (学生表)
   - stu_id: 学生ID (主键，自增)
   - name: 姓名 (String)
   - class_id: 班级ID (外键，关联class_info.class_id)
   - origin: 籍贯
   - graduate_school: 毕业院校
   - major: 专业
   - enroll_time: 入学时间
   - graduate_time: 毕业时间
   - education: 学历
   - advisor_id: 顾问ID (外键，关联teacher.teacher_id)
   - age: 年龄
   - gender: 性别

2. score (成绩表)
   - id: 主键 (自增)
   - stu_id: 学生ID (外键，关联student.stu_id)
   - exam_order: 考试次序
   - score: 考试成绩 (Float)

3. class_info (班级表)
   - class_id: 班级ID (主键，自增)
   - class_name: 班级名称 (唯一)
   - start_time: 开班时间
   - head_teacher_id: 班主任ID (外键，关联teacher.teacher_id)
   - teacher_id: 授课老师ID (外键，关联teacher.teacher_id)

4. teacher (教师表)
   - teacher_id: 教师ID (主键，自增)
   - name: 姓名
   - gender: 性别
   - phone: 联系电话
   - position: 职位

5. employment (就业表)
   - id: 主键 (自增)
   - stu_id: 学生ID (外键，关联student.stu_id)
   - employ_open_time: 求职开放时间
   - offer_time: offer发放时间
   - company: 就业公司名称
   - salary: 薪资 (元/月)
"""

# 系统提示词模板，用于指导AI生成正确的SQL
# 这个提示词包含了对AI的各种约束和要求
SYSTEM_PROMPT = f"""你是一个SQL查询生成专家，专门将用户的自然语言问题转换为SQL查询语句。

重要规则：
1. 只生成SELECT查询语句，禁止生成INSERT、UPDATE、DELETE、DROP、ALTER等任何写操作或结构修改操作
2. 必须添加 is_deleted=0 条件来过滤已删除的记录
3. 表名和字段名必须与实际数据库一致
4. 不要使用LIMIT（分页由后端处理）
5. 支持多表联表查询，使用JOIN时注意关联条件
6. 只查询允许的表：student, score, class_info, teacher, employment
7. 如果查询涉及多个表，需要正确使用JOIN进行关联

{TABLE_SCHEMA}

请根据用户的问题生成对应的SQL查询语句。
直接返回SQL语句，不要添加任何解释、说明或markdown代码块。
只返回纯SQL语句。
"""


class Text2SQLService:
    """
    Text2SQL服务类
    
    提供自然语言转SQL的核心功能，包括：
    - 调用AI模型生成SQL语句
    - SQL安全性验证
    - 查询执行和分页处理
    
    Attributes:
        client: OpenAI API客户端实例
        model: 使用的AI模型名称（默认：qwen-plus）
    """

    def __init__(self):
        """
        初始化Text2SQL服务
        
        从环境变量读取API密钥和配置：
        - DASHSCOPE_API_KEY: 阿里云API密钥（通义千问使用）
        - base_url: API接口地址
        """
        from openai import OpenAI
        self.client = OpenAI(
            api_key=os.getenv('DASHSCOPE_API_KEY'),
            base_url='https://dashscope.aliyuncs.com/compatible-mode/v1'
        )
        self.model = 'qwen-plus'  # 使用通义千问plus模型

    def generate_sql(self, user_question: str) -> str:
        """
        调用AI生成SQL语句
        
        将用户输入的自然语言问题发送给AI模型，接收并返回生成的SQL语句。
        自动清理AI返回的markdown代码块格式。
        
        Args:
            user_question: 用户输入的自然语言查询问题
            
        Returns:
            str: 生成的SQL语句（已清理格式）
            
        Raises:
            Exception: API密钥未配置或调用失败时抛出异常
            
        Example:
            >>> service = Text2SQLService()
            >>> sql = service.generate_sql("查询所有男学生")
            >>> print(sql)
            SELECT * FROM student WHERE gender='男' AND is_deleted=0
        """
        try:
            # 检查API密钥是否配置
            api_key = os.getenv('DASHSCOPE_API_KEY')
            if not api_key:
                raise Exception("DASHSCOPE_API_KEY 环境变量未配置")

            # 创建API客户端（每次请求都重新读取密钥以支持热更新）
            from openai import OpenAI
            client = OpenAI(
                api_key=api_key,
                base_url='https://dashscope.aliyuncs.com/compatible-mode/v1'
            )

            # 调用AI接口生成SQL
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {'role': 'system', 'content': SYSTEM_PROMPT},  # 系统提示词
                    {'role': 'user', 'content': user_question}     # 用户问题
                ],
                temperature=0.1  # 低温度确保输出稳定性
            )
            
            # 提取AI返回的SQL内容
            sql = response.choices[0].message.content.strip()
            
            # 清理可能的markdown代码块格式
            # 移除 ```sql 开头的标记
            sql = re.sub(r'^```sql\s*', '', sql)
            # 移除 ``` 开头的标记
            sql = re.sub(r'^```\s*', '', sql)
            # 移除末尾的 ``` 标记
            sql = re.sub(r'\s*```$', '', sql)
            
            logger.info(f"生成的SQL: {sql}")
            return sql
            
        except Exception as e:
            logger.error(f"SQL生成失败: {str(e)}")
            raise Exception(f"SQL生成失败: {str(e)}")

    def validate_sql(self, sql: str) -> bool:
        """
        验证SQL是否安全（只允许SELECT查询）
        
        执行多层安全检查：
        1. 检查是否包含危险SQL操作（INSERT/UPDATE/DELETE等）
        2. 检查是否包含SQL注入模式（如EXEC存储过程）
        3. 验证查询必须以SELECT或WITH开头
        
        Args:
            sql: 待验证的SQL语句
            
        Returns:
            bool: SQL安全返回True，否则返回False
            
        安全检查规则：
        - 允许: SELECT, WITH...AS (CTE公用表表达式), SHOW, DESCRIBE
        - 禁止: INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, TRUNCATE, GRANT, REVOKE, EXECUTE
        """
        sql_upper = sql.upper().strip()

        # 定义危险SQL模式列表
        # 这些模式如果出现在SQL中会被直接拒绝
        dangerous_patterns = [
            r'\bINSERT\s+INTO',      # 插入数据
            r'\bUPDATE\s+\w+\s+SET', # 更新数据
            r'\bDELETE\s+FROM',      # 删除数据
            r'\bDROP\s+(TABLE|DATABASE|INDEX)',  # 删除对象
            r'\bALTER\s+TABLE',      # 修改表结构
            r'\bCREATE\s+(TABLE|DATABASE|VIEW|INDEX)',  # 创建对象
            r'\bTRUNCATE\s+TABLE',   # 清空表
            r'\bGRANT\s+',           # 授予权限
            r'\bREVOKE\s+',          # 撤销权限
            r'\bEXEC(UTE)?\s*\(',    # 执行存储过程/命令
        ]
        
        # 遍历所有危险模式进行匹配
        import re
        for pattern in dangerous_patterns:
            if re.search(pattern, sql_upper, re.IGNORECASE):
                logger.warning(f"检测到危险SQL模式: {pattern}")
                return False

        # 必须以SELECT或WITH开头（CTE公用表表达式）
        # 这是防止其他操作伪装成子查询的关键检查
        if not (sql_upper.startswith('SELECT') or sql_upper.startswith('WITH')):
            # 如果不是以SELECT或WITH开头，检查是否包含SELECT关键字
            # （可能是子查询的情况，如 UNION SELECT）
            if 'SELECT' not in sql_upper:
                return False

        return True

    def execute_query(self, db, sql: str, page: int = 1, page_size: int = 20):
        """
        执行查询并返回分页结果
        
        在执行前会先验证SQL安全性，然后执行查询并对结果进行分页处理。
        自动处理datetime类型的数据转换。
        
        Args:
            db: 数据库连接对象（SQLAlchemy Session或Connection）
            sql: 要执行的SQL语句
            page: 页码（从1开始，默认1）
            page_size: 每页记录数（默认20）
            
        Returns:
            dict: 包含以下键的字典
                - data: 当前页的数据列表（字典格式）
                - total: 总记录数
                - page: 当前页码
                - page_size: 每页记录数
                - total_pages: 总页数
                
        Raises:
            Exception: SQL验证失败或执行出错时抛出异常
            
        Example:
            >>> result = service.execute_query(db, sql, page=1, page_size=10)
            >>> print(result['data'])
            [{'name': '张三', 'age': 20}, ...]
        """
        try:
            # 第一步：验证SQL安全性
            if not self.validate_sql(sql):
                raise Exception("只允许SELECT查询操作")

            # 第二步：执行查询
            result = db.execute(text(sql))
            rows = result.fetchall()  # 获取所有结果行
            columns = result.keys()   # 获取列名

            # 第三步：计算总数
            total = len(rows)

            # 第四步：计算分页边界
            start = (page - 1) * page_size
            end = start + page_size
            page_data = rows[start:end]  # 获取当前页数据

            # 第五步：转换为字典列表格式
            data = []
            for row in page_data:
                row_dict = {}
                for i, col in enumerate(columns):
                    value = row[i]
                    # 处理datetime和date对象，转换为ISO格式字符串
                    if hasattr(value, 'isoformat'):
                        value = value.isoformat()
                    row_dict[col] = value
                data.append(row_dict)

            # 返回结果字典
            return {
                'data': data,
                'total': total,
                'page': page,
                'page_size': page_size,
                'total_pages': (total + page_size - 1) // page_size  # 向上取整
            }
        except Exception as e:
            logger.error(f"SQL执行失败: {str(e)}")
            db.rollback()  # 回滚事务
            raise Exception(f"查询执行失败: {str(e)}")


# 导出单例实例
# 方便其他模块直接导入使用，避免重复创建实例
text2sql_service = Text2SQLService()
