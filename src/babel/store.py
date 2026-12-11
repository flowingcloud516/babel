"""Transactional local persistence. Each operation owns its SQLite connection."""
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
import json
import math
from pathlib import Path
import random
import sqlite3
import time

from .domain import TYPES, Question, allocate


def encode(value):
    return json.dumps(value,ensure_ascii=False)


def utcnow():
    return datetime.now(timezone.utc)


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

    def last_configuration(self,bank):
        """Practice and exams share the bank's last successfully started configuration."""
        with self.connection() as db:
            self._bank(db,bank)
            row=db.execute('SELECT mode,config_json FROM sessions WHERE bank_id=? ORDER BY id DESC LIMIT 1',(bank,)).fetchone()
            if not row:
                return None
            result=json.loads(row['config_json'])
            result['practice_mode']='sequential' if row['mode']=='sequential' else 'random'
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
        selected=[]
        for k in TYPES:
            pool=[q for q in questions if q['type']==k]
            selected.extend(pool[:counts[k]] if mode=='sequential' else random.SystemRandom().sample(pool,counts[k]))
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
            self._bank(db,bank)
            if not db.execute('SELECT id FROM questions WHERE id=? AND bank_id=? AND deleted_at IS NULL',(question_id,bank)).fetchone():
                raise ValueError('题目不属于当前题库或已删除')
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
                for table in ('banks','questions','imports','sessions','session_items'):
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
            return recovery
        finally:
            candidate.close()
