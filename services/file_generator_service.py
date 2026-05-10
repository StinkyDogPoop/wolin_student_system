"""
教学资源文件生成服务
将 LLM 生成的 Markdown 内容转换为 PPT/PDF/Word/Excel/CSV 文件

设计原则：宽容解析 + 多级兜底 —— 无论 LLM 输出什么格式，
都尽量生成可用的文件，绝不因解析失败而返回 None。
"""

import os
import re
import io
from typing import Optional

from utils.logger import get_logger

logger = get_logger(__name__)


def _sanitize_filename(name: str, max_len: int = 40) -> str:
    """清理文件名中的非法字符"""
    safe = re.sub(r'[\\/:*?"<>|\s]', '_', name)
    return safe[:max_len]


# ====================== Markdown 解析器 ======================

def _iter_markdown_tables(md_text: str) -> list:
    """从 Markdown 文本中解析所有表格，返回 [{"headers": [...], "rows": [[...], ...]}]"""
    tables = []
    lines = md_text.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith('|') and line.endswith('|'):
            start = i
            while i < len(lines) and lines[i].strip().startswith('|'):
                i += 1
            block = lines[start:i]
            if len(block) >= 2:
                headers = [c.strip() for c in block[0].split('|')[1:-1]]
                row_start = 2 if len(block) >= 3 and re.match(r'^[\|\s\-:]+$', block[1]) else 1
                rows = []
                for r in block[row_start:]:
                    cells = [c.strip() for c in r.split('|')[1:-1]]
                    if cells:
                        rows.append(cells)
                if headers:
                    tables.append({"headers": headers, "rows": rows})
        else:
            i += 1
    return tables


def _iter_slides(md_text: str) -> list:
    """多策略解析幻灯片结构

    按优先级尝试：
    1. ## Slide N: 标题   ← 显式幻灯片标记
    2. ## 标题            ← 二级标题作为幻灯片边界
    3. --- 分隔线         ← 水平线分隔
    4. 全部内容作为一个幻灯片 ← 最终兜底
    """
    slides = []

    # 策略1: ## Slide N: 标题
    pattern1 = re.compile(r'^##\s+Slide\s+\d+[:：]\s*(.+)', re.IGNORECASE | re.MULTILINE)
    parts = pattern1.split(md_text)
    if len(parts) > 1:
        titles = parts[1::2]
        contents = parts[2::2]
        for title, body in zip(titles, contents):
            slides.append({
                "title": title.strip(),
                "content": _extract_bullets(body)
            })
        if slides:
            return slides

    # 策略2: 按 ## 二级标题分割
    headings = re.split(r'^##\s+', md_text, flags=re.MULTILINE)
    if len(headings) > 1:
        for section in headings[1:]:
            lines = section.strip().split('\n', 1)
            title = lines[0].strip()
            body = lines[1] if len(lines) > 1 else ''
            slides.append({
                "title": title,
                "content": _extract_bullets(body)
            })
        if slides:
            return slides

    # 策略3: 按 --- 水平线分割
    chunks = md_text.split('\n---\n')
    if len(chunks) > 1:
        for i, chunk in enumerate(chunks):
            chunk = chunk.strip()
            if not chunk:
                continue
            title_match = re.search(r'^#+\s*(.+)', chunk, re.MULTILINE)
            title = title_match.group(1).strip() if title_match else f'幻灯片 {i + 1}'
            body = re.sub(r'^#+\s*.+\n?', '', chunk, flags=re.MULTILINE)
            slides.append({
                "title": title,
                "content": _extract_bullets(body)
            })
        if slides:
            return slides

    # 策略4: 最终兜底 —— 整个文档作为一个幻灯片
    first_heading = re.search(r'^#+\s*(.+)', md_text, re.MULTILINE)
    title = first_heading.group(1).strip() if first_heading else '教学资源'
    body = re.sub(r'^#+\s*.+\n?', '', md_text, flags=re.MULTILINE) if first_heading else md_text
    slides.append({
        "title": title,
        "content": _extract_bullets(body)
    })
    return slides


def _extract_bullets(text: str) -> list:
    """从文本中提取要点列表"""
    bullets = []
    for line in text.strip().split('\n'):
        stripped = line.strip()
        if not stripped:
            continue
        # 列表项
        if re.match(r'^[-*+]\s+', stripped):
            bullets.append(re.sub(r'^[-*+]\s+', '', stripped))
        elif re.match(r'^\d+[.)]\s+', stripped):
            bullets.append(re.sub(r'^\d+[.)]\s+', '', stripped))
        # 粗体标题行
        elif re.match(r'^\*\*.+\*\*$', stripped):
            bullets.append(stripped.strip('*'))
        elif stripped.startswith('#'):
            bullets.append(stripped.lstrip('#').strip())
        elif bullets and not stripped.startswith('#'):
            bullets[-1] = bullets[-1] + ' ' + stripped
        else:
            bullets.append(stripped)
    return bullets


