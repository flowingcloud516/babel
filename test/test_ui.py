import json
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication,QMessageBox,QPushButton,QComboBox,QTableWidget
import pytest
from babel.ui import MainWindow
from conftest import config


@pytest.fixture(scope='session')
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(app,populated,monkeypatch):
    errors=[]
    monkeypatch.setattr(QMessageBox,'warning',lambda *a:errors.append(a[-1]))
    monkeypatch.setattr(QMessageBox,'information',lambda *a:QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox,'question',lambda *a:QMessageBox.StandardButton.Yes)
    w=MainWindow(populated[0]);w._test_errors=errors;w.show();app.processEvents()
    yield w
    w.close();app.processEvents()
    assert not errors,errors



def test_practice_submission_long_feedback_and_no_leak(window,app):
    window.nav.setCurrentRow(1);window.practice_mode.setCurrentIndex(1);window.start_session();app.processEvents()
    assert '正确答案' not in window.feedback.toPlainText()
    first=window.store.items(window.sid,public=False)[0]
    correct=first['question']['answer'][0]
    button=next(b for b in window.option_buttons if b.property('option_id')==correct)
    QTest.mouseClick(button,Qt.MouseButton.LeftButton);app.processEvents()
    assert '正确答案' not in window.feedback.toPlainText()
    QTest.mouseClick(window.submit_answer_button,Qt.MouseButton.LeftButton);app.processEvents()
    assert '正确答案' in window.feedback.toPlainText()
    assert window.enlarge_button.isEnabled()
    window.goto(1);assert '正确答案' not in window.feedback.toPlainText()
    window.finish_session();app.processEvents()
    assert window.sid is None


def test_auto_next_and_multiple_requires_submit(window,app):
    window.nav.setCurrentRow(1);window.practice_mode.setCurrentIndex(1);window.auto.setChecked(True);window.start_session();app.processEvents()
    QTest.mouseClick(window.option_buttons[0],Qt.MouseButton.LeftButton);app.processEvents()
    assert window.position==0
    assert "正确答案" in window.feedback.toPlainText()
    QTest.qWait(3150);app.processEvents()
    assert window.position==1
    window.goto(8);assert window.current_items[8]['question']['type']=='multiple'
    QTest.mouseClick(window.option_buttons[0],Qt.MouseButton.LeftButton);app.processEvents()
    assert window.position==8
    assert '正确答案' not in window.feedback.toPlainText()


def test_exam_review_flag_and_timer(window,app,clock):
    store=window.store;sid=store.start(window.bank,'exam',config())
    window.open_session(sid);app.processEvents()
    assert '正确答案' not in window.feedback.toPlainText()
    assert not window.bank_combo.isEnabled() and not window.nav.isEnabled()
    QTest.mouseClick(window.option_buttons[0],Qt.MouseButton.LeftButton)
    window.flag.setChecked(True);app.processEvents()
    assert store.items(sid)[0]['flagged']==1
    assert '已做，存疑' in window.answer_card.itemText(window.answer_card.findData(0))
    clock.advance(60);window.tick();app.processEvents()
    assert window.sid is None and store.session(sid)['status']=='submitted'
    window.review(sid);app.processEvents()
    combos=window.body.findChildren(QComboBox)
    combos[0].setCurrentIndex(3);app.processEvents()
    assert '★' in ''.join(x.toPlainText() for x in window.body.findChildren(__import__('PySide6.QtWidgets',fromlist=['QTextBrowser']).QTextBrowser))


def test_browse_and_statistics_render(window,app):
    window.nav.setCurrentRow(3);app.processEvents()
    window.nav.setCurrentRow(4);app.processEvents()
    assert window.body.findChildren(QTableWidget)
    window.nav.setCurrentRow(5);app.processEvents()
    assert any('备份' in b.text() for b in window.body.findChildren(QPushButton))


def test_import_from_ui_background_worker(window,app,tmp_path,monkeypatch):
    from PySide6.QtWidgets import QFileDialog,QDialog
    from babel.excel import write_excel
    from conftest import make_question
    p=tmp_path/'new.xlsx';write_excel(p,[make_question('single',99).to_dict()])
    monkeypatch.setattr(QFileDialog,'getOpenFileName',lambda *a:(str(p),''))
    monkeypatch.setattr(QDialog,'exec',lambda self:QDialog.DialogCode.Accepted)
    before=len(window.store.questions(window.bank));window.import_excel()
    for _ in range(150):
        QTest.qWait(20);app.processEvents()
        if not window.busy:break
    assert not window.busy
    assert len(window.store.questions(window.bank))==before+1


