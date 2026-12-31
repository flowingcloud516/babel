"""Transactional local persistence. Each operation owns its SQLite connection."""
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
import json
import math
from pathlib import Path
import random
import re
import sqlite3
import time
import unicodedata

from .domain import TYPES, Question, allocate


# Additive extension for original five-table v1 files and backups.
FAVORITES_SQL = 'CREATE TABLE IF NOT EXISTS favorites(question_id INTEGER PRIMARY KEY REFERENCES questions(id) ON DELETE CASCADE)'


def encode(value):
    return json.dumps(value,ensure_ascii=False)


def draw_strategy(config):
    strategy=config.get('draw_strategy')
    if strategy in ('random','less','wrong'):
        return strategy
    return 'less' if config.get('prefer_less_practiced') else 'random'


def utcnow():
    return datetime.now(timezone.utc)


def depends_on_order(question):
    parts=[question['stem'],*(o['text'] for o in question['options'])]
    text=unicodedata.normalize('NFKC','\n'.join(parts))
    if re.search(r'(?:以上|上述|上面|前述|前[两二三四])(?:各?个?选项|答案|说法|项|种)?\s*(?:都|全|均|皆|任一|所有|全部|综合|正确|错误)|\b(?:all|none|both) of the above\b',text,re.I):
        return True
    labels='|'.join(re.escape(o['label']) for o in question['options'])
    label=rf'(?<![a-zA-Z0-9])(?:{labels})(?![a-zA-Z0-9])'
    return bool(re.search(rf'{label}\s*(?:项|选项)?\s*(?:和|与|或|及|、|,|&|/|\+|and|or)\s*{label}|(?:选项|选|答案是)\s*{label}|{label}\s*(?:项|选项)',text,re.I))


def shuffle_options(question,previous,rng):
    """Keep grading IDs stable. Only change the new practice snapshot."""
    if depends_on_order(question):
        question['shuffle_note']='题目内容涉及选项顺序，本题保留原序。'
        return
    options=question['options']
    labels=[o['label'] for o in options]
    prior=[o['id'] for o in previous or options]
    rng.shuffle(options)
    if [o['id'] for o in options]==prior:
        options[0],options[1]=options[1],options[0]
    for label,option in zip(labels,options):
        option['original_label']=option['label']
        option['label']=label


