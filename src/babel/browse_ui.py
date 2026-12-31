"""Question bank browsing, using the same source editor as question management."""
from datetime import datetime
from html import escape

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QSplitter, QStyle, QStyledItemDelegate, QTableWidget,
    QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget,
)

from .domain import TYPE_NAMES
from .question_ui import EditQuestionDialog
from .theme import COLORS


class QuestionCells(QStyledItemDelegate):
    """Keep result colors legible even when the entire row is highlighted."""
    def paint(self, painter, option, index):
        colors = COLORS[self.parent().window().theme.effective]
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        background = 'selected' if selected else 'alternate' if index.row() % 2 else 'surface'
        foreground = 'selected_text' if selected else 'text'
        text = index.data()
        if (index.column() == 3 and text != '0') or (index.column() == 4 and text == '答错'):
            foreground = 'error'
        elif index.column() == 4 and text == '答对':
            foreground = 'success'
        painter.save()
        painter.fillRect(option.rect, QColor(colors[background]))
        font = option.font
        font.setBold(selected)
        painter.setFont(font)
        painter.setPen(QColor(colors[foreground]))
        rect = option.rect.adjusted(7, 0, -7, 0)
        alignment = [Qt.AlignCenter, Qt.AlignLeft, Qt.AlignRight, Qt.AlignRight, Qt.AlignCenter]
        caption = painter.fontMetrics().elidedText(text, Qt.ElideRight, rect.width())
        painter.drawText(rect, alignment[index.column()] | Qt.AlignVCenter, caption)
        painter.restore()


