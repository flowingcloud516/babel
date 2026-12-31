import json
import sqlite3
import pytest
from babel.store import Store
from babel.domain import parse_question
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


def test_favorites_isolated_from_flags_and_banks(populated,clock):
    store,bank=populated
    other=store.create_bank('另一个题库')
    for mode in ('exam','sequential'):
        sid=store.start(bank,mode,config())
        first,second=store.items(sid)[:2]
        qid=first['question_id']
        store.answer(sid,second['position'],[],flagged=True)
        for _ in range(2):
            store.set_favorite(bank,qid,True)
        assert Store(store.path,clock).favorite_ids(bank)=={qid}
        assert not store.favorite_ids(other)
        with pytest.raises(ValueError):
            store.set_favorite(other,qid,False)
        store.submit(sid)
        assert [i['flagged'] for i in store.items(sid)[:2]]==[0,1]
        store.set_favorite(bank,qid,False)
        assert not store.favorite_ids(bank)
        assert store.items(sid)[1]['flagged']


def test_edits_keep_identity_attempts_and_snapshots(populated):
    store,bank=populated
    sid=store.start(bank,'sequential',config())
    source=store.items(sid,public=False)[0]['question']
    qid=source['id']
    store.set_favorite(bank,qid,True)
    edited=parse_question(['消防','检查','single','新题干','A. 甲\nB. 乙','B','新解析','新备注'])
    other=store.create_bank('其他')
    with pytest.raises(ValueError):
        store.update_question(other,qid,edited,source['version'])
    store.update_question(bank,qid,edited,source['version'])
    with pytest.raises(ValueError):
        store.update_question(bank,qid,make_question(),source['version'])
    updated=store.questions(bank)[0]
    assert (updated['id'],updated['version'],updated['import_id'])==(qid,source['version']+1,source['import_id'])
    assert updated['fingerprint']==edited.fingerprint
    for key,value in edited.to_dict().items():
        assert updated[key]==value
    assert store.import_questions(bank,[edited],'again')['skipped']==1
    store.answer(sid,1,source['answer'])
    store.submit(sid)
    assert store.items(sid)[0]['question']==source
    assert store.items(sid)[0]['is_correct']
    assert store.question_history(bank,qid)['attempts']==1
    assert store.favorite_ids(bank)=={qid}
    next_sid=store.start(bank,'sequential',config(shuffle_single=False))
    assert next(i['question'] for i in store.items(next_sid,public=False) if i['question_id']==qid)==updated


