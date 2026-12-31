import json

import pytest
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QListWidget, QMessageBox, QPushButton, QTextBrowser, QTableWidget,
)

from babel.question_ui import EditQuestionDialog, QuestionEditor
from babel.browse_ui import QuestionBrowser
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
    listing = visible(w.body, QTableWidget)
    assert listing.rowCount() == 1 and listing.item(0, 1).text().startswith('★')
    visible(w.body, QPushButton, '取消收藏').click()
    assert listing.rowCount() == 0 and not w.store.favorite_ids(w.bank)
    only.click()
    listing.setCurrentCell(4, 1)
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
    assert w.strategy_buttons['random'].isChecked() and w.shuffle_single.isChecked()
    w.strategy_buttons['less'].click()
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
    assert w.strategy_buttons['less'].isChecked() and not w.shuffle_single.isChecked()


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


def test_browse_order_filters_and_editing(window):
    w = window
    store, bank = w.store, w.bank
    questions = store.questions(bank)
    qid = questions[2]['id']
    store.set_favorite(bank, qid, True)
    for mode in ('sequential', 'sequential', 'exam'):
        sid = store.start(bank, mode, config(counts={'boolean':4}, pass_score=4))
        for item in store.items(sid):
            index = next(i for i,q in enumerate(questions) if q['id'] == item['question_id'])
            if index == 2:
                store.answer(sid, item['position'], ['o1'] if mode == 'exam' else ['o2'])
            if index == 1 and mode == 'exam':
                store.answer(sid, item['position'], ['o2'])
            if index == 0 and mode != 'exam':
                store.answer(sid, item['position'], ['o1'])
        store.submit(sid)
    snapshot = store.items(sid, public=False)
    w.nav.setCurrentRow(3)
    QApplication.processEvents()
    page = visible(w.body, QuestionBrowser)
    table = page.table
    assert table.showGrid() and table.alternatingRowColors() and table.font().pixelSize() == 18
    assert [table.item(0,c).text() for c in [0,2,3,4]] == ['判断', '3', '2', '答对']
    assert table.item(0,1).text().startswith('★')
    assert table.item(1,4).text() == '答错' and table.item(3,4).text() == '—'
    header = table.horizontalHeader()
    def ids():
        return [table.item(r,1).data(Qt.UserRole) for r in range(table.rowCount())]
    header.sectionClicked.emit(3)
    assert ids()[-2:] == [questions[1]['id'], qid] and table.currentRow() == 0
    header.sectionClicked.emit(2)
    assert [table.item(i,2).text() for i in range(3)] == ['3','2','1']
    header.sectionClicked.emit(2)
    assert [table.item(i,2).text() for i in range(9)] == ['0'] * 9
    header.sectionClicked.emit(1)
    assert ids() == [q['id'] for q in questions]
    header.sectionClicked.emit(3)
    page.wrong.setCurrentIndex(2)
    assert ids() == [questions[1]['id']]
    page.wrong.setCurrentIndex(1)
    assert ids() == [qid, questions[1]['id']]
    page.category1.setCurrentIndex(1)
    page.category2.setCurrentIndex(1)
    page.kind.setCurrentIndex(1)
    page.only_favorites.click()
    page.search.setText('测试题 3')
    assert ids() == [qid]
    history = page.history.toPlainText()
    def save(stem):
        dialog = QApplication.activeModalWidget()
        dialog.stem.setPlainText(stem)
        dialog.save.click()
    QTimer.singleShot(0, lambda: save('测试题 3 更新'))
    page.edit.click()
    assert ids() == [qid] and '测试题 3 更新' in page.detail.toPlainText()
    assert page.history.toPlainText() == history and store.favorite_ids(bank) == {qid}
    assert page.search.text() == '测试题 3' and page.wrong.currentIndex() == 1
    assert [b.currentIndex() for b in (page.category1, page.category2, page.kind)] == [1,1,1]
    assert page.only_favorites.isChecked() and '▼' in table.horizontalHeaderItem(3).text()
    QTimer.singleShot(0, lambda: save('移出搜索结果'))
    table.cellDoubleClicked.emit(0, 1)
    assert not table.rowCount() and not page.edit.isEnabled() and not page.favorite.isEnabled()
    assert '暂无符合' in page.detail.toPlainText() and not page.history.toPlainText()
    page.search.clear()
    assert ids() == [qid] and page.history.toPlainText() == history
    assert store.items(sid, public=False) == snapshot


def test_browse_scroll_and_edit_selection(window):
    w = window
    w.nav.setCurrentRow(3)
    QApplication.processEvents()
    page = visible(w.body, QuestionBrowser)
    page.table.setCurrentCell(10, 1)
    scroll = page.table.verticalScrollBar()
    scroll.setValue(scroll.maximum())
    offset = scroll.value()
    assert offset > 0
    qid = page.table.currentItem().data(Qt.UserRole)
    def save():
        dialog = QApplication.activeModalWidget()
        dialog.stem.setPlainText('保留选中项')
        dialog.save.click()
    QTimer.singleShot(0, save)
    page.edit.click()
    assert page.table.currentItem().data(Qt.UserRole) == qid
    assert page.detail.toPlainText().startswith('保留选中项') and scroll.value() == offset
    page.search.setText('保留选中项')
    page.search.clear()
    assert scroll.value() == page.table.currentRow() == 0


def test_practice_layout_and_strategy_switch(window):
    w = window
    w.nav.setCurrentRow(1)
    w.strategy_buttons['wrong'].click()
    QApplication.processEvents()
    assert w.size().width() == 1020 and w.height() == 680
    assert w.start_button.isVisible() and w.start_button.visibleRegion().boundingRect() == w.start_button.rect()
    for boxes in (w.count_boxes, w.score_boxes):
        controls = list(boxes.values())
        for upper, lower in zip(controls, controls[1:]):
            assert upper.geometry().bottom() < lower.geometry().top()
        assert all(box.visibleRegion().boundingRect() == box.rect() for box in controls)
    assert not w.prefer_less_practiced.isVisible()
    assert [b.text() for b in w.strategy_group.buttons() if b.isChecked()] == ['优先做错过的题']
    w.practice_mode.setCurrentIndex(1)
    assert w.prefer_less_practiced.isVisible() and not w.strategy_bar.isVisible()
    w.prefer_less_practiced.click()
    assert w.config_values()[0]['prefer_less_practiced']
    w.practice_mode.setCurrentIndex(0)
    assert w.config_values()[0]['draw_strategy'] == 'wrong'
    w.start_session()
    w.store.submit(w.sid)
    w.complete_session()
    w.nav.setCurrentRow(2)
    w.pass_score.setValue(1)
    w.start_session()
    w.store.submit(w.sid)
    w.complete_session()
    w.nav.setCurrentRow(1)
    assert w.strategy_buttons['wrong'].isChecked()
