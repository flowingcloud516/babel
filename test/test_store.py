import json
import sqlite3
import pytest
from babel.store import Store
from conftest import make_question,config


def test_import_dedupe_and_override(store,bank):
    q=make_question()
    assert store.import_questions(bank,[q,q],'a')['accepted']==1
    assert store.import_questions(bank,[q],'b')['skipped']==1
    assert store.import_questions(bank,[q],'c',keep_rows=[0])['accepted']==1
    assert store.import_questions(bank,[q],'d',dedupe=False)['accepted']==1
    assert len(store.questions(bank))==3
    assert len(store.imports(bank))==4


def test_import_atomic_rollback(store,bank):
    class Broken:
        @property
        def fingerprint(self):raise ValueError('broken')
    with pytest.raises(ValueError):store.import_questions(bank,[make_question(),Broken()],'bad')
    assert not store.questions(bank) and not store.imports(bank)


def test_bank_isolation(store,bank):
    other=store.create_bank('其他');q=make_question()
    store.import_questions(bank,[q],'a');store.import_questions(other,[q],'b')
    assert len(store.questions(bank))==len(store.questions(other))==1
    store.rename_bank(bank,'新名称');assert store.banks()[0]['name']=='新名称'
    store.delete_bank(bank)
    with pytest.raises(ValueError):store.questions(bank)
    assert len(store.banks())==1


def test_ratio_no_replacement(populated):
    store,bank=populated
    sid=store.start(bank,'exam',config(sampling='ratio',total_count=5,ratios={'boolean':40,'single':40,'multiple':20}))
    items=store.items(sid)
    assert len({x['question_id'] for x in items})==5
    assert json.loads(store.session(sid)['config_json'])['counts']=={'boolean':2,'single':2,'multiple':1}


@pytest.mark.parametrize('kwargs',[
    {'counts':{'single':20}}, {'sampling':'ratio','total_count':3,'ratios':{'single':50}},
    {'counts':{'single':-1}}, {'limit_seconds':0}, {'pass_score':500}, {'scores':{'single':float('nan')}}])
def test_bad_configuration(populated,kwargs):
    store,bank=populated
    with pytest.raises(ValueError):store.start(bank,'exam',config(**kwargs))
    assert not store.active()


def test_exam_hides_answers_and_idempotent_score(populated,clock):
    store,bank=populated;sid=store.start(bank,'exam',config())
    for item in store.items(sid):
        assert 'answer' not in item['question'] and 'explanation' not in item['question']
    raw=store.items(sid,public=False)
    for item in raw:store.answer(sid,item['position'],item['question']['answer'],flagged=True)
    clock.advance(10);first=store.submit(sid);clock.advance(10);second=store.submit(sid)
    assert first==second
    assert first['earned_score']==14 and first['elapsed_seconds']==10
    assert all(x['flagged'] and x['is_correct'] for x in store.items(sid))
    with pytest.raises(ValueError):store.answer(sid,1,[])
    assert len(store.history(bank))==1


def test_multiple_partial_and_unanswered(populated):
    store,bank=populated;sid=store.start(bank,'exam',config())
    item=next(x for x in store.items(sid,public=False) if x['question']['type']=='multiple')
    store.answer(sid,item['position'],item['question']['answer'][:1],True)
    assert store.submit(sid)['earned_score']==0
    stats=store.statistics(bank);assert stats['wrong']==1 and stats['unanswered']==2 and stats['covered']==1


def test_restart_and_deadline(populated,clock):
    store,bank=populated;sid=store.start(bank,'exam',config())
    item=store.items(sid,public=False)[0];store.answer(sid,1,item['question']['answer'],True)
    reopened=Store(store.path,clock);assert reopened.recover()[0]['id']==sid
    assert reopened.items(sid)[0]['flagged']
    clock.advance(60)
    assert not reopened.recover()
    result=reopened.session(sid);assert result['status']=='submitted' and result['elapsed_seconds']==60
    assert result['earned_score']==item['possible_score']


def test_cannot_answer_after_deadline(populated,clock):
    store,bank=populated;sid=store.start(bank,'exam',config());clock.advance(61)
    with pytest.raises(ValueError):store.answer(sid,1,['o1'])
    assert store.session(sid)['status']=='submitted'
    assert not any(x['selected'] for x in store.items(sid))


def test_practice_draft_then_feedback(populated):
    store,bank=populated;sid=store.start(bank,'random',config())
    item=store.items(sid,public=False)[0]
    store.answer(sid,1,item['question']['answer'],elapsed=4,commit=False)
    assert 'answer' not in store.items(sid)[0]['question']
    store.answer(sid,1,item['question']['answer'],elapsed=3)
    assert store.items(sid)[0]['is_correct']==1
    assert 'explanation' in store.items(sid)[0]['question']
    assert store.statistics(bank)['covered']==0
    store.submit(sid);assert store.statistics(bank)['correct']==1
    assert store.session(sid)['elapsed_seconds']==7


def test_snapshot_survives_question_edit(populated):
    store,bank=populated;sid=store.start(bank,'sequential',config());original=store.items(sid,public=False)[0]['question']
    with store.connection() as db:db.execute('UPDATE questions SET stem=?,version=2 WHERE id=?',('新题干',original['id']))
    store.submit(sid)
    assert store.items(sid)[0]['question']['stem']==original['stem']


def test_one_active_and_block_delete(populated):
    store,bank=populated;store.start(bank,'random',config())
    with pytest.raises(ValueError):store.start(bank,'random',config())
    with pytest.raises(ValueError):store.delete_bank(bank)