def test_exam_pass_line_disables_start(window,app):
    window.nav.setCurrentRow(2);window.pass_score.setValue(9999);app.processEvents()
    assert not window.start_button.isEnabled()
    window.pass_score.setValue(1);assert window.start_button.isEnabled()


def test_wrapping_option_caption_click(window,app):
    from babel.ui import OptionLabel
    window.nav.setCurrentRow(1);window.practice_mode.setCurrentIndex(1);window.start_session();app.processEvents()
    captions=window.body.findChildren(OptionLabel)
    assert captions
    QTest.mouseClick(captions[0],Qt.MouseButton.LeftButton);app.processEvents()
    assert window.option_buttons[0].isChecked()



def test_manual_submit_wait_and_cancel_on_navigation(window,app):
    window.nav.setCurrentRow(1);window.practice_mode.setCurrentIndex(1);window.start_session()
    window.option_buttons[0].click();window.submit_answer()
    assert window.position==0 and '正确答案' in window.feedback.toPlainText()
    window.goto(2);QTest.qWait(3150);app.processEvents()
    assert window.position==2


def test_restore_bank_configuration_across_practice_and_exam(window,app):
    store=window.store
    sid=store.start(window.bank,'exam',config(counts={'boolean':2,'single':1,'multiple':1},scores={'boolean':3,'single':5,'multiple':9}))
    store.submit(sid)
    window.nav.setCurrentRow(1);app.processEvents()
    assert window.count_boxes['boolean'].value()==2
    assert window.score_boxes['multiple'].value()==9
    window.nav.setCurrentRow(2);app.processEvents()
    assert window.count_boxes['boolean'].value()==2
    assert window.score_boxes['multiple'].value()==9


def test_practice_ratio_score_editable_with_keyboard_and_remembered(window,app):
    window.nav.setCurrentRow(1)
    score=window.score_boxes['single']
    assert score.isEnabled()
    score.setFocus();score.selectAll();QTest.keyClicks(score,'7');QTest.keyClick(score,Qt.Key.Key_Tab)
    assert score.value()==7
    window.start_session();sid=window.sid;window.store.submit(sid);window.complete_session()
    window.nav.setCurrentRow(2);app.processEvents()
    assert window.score_boxes['single'].value()==7
    assert window.score_boxes['single'].isEnabled()



def test_bank_table_click_switches_bank(window,app):
    other=window.store.create_bank('第二题库');window.refresh_banks();window.navigate();app.processEvents()
    bank_table=next(t for t in window.body.findChildren(QTableWidget) if t.isVisible())
    bank_table.cellClicked.emit(1,0);app.processEvents()
    assert window.bank==other


def test_last_question_next_disabled(window,app):
    window.nav.setCurrentRow(1);window.practice_mode.setCurrentIndex(1);window.start_session()
    window.goto(len(window.current_items)-1);app.processEvents()
    button=next(b for b in window.body.findChildren(QPushButton) if b.text()=='最后一题')
    assert not button.isEnabled()


def test_empty_review_buttons_disabled(window,app):
    window.nav.setCurrentRow(3);app.processEvents()
    buttons=[b for b in window.body.findChildren(QPushButton) if b.text()=='查看所选回顾']
    assert len(buttons)==2 and all(not b.isEnabled() for b in buttons)


def wait_job(window,app):
    for _ in range(200):
        QTest.qWait(15);app.processEvents()
        if not window.busy:return
    assert not window.busy


def click_named(window,text):
    buttons=[b for b in window.body.findChildren(QPushButton) if b.isVisible() and b.text()==text]
    assert len(buttons)==1,text
    QTest.mouseClick(buttons[0],Qt.MouseButton.LeftButton)


