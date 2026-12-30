"""Question management and the pre-submission exam checklist."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QGridLayout, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout,
)

from .domain import HEADERS, TYPE_NAMES, parse_question


def answer_status(item):
    status = '已做' if item['answered_at'] else '未做'
    return status + ('，存疑' if item['flagged'] else '')


def question_list(headers, rows):
    view = QTableWidget(len(rows), len(headers))
    view.setHorizontalHeaderLabels(headers)
    view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    view.setWordWrap(False)
    view.verticalHeader().hide()
    view.verticalHeader().setDefaultSectionSize(42)
    header = view.horizontalHeader()
    header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = QTableWidgetItem(str(value))
            view.setItem(i, j, cell)
    return view


class SubmissionDialog(QDialog):
    def __init__(self, parent, items):
        super().__init__(parent)
        self.setWindowTitle('交卷前检查')
        self.resize(900, 590)
        self.jump_to = None
        layout = QVBoxLayout(self)
        title = QLabel('交卷前检查')
        title.setObjectName('heading')
        layout.addWidget(title)
        done = sum(bool(x['answered_at']) for x in items)
        flagged = sum(bool(x['flagged']) for x in items)
        self.summary = QLabel(f'共 {len(items)} 道题，已做 {done} 道，未做 {len(items)-done} 道，其中 {flagged} 道存疑。')
        layout.addWidget(self.summary)
        rows = [(x['position'], TYPE_NAMES[x['question']['type']], x['question']['stem'], answer_status(x))
                for x in items]
        self.table = question_list(['题号', '题型', '题目', '状态'], rows)
        self.table.cellDoubleClicked.connect(self.return_to_question)
        layout.addWidget(self.table, 1)
        bar = QHBoxLayout()
        bar.addWidget(QLabel('双击题目可返回检查。'), 1)
        resume = QPushButton('继续答题')
        resume.clicked.connect(self.reject)
        resume.setDefault(True)
        bar.addWidget(resume)
        self.confirm = QPushButton('确认交卷')
        self.confirm.setObjectName('primary')
        self.confirm.setAutoDefault(False)
        self.confirm.clicked.connect(self.accept)
        bar.addWidget(self.confirm)
        layout.addLayout(bar)

    def return_to_question(self, row, column):
        self.jump_to = row
        self.reject()


class QuestionEditor(QDialog):
    def __init__(self, parent, store, bank):
        super().__init__(parent)
        self.store = store
        self.bank = bank
        self.setWindowTitle('题目管理')
        self.resize(920, 600)
        layout = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText('搜索题干、分类或选项')
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter_questions)
        layout.addWidget(self.search)
        self.table = question_list(['题号', '题型', '题干', '一层知识归类', '二层知识归类'], [])
        for column in (3, 4):
            self.table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.Interactive)
            self.table.setColumnWidth(column, 145)
        layout.addWidget(self.table, 1)
        bar = QHBoxLayout()
        self.count = QLabel()
        bar.addWidget(self.count, 1)
        close = QPushButton('关闭')
        close.clicked.connect(self.reject)
        bar.addWidget(close)
        self.edit = QPushButton('编辑题目')
        self.edit.setObjectName('primary')
        self.edit.clicked.connect(self.open_question)
        self.edit.setDefault(True)
        self.table.cellDoubleClicked.connect(self.open_question)
        bar.addWidget(self.edit)
        layout.addLayout(bar)
        self.reload()

    def reload(self):
        self.questions = self.store.questions(self.bank)
        self.table.setRowCount(len(self.questions))
        for i, q in enumerate(self.questions):
            row = [i+1, TYPE_NAMES[q['type']], q['stem'], q['category1'], q['category2']]
            for j, value in enumerate(row):
                self.table.setItem(i, j, QTableWidgetItem(str(value)))
        self.filter_questions()

    def filter_questions(self):
        needle = self.search.text().strip().casefold()
        visible = []
        for i, q in enumerate(self.questions):
            fields = [q['stem'], q['category1'], q['category2'], *(o['text'] for o in q['options'])]
            match = any(needle in field.casefold() for field in fields)
            self.table.setRowHidden(i, not match)
            if match:
                visible.append(i)
        self.count.setText(f'共 {len(visible)} 道')
        self.edit.setEnabled(bool(visible))
        if visible and self.table.currentRow() not in visible:
            self.table.selectRow(visible[0])

    def open_question(self):
        row = self.table.currentRow()
        if row < 0 or self.table.isRowHidden(row):
            return
        dialog = EditQuestionDialog(self, self.questions[row])
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.reload()
            self.count.setText('已保存修改  ·  ' + self.count.text())
        dialog.deleteLater()


class EditQuestionDialog(QDialog):
    def __init__(self, parent, question):
        super().__init__(parent)
        self.question = question
        self.setWindowTitle('编辑题目')
        self.resize(920, 610)
        layout = QVBoxLayout(self)
        title = QLabel('题库管理  /  编辑题目')
        title.setObjectName('heading')
        layout.addWidget(title)
        notice = QLabel('修改用于今后的练习和考试。历史记录保留当时的题目、答案和分数。')
        notice.setObjectName('muted')
        layout.addWidget(notice)
        q = question
        self.category1 = QLineEdit(q['category1'])
        self.category2 = QLineEdit(q['category2'])
        self.kind = QComboBox()
        for key, name in TYPE_NAMES.items():
            self.kind.addItem(name, key)
        self.kind.setCurrentIndex(self.kind.findData(q['type']))
        header = QGridLayout()
        for i, field in enumerate((self.category1, self.category2, self.kind)):
            header.addWidget(QLabel(HEADERS[i]), 0, i)
            header.addWidget(field, 1, i)
            header.setColumnStretch(i, 1)
        layout.addLayout(header)
        self.stem = QPlainTextEdit(q['stem'])
        self.options = QPlainTextEdit('\n'.join(f"{o['label']}. {o['text']}" for o in q['options']))
        self.options.setPlaceholderText('每行一个选项，如 A. 正确')
        labels = {o['id']: o['label'] for o in q['options']}
        self.answer = QLineEdit(','.join(labels[k] for k in q['answer']))
        self.answer.setPlaceholderText('如 A 或 A,C')
        self.explanation = QPlainTextEdit(q['explanation'])
        self.remark = QPlainTextEdit(q['remark'])
        form = QGridLayout()
        form.addWidget(QLabel('题干'), 0, 0)
        form.addWidget(self.stem, 0, 1, 1, 3)
        form.addWidget(QLabel('答案选项'), 1, 0)
        form.addWidget(self.options, 1, 1, 2, 1)
        form.addWidget(QLabel('正确答案'), 1, 2)
        form.addWidget(self.answer, 1, 3)
        form.addWidget(QLabel('备注'), 2, 2)
        form.addWidget(self.remark, 2, 3)
        form.addWidget(QLabel('解析'), 3, 0)
        form.addWidget(self.explanation, 3, 1, 1, 3)
        form.setColumnStretch(1, 3)
        form.setColumnStretch(3, 2)
        for row in (0, 2, 3):
            form.setRowStretch(row, 1)
        layout.addLayout(form, 1)
        bar = QHBoxLayout()
        bar.addStretch()
        cancel = QPushButton('取消')
        cancel.clicked.connect(self.reject)
        bar.addWidget(cancel)
        self.save = QPushButton('保存修改')
        self.save.setAutoDefault(False)
        self.save.setObjectName('primary')
        self.save.clicked.connect(self.save_changes)
        bar.addWidget(self.save)
        layout.addLayout(bar)

    def save_changes(self):
        try:
            parsed = parse_question([
                self.category1.text(), self.category2.text(), self.kind.currentData(),
                self.stem.toPlainText(), self.options.toPlainText(), self.answer.text(),
                self.explanation.toPlainText(), self.remark.toPlainText(),
            ])
            parent = self.parent()
            parent.store.update_question(parent.bank, self.question['id'], parsed, self.question['version'])
        except Exception as exc:
            QMessageBox.warning(self, '无法保存修改', str(exc))
            return
        self.accept()
