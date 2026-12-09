"""PySide6 desktop UI. No browser or HTTP server is used."""
import html
import json
import math
from pathlib import Path
import time
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, QObject, Signal, QRunnable, QThreadPool
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,
    QPushButton,QComboBox,QListWidget,QTableWidget,QTableWidgetItem,QHeaderView,QLineEdit,QCheckBox,
    QSpinBox,QDoubleSpinBox,QTextBrowser,QSplitter,QMessageBox,QFileDialog,QInputDialog,QDialog,
    QDialogButtonBox,QAbstractItemView,QButtonGroup,QRadioButton,QProgressDialog,QTabWidget)
from .domain import TYPES,TYPE_NAMES,HEADERS,allocate
from .excel import read_excel,write_excel

STYLE='''
QWidget {font-family: "Microsoft YaHei"; font-size: 16px; color: #253956;}
QMainWindow, QDialog {background: #F3F6FB;}
QLabel#heading {font-size: 25px; font-weight: bold; color: #263F4B; padding: 8px 0;}
QLabel#muted {color: #63738A;}
QListWidget#nav {background: #263F4B; color: white; border: 0; padding: 14px; font-size: 17px;}
QListWidget#nav::item {padding: 15px 8px; border-radius: 9px;}
QListWidget#nav::item:selected {background: #527C91;}
QPushButton {background: white; border: 1px solid #D6DFEC; padding: 9px 16px; border-radius: 10px;}
QPushButton:hover {background: #EAF1FF;}
QPushButton#primary {background: #527C91; color: white; border: 0;}
QPushButton:disabled, QPushButton#primary:disabled {background: #E4E9F1; color: #91A0B5;}
QLineEdit,QSpinBox,QDoubleSpinBox,QComboBox {background: white; border: 1px solid #D6DFEC; border-radius: 9px; padding: 7px;}
QTableWidget,QTextBrowser,QListWidget {background: white; border: 1px solid #DCE4EF; border-radius: 9px;}
QHeaderView::section {background: #EAF1FB; padding: 10px; border: 0; font-weight: bold;}
QRadioButton,QCheckBox {padding: 8px; spacing: 8px;}
QTabBar::tab {padding: 10px 24px; background: #E8EEF8;}
QTabBar::tab:selected {background: white; color: #527C91;}
QWidget#configCard {background: #FFFFFF; border-radius: 14px;}
QLabel#help {background: #EEF5F5; color: #4D6B70; padding: 12px; border-radius: 9px;}
QSpinBox,QDoubleSpinBox,QComboBox {min-height: 26px; selection-background-color: #789EAE;}
QComboBox::drop-down {border: none; width: 26px;}
QSpinBox::up-button,QDoubleSpinBox::up-button {border: none; background: #EDF3F6; border-top-right-radius: 8px; width: 22px;}
QSpinBox::down-button,QDoubleSpinBox::down-button {border: none; background: #EDF3F6; border-bottom-right-radius: 8px; width: 22px;}
QLineEdit:focus,QSpinBox:focus,QDoubleSpinBox:focus,QComboBox:focus {border: 1px solid #86ABB5;}
QLabel#field {color: #71818B; font-size: 14px; padding-top: 6px;}

'''

_ARROW_DIR=Path(__file__).with_name('assets').as_posix()
STYLE += f"""
QComboBox::down-arrow,QSpinBox::down-arrow,QDoubleSpinBox::down-arrow {{image: url({_ARROW_DIR}/down.svg); width: 12px; height: 10px;}}
QSpinBox::up-arrow,QDoubleSpinBox::up-arrow {{image: url({_ARROW_DIR}/up.svg); width: 12px; height: 10px;}}
"""


class OptionLabel(QLabel):
    """A wrapping option caption that forwards clicks to its answer control."""
    def __init__(self,text,button):
        super().__init__(text)
        self.button=button
    def mouseReleaseEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.button.click()
            event.accept()
        else:
            super().mouseReleaseEvent(event)


def heading(text):
    w=QLabel(text);w.setObjectName('heading');return w


def table(headers,rows):
    w=QTableWidget(len(rows),len(headers));w.setHorizontalHeaderLabels(headers)
    w.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    w.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    w.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    w.verticalHeader().hide()
    w.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    for i,row in enumerate(rows):
        for j,v in enumerate(row):w.setItem(i,j,QTableWidgetItem(str(v)))
    return w


def browser(text=''):
    w=QTextBrowser();w.setPlainText(text);return w


def explain(q,selected=None,correct=None):
    labels={o['id']:o['label'] for o in q['options']}
    lines=[]
    if selected is not None:
        lines.append('回答正确' if correct else '未作答' if not selected else '回答错误')
        lines.append('你的答案：'+('、'.join(labels[x] for x in selected) or '未作答'))
    lines += ['正确答案：'+'、'.join(labels[x] for x in q['answer']), '', '解析', q.get('explanation') or '暂无解析']
    return '\n'.join(lines)


class JobSignals(QObject):
    done=Signal(object)
    failed=Signal(str)


