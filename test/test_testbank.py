from babel.testbank import generate
from babel.excel import read_excel


def test_500_question_bank_unique_and_valid(tmp_path):
    path=tmp_path/'500.xlsx';generate(path);result=read_excel(path)
    assert not result.errors and not result.duplicates
    assert len(result.questions)==500
    assert [sum(q.type==k for q in result.questions) for k in ('boolean','single','multiple')]==[170,170,160]
