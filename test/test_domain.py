import pytest
from babel.domain import parse_question,allocate,normalize
from conftest import make_question


@pytest.mark.parametrize('options,answer,expected',[
    ('A. 检查\nB. 继续','A',['o1']),('a) 检查\nb) 继续','a',['o1']),
    ('(1) 检查\n（2）继续','2',['o2']),('A、检查\nB、继续','B',['o2']),
    ('检查\n继续','A',['o1']),('A. 检查\nB. 继续\nC. 撤离','AC',['o1','o3'])])
def test_option_formats(options,answer,expected):
    kind='multiple' if len(expected)>1 else 'single'
    q=parse_question(['','',kind,'题目',options,answer,'',''])
    assert q.answer==expected


@pytest.mark.parametrize('answer,expected',[('对','o1'),('false','o2'),('√','o1'),('×','o2'),('0','o2'),('TRUE','o1')])
def test_boolean(answer,expected):
    assert parse_question(['','','判断题','题目','',answer,'','']).answer==[expected]


def test_reordered_options_fingerprint():
    q=parse_question(['','','单选题','问题？','A. 检查\nB. 停止','A','',''])
    other=parse_question(['','','单选题','问 题!','A. 停止\nB. 检查','B','',''])
    assert q.fingerprint==other.fingerprint
    other.answer=['o1']
    assert q.fingerprint!=other.fingerprint


@pytest.mark.parametrize('kind,opts,answer',[
    ('single','A. 对\nA. 错','A'),('single','A. 测试！\nB. 测试','A'),
    ('single','A. 甲\nB. 乙','A,B'),('multiple','A. 甲\nB. 乙','A'),
    ('single','A. 甲\nB. 乙','C'),('boolean','A. 甲\nB. 乙','正确'),
    ('single','A. 甲\nB. 乙',''),('unknown','A. 甲\nB. 乙','A')])
def test_invalid_questions(kind,opts,answer):
    with pytest.raises(ValueError):parse_question(['','',kind,'题目',opts,answer,'',''])


@pytest.mark.parametrize('total,weights,expected',[
    (25,{'boolean':40,'single':40,'multiple':20},(10,10,5)),
    (25,{'boolean':40,'single':50,'multiple':30},(8,11,6)),
    (2,{'boolean':1,'single':1,'multiple':1},(1,1,0)),
    (7,{'boolean':0,'single':100,'multiple':0},(0,7,0))])
def test_largest_remainder(total,weights,expected):
    assert tuple(allocate(total,weights).values())==expected


@pytest.mark.parametrize('total,weights',[(0,{'single':1}),(-1,{'single':1}),(2,{}),(2,{'single':-1}),(2,{'single':float('nan')}),(2,{'single':float('inf')})])
def test_bad_ratios(total,weights):
    with pytest.raises(ValueError):allocate(total,weights)


def test_boolean_numeric_option_label():
    q=parse_question(['','','boolean','题目','(1) 错误\n(2) 正确',1,'',''])
    assert q.answer==['o1']