def test_bank_buttons_create_rename_delete(window,app,monkeypatch):
    from PySide6.QtWidgets import QInputDialog
    monkeypatch.setattr(QInputDialog,'getText',lambda *a:('新增题库',True))
    click_named(window,'新建题库');app.processEvents()
    added=window.bank;assert window.store.banks()[-1]['name']=='新增题库'
    monkeypatch.setattr(QInputDialog,'getText',lambda *a:('修改后题库',True))
    click_named(window,'改名');app.processEvents()
    assert window.store.banks()[-1]['name']=='修改后题库'
    click_named(window,'删除题库');app.processEvents()
    assert all(b['id']!=added for b in window.store.banks())


def test_template_export_backup_restore_buttons(window,app,tmp_path,monkeypatch):
    from PySide6.QtWidgets import QFileDialog,QDialog
    from babel.excel import read_excel
    output=tmp_path/'template.xlsx'
    monkeypatch.setattr(QFileDialog,'getSaveFileName',lambda *a:(str(output),''))
    click_named(window,'下载模板');wait_job(window,app);assert output.is_file()
    output=tmp_path/'export.xlsx';monkeypatch.setattr(QDialog,'exec',lambda self:QDialog.DialogCode.Accepted)
    click_named(window,'导出题库');wait_job(window,app)
    assert len(read_excel(output).questions)==12
    window.nav.setCurrentRow(5);app.processEvents();output=tmp_path/'backup.db'
    click_named(window,'备份完整数据库');wait_job(window,app);assert output.is_file()
    window.store.create_bank('恢复前额外题库')
    monkeypatch.setattr(QFileDialog,'getOpenFileName',lambda *a:(str(output),''))
    click_named(window,'从备份恢复');wait_job(window,app)
    assert len(window.store.banks())==1


def test_browse_filters_and_review_open_buttons(window,app):
    from PySide6.QtWidgets import QTabWidget,QTableWidget,QLineEdit
    sid=window.store.start(window.bank,'exam',config());window.store.submit(sid)
    window.nav.setCurrentRow(3);app.processEvents()
    tabs=next(t for t in window.body.findChildren(QTabWidget) if t.isVisible())
    search=next(w for w in window.body.findChildren(QLineEdit) if w.isVisible())
    search.setText('does-not-exist');app.processEvents()
    assert next(w for w in window.body.findChildren(QTableWidget) if w.isVisible()).rowCount()==0
    search.clear();tabs.setCurrentIndex(1);app.processEvents()
    click_named(window,'查看所选回顾');app.processEvents()
    filters=next(c for c in window.body.findChildren(QComboBox) if c.isVisible())
    for i in range(4):filters.setCurrentIndex(i);app.processEvents()
    click_named(window,'放大阅读解析');app.processEvents()
    assert '没有可阅读' in window.statusBar().currentMessage()
    click_named(window,'返回浏览与记录');app.processEvents()
    assert any(t.isVisible() for t in window.body.findChildren(QTabWidget))


def test_statistics_all_mode_controls(window,app):
    window.nav.setCurrentRow(4);app.processEvents()
    modes=next(c for c in window.body.findChildren(QComboBox) if c.isVisible())
    for i in range(3):
        modes.setCurrentIndex(i);app.processEvents()
        assert any(t.isVisible() for t in window.body.findChildren(QTableWidget))


def test_count_slider_sync_and_bounds(window,app):
    window.nav.setCurrentRow(1)
    window.count_sliders['single'].setValue(2)
    assert window.count_boxes['single'].value()==2
    window.count_boxes['single'].setValue(3)
    assert window.count_sliders['single'].value()==3
    window.count_boxes['single'].setValue(999)
    assert window.count_boxes['single'].value()==4


def test_unified_adjustments_and_neutral_reset(window,app):
    window.nav.setCurrentRow(1)
    for k,v in zip(('boolean','single','multiple'),(1,2,3)):window.count_boxes[k].setValue(v)
    window.begin_adjustment('equal');window.unified_sliders['equal'].setValue(100)
    assert [w.value() for w in window.count_boxes.values()]==[2,3,4]
    window.end_adjustment('equal');assert window.unified_sliders['equal'].value()==0
    for k,v in zip(('boolean','single','multiple'),(1,2,0)):window.count_boxes[k].setValue(v)
    window.begin_adjustment('ratio');window.unified_sliders['ratio'].setValue(100)
    assert [w.value() for w in window.count_boxes.values()]==[2,4,0]
    window.end_adjustment('ratio')