class QuestionBrowser(QWidget):
    headers = ['题型', '题干', '已做', '答错', '上次']
    sort_keys = {2: 'attempts', 3: 'wrong'}

    def __init__(self, window):
        super().__init__(window)
        self.setObjectName('questionBrowse')
        self.main = window
        self.store = window.store
        self.bank = window.bank
        self.summary = self.store.attempt_summary(self.bank)
        self.favorites = self.store.favorite_ids(self.bank)
        self.sort_column = 3
        self.descending = True
        self.rows = []
        layout = QVBoxLayout(self)
        filters = QHBoxLayout()
        self.category1 = QComboBox()
        self.category2 = QComboBox()
        self.kind = QComboBox()
        self.kind.addItem('全部题型', '')
        for key, label in TYPE_NAMES.items():
            self.kind.addItem(label, key)
        for box in (self.category1, self.category2, self.kind):
            box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            box.setMinimumContentsLength(8 if box != self.kind else 6)
            filters.addWidget(box)
        self.search = QLineEdit()
        self.search.setPlaceholderText('搜索题干')
        self.search.setClearButtonEnabled(True)
        filters.addWidget(self.search, 1)
        layout.addLayout(filters)

        actions = QHBoxLayout()
        self.wrong = QComboBox()
        self.wrong.addItems(['全部题目', '曾经答错', '上次答错'])
        self.only_favorites = QCheckBox('仅收藏')
        self.count = QLabel()
        self.count.setObjectName('muted')
        self.favorite = window.button('收藏', self.toggle_favorite)
        self.edit = window.button('编辑题目', self.open_question, True)
        actions.addWidget(self.wrong)
        actions.addWidget(self.only_favorites)
        actions.addWidget(self.count, 1, Qt.AlignRight)
        actions.addWidget(self.favorite)
        actions.addWidget(self.edit)
        layout.addLayout(actions)

        self.split = QSplitter()
        self.split.setObjectName('browseSplit')
        self.split.setHandleWidth(14)
        self.split.setChildrenCollapsible(False)
        self.table = QTableWidget(0, len(self.headers))
        self.table.setObjectName('questionTable')
        self.table.setHorizontalHeaderLabels(self.headers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setWordWrap(False)
        self.table.setShowGrid(True)
        self.table.setItemDelegate(QuestionCells(self.table))
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(48)
        header = self.table.horizontalHeader()
        header.setSectionsClickable(True)
        header.setHighlightSections(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setMinimumSectionSize(60)
        for col, width in [(0, 65), (2, 78), (3, 78), (4, 66)]:
            self.table.setColumnWidth(col, width)
        self.table.setMinimumWidth(360)
        self.split.addWidget(self.table)
        right = QSplitter(Qt.Orientation.Vertical)
        right.setChildrenCollapsible(False)
        right.setMinimumWidth(250)
        self.detail = QTextBrowser()
        self.detail.setObjectName('browseDetail')
        self.history = QTextBrowser()
        self.history.setObjectName('questionHistory')
        right.addWidget(self.detail)
        right.addWidget(self.history)
        right.setSizes([380, 180])
        self.split.addWidget(right)
        self.split.setSizes([610, 400])
        layout.addWidget(self.split, 1)
        hint = QLabel('单击查看详情，双击编辑。点击“已做”或“答错”排序，点击“题干”恢复题库原序。')
        hint.setObjectName('muted')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.category1.currentIndexChanged.connect(self.subcategories)
        for box in (self.category2, self.kind, self.wrong):
            box.currentIndexChanged.connect(self.filter_changed)
        self.search.textChanged.connect(self.filter_changed)
        self.only_favorites.toggled.connect(self.filter_changed)
        header.sectionClicked.connect(self.sort_by)
        self.table.currentCellChanged.connect(self.show_item)
        self.table.cellDoubleClicked.connect(window.guarded(self.open_question))
        self.reload()

    @staticmethod
    def fill_categories(box, title, values):
        # Keep even a now-empty category selected when an edit moves its last question.
        selected = box.currentData()
        if selected is not None:
            values.add(selected)
        with QSignalBlocker(box):
            box.clear()
            box.addItem(title, None)
            for value in sorted(values):
                box.addItem(value or '未分类', value)
            if selected is not None:
                box.setCurrentIndex(box.findData(selected))

    def reload(self):
        self.questions = self.store.questions(self.bank)
        self.fill_categories(self.category1, '全部一层分类', {q['category1'] for q in self.questions})
        self.subcategories()

    def subcategories(self, index=None):
        parent = self.category1.currentData()
        values = {q['category2'] for q in self.questions if parent is None or q['category1'] == parent}
        if index is not None:
            with QSignalBlocker(self.category2):
                self.category2.setCurrentIndex(0)
        self.fill_categories(self.category2, '全部二层分类', values)
        self.refresh(reset_position=index is not None)

    def filter_changed(self, *_):
        self.refresh(reset_position=True)

    def sort_by(self, column):
        if column not in (1, 2, 3):
            return
        self.descending = not self.descending if column == self.sort_column else True
        self.sort_column = column
        self.refresh(reset_position=True)

    def current_question(self):
        row = self.table.currentRow()
        return self.rows[row] if row >= 0 else None

    def toggle_favorite(self):
        q = self.current_question()
        if q:
            self.main.change_favorite(self.favorites, q['id'])
            self.refresh()

    def open_question(self):
        q = self.current_question()
        if q:
            dialog = EditQuestionDialog(self, q)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.reload()
            dialog.deleteLater()

    def refresh(self, reset_position=False):
        previous = None if reset_position else self.current_question()
        scroll = self.table.verticalScrollBar().value()
        first, second = self.category1.currentData(), self.category2.currentData()
        kind = self.kind.currentData()
        needle = self.search.text().strip().casefold()
        wrong = self.wrong.currentIndex()
        self.rows = []
        for q in self.questions:
            if first is not None and q['category1'] != first:
                continue
            if second is not None and q['category2'] != second:
                continue
            if (kind and q['type'] != kind) or needle not in q['stem'].casefold():
                continue
            if self.only_favorites.isChecked() and q['id'] not in self.favorites:
                continue
            stats = self.summary.get(q['id'], {})
            if (wrong == 1 and not stats.get('wrong')) or (wrong == 2 and stats.get('last_correct') != 0):
                continue
            self.rows.append(q)
        key = self.sort_keys.get(self.sort_column)
        if key:
            self.rows.sort(key=lambda q: self.summary.get(q['id'], {}).get(key, 0), reverse=self.descending)
        for col in self.sort_keys:
            arrow = (' ▼' if self.descending else ' ▲') if col == self.sort_column else ''
            self.table.horizontalHeaderItem(col).setText(self.headers[col] + arrow)
        order = '题库原序' if not key else self.headers[self.sort_column] + '次数' + ('降序' if self.descending else '升序')
        self.count.setText(f'共 {len(self.rows)} 道，按{order}')
        selected = None
        with QSignalBlocker(self.table):
            self.table.setRowCount(len(self.rows))
            for row, q in enumerate(self.rows):
                if previous and q['id'] == previous['id']:
                    selected = row
                stats = self.summary.get(q['id'], {})
                star = '★  ' if q['id'] in self.favorites else ''
                stem = star + q['stem'].replace('\n', ' ')
                last = ('答对' if stats['last_correct'] else '答错') if stats else '—'
                values = [TYPE_NAMES[q['type']][:2], stem, stats.get('attempts', 0), stats.get('wrong', 0), last]
                for col, value in enumerate(values):
                    item = QTableWidgetItem(str(value))
                    if col == 1:
                        item.setToolTip(q['stem'])
                        item.setData(Qt.UserRole, q['id'])
                    self.table.setItem(row, col, item)
            if self.rows:
                self.table.setCurrentCell(selected or 0, 1)
                if selected is not None:
                    self.table.verticalScrollBar().setValue(scroll)
                else:
                    self.table.scrollToTop()
        self.show_item()

    def show_item(self, *_):
        q = self.current_question()
        self.favorite.setEnabled(bool(q))
        self.edit.setEnabled(bool(q))
        self.favorite.setText('取消收藏' if q and q['id'] in self.favorites else '收藏')
        if not q:
            self.detail.setPlainText('暂无符合条件的题目')
            self.history.clear()
            return
        options = '<br>'.join(escape(o['label'] + '. ' + o['text']) for o in q['options'])
        labels = {o['id']:o['label'] for o in q['options']}
        answer = escape('、'.join(labels[k] for k in q['answer']))
        stem = escape(q['stem']).replace('\n', '<br>')
        explanation = escape(q['explanation'] or '暂无解析').replace('\n', '<br>')
        self.detail.setHtml(f'<b style="font-size:22px">{stem}</b><p>{options}</p>'
                            f'<p><b>正确答案：{answer}</b></p><b>解析</b><p>{explanation}</p>')
        history = self.store.question_history(self.bank, q['id'])
        lines = ['做题记录', f"已做 {history['attempts']} 次    错误 {history['wrong']} 次    最近连续答对 {history['correct_streak']} 次",
                 '仅统计已结束会话中的已作答题目，未答不计入，每次会话每题计一次。', '']
        if not history['recent']:
            lines.append('暂无做题记录。完成练习或考试后会显示在这里。')
        else:
            lines.append('最近记录（最多 10 次，新到旧）')
            for record in history['recent']:
                when = datetime.fromisoformat(record['submitted_at']).astimezone().strftime('%Y-%m-%d %H:%M')
                mode = {'exam':'模拟考试', 'random':'抽题练习', 'sequential':'顺序练习'}[record['mode']]
                lines.append(f"{when}  {mode}  {'正确' if record['is_correct'] else '错误'}" + ('  ★ 已做，存疑' if record['flagged'] else ''))
        self.history.setPlainText('\n'.join(lines))