# ====================== 文件生成器 ======================

def _save_to_storage(buf: io.BytesIO, filename: str, user_id: str, label: str) -> Optional[dict]:
    """保存文件到存储，返回文件信息"""
    from services.file_storage_service import file_storage_service
    buf.seek(0)
    file_info = file_storage_service.save_file(buf.read(), filename, user_id)
    logger.info(f"[FileGen] {label} 生成成功: {file_info.file_id}")
    return {"file_id": file_info.file_id, "filename": filename, "label": label}


def generate_pptx(md_content: str, topic: str, user_id: str) -> Optional[dict]:
    """将 Markdown 内容转换为 PPTX 文件（多策略解析 + 兜底保证）"""
    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt, Emu

        slides_data = _iter_slides(md_content)
        # _iter_slides 有策略4兜底，保证至少返回一个幻灯片

        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)

        for sd in slides_data:
            slide_layout = prs.slide_layouts[1]  # Title and Content
            slide = prs.slides.add_slide(slide_layout)

            title = slide.shapes.title
            title.text = sd["title"]

            if sd["content"]:
                body_shape = slide.placeholders[1]
                text_frame = body_shape.text_frame
                text_frame.clear()

                for i, bullet in enumerate(sd["content"]):
                    if i == 0:
                        text_frame.paragraphs[0].text = bullet
                        text_frame.paragraphs[0].font.size = Pt(20)
                    else:
                        p = text_frame.add_paragraph()
                        p.text = bullet
                        p.font.size = Pt(20)
                        p.level = 0

        buf = io.BytesIO()
        prs.save(buf)

        safe_topic = _sanitize_filename(topic)
        filename = f"{safe_topic}.pptx"
        return _save_to_storage(buf, filename, user_id, "PPT课件")

    except ImportError:
        logger.error("[FileGen] python-pptx 未安装")
        return None
    except Exception as e:
        logger.error(f"[FileGen] PPTX 生成失败: {str(e)}")
        return None


def generate_pdf(md_content: str, topic: str, user_id: str) -> Optional[dict]:
    """将 Markdown 内容转换为 PDF 文件（支持中文、表格）"""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                         Table, TableStyle)
        from reportlab.lib import colors
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4,
                                leftMargin=20 * mm, rightMargin=20 * mm,
                                topMargin=20 * mm, bottomMargin=20 * mm)

        # 注册中文字体
        chinese_font = 'Helvetica'
        font_registered = False
        for font_path, font_name in [
            ("C:/Windows/Fonts/simhei.ttf", "SimHei"),
            ("C:/Windows/Fonts/msyh.ttc", "MSYH"),
            ("C:/Windows/Fonts/simsun.ttc", "SimSun"),
            ("C:/Windows/Fonts/simkai.ttf", "SimKai"),
            ("C:/Windows/Fonts/mingliu.ttc", "MingLiU"),
        ]:
            if os.path.exists(font_path):
                try:
                    pdfmetrics.registerFont(TTFont(font_name, font_path))
                    chinese_font = font_name
                    font_registered = True
                    break
                except Exception:
                    continue

        styles = getSampleStyleSheet()
        body_style = ParagraphStyle('ChineseBody', parent=styles['Normal'],
                                     fontName=chinese_font, fontSize=11,
                                     leading=18, spaceAfter=6,
                                     wordSpace=font_registered and 'CJK' or None)
        h1_style = ParagraphStyle('ChineseH1', parent=styles['Heading1'],
                                   fontName=chinese_font, fontSize=18,
                                   spaceAfter=12, spaceBefore=12)
        h2_style = ParagraphStyle('ChineseH2', parent=styles['Heading2'],
                                   fontName=chinese_font, fontSize=14,
                                   spaceAfter=8, spaceBefore=8)

        story = []
        table_block = []  # 缓存表格行

        def flush_table():
            nonlocal table_block
            if len(table_block) >= 2:
                header_cells = [c.strip() for c in table_block[0].split('|')[1:-1]]
                row_cells = []
                for r in table_block[1:]:
                    if re.match(r'^[\|\s\-:]+$', r):
                        continue
                    row_cells.append([c.strip() for c in r.split('|')[1:-1]])
                if header_cells and row_cells:
                    tbl_data = [header_cells] + row_cells
                    tbl = Table(tbl_data)
                    tbl.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                        ('FONTNAME', (0, 0), (-1, -1), chinese_font),
                        ('FONTSIZE', (0, 0), (-1, 0), 11),
                        ('FONTSIZE', (0, 1), (-1, -1), 10),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('TOPPADDING', (0, 0), (-1, -1), 4),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                    ]))
                    story.append(tbl)
                    story.append(Spacer(1, 8))
            table_block = []

        for line in md_content.split('\n'):
            stripped = line.strip()

            # 表格行收集
            if stripped.startswith('|') and stripped.endswith('|'):
                table_block.append(stripped)
                continue
            elif table_block:
                flush_table()

            if not stripped:
                story.append(Spacer(1, 4))
                continue

            if stripped.startswith('# '):
                story.append(Paragraph(stripped[2:].strip(), h1_style))
            elif stripped.startswith('## '):
                story.append(Paragraph(stripped[3:].strip(), h2_style))
            elif stripped.startswith('- ') or stripped.startswith('* '):
                text = '• ' + re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', stripped[2:])
                story.append(Paragraph(text, body_style))
            elif re.match(r'^\d+[.)]', stripped):
                story.append(Paragraph(stripped, body_style))
            else:
                text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', stripped)
                story.append(Paragraph(text, body_style))

        flush_table()
        doc.build(story)

        safe_topic = _sanitize_filename(topic)
        filename = f"{safe_topic}.pdf"
        return _save_to_storage(buf, filename, user_id, "PDF文档")

    except ImportError:
        logger.error("[FileGen] reportlab 未安装")
        return None
    except Exception as e:
        logger.error(f"[FileGen] PDF 生成失败: {str(e)}")
        return None