class Store:
    def __init__(self, path, clock=utcnow):
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.clock=clock
        with self.connection() as db:
            version=db.execute('PRAGMA user_version').fetchone()[0]
            if version > 1:
                raise ValueError('数据库版本高于当前程序，请升级软件')
            if version == 0:
                if db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchone():
                    raise ValueError('无法识别未标记版本的数据库')
                schema=Path(__file__).with_name('schema.sql').read_text(encoding='utf-8-sig')
                db.executescript('BEGIN;\n'+schema+'\nPRAGMA user_version=1;\nCOMMIT;')
            else:
                db.execute(FAVORITES_SQL)
            db.execute('PRAGMA journal_mode=WAL')

    @contextmanager
    def connection(self):
        db=sqlite3.connect(self.path,timeout=10)
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            with db:
                yield db
        finally:
            db.close()

    def _bank(self,db,bank):
        if not db.execute('SELECT id FROM banks WHERE id=? AND deleted_at IS NULL',(bank,)).fetchone():
            raise ValueError('题库不存在或已删除')

    def banks(self):
        with self.connection() as db:
            return [dict(r) for r in db.execute('SELECT b.*, (SELECT count(*) FROM questions q WHERE q.bank_id=b.id AND q.deleted_at IS NULL) AS count FROM banks b WHERE deleted_at IS NULL ORDER BY b.id')]

    def create_bank(self,name):
        name=name.strip()
        if not name:
            raise ValueError('题库名称不能为空')
        with self.connection() as db:
            return db.execute('INSERT INTO banks(name) VALUES(?)',(name,)).lastrowid

    def rename_bank(self,bank,name):
        if not name.strip():
            raise ValueError('名称不能为空')
        with self.connection() as db:
            self._bank(db,bank)
            db.execute('UPDATE banks SET name=? WHERE id=?',(name.strip(),bank))

    def delete_bank(self,bank):
        with self.connection() as db:
            self._bank(db,bank)
            if db.execute("SELECT id FROM sessions WHERE bank_id=? AND status='active'",(bank,)).fetchone():
                raise ValueError('请先结束该题库的进行中会话')
            db.execute('UPDATE banks SET deleted_at=? WHERE id=?',(self.clock().isoformat(),bank))

    @staticmethod
    def decode_question(row):
        d=dict(row)
        d['options']=json.loads(d.pop('options_json'))
        d['answer']=json.loads(d.pop('answer_json'))
        return d

    def questions(self,bank):
        with self.connection() as db:
            self._bank(db,bank)
            return [self.decode_question(r) for r in db.execute('SELECT * FROM questions WHERE bank_id=? AND deleted_at IS NULL ORDER BY id',(bank,))]

    def favorite_ids(self,bank):
        with self.connection() as db:
            self._bank(db,bank)
            return {r[0] for r in db.execute('''SELECT q.id FROM questions q
                JOIN favorites f ON f.question_id=q.id
                WHERE q.bank_id=? AND q.deleted_at IS NULL''',(bank,))}

    def _check_question(self,db,bank,question_id):
        self._bank(db,bank)
        if not db.execute('SELECT id FROM questions WHERE id=? AND bank_id=? AND deleted_at IS NULL',(question_id,bank)).fetchone():
            raise ValueError('题目不属于当前题库或已删除')

    def set_favorite(self,bank,question_id,enabled):
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            self._check_question(db,bank,question_id)
            if enabled:
                db.execute('INSERT OR IGNORE INTO favorites(question_id) VALUES(?)',(question_id,))
            else:
                db.execute('DELETE FROM favorites WHERE question_id=?',(question_id,))

    def update_question(self,bank,question_id,question: Question,expected_version):
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            self._check_question(db,bank,question_id)
            result=db.execute('''UPDATE questions SET category1=?,category2=?,type=?,stem=?,
                options_json=?,answer_json=?,explanation=?,remark=?,fingerprint=?,version=version+1
                WHERE id=? AND bank_id=? AND version=? AND deleted_at IS NULL''',
                (question.category1,question.category2,question.type,question.stem,
                 encode(question.options),encode(question.answer),question.explanation,
                 question.remark,question.fingerprint,question_id,bank,expected_version))
            if not result.rowcount:
                raise ValueError('题目已被其他操作修改，请刷新后重试')

    def last_configuration(self,bank):
        """Practice and exams share the bank's last successfully started configuration."""
        with self.connection() as db:
            self._bank(db,bank)
            row=db.execute('SELECT mode,config_json FROM sessions WHERE bank_id=? ORDER BY id DESC LIMIT 1',(bank,)).fetchone()
            if not row:
                return None
            result=json.loads(row['config_json'])
            result['practice_mode']='sequential' if row['mode']=='sequential' else 'random'
            # Counts and scores are shared. Each practice mode keeps its own selection preference.
            for mode in ('random','sequential'):
                previous=db.execute('SELECT config_json FROM sessions WHERE bank_id=? AND mode=? ORDER BY id DESC LIMIT 1',(bank,mode)).fetchone()
                settings=json.loads(previous[0]) if previous else result
                if mode=='random':
                    result['draw_strategy']=draw_strategy(settings)
                else:
                    result['prefer_less_practiced']=settings.get('prefer_less_practiced',False)
            return result

    def counts(self,bank):
        result=dict.fromkeys(TYPES,0)
        for q in self.questions(bank):
            result[q['type']]+=1
        return result

    def import_questions(self,bank,questions,filename,dedupe=True,keep_rows=()):
        """keep_rows contains zero-based valid-row indexes explicitly kept despite duplicates."""
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            self._bank(db,bank)
            batch=db.execute('INSERT INTO imports(bank_id,filename,dedupe) VALUES(?,?,?)',(bank,filename,int(dedupe))).lastrowid
            seen={r[0] for r in db.execute('SELECT fingerprint FROM questions WHERE bank_id=? AND deleted_at IS NULL',(bank,))}
            accepted=skipped=0
            for i,q in enumerate(questions):
                if dedupe and q.fingerprint in seen and i not in keep_rows:
                    skipped+=1
                    continue
                db.execute('INSERT INTO questions(bank_id,import_id,category1,category2,type,stem,options_json,answer_json,explanation,remark,fingerprint) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                           (bank,batch,q.category1,q.category2,q.type,q.stem,encode(q.options),encode(q.answer),q.explanation,q.remark,q.fingerprint))
                accepted+=1
                seen.add(q.fingerprint)
            db.execute('UPDATE imports SET accepted=?,skipped=? WHERE id=?',(accepted,skipped,batch))
            return {'accepted':accepted,'skipped':skipped,'id':batch}

    def imports(self,bank):
        with self.connection() as db:
            return [dict(r) for r in db.execute('SELECT * FROM imports WHERE bank_id=? ORDER BY id DESC',(bank,))]

    @staticmethod
    def _attempt_summary(db,bank):
        rows=db.execute('''WITH answered AS (
            SELECT i.question_id,i.is_correct,
                   row_number() OVER (PARTITION BY i.question_id
                       ORDER BY s.submitted_at DESC,s.id DESC,i.id DESC) AS recency
            FROM sessions s JOIN session_items i ON i.session_id=s.id
            WHERE s.bank_id=? AND s.status='submitted' AND i.answered_at IS NOT NULL)
            SELECT question_id,count(*) AS attempts,sum(is_correct=0) AS wrong,
                   max(CASE WHEN recency=1 THEN is_correct END) AS last_correct
            FROM answered GROUP BY question_id''',(bank,))
        return {r['question_id']:dict(r) for r in rows}

    def attempt_summary(self,bank):
        with self.connection() as db:
            self._bank(db,bank)
            return self._attempt_summary(db,bank)

    @staticmethod
    def _select_questions(db,bank,mode,config,questions):
        counts=config['counts']
        rng=random.SystemRandom()
        strategy='random'
        if mode=='random':
            strategy=draw_strategy(config)
        elif mode=='sequential' and config.get('prefer_less_practiced'):
            strategy='less'
        summary=Store._attempt_summary(db,bank) if strategy!='random' else {}

        def priority(q):
            stats=summary.get(q['id'])
            if strategy=='less':
                return stats['attempts'] if stats else 0
            if not stats or not stats['wrong']:
                return 2
            return 1 if stats['last_correct'] else 0

        selected=[]
        for kind in TYPES:
            if not counts[kind]:
                continue
            pool=[q for q in questions if q['type']==kind]
            if mode!='sequential':
                if strategy=='random':
                    selected.extend(rng.sample(pool,counts[kind]))
                    continue
                rng.shuffle(pool)
            if strategy!='random':
                # Stable sort keeps the sequential or random tie order.
                pool.sort(key=priority)
            selected.extend(pool[:counts[kind]])

        if mode!='exam' and counts['single'] and config.get('shuffle_single',True):
            # Join only the latest practice snapshot for each question.
            rows=db.execute('''WITH latest AS (
                SELECT i.question_id,max(s.id) AS session_id FROM sessions s
                JOIN session_items i ON i.session_id=s.id
                WHERE s.bank_id=? AND s.mode!='exam' AND s.status='submitted'
                GROUP BY i.question_id)
                SELECT i.question_id,i.snapshot_json FROM latest l
                JOIN session_items i ON i.session_id=l.session_id AND i.question_id=l.question_id''',(bank,))
            singles={q['id']:q for q in selected if q['type']=='single'}
            previous={qid:json.loads(snapshot)['options'] for qid,snapshot in rows if qid in singles}
            for qid,q in singles.items():
                shuffle_options(q,previous.get(qid),rng)
        return selected

    def start(self,bank,mode,config):
        if mode not in ('sequential','random','exam'):
            raise ValueError('无效的练习模式')
        questions=self.questions(bank)
        config=dict(config)
        available={k:sum(q['type']==k for q in questions) for k in TYPES}
        if mode=='sequential' and config.get('sampling') not in ('ratio','sliders'):
            counts=available
        elif config.get('sampling')=='ratio':
            weights=available if config.get('ratio_source')=='bank' else config.get('ratios',{})
            if config.get('ratio_source')!='bank' and not math.isclose(sum(weights.values()),100,abs_tol=1e-7):
                raise ValueError('比例合计必须为 100%')
            counts=allocate(config.get('total_count',0),weights)
        else:
            counts={k:config.get('counts',{}).get(k,0) for k in TYPES}
        if any(isinstance(v,bool) or not isinstance(v,int) or v<0 for v in counts.values()) or sum(counts.values())==0:
            raise ValueError('题数必须为非负整数，且至少抽取一道')
        for k in TYPES:
            if counts[k]>available[k]:
                raise ValueError(f'{k} 题量不足：需要 {counts[k]}，只有 {available[k]}')
        config['counts']=counts
        scores={k:float(config.get('scores',{}).get(k,0)) if mode=='exam' else 0 for k in TYPES}
        if any(not math.isfinite(x) or x<0 for x in scores.values()):
            raise ValueError('分值必须为有限非负数')
        total=sum(counts[k]*scores[k] for k in TYPES)
        passing=float(config.get('pass_score',0)) if mode=='exam' else None
        limit=float(config.get('limit_seconds',0)) if mode=='exam' else 0
        if mode=='exam' and (not math.isfinite(limit) or limit<=0 or total<=0 or not math.isfinite(passing) or not 0<=passing<=total):
            raise ValueError('请检查考试时限、总分和及格线')
        now=self.clock()
        deadline=(now+timedelta(seconds=limit)).isoformat() if mode=='exam' else None
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            self._bank(db,bank)
            if db.execute("SELECT id FROM sessions WHERE status='active'").fetchone():
                raise ValueError('请先结束或继续已有会话')
            selected=self._select_questions(db,bank,mode,config,questions)
            sid=db.execute('INSERT INTO sessions(bank_id,mode,status,config_json,started_at,deadline_at,pass_score,total_score) VALUES(?,?,\'active\',?,?,?,?,?)',
                           (bank,mode,encode(config),now.isoformat(),deadline,passing,total)).lastrowid
            for pos,q in enumerate(selected,1):
                db.execute('INSERT INTO session_items(session_id,question_id,position,snapshot_json,possible_score) VALUES(?,?,?,?,?)',(sid,q['id'],pos,encode(q),scores[q['type']]))
            return sid

    def session(self,sid):
        with self.connection() as db:
            r=db.execute('SELECT * FROM sessions WHERE id=?',(sid,)).fetchone()
            if not r:
                raise ValueError('会话不存在')
            return dict(r)

    def active(self):
        with self.connection() as db:
            return [dict(r) for r in db.execute("SELECT * FROM sessions WHERE status='active' ORDER BY id")]

    def expired(self,session):
        return bool(session['deadline_at'] and self.clock()>=datetime.fromisoformat(session['deadline_at']))

    def items(self,sid,public=True):
        session=self.session(sid)
        with self.connection() as db:
            result=[]
            for row in db.execute('SELECT * FROM session_items WHERE session_id=? ORDER BY position',(sid,)):
                d=dict(row)
                q=json.loads(d.pop('snapshot_json'))
                d['selected']=json.loads(d.pop('selected_json'))
                if public and session['status']=='active' and (session['mode']=='exam' or not d['answered_at']):
                    q.pop('answer',None)
                    q.pop('explanation',None)
                    d['is_correct']=None
                d['question']=q
                result.append(d)
            return result

    def answer(self,sid,position,selected,flagged=False,elapsed=0,commit=True):
        session=self.session(sid)
        if session['status']!='active':
            raise ValueError('会话已经结束')
        if self.expired(session):
            self.submit(sid)
            raise ValueError('考试已到期，已自动交卷')
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT * FROM session_items WHERE session_id=? AND position=?',(sid,position)).fetchone()
            if not row:
                raise ValueError('题目不存在')
            # Re-check state inside write transaction; prevents answer-after-submit races.
            current=dict(db.execute('SELECT * FROM sessions WHERE id=?',(sid,)).fetchone())
            if current['status']!='active':
                raise ValueError('会话已经结束')
            if self.expired(current):
                raise ValueError('考试已到期')
            q=json.loads(row['snapshot_json'])
            selected=list(selected)
            valid={o['id'] for o in q['options']}
            if len(set(selected))!=len(selected) or not set(selected)<=valid or (q['type']!='multiple' and len(selected)>1):
                raise ValueError('所选答案无效')
            correct=int(set(selected)==set(q['answer'])) if selected and commit and session['mode']!='exam' else None
            seconds=max(0,int(elapsed))
            db.execute('UPDATE session_items SET selected_json=?,flagged=?,answered_at=?,is_correct=?,elapsed_seconds=elapsed_seconds+? WHERE id=?',
                       (encode(selected),int(bool(flagged)),self.clock().isoformat() if selected and (commit or session['mode']=='exam') else None,correct,seconds,row['id']))
            if session['mode']!='exam':
                db.execute('UPDATE sessions SET elapsed_seconds=elapsed_seconds+? WHERE id=?',(seconds,sid))

    def submit(self,sid):
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT * FROM sessions WHERE id=?',(sid,)).fetchone()
            if not row:
                raise ValueError('会话不存在')
            session=dict(row)
            if session['status']=='submitted':
                return session
            total=0
            for r in db.execute('SELECT * FROM session_items WHERE session_id=?',(sid,)).fetchall():
                answer=json.loads(r['selected_json'])
                correct=int(bool(r['answered_at']) and bool(answer) and set(answer)==set(json.loads(r['snapshot_json'])['answer']))
                earned=r['possible_score']*correct
                total+=earned
                db.execute('UPDATE session_items SET is_correct=?,earned_score=?,selected_json=? WHERE id=?',(correct,earned,encode(answer if r['answered_at'] else []),r['id']))
            now=self.clock()
            elapsed=session['elapsed_seconds']
            if session['mode']=='exam':
                end=min(now,datetime.fromisoformat(session['deadline_at']))
                elapsed=max(0,int((end-datetime.fromisoformat(session['started_at'])).total_seconds()))
            db.execute("UPDATE sessions SET status='submitted',submitted_at=?,earned_score=?,elapsed_seconds=? WHERE id=? AND status='active'",(now.isoformat(),total,elapsed,sid))
        return self.session(sid)

    def recover(self):
        for s in self.active():
            if self.expired(s):
                self.submit(s['id'])
        return self.active()

    def history(self,bank,mode=None):
        with self.connection() as db:
            sql="SELECT * FROM sessions WHERE bank_id=? AND status='submitted'"
            args=[bank]
            if mode=='practice':
                sql+=" AND mode IN ('sequential','random')"
            elif mode:
                sql+=' AND mode=?';args.append(mode)
            return [dict(r) for r in db.execute(sql+' ORDER BY id DESC',args)]

    def question_history(self,bank,question_id):
        """Only answered items in submitted sessions count as completed attempts."""
        with self.connection() as db:
            self._check_question(db,bank,question_id)
            rows=[dict(r) for r in db.execute("SELECT s.id AS session_id,s.mode,s.submitted_at,i.answered_at,i.is_correct,i.flagged FROM session_items i JOIN sessions s ON s.id=i.session_id WHERE i.question_id=? AND s.bank_id=? AND s.status='submitted' AND i.answered_at IS NOT NULL ORDER BY s.submitted_at DESC,s.id DESC,i.id DESC",(question_id,bank))]
        correct=sum(bool(r['is_correct']) for r in rows)
        streak=0
        for row in rows:
            if not row['is_correct']:break
            streak+=1
        return {'attempts':len(rows),'correct':correct,'wrong':len(rows)-correct,'correct_streak':streak,'recent':rows[:10]}

    def statistics(self,bank,mode=None):
        questions=self.questions(bank)
        sessions=self.history(bank,mode)
        attempted=set();correct=wrong=unanswered=0;trend=[];categories={};latest={}
        # Oldest to newest to make last-answer filtering deterministic.
        for s in reversed(sessions):
            good=bad=empty=0
            for item in self.items(s['id'],public=False):
                if not item['answered_at']:
                    empty+=1;continue
                attempted.add(item['question_id'])
                latest[item['question_id']]=bool(item['is_correct'])
                if item['is_correct']:good+=1
                else:bad+=1
                cat=item['question']['category1'] or '未分类'
                a=categories.setdefault(cat,{'correct':0,'answered':0})
                a['answered']+=1;a['correct']+=int(bool(item['is_correct']))
            correct+=good;wrong+=bad;unanswered+=empty
            trend.append({**s,'correct':good,'wrong':bad,'unanswered':empty})
        active_ids={q['id'] for q in questions}
        return {'total':len(questions),'covered':len(attempted&active_ids),'correct':correct,'wrong':wrong,'unanswered':unanswered,
                'coverage':len(attempted&active_ids)/len(questions) if questions else 0,'accuracy':correct/(correct+wrong) if correct+wrong else 0,
                'trend':trend,'categories':categories,'wrong_ids':{k for k,v in latest.items() if not v}}

    def backup(self,destination):
        dest=Path(destination)
        if dest.resolve()==self.path.resolve():
            raise ValueError('备份路径不能是当前数据库')
        if dest.exists():
            raise ValueError('备份文件已存在，请选择新文件名')
        with self.connection() as source:
            target=sqlite3.connect(dest)
            try:source.backup(target)
            finally:target.close()

    def restore(self,source):
        source=Path(source).resolve()
        if not source.is_file() or source.resolve()==self.path.resolve():
            raise ValueError('请选择其他有效的备份文件')
        if self.active():
            raise ValueError('请先结束所有进行中的练习或考试')
        candidate=sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)
        try:
            if candidate.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or candidate.execute('PRAGMA user_version').fetchone()[0]!=1:
                raise ValueError('备份损坏或版本不匹配')
            reference=sqlite3.connect(':memory:')
            try:
                reference.executescript(Path(__file__).with_name('schema.sql').read_text(encoding='utf-8-sig'))
                tables=['banks','questions','imports','sessions','session_items']
                if candidate.execute("SELECT 1 FROM sqlite_master WHERE name='favorites' COLLATE NOCASE").fetchone():
                    tables.append('favorites')
                for table in tables:
                    expected=[(r[1],r[2]) for r in reference.execute(f'PRAGMA table_info({table})')]
                    actual=[(r[1],r[2]) for r in candidate.execute(f'PRAGMA table_info({table})')]
                    if expected!=actual:
                        raise ValueError('备份表结构不匹配')
            finally:
                reference.close()
            if candidate.execute('PRAGMA foreign_key_check').fetchone():
                raise ValueError('备份关联数据损坏')
            recovery=self.path.with_name(f'before-restore-{time.time_ns()}.db')
            self.backup(recovery)
            with self.connection() as target:
                candidate.backup(target)
                target.execute(FAVORITES_SQL)
            return recovery
        finally:
            candidate.close()
