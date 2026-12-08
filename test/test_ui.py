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


def test_ratio_configuration_and_preview(window,app):
    window.nav.setCurrentRow(1);window.sampling.setCurrentIndex(1);window.total_count.setValue(5);app.processEvents()
    assert [window.actual_labels[k].text() for k in ('boolean','single','multiple')]==['2','2','1']
    assert window.start_button.isEnabled()
    window.ratio_boxes['single'].setValue(30)
    assert not window.start_button.isEnabled()
    window.ratio_source.setCurrentIndex(1)
    assert window.start_button.isEnabled()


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
    assert '已答' in window.answer_card.itemText(window.answer_card.findData(0)) and '可疑' in window.answer_card.itemText(window.answer_card.findData(0))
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


def test_invalid_ratio_still_editable_and_sequential_ratio(window,app):
    window.nav.setCurrentRow(1);window.practice_mode.setCurrentIndex(1)
    window.sampling.setCurrentIndex(1);window.total_count.setValue(5)
    window.ratio_boxes['single'].setValue(10)
    assert window.ratio_boxes['single'].isEnabled()
    assert window.ratio_source.isEnabled()
    window.ratio_boxes['single'].setValue(40)
    assert window.start_button.isEnabled()
    window.start_session()
    assert len(window.store.items(window.sid))==5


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
    window.sampling.setCurrentIndex(1);window.total_count.setValue(5)
    assert window.sampling.isEnabled()
    window.sampling.setFocus();QTest.keyClick(window.sampling,Qt.Key.Key_Up)
    assert window.sampling.currentIndex()==0
    QTest.keyClick(window.sampling,Qt.Key.Key_Down)
    assert window.sampling.currentIndex()==1
    score=window.score_boxes['single']
    assert score.isEnabled()
    score.setFocus();score.selectAll();QTest.keyClicks(score,'7');QTest.keyClick(score,Qt.Key.Key_Tab)
    assert score.value()==7
    window.start_session();sid=window.sid;window.store.submit(sid);window.complete_session()
    window.nav.setCurrentRow(2);app.processEvents()
    assert window.score_boxes['single'].value()==7
    assert window.score_boxes['single'].isEnabled()


def test_configuration_explains_and_hides_unused_controls(window,app):
    window.nav.setCurrentRow(1);app.processEvents()
    assert window.total_panel.isHidden() and window.ratio_panel.isHidden()
    assert '三项相加' in window.mode_help.text()
    assert window.count_boxes['single'].isVisible()
    assert not window.ratio_boxes['single'].isVisible()
    window.sampling.setCurrentIndex(1);app.processEvents()
    assert window.total_panel.isVisible() and window.ratio_panel.isVisible()
    assert window.total_count.isEnabled() and window.ratio_source.isEnabled()
    assert '100%' in window.mode_help.text()
    assert not window.count_boxes['single'].isVisible()
    assert window.ratio_boxes['single'].isEnabled()