def generate_docx(md_content: str, topic: str, user_id: str) -> Optional[dict]:
    """将 Markdown 内容转换为 Word 文档（支持标题/列表/粗体/表格）"""
    try:
        from docx import Document
        from docx.shared import Pt, Inches, RGBColor, Cm
        from docx.oxml.ns import qn

        doc = Document()

        style = doc.styles['Normal']
        style.font.size = Pt(11)
        style.paragraph_format.space_after = Pt(6)

        table_rows = []

        def flush_table_to_docx():
            nonlocal table_rows
            if len(table_rows) >= 2:
                headers = [c.strip() for c in table_rows[0].split('|')[1:-1]]
                data_rows = []
                for r in table_rows[1:]:
                    if re.match(r'^[\|\s\-:]+$', r):
                        continue
                    data_rows.append([c.strip() for c in r.split('|')[1:-1]])
                if headers and data_rows:
                    tbl = doc.add_table(rows=1 + len(data_rows), cols=len(headers))
                    tbl.style = 'Light Grid Accent 1'
                    for ci, h in enumerate(headers):
                        tbl.rows[0].cells[ci].text = h
                    for ri, row in enumerate(data_rows):
                        for ci, val in enumerate(row):
                            if ci < len(headers):
                                tbl.rows[ri + 1].cells[ci].text = val
                    doc.add_paragraph()
            table_rows = []

        for line in md_content.split('\n'):
            stripped = line.strip()

            if stripped.startswith('|') and stripped.endswith('|'):
                table_rows.append(stripped)
                continue
            elif table_rows:
                flush_table_to_docx()

            if not stripped:
                continue

            if stripped.startswith('# '):
                doc.add_heading(stripped[2:].strip(), level=1)
            elif stripped.startswith('## '):
                doc.add_heading(stripped[3:].strip(), level=2)
            elif stripped.startswith('### '):
                doc.add_heading(stripped[4:].strip(), level=3)
            elif stripped.startswith('- ') or stripped.startswith('* '):
                text = re.sub(r'\*\*(.+?)\*\*', r'\1', stripped[2:])
                p = doc.add_paragraph(text, style='List Bullet')
                _apply_bold_runs(p, stripped[2:])
            elif re.match(r'^\d+[.)]', stripped):
                text = re.sub(r'^\d+[.)]\s*', '', stripped)
                text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
                p = doc.add_paragraph(text, style='List Number')
            else:
                text = re.sub(r'\*\*(.+?)\*\*', r'\1', stripped)
                p = doc.add_paragraph(text)
                _apply_bold_runs(p, stripped)

        flush_table_to_docx()

        buf = io.BytesIO()
        doc.save(buf)

        safe_topic = _sanitize_filename(topic)
        filename = f"{safe_topic}.docx"
        return _save_to_storage(buf, filename, user_id, "Word文档")

    except ImportError:
        logger.error("[FileGen] python-docx 未安装")
        return None
    except Exception as e:
        logger.error(f"[FileGen] DOCX 生成失败: {str(e)}")
        return None