def test_slider_sequential_uses_selected_counts(window,app):
    window.nav.setCurrentRow(1);window.practice_mode.setCurrentIndex(1)
    for w in window.count_boxes.values():w.setValue(1)
    window.start_session()
    assert len(window.store.items(window.sid))==3


def test_zero_counts_and_exam_total_validation(window,app):
    window.nav.setCurrentRow(2)
    for w in window.count_boxes.values():w.setValue(0)
    assert not window.start_button.isEnabled()
    window.begin_adjustment('ratio');window.unified_sliders['ratio'].setValue(50)
    assert '至少一种' in window.mode_help.text()
    window.end_adjustment('ratio');window.begin_adjustment('equal');window.unified_sliders['equal'].setValue(100)
    assert [w.value() for w in window.count_boxes.values()]==[4,4,4]
    window.pass_score.setValue(1);assert window.start_button.isEnabled()


def test_browse_question_history_panel(window,app):
    from PySide6.QtWidgets import QTextBrowser,QTableWidget
    sid=window.store.start(window.bank,'sequential',config());q=window.store.items(sid,public=False)[0]['question'];window.store.answer(sid,1,q['answer']);window.store.submit(sid)
    window.nav.setCurrentRow(3);app.processEvents()
    panel=next(p for p in window.body.findChildren(QTextBrowser) if p.objectName()=='questionHistory' and p.isVisible())
    assert '已做 1 次' in panel.toPlainText() and '最近连续答对 1 次' in panel.toPlainText()
    listing=next(w for w in window.body.findChildren(QTableWidget) if w.isVisible())
    listing.setCurrentCell(1,1);app.processEvents()
    assert '已做 0 次' in panel.toPlainText() and '暂无做题记录' in panel.toPlainText()


@pytest.mark.parametrize('mode',['light','dark'])
def test_practice_colors_and_editing(window,app,mode):
    from babel.theme import COLORS
    from PySide6.QtWidgets import QLabel,QTextBrowser
    window.theme.set_mode(mode)
    window.open_session(window.store.start(window.bank,'sequential',config(shuffle_single=False)))
    app.processEvents()
    assert window.body.findChild(QTextBrowser,'questionStem').font().pixelSize()==22
    assert window.feedback.font().pixelSize()==18
    assert not window.result_label.isVisible()
    window.option_buttons[1].click()
    window.submit_answer()
    app.processEvents()
    def check_color(widget,key):
        assert widget.palette().color(widget.backgroundRole()).name()==COLORS[mode][key].lower()
    check_color(window.result_label,'error_bg')
    check_color(window.option_buttons[0].parentWidget(),'success_bg')
    check_color(window.option_buttons[1].parentWidget(),'error_bg')
    assert window.feedback.palette().color(window.feedback.foregroundRole()).name()==COLORS[mode]['text'].lower()
    window.goto(1)
    window.option_buttons[0].click()
    window.submit_answer()
    app.processEvents()
    check_color(window.result_label,'success_bg')
    assert window.result_label.text()=='回答正确'
    window.goto(1)
    window.option_buttons[1].click()
    app.processEvents()
    assert not window.result_label.isVisible()
    assert not window.enlarge_button.isEnabled()
    assert all(not b.parentWidget().property('resultState') for b in window.option_buttons)
    assert all(b.parentWidget().findChild(QLabel,'answerTag').isHidden() for b in window.option_buttons)


def test_delay_restored_after_exam_and_scoped_to_bank(window,app,monkeypatch):
    from babel.question_ui import SubmissionDialog
    monkeypatch.setattr(SubmissionDialog,'exec',lambda self:SubmissionDialog.DialogCode.Accepted)
    other=window.store.create_bank('另一题库')
    window.refresh_banks()
    bank=window.bank
    window.nav.setCurrentRow(1)
    assert (window.auto_delay.minimum(),window.auto_delay.maximum(),window.auto_delay.value())==(1,60,3)
    window.auto_delay.setValue(60)
    window.auto.setChecked(True)
    window.start_session()
    window.finish_session()
    window.nav.setCurrentRow(2)
    app.processEvents()
    assert not window.auto_delay.isVisible() and not window.auto.isVisible()
    window.pass_score.setValue(1)
    window.start_session()
    window.option_buttons[0].click()
    assert not window.next_timer.isActive() and '正确答案' not in window.feedback.toPlainText()
    window.finish_session()
    window.nav.setCurrentRow(1)
    assert window.auto_delay.value()==60 and window.auto.isChecked()
    window.bank_combo.setCurrentIndex(window.bank_combo.findData(other))
    assert window.auto_delay.value()==3 and not window.auto.isChecked()
    window.bank_combo.setCurrentIndex(window.bank_combo.findData(bank))
    assert window.auto_delay.value()==60