def test_original_v1_open_restore_and_new_backup(populated,clock,tmp_path):
    store,bank=populated
    sid=store.start(bank,'sequential',config(shuffle_single=False))
    q=store.items(sid,public=False)[0]['question']
    store.answer(sid,1,q['answer'],flagged=True)
    store.submit(sid)
    legacy=tmp_path/'original.db'
    store.backup(legacy)
    with sqlite3.connect(legacy) as db:
        db.execute('DROP TABLE favorites')
        assert db.execute("SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0]==5
        assert db.execute('PRAGMA user_version').fetchone()[0]==1
    original_copy=tmp_path/'original-copy.db'
    original_copy.write_bytes(legacy.read_bytes())
    for current in (Store(original_copy,clock),store):
        if current is store:
            current.restore(legacy)
        assert current.favorite_ids(bank)==set()
        assert current.items(sid)[0]['flagged']
        assert current.question_history(bank,q['id'])['attempts']==1
        current.set_favorite(bank,q['id'],True)
        assert current.favorite_ids(bank)=={q['id']}
    backup=tmp_path/'updated.db'
    store.backup(backup)
    store.set_favorite(bank,q['id'],False)
    store.restore(backup)
    assert store.favorite_ids(bank)=={q['id']}
    with sqlite3.connect(legacy) as db:
        assert not db.execute("SELECT 1 FROM sqlite_master WHERE name='favorites'").fetchone()


def test_invalid_favorites_backup_preserves_current_data(populated,tmp_path):
    store,bank=populated
    qid=store.questions(bank)[0]['id']
    store.set_favorite(bank,qid,True)
    invalid=tmp_path/'bad.db'
    store.backup(invalid)
    with sqlite3.connect(invalid) as db:
        db.executescript('DROP TABLE favorites; CREATE TABLE favorites(wrong TEXT)')
    with pytest.raises(ValueError):
        store.restore(invalid)
    assert store.favorite_ids(bank)=={qid}


@pytest.mark.parametrize('mode',['sequential','random'])
def test_fewer_completed_attempts_per_type(populated,mode):
    store,bank=populated
    kinds=('boolean','single','multiple')
    groups=[[q['id'] for q in store.questions(bank) if q['type']==kind] for kind in kinds]
    for run_mode in ('sequential','exam'):
        sid=store.start(bank,run_mode,config(counts=dict.fromkeys(kinds,4)))
        for item in store.items(sid,public=False):
            group=groups[kinds.index(item['question']['type'])]
            index=group.index(item['question_id'])
            if index==0 or (index==1 and run_mode=='exam'):
                store.answer(sid,item['position'],item['question']['answer'])
            elif index==2 and run_mode=='sequential':
                store.answer(sid,item['position'],item['question']['answer'],commit=False)
        store.submit(sid)
    sid=store.start(bank,mode,config(sampling='sliders',counts=dict.fromkeys(kinds,3),prefer_less_practiced=True))
    ids=[i['question_id'] for i in store.items(sid)]
    for n,group in enumerate(groups):
        chunk=ids[n*3:n*3+3]
        assert set(chunk[:2])==set(group[2:])
        if mode=='sequential':
            assert chunk[:2]==group[2:]
        assert chunk[2]==group[1]
    store.submit(sid)
    sid=store.start(bank,'sequential',config(sampling='sliders'))
    assert [i['question_id'] for i in store.items(sid)]==[g[0] for g in groups]


def test_attempt_summary_and_wrong_priority_by_type(populated, monkeypatch):
    store, bank = populated
    kinds = ('boolean', 'single', 'multiple')
    groups = [[q['id'] for q in store.questions(bank) if q['type'] == k] for k in kinds]
    outcomes = {qid: index for group in groups for index, qid in enumerate(group)}
    settings = config(counts=dict.fromkeys(kinds, 4), shuffle_single=False)
    # Equal submission timestamps deliberately exercise the session-id tie breaker.
    for mode in ('sequential', 'exam', 'random'):
        sid = store.start(bank, mode, settings)
        for item in store.items(sid, public=False):
            index = outcomes[item['question_id']]
            q = item['question']
            if (index == 0 and mode != 'random') or (index == 1 and mode == 'exam'):
                store.answer(sid, item['position'], [next(o['id'] for o in q['options'] if o['id'] not in q['answer'])])
            elif index == 0 or (index == 2 and mode == 'sequential'):
                store.answer(sid, item['position'], q['answer'])
            elif index == 3 and mode != 'exam':
                store.answer(sid, item['position'], q['answer'], commit=False)
        store.submit(sid)
    stats = store.attempt_summary(bank)
    assert len(stats) == 9
    for a, b, c, d in groups:
        assert stats[a] == dict(question_id=a, attempts=3, wrong=2, last_correct=1)
        assert stats[b] == dict(question_id=b, attempts=1, wrong=1, last_correct=0)
        assert stats[c] == dict(question_id=c, attempts=1, wrong=0, last_correct=1)
        assert d not in stats
    other = store.create_bank('另一题库')
    store.import_questions(other, [make_question()], 'seed')
    active = store.start(other, 'sequential', config())
    store.answer(active, 1, ['o2'])
    assert store.attempt_summary(other) == {}
    store.submit(active)
    assert len(store.attempt_summary(other)) == 1 and store.attempt_summary(bank) == stats

    shuffles = []
    def reverse_pool(self, pool):
        shuffles.append(len(pool))
        pool.reverse()
    monkeypatch.setattr('babel.store.random.SystemRandom.shuffle', reverse_pool)
    for count in range(1, 5):
        sid = store.start(bank, 'random', config(counts=dict.fromkeys(kinds, count), draw_strategy='wrong', shuffle_single=False))
        ids = [item['question_id'] for item in store.items(sid)]
        expected = [qid for a,b,c,d in groups for qid in [b,a,d,c][:count]]
        assert ids == expected and len(ids) == len(set(ids))
        store.submit(sid)
    assert shuffles == [4] * 12
    assert store.attempt_summary(bank) == stats
    sid = store.start(bank, 'sequential', dict(settings, sampling='sliders', draw_strategy='wrong'))
    assert [i['question_id'] for i in store.items(sid)] == [qid for g in groups for qid in g]
    store.submit(sid)
    monkeypatch.setattr('babel.store.random.SystemRandom.sample', lambda self, pool, n: pool[:n])
    for mode in ('exam', 'random'):
        sid = store.start(bank, mode, dict(settings, draw_strategy='wrong' if mode=='exam' else 'random', prefer_less_practiced=True))
        assert [i['question_id'] for i in store.items(sid)] == [qid for g in groups for qid in g]
        store.submit(sid)


@pytest.mark.parametrize('legacy, expected', [(True, 'less'), (False, 'random')])
def test_draw_preferences_by_bank_and_mode(populated, clock, legacy, expected):
    store, bank = populated
    other = store.create_bank('另一题库')
    store.import_questions(other, [make_question()], 'seed')
    store.submit(store.start(bank, 'random', config(prefer_less_practiced=legacy)))
    assert store.last_configuration(bank)['draw_strategy'] == expected
    store.submit(store.start(other, 'random', config(counts={'single':1}, draw_strategy='less')))
    store.submit(store.start(bank, 'random', config(draw_strategy='wrong')))
    store.submit(store.start(bank, 'sequential', config(prefer_less_practiced=True)))
    store.submit(store.start(bank, 'exam', config(counts={'single':2}, pass_score=4)))
    restored = Store(store.path, clock).last_configuration(bank)
    assert restored['draw_strategy'] == 'wrong' and restored['prefer_less_practiced']
    assert restored['counts']['single'] == 2
    assert store.last_configuration(other)['draw_strategy'] == 'less'


def test_single_label_shuffle_stable_and_scored_by_id(store,bank,clock):
    question=parse_question(['分类','','single','选择颜色','1. 蓝色\n2. 绿色','1','应选 1。'])
    store.import_questions(bank,[question],'seed')
    source=store.questions(bank)[0]
    previous=source['options']
    for mode in ('sequential','random','sequential','random'):
        sid=store.start(bank,mode,config(counts={'single':1}))
        snapshot=store.items(sid)[0]['question']
        options=snapshot['options']
        assert [o['id'] for o in options]!=[o['id'] for o in previous]
        assert [o['label'] for o in options]==['1','2']
        assert {o['original_label'] for o in options}=={'1','2'}
        assert Store(store.path,clock).items(sid)[0]['question']==snapshot
        correct=next(o['id'] for o in options if o['text']=='蓝色')
        store.answer(sid,1,[correct])
        store.submit(sid)
        reviewed=store.items(sid)[0]
        assert reviewed['is_correct'] and reviewed['question']['answer']==[correct]
        assert reviewed['question']['options']==options
        previous=options
    assert store.questions(bank)==[source]


@pytest.mark.parametrize('dependent',['以上皆是','上述选项都正确','A 和 B','Ａ、Ｂ 均正确','All of the above'])
def test_order_dependent_options_preserved(store,bank,dependent):
    question=parse_question(['','','single','选择描述','A. 甲\nB. 乙\nC. '+dependent,'C','解析'])
    store.import_questions(bank,[question],'seed')
    sid=store.start(bank,'sequential',config())
    q=store.items(sid)[0]['question']
    assert q['options']==question.options and q['shuffle_note']


@pytest.mark.parametrize('mode,settings',[('exam',{'shuffle_single':True,'prefer_less_practiced':True}),
                                         ('random',{'shuffle_single':False}),('sequential',{})])
def test_unchanged_source_order_for_exams_and_other_types(populated,mode,settings):
    store,bank=populated
    originals={q['id']:q for q in store.questions(bank)}
    sid=store.start(bank,mode,config(**settings))
    for item in store.items(sid,public=False):
        q=item['question']
        if mode!='sequential' or q['type']!='single':
            assert q==originals[q['id']]