def _apply_bold_runs(paragraph, raw_text: str):
    """对段落中的 **粗体** 标记应用 bold 样式"""
    parts = re.split(r'(\*\*.+?\*\*)', raw_text)
    if len(parts) <= 1:
        return
    for run in paragraph.runs:
        run.text = ''
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            r = paragraph.add_run(part[2:-2])
            r.bold = True
        else:
            paragraph.add_run(part)


def generate_xlsx(md_content: str, topic: str, user_id: str) -> Optional[dict]:
    """将 Markdown 中的表格转换为 Excel 文件"""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

        tables = _iter_markdown_tables(md_content)
        if not tables:
            logger.warning("[FileGen] 未找到 Markdown 表格，无法生成 XLSX")
            return None

        wb = Workbook()
        header_font = Font(bold=True, size=12, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        thin_border = Border(
            left=Side(style='thin'), right=Side(style='thin'),
            top=Side(style='thin'), bottom=Side(style='thin')
        )

        for ti, table in enumerate(tables):
            ws = wb.active if ti == 0 else wb.create_sheet()
            ws.title = f"Sheet{ti + 1}"

            for ci, header in enumerate(table["headers"], 1):
                cell = ws.cell(row=1, column=ci, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal='center', vertical='center')
                cell.border = thin_border

            for ri, row in enumerate(table["rows"], 2):
                for ci, val in enumerate(row, 1):
                    cell = ws.cell(row=ri, column=ci, value=val)
                    cell.alignment = Alignment(vertical='center', wrap_text=True)
                    cell.border = thin_border

            for ci in range(1, len(table["headers"]) + 1):
                max_width = len(str(table["headers"][ci - 1])) * 1.8
                for row in table["rows"]:
                    if ci <= len(row):
                        max_width = max(max_width, len(str(row[ci - 1])) * 1.4)
                col_letter = ws.cell(row=1, column=ci).column_letter
                ws.column_dimensions[col_letter].width = min(max_width + 2, 55)

        buf = io.BytesIO()
        wb.save(buf)

        safe_topic = _sanitize_filename(topic)
        filename = f"{safe_topic}.xlsx"
        return _save_to_storage(buf, filename, user_id, "Excel表格")

    except ImportError:
        logger.error("[FileGen] openpyxl 未安装")
        return None
    except Exception as e:
        logger.error(f"[FileGen] XLSX 生成失败: {str(e)}")
        return None


def generate_csv(md_content: str, topic: str, user_id: str) -> Optional[dict]:
    """将 Markdown 中的表格转换为 CSV 文件"""
    try:
        tables = _iter_markdown_tables(md_content)
        if not tables:
            logger.warning("[FileGen] 未找到表格，无法生成 CSV")
            return None

        # 将第一个表格导出为 CSV（CSV 通常只支持单表）
        table = tables[0]
        buf = io.StringIO()
        buf.write(','.join(f'"{h}"' for h in table["headers"]) + '\n')
        for row in table["rows"]:
            buf.write(','.join(f'"{c}"' for c in row) + '\n')

        csv_bytes = buf.getvalue().encode('utf-8-sig')
        safe_topic = _sanitize_filename(topic)
        filename = f"{safe_topic}.csv"

        from services.file_storage_service import file_storage_service
        file_info = file_storage_service.save_file(csv_bytes, filename, user_id)
        logger.info(f"[FileGen] CSV 生成成功: {file_info.file_id}")
        return {"file_id": file_info.file_id, "filename": filename, "label": "CSV表格"}

    except Exception as e:
        logger.error(f"[FileGen] CSV 生成失败: {str(e)}")
        return None


# ====================== 格式映射 ======================

GENERATORS = {
    "pptx": generate_pptx,
    "pdf": generate_pdf,
    "docx": generate_docx,
    "xlsx": generate_xlsx,
    "csv": generate_csv,
}


def generate_file(md_content: str, output_format: str, topic: str, user_id: str) -> Optional[dict]:
    """统一入口：根据格式生成文件并返回文件信息"""
    generator = GENERATORS.get(output_format)
    if not generator:
        logger.warning(f"[FileGen] 不支持的输出格式: {output_format}")
        return None

    return generator(md_content, topic, user_id)