def test_statistics_bank_and_mode_isolation(populated):
    store,bank=populated;sid=store.start(bank,'random',config());item=store.items(sid,public=False)[0];store.answer(sid,1,item['question']['answer']);store.submit(sid)
    other=store.create_bank('其他');store.import_questions(other,[make_question()],'a')
    assert store.statistics(other)['covered']==0
    assert store.statistics(bank,'exam')['covered']==0
    assert store.statistics(bank,'practice')['covered']==1


def test_backup_restore(store,bank,tmp_path):
    store.import_questions(bank,[make_question()],'a');backup=tmp_path/'copy.db';store.backup(backup)
    store.create_bank('多余题库');recovery=store.restore(backup)
    assert recovery.is_file() and len(store.banks())==1
    assert len(store.questions(bank))==1
    with pytest.raises(ValueError):store.backup(backup)


def test_invalid_backup_unchanged(store,bank,tmp_path):
    bad=tmp_path/'bad.db';bad.write_text('not a database')
    with pytest.raises((ValueError,sqlite3.DatabaseError)):store.restore(bad)
    assert store.banks()[0]['id']==bank


def test_practice_draft_not_counted_as_correct(populated):
    store,bank=populated;sid=store.start(bank,'random',config());q=store.items(sid,public=False)[0]['question']
    store.answer(sid,1,q['answer'],commit=False)
    store.submit(sid)
    assert store.statistics(bank)['correct']==0
    assert store.statistics(bank)['unanswered']==3
    assert store.items(sid)[0]['selected']==[]


def test_restore_wrong_schema_unchanged(store,bank,tmp_path):
    p=tmp_path/'fake.db';db=sqlite3.connect(p);db.executescript('PRAGMA user_version=1; CREATE TABLE banks(id INTEGER);');db.close()
    with pytest.raises(ValueError):store.restore(p)
    assert len(store.banks())==1


def test_package_schema_matches_design():
    from pathlib import Path
    assert Path('docs/schema.sql').read_text(encoding='utf-8-sig')==Path('src/babel/schema.sql').read_text(encoding='utf-8-sig')


def test_future_version_refused(tmp_path):
    path=tmp_path/'future.db';db=sqlite3.connect(path);db.execute('PRAGMA user_version=999');db.close()
    with pytest.raises(ValueError,match='版本'):Store(path)


def test_restore_blocked_during_exam(populated,tmp_path):
    store,bank=populated;backup=tmp_path/'copy.db';store.backup(backup);store.start(bank,'exam',config())
    with pytest.raises(ValueError,match='进行中'):store.restore(backup)


def test_latest_answer_drives_wrong_filter(populated):
    store,bank=populated
    for correct in [False,True]:
        sid=store.start(bank,'sequential',config());q=store.items(sid,public=False)[0]['question'];selection=q['answer'] if correct else [next(o['id'] for o in q['options'] if o['id'] not in q['answer'])];store.answer(sid,1,selection);store.submit(sid)
        assert (q['id'] in store.statistics(bank)['wrong_ids'])== (not correct)


@pytest.mark.parametrize('mode',['random','exam','sequential'])
def test_fixed_question_type_order(populated,mode):
    store,bank=populated
    sid=store.start(bank,mode,config(sampling='ratio',total_count=5,ratios={'boolean':40,'single':40,'multiple':20}))
    assert [x['question']['type'] for x in store.items(sid)]==['boolean','boolean','single','single','multiple']


def test_last_configuration_per_bank_and_restart(populated,clock):
    store,bank=populated
    assert store.last_configuration(bank) is None
    sid=store.start(bank,'exam',config(counts={'boolean':2,'single':1,'multiple':1},scores={'boolean':3,'single':5,'multiple':9}))
    store.submit(sid)
    other=store.create_bank('隔离题库')
    assert store.last_configuration(other) is None
    assert Store(store.path,clock).last_configuration(bank)['scores']['multiple']==9
    with pytest.raises(ValueError):store.start(bank,'exam',config(counts={'single':999}))
    assert store.last_configuration(bank)['counts']['boolean']==2
    sid=store.start(bank,'random',config(counts={'single':2}));store.submit(sid)
    assert store.last_configuration(bank)['counts']['single']==2


def test_question_history_counts_streak_and_ignored_unanswered(populated,clock):
    store,bank=populated
    question_id=store.questions(bank)[0]['id']
    assert store.question_history(bank,question_id)['attempts']==0
    for value in [True,False,True,True,None]:
        sid=store.start(bank,'sequential',config());item=store.items(sid,public=False)[0];q=item['question']
        if value is not None:
            selected=q['answer'] if value else [next(o['id'] for o in q['options'] if o['id'] not in q['answer'])]
            store.answer(sid,1,selected)
        clock.advance(1);store.submit(sid)
    history=store.question_history(bank,question_id)
    assert (history['attempts'],history['wrong'],history['correct_streak'])==(4,1,2)
    sid=store.start(bank,'sequential',config());store.answer(sid,1,[])
    assert store.question_history(bank,question_id)==history


def test_question_history_bank_isolation_and_limit(populated,clock):
    store,bank=populated;question_id=store.questions(bank)[0]['id'];other=store.create_bank('其他')
    with pytest.raises(ValueError):store.question_history(other,question_id)
    for _ in range(12):
        sid=store.start(bank,'sequential',config());q=store.items(sid,public=False)[0]['question'];store.answer(sid,1,q['answer']);clock.advance(1);store.submit(sid)
    history=store.question_history(bank,question_id)
    assert history['attempts']==history['correct_streak']==12 and len(history['recent'])==10
    assert history['recent'][0]['session_id']==sid
