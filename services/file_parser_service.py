"""
表格文件解析服务
支持 Excel (.xlsx/.xls) 和 CSV 文件的解析，输出结构化数据和 Markdown 表格预览
"""

import os
import json
import csv
from typing import Dict, List, Optional

from utils.logger import get_logger

logger = get_logger(__name__)


class FileParserService:
    """表格文件解析器"""

    # 常见字段名映射（中文表头 → 英文字段名）
    FIELD_MAPPING = {
        "姓名": "name", "名字": "name", "学生姓名": "name",
        "电话": "phone", "手机": "phone", "手机号": "phone", "联系电话": "phone",
        "性别": "gender",
        "年龄": "age",
        "班级": "class_id", "班级ID": "class_id", "班级编号": "class_id",
        "学号": "stu_id", "学生ID": "stu_id", "学生编号": "stu_id",
        "籍贯": "origin",
        "毕业院校": "graduate_school", "毕业学校": "graduate_school",
        "专业": "major",
        "学历": "education",
        "入学时间": "enroll_time",
        "毕业时间": "graduate_time",
        "顾问ID": "advisor_id", "辅导员ID": "advisor_id",
        "考试次序": "exam_order", "考试次": "exam_order", "第几次考试": "exam_order",
        "成绩": "score", "分数": "score", "考试成绩": "score",
        "科目": "subject",
        "公司": "company", "就业公司": "company", "公司名称": "company",
        "薪资": "salary", "月薪": "salary", "工资": "salary",
        "职位": "position", "岗位": "position",
        "求职开放时间": "employ_open_time", "入职时间": "employ_open_time",
        "offer时间": "offer_time", "offer发放时间": "offer_time",
    }

    SUPPORTED_EXTENSIONS = {'.xlsx', '.xls', '.csv'}

    @classmethod
    def parse_table_file(cls, file_path: str, file_type: str = None) -> Dict:
        """
        解析表格文件为结构化数据

        Args:
            file_path: 文件路径
            file_type: 文件类型 ('xlsx'/'xls'/'csv')，若为 None 则从扩展名推断

        Returns:
            {
                "success": True/False,
                "columns": ["原始列名1", "原始列名2", ...],
                "mapped_columns": ["mapped_field1", "mapped_field2", ...],
                "rows": [["值1", "值2", ...], ...],
                "total_rows": N,
                "preview_md": "| col1 | col2 | ... |\\n| ... |",
                "all_data_json": "[{\"field\": \"value\", ...}, ...]",
                "error": None or "错误信息"
            }
        """
        if file_type is None:
            ext = os.path.splitext(file_path)[1].lower()
            if ext not in cls.SUPPORTED_EXTENSIONS:
                return {"success": False, "error": f"不支持的文件格式: {ext}，仅支持 .xlsx / .xls / .csv"}
        elif file_type not in ('xlsx', 'xls', 'csv'):
            return {"success": False, "error": f"不支持的文件类型: {file_type}"}

        try:
            if file_path.endswith('.csv'):
                return cls._parse_csv(file_path)
            elif file_path.endswith('.xlsx'):
                return cls._parse_xlsx(file_path)
            elif file_path.endswith('.xls'):
                return cls._parse_xls(file_path)
            else:
                return {"success": False, "error": f"无法识别的文件类型: {file_path}"}
        except Exception as e:
            logger.error(f"文件解析失败: {file_path}, 错误: {str(e)}")
            return {"success": False, "error": f"文件解析失败: {str(e)}"}

    @classmethod
    def _parse_csv(cls, file_path: str) -> Dict:
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            rows = list(reader)

        if not rows:
            return {"success": False, "error": "文件为空"}

        return cls._build_result(rows)

    @classmethod
    def _parse_xlsx(cls, file_path: str) -> Dict:
        import openpyxl
        wb = openpyxl.load_workbook(file_path, read_only=True)
        ws = wb.active
        rows = [[str(cell.value) if cell.value is not None else '' for cell in row] for row in ws.iter_rows()]
        wb.close()
        return cls._build_result(rows)

    @classmethod
    def _parse_xls(cls, file_path: str) -> Dict:
        import xlrd
        wb = xlrd.open_workbook(file_path)
        ws = wb.sheet_by_index(0)
        rows = []
        for row_idx in range(ws.nrows):
            row = [str(ws.cell_value(row_idx, col_idx)) for col_idx in range(ws.ncols)]
            rows.append(row)
        return cls._build_result(rows)

    @classmethod
    def _build_result(cls, rows: List[List[str]]) -> Dict:
        if len(rows) < 2:
            return {"success": False, "error": "文件至少需要包含表头和一行数据"}

        raw_columns = [c.strip() for c in rows[0]]
        data_rows = rows[1:]

        # 过滤空行
        data_rows = [r for r in data_rows if any(c.strip() for c in r)]

        if not data_rows:
            return {"success": False, "error": "文件中没有数据行"}

        # 映射列名
        mapped_columns = [cls.FIELD_MAPPING.get(col, col.lower().replace(' ', '_')) for col in raw_columns]

        # 构建 JSON 数据
        all_data = []
        for row in data_rows:
            record = {}
            for i, col in enumerate(raw_columns):
                if i < len(row):
                    record[cls.FIELD_MAPPING.get(col, col)] = row[i].strip()
                else:
                    record[cls.FIELD_MAPPING.get(col, col)] = ''
            all_data.append(record)

        # 生成 Markdown 表格预览（前 20 行）
        preview_rows = data_rows[:20]
        md_lines = []
        md_lines.append("| " + " | ".join(raw_columns) + " |")
        md_lines.append("| " + " | ".join(["---"] * len(raw_columns)) + " |")
        for row in preview_rows:
            cells = []
            for i in range(len(raw_columns)):
                cells.append(row[i] if i < len(row) else '')
            md_lines.append("| " + " | ".join(cells) + " |")

        if len(data_rows) > 20:
            md_lines.append(f"\n*...共 {len(data_rows)} 行，仅显示前 20 行*")

        return {
            "success": True,
            "columns": raw_columns,
            "mapped_columns": mapped_columns,
            "rows": data_rows,
            "total_rows": len(data_rows),
            "preview_md": "\n".join(md_lines),
            "all_data_json": json.dumps(all_data, ensure_ascii=False),
            "error": None
        }


file_parser_service = FileParserService()
