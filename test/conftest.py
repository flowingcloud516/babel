import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from datetime import datetime,timezone,timedelta
import pytest
from babel.domain import parse_question
from babel.store import Store


@pytest.fixture
def clock():
    class Clock:
        now=datetime(2026,12,7,12,tzinfo=timezone.utc)
        def __call__(self):return self.now
        def advance(self,seconds):self.now+=timedelta(seconds=seconds)
    return Clock()


@pytest.fixture
def store(tmp_path,clock):return Store(tmp_path/'babel.db',clock)


@pytest.fixture
def bank(store):return store.create_bank('安全知识')


def make_question(kind='single',number=1):
    options='' if kind=='boolean' else 'A. 检查电线\nB. 湿手操作\nC. 切断电源'
    answer='正确' if kind=='boolean' else 'A,C' if kind=='multiple' else 'A'
    return parse_question(['安全','用电',kind,f'{kind} 测试题 {number}',options,answer,'先确保人员安全。','备注'])


@pytest.fixture
def populated(store,bank):
    store.import_questions(bank,[make_question(k,i) for k in ('boolean','single','multiple') for i in range(1,5)],'seed.xlsx')
    return store,bank


def config(**kwargs):
    return {'counts':{'boolean':1,'single':1,'multiple':1},'scores':{'boolean':2,'single':4,'multiple':8},'limit_seconds':60,'pass_score':10,**kwargs}
