from openpyxl import Workbook,load_workbook
import pytest
from babel.domain import HEADERS
from babel.excel import read_excel,write_excel
from conftest import make_question


def test_roundtrip_all_types(tmp_path):
    path=tmp_path/'题库.xlsx'
    source=[make_question(k).to_dict() for k in ('boolean','single','multiple')]
    write_excel(path,source)
    preview=read_excel(path)
    assert not preview.errors
    assert [q.to_dict() for q in preview.questions]==source


def test_invalid_row_numbers_and_formula(tmp_path):
    b=Workbook();w=b.active;w.append(HEADERS);w.append(['','','单选题','bad','A.甲\nB.乙','Z','','']);w.append(['','','单选题','=1+1','A.甲\nB.乙','A','','']);p=tmp_path/'bad.xlsx';b.save(p)
    result=read_excel(p)
    assert [e['row'] for e in result.errors]==[2,3]
    assert '公式' in result.errors[1]['reason']


def test_batch_duplicates_and_no_header(tmp_path):
    p=tmp_path/'重复.xlsx';q=make_question().to_dict();write_excel(p,[q,q]);b=load_workbook(p);b.active.delete_rows(1);b.save(p);b.close()
    preview=read_excel(p,has_header=False)
    assert preview.rows==[1,2] and preview.duplicates==[1]


def test_safe_export_and_mandatory_fields(tmp_path):
    q=make_question().to_dict();q['stem']='=HYPERLINK("http://example.com")';p=tmp_path/'安全.xlsx'
    write_excel(p,[q],fields=[7])
    b=load_workbook(p,data_only=False);w=b.active
    assert w.max_column==4
    assert w.cell(2,1).value==q['stem'] and w.cell(2,1).data_type=='s'
    b.close()


def test_extra_columns_rejected(tmp_path):
    b=Workbook();b.active.append(HEADERS+('额外列',));b.active.append(['','','single','题目','A.甲\nB.乙','A','','','extra']);p=tmp_path/'extra.xlsx';b.save(p)
    assert read_excel(p).errors
