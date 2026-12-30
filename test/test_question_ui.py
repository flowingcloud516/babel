import json

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QListWidget, QMessageBox, QPushButton, QTextBrowser,
)

from babel.question_ui import EditQuestionDialog, QuestionEditor
from babel.ui import MainWindow
from conftest import config


@pytest.fixture
def window(populated, monkeypatch):
    app = QApplication.instance() or QApplication([])
    errors = []
    monkeypatch.setattr(QMessageBox, 'warning', lambda *args: errors.append(str(args[-1])))
    monkeypatch.setattr(QMessageBox, 'question', lambda *args: QMessageBox.StandardButton.Yes)
    w = MainWindow(populated[0])
    w.resize(1020, 680)
    w.show()
    app.processEvents()
    yield w
    w.close()
    w.deleteLater()
    app.processEvents()
    assert not errors


def visible(root, cls, name=None):
    return next(w for w in root.findChildren(cls) if w.isVisible() and (name is None or w.text()==name))


@pytest.mark.parametrize('mode', ['sequential', 'exam'])
def test_favorite_from_question_to_browse(window, mode):
    w = window
    sid = w.store.start(w.bank, mode, config())
    w.open_session(sid)
    qid = w.current_items[0]['question_id']
    w.favorite_button.click()
    assert w.store.favorite_ids(w.bank) == {qid}
    assert not w.store.items(sid)[0]['answered_at'] and not w.flag.isChecked()
    w.goto(1)
    assert '已收藏' not in w.favorite_button.text()
    w.goto(0)
    assert '已收藏' in w.favorite_button.text()
    w.favorite_button.click()
    assert not w.store.favorite_ids(w.bank)
    w.favorite_button.click()
    w.store.submit(sid)
    w.complete_session()
    w.browse_page()
    QApplication.processEvents()
    only = visible(w.body, QCheckBox, '仅收藏')
    only.click()
    listing = visible(w.body, QListWidget)
    assert listing.count() == 1 and listing.item(0).text().startswith('★')
    visible(w.body, QPushButton, '取消收藏').click()
    assert listing.count() == 0 and not w.store.favorite_ids(w.bank)
    only.click()
    listing.setCurrentRow(4)
    visible(w.body, QPushButton, '收藏').click()
    assert listing.currentRow() == 4
    assert len(w.store.favorite_ids(w.bank)) == 1


def test_exam_checklist_jump_and_review(window):
    w = window
    sid = w.store.start(w.bank, 'exam', config())
    w.open_session(sid)
    w.option_buttons[0].click()
    w.flag.click()
    w.goto(1)
    w.flag.click()
    assert '未做，存疑' in w.answer_card.currentText()
    captured = []
    def inspect():
        dialog = w.submission_dialog
        captured.extend([dialog.table.item(i,3).text() for i in range(3)])
        captured.append(dialog.summary.text())
        dialog.table.cellDoubleClicked.emit(0,2)
    QTimer.singleShot(0, inspect)
    w.finish_session()
    assert captured[:3] == ['已做，存疑', '未做，存疑', '未做']
    assert '未做 2 道' in captured[3] and '2 道存疑' in captured[3]
    assert w.position == 0 and w.flag.isChecked() and '正确答案' not in w.feedback.toPlainText()
    QTimer.singleShot(0, lambda: w.submission_dialog.confirm.click())
    w.finish_session()
    assert w.sid is None
    w.review(sid)
    QApplication.processEvents()
    listing = visible(w.body, QListWidget)
    rows = [listing.item(i).text() for i in range(listing.count())]
    assert any('已做，存疑' in row and '正确' in row for row in rows)
    assert any('未做，存疑' in row for row in rows)


def test_exam_timeout_dismisses_checklist(window, clock):
    w = window
    sid = w.store.start(w.bank, 'exam', config())
    w.open_session(sid)
    def expire():
        clock.advance(61)
        w.tick()
    QTimer.singleShot(0, expire)
    w.finish_session()
    assert w.sid is None and w.submission_dialog is None
    assert w.store.session(sid)['status'] == 'submitted'
    assert QApplication.activeModalWidget() is None


def test_practice_preferences_hidden_and_retained(window):
    w = window
    w.nav.setCurrentRow(1)
    assert not w.prefer_less_practiced.isChecked() and w.shuffle_single.isChecked()
    w.prefer_less_practiced.click()
    w.shuffle_single.click()
    w.start_session()
    saved = json.loads(w.store.session(w.sid)['config_json'])
    assert saved['prefer_less_practiced'] and not saved['shuffle_single']
    w.finish_session()
    w.nav.setCurrentRow(2)
    QApplication.processEvents()
    assert not w.prefer_less_practiced.isVisible() and not w.shuffle_single.isVisible()
    w.pass_score.setValue(1)
    w.start_session()
    w.store.submit(w.sid)
    w.complete_session()
    w.nav.setCurrentRow(1)
    assert w.prefer_less_practiced.isChecked() and not w.shuffle_single.isChecked()


def test_shuffled_question_explanation_and_review(window):
    w = window
    sid = w.store.start(w.bank, 'sequential', config(sampling='sliders'))
    w.open_session(sid)
    w.goto(1)
    q = w.store.items(sid, public=False)[1]['question']
    assert '原题' not in w.feedback.toPlainText()
    next(b for b in w.option_buttons if b.property('option_id') == q['answer'][0]).click()
    w.submit_answer()
    assert '原题 A 对应本题' in w.feedback.toPlainText()
    assert w.result_label.text() == '回答正确'
    w.finish_session()
    w.review(sid)
    QApplication.processEvents()
    listing = visible(w.body, QListWidget)
    listing.setCurrentRow(next(i for i in range(listing.count()) if listing.item(i).text().startswith('2 ·')))
    assert any('原题 A 对应本题' in pane.toPlainText() for pane in w.body.findChildren(QTextBrowser) if pane.isVisible())


def test_edit_question_validation_and_snapshot(window, monkeypatch):
    w = window
    sid = w.store.start(w.bank, 'sequential', config(sampling='sliders'))
    w.store.submit(sid)
    snapshot = w.store.items(sid)[1]['question']
    manager = QuestionEditor(w, w.store, w.bank)
    manager.search.setText(snapshot['stem'])
    assert manager.table.currentRow() == 4
    form = EditQuestionDialog(manager, manager.questions[4])
    errors = []
    monkeypatch.setattr(QMessageBox, 'warning', lambda *args: errors.append(str(args[-1])))
    form.stem.setPlainText('修改后的题干')
    form.answer.setText('Z')
    form.save.click()
    assert errors and not form.result()
    assert w.store.questions(w.bank)[4]['stem'] == snapshot['stem']
    form.answer.setText('B')
    form.save.click()
    assert form.result()
    updated = w.store.questions(w.bank)[4]
    assert updated['stem'] == '修改后的题干' and updated['answer'] == ['o2']
    assert w.store.items(sid)[1]['question'] == snapshot
    stale = EditQuestionDialog(manager, manager.questions[4])
    stale.save.click()
    assert not stale.result() and len(errors) == 2
    assert w.store.questions(w.bank)[4] == updated
    manager.close()