def test_practice_delay_and_submission_hint(window,app):
    window.nav.setCurrentRow(1)
    window.practice_mode.setCurrentIndex(1)
    window.auto_delay.setValue(1)
    window.start_session()
    assert '提交答案' in window.feedback.toPlainText()
    window.auto_next.setChecked(True)
    assert '点击选项即提交' in window.feedback.toPlainText()
    window.auto_next.setChecked(False)
    assert '提交答案' in window.feedback.toPlainText()
    window.auto_next.setChecked(True)
    window.option_buttons[0].click()
    assert window.submit_answer_button.text().startswith('1 秒')
    QTest.qWait(1200)
    assert window.position==1
    window.goto(8)
    assert '提交答案' in window.feedback.toPlainText()
    window.option_buttons[0].click()
    assert not window.next_timer.isActive()
    window.submit_answer()
    assert window.next_timer.isActive() and window.submit_answer_button.text().startswith('1 秒')
    window.goto(len(window.current_items)-1)
    window.option_buttons[0].click()
    window.submit_answer()
    assert not window.next_timer.isActive()


def test_manual_countdown_and_cancellation(window,app):
    window.open_session(window.store.start(window.bank,'sequential',config(auto_next_seconds=2)))
    window.option_buttons[0].click()
    window.submit_answer()
    assert window.submit_answer_button.text().startswith('2 秒')
    QTest.qWait(1150)
    assert window.submit_answer_button.text().startswith('1 秒')
    window.goto(1)
    assert not window.next_timer.isActive()
    QTest.qWait(1050)
    assert window.position==1


@pytest.mark.parametrize('mode',['sequential','exam'])
def test_adjustable_stem_size_and_navigation(window,app,mode):
    window.resize(1280,820)
    window.open_session(window.store.start(window.bank,mode,config()))
    app.processEvents()
    split=window.stem_splitter
    assert split.orientation()==Qt.Orientation.Vertical
    assert split.widget(0).height()>=215
    assert split.widget(1).orientation()==Qt.Orientation.Horizontal
    split.moveSplitter(320,1)
    sizes=split.sizes()
    assert sizes[0]>=300
    window.goto(1)
    app.processEvents()
    assert abs(window.stem_splitter.sizes()[0]-sizes[0])<=2
    window.resize(1020,680)
    app.processEvents()
    window.stem_splitter.moveSplitter(1000,1)
    assert window.stem_splitter.sizes()[1]>=240
    assert window.feedback.height()>0 and window.option_buttons[0].isVisible()


def test_multiple_feedback_and_exam_privacy(window,app):
    from PySide6.QtWidgets import QLabel
    window.open_session(window.store.start(window.bank,'sequential',config()))
    window.goto(next(i for i,item in enumerate(window.current_items) if item['question']['type']=='multiple'))
    window.option_buttons[0].click()
    window.option_buttons[1].click()
    assert not window.result_label.isVisible()
    window.submit_answer()
    app.processEvents()
    rows=[b.parentWidget() for b in window.option_buttons]
    assert [r.findChild(QLabel,'answerTag').text() for r in rows]==['你选对了','错选','漏选']
    assert [r.property('resultState') for r in rows]==['success','error','success']
    assert window.result_label.text()=='回答错误'
    window.finish_session()
    window.open_session(window.store.start(window.bank,'exam',config()))
    window.option_buttons[0].click()
    window.submit_answer()
    window.goto(0)
    app.processEvents()
    assert not window.result_label.isVisible()
    assert '正确答案' not in window.feedback.toPlainText()
    assert all(not b.parentWidget().property('resultState') for b in window.option_buttons)