class Job(QRunnable):
    def __init__(self,fn):super().__init__();self.fn=fn;self.signals=JobSignals()
    def run(self):
        try:self.signals.done.emit(self.fn())
        except Exception as exc:self.signals.failed.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self,store):
        super().__init__();QApplication.instance().setStyle('Fusion');self.store=store;self.sid=None;self.position=0;self.loading=False;self.marked_at=time.monotonic();self.busy=False
        self.setWindowTitle('Babel · 本地练题');self.resize(1280,820);self.setMinimumSize(1020,680);self.setStyleSheet(STYLE)
        root=QWidget();self.setCentralWidget(root);outer=QHBoxLayout(root);outer.setContentsMargins(0,0,0,0)
        self.nav=QListWidget();self.nav.setObjectName('nav');self.nav.setFixedWidth(190);self.nav.addItems(['题库管理','练习','模拟考试','浏览','统计','设置与备份']);outer.addWidget(self.nav)
        right=QWidget();r=QVBoxLayout(right);r.setContentsMargins(25,18,25,18);outer.addWidget(right,1)
        top=QHBoxLayout();top.addWidget(heading('BABEL'));top.addStretch();top.addWidget(QLabel('当前题库'));self.bank_combo=QComboBox();self.bank_combo.setMinimumWidth(240);top.addWidget(self.bank_combo);r.addLayout(top)
        self.body=QWidget();self.body_layout=QVBoxLayout(self.body);self.body_layout.setContentsMargins(0,0,0,0);r.addWidget(self.body,1)
        self.nav.currentRowChanged.connect(self.navigate);self.bank_combo.currentIndexChanged.connect(self.navigate)
        self.refresh_banks();self.nav.setCurrentRow(0)
        self.timer=QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(500)
        active=self.store.recover()
        if active:
            self.sid=active[0]['id'];self.bank_combo.setCurrentIndex(self.bank_combo.findData(active[0]['bank_id']));self.open_session(self.sid)

    def error(self,message):QMessageBox.warning(self,'提示',str(message))
    def guarded(self,fn):
        def run(*_):
            try:fn()
            except Exception as exc:self.error(exc)
        return run
    def button(self,text,fn,primary=False):
        w=QPushButton(text);w.clicked.connect(self.guarded(fn))
        if primary:w.setObjectName('primary')
        return w
    def run_job(self,fn,done):
        if self.busy:raise ValueError('请等待当前任务完成')
        self.busy=True;self.nav.setEnabled(False);self.bank_combo.setEnabled(False)
        progress=QProgressDialog('正在处理本地文件…',None,0,0,self);progress.setWindowModality(Qt.WindowModality.ApplicationModal);progress.setMinimumDuration(0);progress.show()
        job=Job(fn);self._job=job
        def finish():
            self.busy=False;progress.close();self.nav.setEnabled(not self.sid);self.bank_combo.setEnabled(not self.sid)
        def good(value):finish();self.guarded(lambda:done(value))()
        def bad(message):finish();self.error(message)
        job.signals.done.connect(good);job.signals.failed.connect(bad);QThreadPool.globalInstance().start(job)
    @property
    def bank(self):return self.bank_combo.currentData()
    def refresh_banks(self):
        current=self.bank;self.bank_combo.blockSignals(True);self.bank_combo.clear()
        for b in self.store.banks():self.bank_combo.addItem(f"{b['name']}（{b['count']} 道）",b['id'])
        at=self.bank_combo.findData(current);self.bank_combo.setCurrentIndex(max(at,0));self.bank_combo.blockSignals(False)
    def clear(self):
        while self.body_layout.count():
            item=self.body_layout.takeAt(0)
            if item.widget():item.widget().hide();item.widget().deleteLater()
    def navigate(self,*_):
        if self.sid:return
        self.clear();idx=self.nav.currentRow()
        if idx==0:self.bank_page();return
        if idx==5:self.settings_page();return
        if self.bank is None:self.body_layout.addWidget(heading('请先创建并导入一个题库'));return
        try:[None,self.config_page,self.config_page,self.browse_page,self.stats_page][idx]()
        except Exception as exc:self.error(exc)
    def bank_page(self):
        self.body_layout.addWidget(heading('题库管理'))
        bar=QWidget();b=QHBoxLayout(bar);b.setContentsMargins(0,0,0,0)
        for name,fn in [('新建题库',self.create_bank),('改名',self.rename_bank),('删除题库',self.delete_bank),('导入 Excel',self.import_excel),('导出题库',self.export_excel),('下载模板',self.template)]:
            button=self.button(name,fn,name=='导入 Excel');button.setEnabled(self.bank is not None or name in ('新建题库','下载模板'));b.addWidget(button)
        self.body_layout.addWidget(bar)
        banks=self.store.banks();bank_table=table(['题库','题量','创建时间'],[[b['name'],b['count'],b['created_at']] for b in banks]);self.body_layout.addWidget(bank_table,2)
        bank_table.setToolTip('点击一行即可切换当前题库；后续操作作用于选中的题库。')
        for i,bank in enumerate(banks):
            if bank['id']==self.bank:bank_table.selectRow(i)
        bank_table.cellClicked.connect(lambda row,_:self.bank_combo.setCurrentIndex(self.bank_combo.findData(banks[row]['id'])))
        self.body_layout.addWidget(heading('导入记录'))
        logs=self.store.imports(self.bank) if self.bank else []
        self.body_layout.addWidget(table(['时间','文件','成功','跳过'],[[x['created_at'],x['filename'],x['accepted'],x['skipped']] for x in logs]),1)
    def create_bank(self):
        name,ok=QInputDialog.getText(self,'新建题库','题库名称')
        if ok:
            bank=self.store.create_bank(name);self.refresh_banks();self.bank_combo.setCurrentIndex(self.bank_combo.findData(bank));self.navigate()
    def rename_bank(self):
        if not self.bank:raise ValueError('请先选择题库')
        name,ok=QInputDialog.getText(self,'改名','新名称')
        if ok:self.store.rename_bank(self.bank,name);self.refresh_banks();self.navigate()
    def delete_bank(self):
        if self.bank and QMessageBox.question(self,'删除题库','确定删除当前题库？历史记录仍会保留在数据库中。')==QMessageBox.StandardButton.Yes:
            self.store.delete_bank(self.bank);self.refresh_banks();self.navigate()
    def template(self):
        path,_=QFileDialog.getSaveFileName(self,'保存八列模板','题库模板.xlsx','Excel (*.xlsx)')
        if path:self.run_job(lambda:write_excel(path),lambda _:self.statusBar().showMessage('模板已保存',5000))
    def import_excel(self):
        if not self.bank:raise ValueError('请先创建题库')
        path,_=QFileDialog.getOpenFileName(self,'导入题库','','Excel (*.xlsx)')
        if not path:return
        header=QMessageBox.question(self,'表头','第一行是否为表头？',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No|QMessageBox.StandardButton.Cancel)
        if header==QMessageBox.StandardButton.Cancel:return
        bank=self.bank;existing=self.store.questions(bank)
        self.run_job(lambda:read_excel(path,header==QMessageBox.StandardButton.Yes,existing),lambda preview:self.preview_import(bank,path,preview))
    def preview_import(self,bank,path,preview):
        dialog=QDialog(self);dialog.setWindowTitle('导入预览');dialog.resize(1000,650);layout=QVBoxLayout(dialog)
        layout.addWidget(heading(f'有效 {len(preview.questions)} 行 · 重复候选 {len(preview.duplicates)} 行 · 错误 {len(preview.errors)} 行'))
        dedupe=QCheckBox('启用去重（取消勾选则保留重复）');dedupe.setChecked(True);layout.addWidget(dedupe)
        rows=[]
        existing=self.store.questions(bank);seen={q['fingerprint']:q['stem']+'\n'+'\n'.join(o['text'] for o in q['options']) for q in existing}
        for i,q in enumerate(preview.questions):
            prior=seen.get(q.fingerprint,'')
            rows.append([preview.rows[i],q.stem,'\n'.join(o['label']+'. '+o['text'] for o in q.options),prior if i in preview.duplicates else '新题'])
            seen[q.fingerprint]=q.stem+'\n'+'\n'.join(o['text'] for o in q.options)
        view=table(['Excel 行','导入题干','导入选项','重复参照'],rows);view.setWordWrap(True);view.resizeRowsToContents();layout.addWidget(view,1)
        keeps=QWidget();kl=QVBoxLayout(keeps);checks={}
        for index in preview.duplicates:
            cb=QCheckBox(f'仍保留 Excel 第 {preview.rows[index]} 行：{preview.questions[index].stem[:50]}');checks[index]=cb;kl.addWidget(cb)
        if checks:
            from PySide6.QtWidgets import QScrollArea
            scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(keeps);scroll.setMaximumHeight(140);layout.addWidget(scroll)
        if preview.errors:
            layout.addWidget(browser('\n'.join(f"行 {e['row']}：{e['reason']}" for e in preview.errors)))
            layout.addWidget(QLabel('存在错误时整批不导入，请修正源文件后重试。'))
        actions=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);actions.button(QDialogButtonBox.StandardButton.Ok).setText('确认导入');actions.button(QDialogButtonBox.StandardButton.Ok).setEnabled(not preview.errors);actions.accepted.connect(dialog.accept);actions.rejected.connect(dialog.reject);layout.addWidget(actions)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            keep=[i for i,cb in checks.items() if cb.isChecked()];dedupe_enabled=dedupe.isChecked()
            def done(result):self.refresh_banks();self.navigate();QMessageBox.information(self,'导入完成',f"成功 {result['accepted']} 道，跳过 {result['skipped']} 道")
            self.run_job(lambda:self.store.import_questions(bank,preview.questions,Path(path).name,dedupe_enabled,keep),done)
    def export_excel(self):
        if not self.bank:raise ValueError('请先选择题库')
        d=QDialog(self);d.setWindowTitle('选择导出字段');v=QVBoxLayout(d);checks=[]
        for i,name in enumerate(HEADERS):
            cb=QCheckBox(name+('（必选）' if i in (3,4,5) else ''));cb.setChecked(True);cb.setEnabled(i not in (3,4,5));checks.append(cb);v.addWidget(cb)
        v.addWidget(QLabel('完整八列可再次导入，部分字段导出用于阅读。'))
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(d.accept);buttons.rejected.connect(d.reject);v.addWidget(buttons)
        if d.exec()!=QDialog.DialogCode.Accepted:return
        path,_=QFileDialog.getSaveFileName(self,'导出 Excel','题库.xlsx','Excel (*.xlsx)')
        if path:
            questions=self.store.questions(self.bank);fields=[i for i,c in enumerate(checks) if c.isChecked()]
            self.run_job(lambda:write_excel(path,questions,fields),lambda _:self.statusBar().showMessage('导出完成',5000))
    def config_page(self):
        exam=self.nav.currentRow()==2;self.body_layout.addWidget(heading('模拟考试配置' if exam else '练习配置'))
        wrapper=QWidget();wrapper.setObjectName('configCard');layout=QVBoxLayout(wrapper);layout.setContentsMargins(20,16,20,20);layout.setSpacing(14);self.body_layout.addWidget(wrapper)
        self.practice_mode=QComboBox();self.practice_mode.addItems(['抽题练习','顺序练习'])
        if not exam:
            layout.addWidget(QLabel('练习方式'));layout.addWidget(self.practice_mode)
        row=QHBoxLayout();row.setSpacing(16)
        def field(label,control):
            panel=QWidget();v=QVBoxLayout(panel);v.setContentsMargins(0,0,0,0);caption=QLabel(label);caption.setObjectName('field');v.addWidget(caption);v.addWidget(control);row.addWidget(panel,1);return panel,caption
        self.sampling=QComboBox();self.sampling.addItems(['按数量','按比例']);field('组题方式',self.sampling)
        self.total_count=QSpinBox();self.total_count.setRange(1,100000);self.total_count.setValue(25)
        self.total_panel,self.total_caption=field('总题数',self.total_count)
        self.ratio_source=QComboBox();self.ratio_source.addItems(['自定义比例','沿用题库比例'])
        self.ratio_panel,_=field('比例来源',self.ratio_source);layout.addLayout(row)
        self.mode_help=QLabel();self.mode_help.setObjectName('help');self.mode_help.setWordWrap(True);layout.addWidget(self.mode_help)
        grid=QGridLayout();layout.addLayout(grid);self.available=self.store.counts(self.bank);self.count_boxes={};self.ratio_boxes={};self.score_boxes={};self.actual_labels={}
        self.column_headers=[]
        for col,t in enumerate(['题型','可用题数','抽取数量','比例 %','实际题数','每题分值']):
            label=QLabel(t);self.column_headers.append(label);grid.addWidget(label,0,col)
        for i,k in enumerate(TYPES,1):
            grid.addWidget(QLabel(TYPE_NAMES[k]),i,0);grid.addWidget(QLabel(str(self.available[k])),i,1)
            count=QSpinBox();count.setRange(0,100000);count.setValue(min(5,self.available[k]));self.count_boxes[k]=count;grid.addWidget(count,i,2)
            ratio=QDoubleSpinBox();ratio.setRange(0,100);ratio.setDecimals(2);ratio.setValue(40 if i<3 else 20);self.ratio_boxes[k]=ratio;grid.addWidget(ratio,i,3)
            actual=QLabel('');self.actual_labels[k]=actual;grid.addWidget(actual,i,4)
            score=QDoubleSpinBox();score.setRange(0,10000);score.setValue(2 if i==1 else 4 if i==2 else 8);self.score_boxes[k]=score;grid.addWidget(score,i,5);score.setEnabled(True)
            count.valueChanged.connect(self.update_config);ratio.valueChanged.connect(self.update_config);score.valueChanged.connect(self.update_config)
        self.pass_score=QDoubleSpinBox();self.pass_score.setRange(0,100000000);self.pass_score.setValue(60);self.time_limit=QSpinBox();self.time_limit.setRange(1,1440);self.time_limit.setValue(30)
        if exam:
            line=QHBoxLayout();line.addWidget(QLabel('及格线'));line.addWidget(self.pass_score);line.addWidget(QLabel('时限（分钟）'));line.addWidget(self.time_limit);layout.addLayout(line)
        self.auto=QCheckBox('判断 / 单选自动下一题（需要阅读解析时可关闭）');layout.addWidget(self.auto);self.auto.setVisible(not exam)
        self.config_summary=QLabel();self.config_summary.setWordWrap(True);layout.addWidget(self.config_summary);self.start_button=self.button('开始考试' if exam else '开始练习',self.start_session,True);layout.addWidget(self.start_button);self.body_layout.addStretch()
        for w in (self.sampling,self.ratio_source,self.practice_mode):w.currentIndexChanged.connect(self.update_config)
        self.total_count.valueChanged.connect(self.update_config);self.pass_score.valueChanged.connect(self.update_config);self.restore_configuration();self.update_config()
    def restore_configuration(self):
        config=self.store.last_configuration(self.bank)
        if not config:return
        controls=[self.practice_mode,self.sampling,self.total_count,self.ratio_source,self.pass_score,self.time_limit,self.auto,*self.count_boxes.values(),*self.ratio_boxes.values(),*self.score_boxes.values()]
        for control in controls:control.blockSignals(True)
        try:
            self.practice_mode.setCurrentIndex(int(config.get('practice_mode')=='sequential'))
            self.sampling.setCurrentIndex(int(config.get('sampling')=='ratio'))
            self.ratio_source.setCurrentIndex(int(config.get('ratio_source')=='bank'))
            self.total_count.setValue(config.get('total_count',25))
            for key in TYPES:
                self.count_boxes[key].setValue(config.get('counts',{}).get(key,0))
                self.ratio_boxes[key].setValue(config.get('ratios',{}).get(key,0))
                self.score_boxes[key].setValue(config.get('scores',{}).get(key,self.score_boxes[key].value()))
            passing=config.get('pass_score')
            if passing is not None:self.pass_score.setValue(passing)
            self.time_limit.setValue(max(1,int(config.get('limit_seconds',1800)/60)))
            self.auto.setChecked(config.get('auto_next',False))
        finally:
            for control in controls:control.blockSignals(False)

    def config_values(self):
        sequential=self.nav.currentRow()==1 and self.practice_mode.currentIndex()==1
        ratio=self.sampling.currentIndex()==1
        config={'sampling':'ratio' if ratio else 'count','total_count':self.total_count.value(),'ratio_source':'bank' if self.ratio_source.currentIndex()==1 else 'custom','ratios':{k:self.ratio_boxes[k].value() for k in TYPES},'counts':{k:self.count_boxes[k].value() for k in TYPES},'scores':{k:self.score_boxes[k].value() for k in TYPES},'pass_score':self.pass_score.value(),'limit_seconds':self.time_limit.value()*60,'auto_next':self.auto.isChecked()}
        counts=self.available if sequential and not ratio else allocate(config['total_count'],self.available if config['ratio_source']=='bank' else config['ratios']) if ratio else config['counts']
        if ratio and config['ratio_source']=='custom' and not math.isclose(sum(config['ratios'].values()),100,abs_tol=1e-7):raise ValueError('比例合计必须为 100%')
        if not sum(counts.values()):raise ValueError('至少选择一道题')
        for k in TYPES:
            if counts[k]>self.available[k]:raise ValueError(f'{TYPE_NAMES[k]}题量不足，请调整数量或比例')
        return config,counts,sequential
    def update_config(self,*_):
        sequential=self.nav.currentRow()==1 and self.practice_mode.currentIndex()==1
        ratio=self.sampling.currentIndex()==1
        self.sampling.setEnabled(True);self.total_count.setEnabled(True);self.ratio_source.setEnabled(True)
        self.total_panel.setVisible(ratio);self.ratio_panel.setVisible(ratio)
        self.column_headers[2].setVisible(not ratio and not sequential);self.column_headers[3].setVisible(ratio)
        self.mode_help.setText('先设置总题数，再选择比例来源。自定义比例合计须为 100%；沿用题库比例会按当前可用题量计算。' if ratio else '顺序练习将依次练习题库中的全部题目；切换“按比例”可选取部分题目。' if sequential else '分别填写判断、单选、多选的抽取数量，总题数由三项相加。需要指定总题数和分配比例时，请切换“按比例”。')
        for k in TYPES:
            self.count_boxes[k].setVisible(not ratio and not sequential)
            self.ratio_boxes[k].setVisible(ratio)
            self.ratio_boxes[k].setToolTip('当前沿用题库比例，切换比例来源为“自定义比例”即可编辑。' if self.ratio_source.currentIndex() else '填写该题型占总题数的百分比。')
            self.count_boxes[k].setEnabled(not sequential and not ratio)
            self.ratio_boxes[k].setEnabled(ratio and self.ratio_source.currentIndex()==0)
        try:
            config,counts,sequential=self.config_values();ratio=self.sampling.currentIndex()==1
            for k in TYPES:
                self.count_boxes[k].setEnabled(not sequential and not ratio);self.ratio_boxes[k].setEnabled(ratio and self.ratio_source.currentIndex()==0);self.actual_labels[k].setText(str(counts[k]))
            self.total_count.setEnabled(ratio);self.ratio_source.setEnabled(ratio);self.sampling.setEnabled(True)
            total=sum(counts[k]*config['scores'][k] for k in TYPES)
            if self.nav.currentRow()==2 and (total<=0 or self.pass_score.value()>total):
                raise ValueError(f'总分 {total:g} 分，及格线不能超过总分且总分必须大于零')
            self.config_summary.setText(f'实际共 {sum(counts.values())} 道'+(f'，总分 {total:g} 分。' if self.nav.currentRow()==2 else '。')+'比例尾数自动分配，题型不足时不会用其他题型补齐。')
            self.start_button.setEnabled(True)
        except ValueError as exc:self.config_summary.setText(str(exc));self.start_button.setEnabled(False)
    def start_session(self):
        config,_,sequential=self.config_values();mode='exam' if self.nav.currentRow()==2 else 'sequential' if sequential else 'random';sid=self.store.start(self.bank,mode,config);self.open_session(sid)
    def open_session(self,sid):
        self.sid=sid;self.position=0;self.nav.setEnabled(False);self.bank_combo.setEnabled(False)
        self.exam_started_mono=time.monotonic();self.exam_remaining=None
        s=self.store.session(sid)
        self.auto_state=json.loads(s['config_json']).get('auto_next',False)
        if s['deadline_at']:
            self.exam_remaining=max(0,(datetime.fromisoformat(s['deadline_at'])-self.store.clock()).total_seconds())
        self.show_question()
    def show_question(self):
        self.pending_next=None;self.loading=True;self.clear();s=self.store.session(self.sid);self.current_items=self.store.items(self.sid);item=self.current_items[self.position];q=item['question'];self.revealed=bool(item['answered_at'])
        self.body_layout.addWidget(heading(f"第 {self.position+1} / {len(self.current_items)} 题 · {TYPE_NAMES[q['type']]}"))
        top=QWidget();tl=QHBoxLayout(top);tl.setContentsMargins(0,0,0,0);self.clock_label=QLabel();tl.addWidget(self.clock_label);self.flag=QCheckBox('标记可疑');self.flag.setChecked(bool(item['flagged']));self.flag.setVisible(s['mode']=='exam');tl.addWidget(self.flag);self.auto_next=QCheckBox('自动下一题');self.auto_next.setChecked(self.auto_state);self.auto_next.setVisible(s['mode']!='exam');tl.addWidget(self.auto_next);tl.addStretch();self.body_layout.addWidget(top)
        stem=browser(q['stem']);stem.setMaximumHeight(150);self.body_layout.addWidget(stem)
        split=QSplitter();left=QWidget();ll=QVBoxLayout(left);ll.setContentsMargins(0,0,10,0);self.option_buttons=[];self.group=QButtonGroup(self);self.group.setExclusive(q['type']!='multiple')
        for o in q['options']:
            cb=QCheckBox(o['label']+'. '+o['text']) if q['type']=='multiple' else QRadioButton(o['label']+'. '+o['text']);cb.setChecked(o['id'] in item['selected']);cb.setProperty('option_id',o['id']);cb.setMinimumHeight(48);self.group.addButton(cb);self.option_buttons.append(cb)
            option_row=QWidget();option_layout=QHBoxLayout(option_row);option_layout.setContentsMargins(0,0,0,0);caption=OptionLabel(o['label']+'. '+o['text'],cb);caption.setWordWrap(True);caption.setTextFormat(Qt.TextFormat.PlainText);cb.setText('');option_layout.addWidget(cb);option_layout.addWidget(caption,1);ll.addWidget(option_row);cb.clicked.connect(self.guarded(self.selection_changed))
        ll.addStretch();split.addWidget(left)
        right=QWidget();rl=QVBoxLayout(right);rl.setContentsMargins(10,0,0,0);self.feedback=browser();rl.addWidget(self.feedback,1);self.enlarge_button=self.button('放大阅读解析',lambda:self.enlarge(self.feedback.toPlainText()));rl.addWidget(self.enlarge_button);split.addWidget(right);split.setSizes([500,500]);self.body_layout.addWidget(split,1)
        if 'answer' in q:self.feedback.setPlainText(explain(q,item['selected'],item['is_correct']))
        else:self.feedback.setPlainText('考试交卷后显示答案与解析。' if s['mode']=='exam' else '选择答案后点击“提交答案”，在此查看解析。')
        self.enlarge_button.setEnabled('answer' in q)
        self.auto_next.toggled.connect(lambda value:setattr(self,'auto_state',value))
        self.flag.toggled.connect(self.guarded(lambda:self.save_current(commit=s['mode']=='exam' or self.revealed)))
        card=QComboBox();self.answer_card=card;card.setMinimumWidth(330)
        previous_kind=None
        for i,x in enumerate(self.current_items):
            if previous_kind!=x['question']['type']:
                card.addItem('── '+TYPE_NAMES[x['question']['type']]+' ──',None)
                card.model().item(card.count()-1).setEnabled(False)
                previous_kind=x['question']['type']
            card.addItem(f"{TYPE_NAMES[x['question']['type']]} / {i+1} · {'已答' if x['answered_at'] else '未答'}{' · 可疑' if x['flagged'] else ''}",i)
        card.setCurrentIndex(card.findData(self.position));card.activated.connect(self.guarded(lambda:self.goto(card.currentData())))
        line=QWidget();bl=QHBoxLayout(line);bl.setContentsMargins(0,0,0,0);prev=self.button('上一题',lambda:self.goto(self.position-1));prev.setEnabled(self.position>0);bl.addWidget(prev);bl.addWidget(card)
        self.submit_answer_button=self.button(('保存本题' if self.position+1==len(self.current_items) else '保存并下一题') if s['mode']=='exam' else '提交答案',self.submit_answer,True);bl.addWidget(self.submit_answer_button)
        if s['mode']!='exam':
            next_button=self.button('下一题' if self.position+1<len(self.current_items) else '最后一题',lambda:self.goto(self.position+1));next_button.setEnabled(self.position+1<len(self.current_items));bl.addWidget(next_button)
        bl.addWidget(self.button('交卷' if s['mode']=='exam' else '结束练习',self.finish_session));self.body_layout.addWidget(line)
        self.marked_at=time.monotonic();self.loading=False;self.update_clock()
    def selected(self):return [b.property('option_id') for b in self.option_buttons if b.isChecked()]
    def save_current(self,commit=False):
        if self.loading or self.sid is None:return
        elapsed=int(time.monotonic()-self.marked_at);self.marked_at+=elapsed
        self.store.answer(self.sid,self.position+1,self.selected(),self.flag.isChecked(),elapsed,commit=commit)
        for i,item in enumerate(self.store.items(self.sid)):
            self.answer_card.setItemText(self.answer_card.findData(i),f"{TYPE_NAMES[item['question']['type']]} / {i+1} · {'已答' if item['answered_at'] else '未答'}{' · 可疑' if item['flagged'] else ''}")
    def selection_changed(self):
        if self.loading:return
        session=self.store.session(self.sid)
        auto=session['mode']!='exam' and self.auto_next.isChecked() and self.current_items[self.position]['question']['type']!='multiple'
        self.save_current(commit=session['mode']=='exam' or auto);self.revealed=auto
        if auto:
            self.show_question();self.schedule_next()
        elif session['mode']!='exam':
            self.feedback.setPlainText('选择已保存。点击“提交答案”查看解析。');self.enlarge_button.setEnabled(False)
    def submit_answer(self):
        session=self.store.session(self.sid)
        if session['mode']!='exam' and not self.selected():raise ValueError('请先选择答案')
        self.save_current(commit=True);self.revealed=True
        if session['mode']=='exam' and self.position+1<len(self.current_items):self.position+=1
        self.show_question()
        if session['mode']!='exam':self.schedule_next()
    def schedule_next(self):
        if self.position+1>=len(self.current_items):return
        token=(self.sid,self.position,time.monotonic());self.pending_next=token
        self.submit_answer_button.setText('3 秒后进入下一题');self.submit_answer_button.setEnabled(False)
        for button in self.option_buttons:button.setEnabled(False)
        def advance():
            if self.pending_next==token and self.sid==token[0] and self.position==token[1]:
                self.goto(self.position+1)
        QTimer.singleShot(3000,advance)
    def goto(self,index):
        if 0<=index<len(self.current_items):
            self.save_current(commit=self.store.session(self.sid)['mode']=='exam' or self.revealed);self.position=index;self.show_question()
    def update_clock(self):
        if self.sid is None:return
        s=self.store.session(self.sid)
        if s['mode']=='exam':
            utc_left=(datetime.fromisoformat(s['deadline_at'])-self.store.clock()).total_seconds()
            mono_left=self.exam_remaining-(time.monotonic()-self.exam_started_mono)
            remaining=max(0,math.ceil(min(utc_left,mono_left)));self.clock_label.setText(f'剩余时间 {remaining//60:02}:{remaining%60:02}')
        else:
            elapsed=s['elapsed_seconds']+int(time.monotonic()-self.marked_at);self.clock_label.setText(f'已用时 {elapsed//60:02}:{elapsed%60:02}')
    def tick(self):
        if not self.sid or self.loading:return
        try:
            s=self.store.session(self.sid)
            if s['status']=='submitted':self.complete_session();return
            if s['mode']=='exam' and (self.store.expired(s) or time.monotonic()-self.exam_started_mono>=self.exam_remaining):
                # Every selection is already persisted; do not accept late answers.
                self.store.submit(self.sid);self.complete_session();return
            self.update_clock()
        except Exception as exc:self.error(exc)
    def finish_session(self):
        self.save_current(commit=self.store.session(self.sid)['mode']=='exam' or self.revealed)
        items=self.store.items(self.sid);empty=sum(not x['answered_at'] for x in items)
        sid=self.sid
        if QMessageBox.question(self,'确认结束',f'还有 {empty} 道未提交答案，确定结束本次会话？')==QMessageBox.StandardButton.Yes and self.sid==sid:
            self.store.submit(sid);self.complete_session()
    def complete_session(self):
        sid=self.sid;s=self.store.session(sid);self.sid=None;self.pending_next=None;self.nav.setEnabled(True);self.bank_combo.setEnabled(True);self.nav.blockSignals(True);self.nav.setCurrentRow(3);self.nav.blockSignals(False);self.clear()
        title='练习已结束'
        if s['mode']=='exam':title=f"考试结束：{s['earned_score']:g} / {s['total_score']:g} 分，{'已通过' if s['earned_score']>=s['pass_score'] else '未通过'}"
        self.body_layout.addWidget(heading(title));self.body_layout.addWidget(self.button('查看本次回顾',lambda:self.review(sid),True));self.body_layout.addWidget(self.button('返回浏览',self.browse_page));self.body_layout.addStretch()
    def enlarge(self,text):
        d=QDialog(self);d.setWindowTitle('解析');d.resize(850,650);layout=QVBoxLayout(d);content=browser(text);content.setStyleSheet('font-size:18px; padding:16px;');layout.addWidget(content);layout.addWidget(self.button('关闭',d.accept));d.exec()
    def browse_page(self):
        self.clear();self.body_layout.addWidget(heading('浏览与回顾'));tabs=QTabWidget();self.body_layout.addWidget(tabs,1)
        browse=QWidget();bv=QVBoxLayout(browse);filters=QHBoxLayout();cat1=QComboBox();cat2=QComboBox();kind=QComboBox();search=QLineEdit();search.setPlaceholderText('搜索题干');wrong=QCheckBox('仅错题')
        questions=self.store.questions(self.bank);wrong_ids=self.store.statistics(self.bank)['wrong_ids'];cat1.addItem('全部一层分类','');cat2.addItem('全部二层分类','');kind.addItem('全部题型','')
        for k in sorted({q['category1'] for q in questions}):cat1.addItem(k or '未分类',k)
        for k in TYPES:kind.addItem(TYPE_NAMES[k],k)
        for w in (cat1,cat2,kind,search,wrong):filters.addWidget(w)
        bv.addLayout(filters);split=QSplitter();listing=QListWidget();detail=browser();split.addWidget(listing);split.addWidget(detail);split.setSizes([300,700]);bv.addWidget(split,1)
        def show_item():
            item=listing.currentItem()
            if item:
                q=item.data(Qt.ItemDataRole.UserRole);detail.setPlainText(q['stem']+'\n\n'+'\n'.join(o['label']+'. '+o['text'] for o in q['options'])+'\n\n'+explain(q))
            else:detail.setPlainText('暂无符合条件的题目')
        def refresh(*_):
            listing.clear()
            for q in questions:
                if cat1.currentData() and q['category1']!=cat1.currentData():continue
                if cat2.currentData() and q['category2']!=cat2.currentData():continue
                if kind.currentData() and q['type']!=kind.currentData():continue
                if search.text().casefold() not in q['stem'].casefold():continue
                if wrong.isChecked() and q['id'] not in wrong_ids:continue
                listing.addItem(q['stem']);listing.item(listing.count()-1).setData(Qt.ItemDataRole.UserRole,q)
            listing.setCurrentRow(0);show_item()
        def subcategories(*_):
            cat2.blockSignals(True);cat2.clear();cat2.addItem('全部二层分类','')
            for k in sorted({q['category2'] for q in questions if not cat1.currentData() or q['category1']==cat1.currentData()}):cat2.addItem(k or '未分类',k)
            cat2.blockSignals(False);refresh()
        cat1.currentIndexChanged.connect(subcategories);cat2.currentIndexChanged.connect(refresh);kind.currentIndexChanged.connect(refresh);search.textChanged.connect(refresh);wrong.toggled.connect(refresh);listing.currentRowChanged.connect(show_item);subcategories();tabs.addTab(browse,'题库浏览')
        for mode,label in [('exam','考试回顾'),('practice','练习回顾')]:
            page=QWidget();pv=QVBoxLayout(page);history=[s for s in self.store.history(self.bank) if (s['mode']=='exam')==(mode=='exam')]
            rows=[]
            for s in history:
                items=self.store.items(s['id']);wrong_count=sum(bool(x['answered_at']) and not x['is_correct'] for x in items);empty=sum(not x['answered_at'] for x in items);flags=sum(bool(x['flagged']) for x in items)
                rows.append([datetime.fromisoformat(s['started_at']).astimezone().strftime('%m-%d %H:%M'),f"{s['earned_score']:g}/{s['total_score']:g}" if mode=='exam' else '练习',f"{s['elapsed_seconds']//60}:{s['elapsed_seconds']%60:02}",f'{wrong_count} / {empty} / {flags}'])
            t=table(['开始时间','得分','耗时','错题 / 未答 / 可疑'],rows);pv.addWidget(t)
            def open_selected(t=t,history=history):
                if t.currentRow()<0:raise ValueError('请先选择一条记录')
                self.review(history[t.currentRow()]['id'])
            open_button=self.button('查看所选回顾',open_selected,True);open_button.setEnabled(bool(history))
            if history:t.selectRow(0)
            else:pv.addWidget(QLabel('暂无已完成记录，结束练习或考试后可在这里回顾。'))
            t.cellDoubleClicked.connect(self.guarded(open_selected));pv.addWidget(open_button);tabs.addTab(page,label)
    def review(self,sid):
        s=self.store.session(sid)
        if s['status']!='submitted':raise ValueError('交卷后才能查看回顾')
        if s['bank_id']!=self.bank:raise ValueError('回顾记录不属于当前题库')
        self.clear();self.body_layout.addWidget(heading('本次考试回顾' if s['mode']=='exam' else '本次练习回顾'));self.body_layout.addWidget(self.button('返回浏览与记录',self.browse_page))
        filter_box=QComboBox();filter_box.addItems(['全部题目','错题','未答','可疑']);self.body_layout.addWidget(filter_box)
        split=QSplitter();listing=QListWidget();question=browser();feedback=browser();split.addWidget(listing);split.addWidget(question);split.addWidget(feedback);split.setSizes([200,430,470]);self.body_layout.addWidget(split,1);items=self.store.items(sid)
        def show():
            item=listing.currentItem()
            if not item:question.setPlainText('暂无符合此筛选条件的题目');feedback.clear();return
            x=item.data(Qt.ItemDataRole.UserRole)
            if not x:return
            q=x['question'];question.setPlainText(q['stem']+'\n\n'+'\n'.join(('☑ ' if o['id'] in x['selected'] else '□ ')+o['label']+'. '+o['text'] for o in q['options']));feedback.setPlainText(('★ 考试时标记可疑\n\n' if x['flagged'] else '')+explain(q,x['selected'],x['is_correct']))
        def refresh(*_):
            listing.clear()
            previous_kind=None
            for x in items:
                f=filter_box.currentIndex()
                if f==1 and (not x['answered_at'] or x['is_correct']):continue
                if f==2 and x['answered_at']:continue
                if f==3 and not x['flagged']:continue
                if previous_kind!=x['question']['type']:
                    listing.addItem('── '+TYPE_NAMES[x['question']['type']]+' ──')
                    listing.item(listing.count()-1).setFlags(Qt.ItemFlag.NoItemFlags)
                    previous_kind=x['question']['type']
                state='未答' if not x['answered_at'] else '正确' if x['is_correct'] else '错误'
                listing.addItem(f"{x['position']} · {state}"+(' ★' if x['flagged'] else ''));listing.item(listing.count()-1).setData(Qt.ItemDataRole.UserRole,x)
            listing.setCurrentRow(1 if listing.count()>1 else -1);show()
        listing.currentRowChanged.connect(show);filter_box.currentIndexChanged.connect(refresh);refresh();self.body_layout.addWidget(self.button('放大阅读解析',lambda:self.enlarge(feedback.toPlainText()) if feedback.toPlainText() else self.statusBar().showMessage('当前没有可阅读的解析，请选择一道题。',5000)))
    def stats_page(self):
        self.body_layout.addWidget(heading('题库统计'));mode=QComboBox();mode.addItems(['全部','仅练习','仅考试']);self.body_layout.addWidget(mode);content=QWidget();layout=QVBoxLayout(content);self.body_layout.addWidget(content,1)
        def refresh(*_):
            while layout.count():
                w=layout.takeAt(0).widget()
                if w:w.deleteLater()
            data=self.store.statistics(self.bank)
            if mode.currentIndex():
                # All practice modes share a combined statistics view.
                if mode.currentIndex()==2:data=self.store.statistics(self.bank,'exam')
                else:
                    data=self.store.statistics(self.bank,'practice')
            layout.addWidget(heading(f"覆盖率 {data['coverage']:.0%}（{data['covered']}/{data['total']}）   已答正确率 {data['accuracy']:.0%}"))
            layout.addWidget(QLabel(f"正确 {data['correct']} 次 / 错误 {data['wrong']} 次 / 未答 {data['unanswered']} 次"))
            layout.addWidget(table(['时间','模式','正确','错误','未答'],[[datetime.fromisoformat(x['started_at']).astimezone().strftime('%m-%d %H:%M'),x['mode'],x['correct'],x['wrong'],x['unanswered']] for x in reversed(data['trend'])]))
            layout.addWidget(heading('分类表现'));layout.addWidget(table(['一层分类','已答次数','正确率'],[[k,v['answered'],f"{v['correct']/v['answered']:.0%}"] for k,v in data['categories'].items()]))
        mode.currentIndexChanged.connect(refresh);refresh()
    def settings_page(self):
        self.body_layout.addWidget(heading('本地数据与备份'));label=QLabel(f'数据库位置：{self.store.path}');label.setTextFormat(Qt.TextFormat.PlainText);label.setWordWrap(True);self.body_layout.addWidget(label);self.body_layout.addWidget(self.button('备份完整数据库',self.backup));self.body_layout.addWidget(self.button('从备份恢复',self.restore));self.body_layout.addWidget(QLabel('软件离线运行，无需登录。升级软件时请保留数据目录。'));self.body_layout.addStretch()
    def backup(self):
        path,_=QFileDialog.getSaveFileName(self,'选择新的备份文件','Babel-backup.db','SQLite (*.db)')
        if path:self.run_job(lambda:self.store.backup(path),lambda _:QMessageBox.information(self,'完成','备份已保存'))
    def restore(self):
        path,_=QFileDialog.getOpenFileName(self,'选择备份','','SQLite (*.db)')
        if path and QMessageBox.question(self,'确认恢复','恢复会替换当前数据，恢复前会自动备份。是否继续？')==QMessageBox.StandardButton.Yes:
            def done(saved):self.refresh_banks();self.navigate();QMessageBox.information(self,'完成',f'已恢复。原数据库备份：{saved}')
            self.run_job(lambda:self.store.restore(path),done)
    def closeEvent(self,event):
        if self.busy:self.error('请等待文件任务完成后再退出');event.ignore();return
        if self.sid:
            try:
                if not self.store.expired(self.store.session(self.sid)):self.save_current(commit=self.store.session(self.sid)['mode']=='exam' or self.revealed)
            except Exception as exc:self.error(exc);event.ignore();return
        self.pending_next=None;self.timer.stop();event.accept()
