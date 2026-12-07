"""Excel IO; formula cells are rejected on import and exported as literal text."""
from dataclasses import dataclass, field
from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from .domain import HEADERS, TYPE_NAMES, parse_question


@dataclass
class Preview:
    questions: list = field(default_factory=list)
    rows: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    duplicates: list = field(default_factory=list)


def read_excel(path, has_header=True, existing=()):
    if Path(path).suffix.lower()!='.xlsx':
        raise ValueError('首版支持 .xlsx，请先转换旧版 .xls 文件')
    book=load_workbook(path,read_only=True,data_only=False)
    result=Preview()
    seen={q['fingerprint'] for q in existing}
    try:
        sheet=book.active
        for number,cells in enumerate(sheet.iter_rows(),1):
            if number==1 and has_header:
                continue
            values=[c.value for c in cells]
            if not any(v is not None and str(v).strip() for v in values):
                continue
            try:
                if any(c.data_type=='f' for c in cells):
                    raise ValueError('不支持公式，请粘贴为纯文本或数值')
                if any(v is not None and str(v).strip() for v in values[8:]):
                    raise ValueError('第八列之后包含内容，请使用八列模板')
                q=parse_question((values+[None]*8)[:8])
                if q.fingerprint in seen:
                    result.duplicates.append(len(result.questions))
                seen.add(q.fingerprint)
                result.questions.append(q)
                result.rows.append(number)
            except ValueError as exc:
                result.errors.append({'row':number,'reason':str(exc)})
    finally:
        book.close()
    if not result.questions and not result.errors:
        raise ValueError('Excel 中没有题目')
    return result


def write_excel(path,questions=(),fields=None):
    fields=list(range(8)) if fields is None else sorted(set(fields)|{3,4,5})
    if any(i not in range(8) for i in fields):
        raise ValueError('无效的导出字段')
    book=Workbook()
    sheet=book.active
    sheet.title='题库'
    sheet.append([HEADERS[i] for i in fields])
    for q in questions:
        labels={o['id']:o['label'] for o in q['options']}
        row=[q.get('category1',''),q.get('category2',''),TYPE_NAMES[q['type']],q['stem'],
             '\n'.join(f"{o['label']}. {o['text']}" for o in q['options']),
             ','.join(labels[k] for k in q['answer']),q.get('explanation',''),q.get('remark','')]
        sheet.append([row[i] for i in fields])
    for row in sheet:
        for cell in row:
            # Explicit string type avoids Excel evaluating leading =, +, -, @.
            cell.data_type='s'
            cell.alignment=Alignment(vertical='top',wrap_text=True)
    for c in sheet[1]:
        c.font=Font(color='FFFFFF',bold=True)
        c.fill=PatternFill('solid',fgColor='243B60')
    for col,index in enumerate(fields,1):
        sheet.column_dimensions[sheet.cell(1,col).column_letter].width=48 if index in (3,4,6) else 20
    sheet.freeze_panes='A2'
    book.save(path)
    book.close()
