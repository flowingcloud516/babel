import json
from pathlib import Path
import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication,QWidget,QVBoxLayout,QComboBox,QLineEdit,QSpinBox,QTableWidget,QListWidget,QTextBrowser
from babel.theme import ThemeManager,COLORS


@pytest.fixture(scope='session')
def app():
    from PySide6.QtGui import QFontDatabase
    instance=QApplication.instance() or QApplication([])
    if not QFontDatabase.families():
        for filename in ('msyh.ttc','msyhbd.ttc'):
            font=Path('C:/Windows/Fonts')/filename
            if font.exists():QFontDatabase.addApplicationFont(str(font))
    return instance


@pytest.mark.parametrize('system',['light','dark'])
@pytest.mark.parametrize('mode',['light','dark','system'])
def test_six_combinations_popup_and_inputs(app,tmp_path,mode,system):
    manager=ThemeManager(app,tmp_path/'settings.json',system_reader=lambda:system)
    try:
        manager.set_mode(mode);expected=system if mode=='system' else mode;c=COLORS[expected]
        w=QWidget();layout=QVBoxLayout(w);widgets=[QComboBox(),QLineEdit('value'),QSpinBox(),QTableWidget(2,2),QListWidget(),QTextBrowser()]
        for x in widgets:layout.addWidget(x)
        widgets[0].addItems(['one','two']);w.show();app.processEvents()
        assert manager.effective==expected
        for control in [*widgets,widgets[0].view()]:
            control.ensurePolished()
            assert control.palette().color(QPalette.ColorRole.Base).name()==c['surface'].lower(),type(control).__name__
            assert control.palette().color(QPalette.ColorRole.Text).name()==c['text'].lower(),type(control).__name__
        popup=widgets[0].view()
        assert popup.palette().color(QPalette.ColorRole.Highlight).name()==c['selected'].lower()
        widgets[1].setEnabled(False);app.processEvents()
        assert widgets[1].palette().color(QPalette.ColorGroup.Disabled,QPalette.ColorRole.Text).name()==c['disabled_text'].lower()
        w.close();w.deleteLater()
    finally:manager.shutdown()


def test_persist_restart_and_system_changes(app,tmp_path):
    state=['dark'];path=tmp_path/'settings.json';manager=ThemeManager(app,path,system_reader=lambda:state[0])
    manager.set_mode('light');state[0]='light';manager.system_changed();app.processEvents();assert manager.effective=='light'
    state[0]='dark';manager.system_changed();app.processEvents();assert manager.effective=='light'
    manager.set_mode('system');assert manager.effective=='dark'
    state[0]='light';manager.system_changed();app.processEvents();assert manager.effective=='light'
    manager.shutdown();reopened=ThemeManager(app,path,system_reader=lambda:'dark')
    assert reopened.mode=='system' and reopened.effective=='dark';reopened.shutdown()
    assert json.loads(path.read_text())['theme']=='system'

from PySide6.QtCore import QCoreApplication,QEvent
from PySide6.QtWidgets import (QDialog,QMessageBox,QInputDialog,QFileDialog,QProgressDialog,QDialogButtonBox,
    QPushButton,QCheckBox,QRadioButton,QSlider,QProgressBar,QTabWidget,QScrollBar,QLabel,QTextEdit)
from PySide6.QtTest import QTest
from babel.ui import MainWindow
from conftest import config


def flush(app):
    app.processEvents();QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);app.processEvents()


def assert_popup(combo,colors,app):
    combo.showPopup();app.processEvents();view=combo.view();view.ensurePolished()
    assert view.isVisible()
    assert view.palette().color(QPalette.ColorRole.Base).name()==colors['surface'].lower()
    assert view.palette().color(QPalette.ColorRole.Text).name()==colors['text'].lower()
    assert view.palette().color(QPalette.ColorRole.HighlightedText).name()==colors['selected_text'].lower()
    combo.hidePopup()


@pytest.mark.parametrize('system',['light','dark'])
@pytest.mark.parametrize('mode',['light','dark','system'])
def test_all_pages_popups_dialogs_six_modes(app,populated,tmp_path,mode,system):
    store,bank=populated
    w=MainWindow(store);w.theme._reader=lambda:system;w.theme.set_mode(mode);w.show();flush(app)
    effective=system if mode=='system' else mode;c=COLORS[effective]
    try:
        for page in range(6):
            w.nav.setCurrentRow(page);flush(app)
            assert w.palette().color(QPalette.ColorRole.Window).name()==c['window'].lower()
            for combo in w.findChildren(QComboBox):
                if combo.isVisible() and combo.isEnabled() and combo.count():assert_popup(combo,c,app)
            for control in [control for cls in (QLineEdit,QSpinBox,QTextBrowser,QTableWidget,QListWidget) for control in w.findChildren(cls)]:
                if control.isVisible() and control.objectName()!='nav':
                    assert control.palette().color(QPalette.ColorRole.Text).name()==c['text'].lower(),(page,type(control).__name__)
            w.grab().save(str(tmp_path/f'{mode}-{system}-page-{page}.png'))
        # Standard and application-owned dialog types use the same global palette.
        dialogs=[QMessageBox(QMessageBox.Icon.Warning,'提示','主题验证',parent=w),QInputDialog(w),QFileDialog(w),QProgressDialog('正在导入',None,0,100,w),QDialog(w)]
        dialogs[2].setOption(QFileDialog.Option.DontUseNativeDialog,True)
        dialogs[3].setValue(30)
        layout=QVBoxLayout(dialogs[-1]);layout.addWidget(QTextBrowser());layout.addWidget(QDialogButtonBox(QDialogButtonBox.StandardButton.Ok))
        for i,dialog in enumerate(dialogs):
            dialog.show();app.processEvents();dialog.ensurePolished()
            assert dialog.palette().color(QPalette.ColorRole.Window).name()==c['window'].lower(),type(dialog).__name__
            assert dialog.palette().color(QPalette.ColorRole.WindowText).name()==c['text'].lower()
            for combo in dialog.findChildren(QComboBox):
                if combo.isVisible() and combo.isEnabled() and combo.count():assert_popup(combo,c,app)
            dialog.grab().save(str(tmp_path/f'{mode}-{system}-dialog-{i}.png'));dialog.close();dialog.deleteLater()
        # The real application settings selector applies and persists without rebuilding its page.
        w.nav.setCurrentRow(5);flush(app);combo=w.theme_combo
        for selected in ('light','dark','system'):
            combo.setCurrentIndex(combo.findData(selected));app.processEvents()
            assert w.theme.mode==selected and w.theme_combo is combo
    finally:w.close();w.deleteLater();flush(app)


@pytest.mark.parametrize('mode',['light','dark','system'])
def test_real_qt_color_scheme_signal(app,tmp_path,mode):
    hints=app.styleHints();hints.setColorScheme(Qt.ColorScheme.Light);app.processEvents()
    manager=ThemeManager(app,tmp_path/'settings.json')
    try:
        manager.set_mode(mode)
        hints.colorSchemeChanged.emit(Qt.ColorScheme.Dark);app.processEvents();app.processEvents()
        assert manager.effective==('dark' if mode=='system' else mode)
        hints.colorSchemeChanged.emit(Qt.ColorScheme.Light);app.processEvents();app.processEvents()
        assert manager.effective==('light' if mode=='system' else mode)
    finally:manager.shutdown();hints.unsetColorScheme();app.processEvents()


def test_live_switch_preserves_exam_answers_deadline_and_widgets(app,populated):
    store,bank=populated;w=MainWindow(store);w.show()
    sid=store.start(bank,'exam',config());w.open_session(sid);flush(app)
    before=store.session(sid);buttons=list(w.option_buttons);w.option_buttons[0].click();w.flag.setChecked(True)
    selected=w.selected();position=w.position
    for mode in ('dark','light','system'):
        w.theme.set_mode(mode);app.processEvents()
        assert w.sid==sid and w.position==position and w.option_buttons==buttons
        assert w.selected()==selected and w.flag.isChecked()
        assert store.session(sid)['deadline_at']==before['deadline_at']
        assert '正确答案' not in w.feedback.toPlainText()
    w.close();w.deleteLater();flush(app)

def make_gallery():
    from PySide6.QtWidgets import QHBoxLayout,QGridLayout,QDoubleSpinBox
    w=QWidget();w.resize(1080,800);v=QVBoxLayout(w);v.addWidget(QLabel('主题控件验证 / 正常、选中、禁用、弹出列表'))
    grid=QGridLayout();v.addLayout(grid)
    combo=QComboBox();combo.addItems(['抽题练习','顺序练习','禁用选项']);combo.model().item(2).setEnabled(False)
    line=QLineEdit('选中部分文字 / 输入内容');line.setSelection(0,6)
    disabled=QLineEdit('禁用输入框');disabled.setEnabled(False)
    spin=QSpinBox();spin.setRange(0,500);spin.setValue(25)
    double=QDoubleSpinBox();double.setValue(8)
    btn=QPushButton('普通按钮');primary=QPushButton('开始考试');primary.setObjectName('primary');off=QPushButton('禁用按钮');off.setEnabled(False)
    slider=QSlider(Qt.Orientation.Horizontal);slider.setValue(40)
    cb=QCheckBox('已勾选');cb.setChecked(True);radio=QRadioButton('已选择');radio.setChecked(True)
    controls=[combo,line,disabled,spin,double,btn,primary,off,slider,cb,radio]
    for i,control in enumerate(controls):grid.addWidget(control,i//3,i%3)
    listing=QListWidget();listing.addItems(['未选中记录','已选中记录','其他记录']);listing.setCurrentRow(1);grid.addWidget(listing,4,0)
    t=QTableWidget(3,2);t.setHorizontalHeaderLabels(['题型','题数'])
    from PySide6.QtWidgets import QTableWidgetItem
    for i in range(3):t.setItem(i,0,QTableWidgetItem('判断题'));t.setItem(i,1,QTableWidgetItem('10'))
    t.selectRow(1);grid.addWidget(t,4,1)
    text=QTextBrowser();text.setPlainText('解析内容\n'+'长解析，滚动条与文字都应清晰。\n'*30);grid.addWidget(text,4,2)
    tabs=QTabWidget();tabs.addTab(QLabel('当前标签页内容'),'考试回顾');tabs.addTab(QLabel('其他内容'),'练习回顾');v.addWidget(tabs)
    progress=QProgressBar();progress.setValue(55);v.addWidget(progress)
    return w,combo,btn


@pytest.mark.parametrize('system',['light','dark'])
@pytest.mark.parametrize('mode',['light','dark','system'])
def test_widget_states_gallery(app,tmp_path,mode,system):
    from PySide6.QtCore import QPoint
    manager=ThemeManager(app,tmp_path/'settings.json',system_reader=lambda:system)
    manager.set_mode(mode);w,combo,button=make_gallery();w.show();flush(app)
    try:
        effective=system if mode=='system' else mode;c=COLORS[effective]
        # Hover, focus and press are real Qt events, not only stylesheet string checks.
        button.setFocus();QTest.mouseMove(button,button.rect().center());QTest.mousePress(button,Qt.MouseButton.LeftButton);app.processEvents()
        image=button.grab().toImage();assert not image.isNull()
        QTest.mouseRelease(button,Qt.MouseButton.LeftButton)
        combo.showPopup();app.processEvents()
        view=combo.view();view.setCurrentIndex(combo.model().index(1,0));app.processEvents()
        assert view.palette().color(QPalette.ColorRole.Text).name()==c['text'].lower()
        assert view.palette().color(QPalette.ColorRole.Base).name()==c['surface'].lower()
        import os
        output=Path(os.environ.get('BABEL_THEME_ARTIFACTS',tmp_path));output.mkdir(parents=True,exist_ok=True)
        w.grab().save(str(output/f'{mode}-{system}-controls.png'))
        view.window().grab().save(str(output/f'{mode}-{system}-popup.png'))
        combo.hidePopup()
    finally:w.close();w.deleteLater();manager.shutdown();flush(app)


def contrast(a,b):
    def lum(code):
        vals=[int(code[i:i+2],16)/255 for i in (1,3,5)]
        vals=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in vals]
        return sum(x*y for x,y in zip(vals,(.2126,.7152,.0722)))
    x,y=sorted((lum(a),lum(b)))
    return (y+.05)/(x+.05)


@pytest.mark.parametrize('theme',['light','dark'])
def test_semantic_text_contrast(theme):
    c=COLORS[theme]
    for foreground,background in [('text','surface'),('text','window'),('muted','window'),('selected_text','selected'),('window','accent'),('success','surface'),('error','surface'),('warning','surface'),('text','progress')]:
        assert contrast(c[foreground],c[background])>=4.5,(theme,foreground,background)


def test_corrupt_settings_fallback_and_preserve_other_settings(app,tmp_path):
    path=tmp_path/'settings.json';path.write_text('{broken',encoding='utf-8')
    manager=ThemeManager(app,path,system_reader=lambda:'unknown');assert manager.mode=='system' and manager.effective=='light'
    manager.shutdown();path.write_text('{"theme":"light","other":7}',encoding='utf-8')
    manager=ThemeManager(app,path);manager.set_mode('dark');manager.shutdown()
    assert json.loads(path.read_text())=={'theme':'dark','other':7}


def test_native_windows_backend_six_combinations(tmp_path):
    import os,sys,subprocess
    if sys.platform!='win32':pytest.skip('Windows native backend test')
    env=os.environ.copy();env['QT_QPA_PLATFORM']='windows';env['PYTHONPATH']=str(Path(__file__).resolve().parents[1]/'src')
    result=subprocess.run([sys.executable,str(Path(__file__).with_name('theme_native_probe.py')),str(tmp_path)],env=env,capture_output=True,text=True,timeout=15)
    assert result.returncode==0,result.stderr
    rows=json.loads(result.stdout);assert len(rows)==6
    assert {r['observed_system'] for r in rows}=={'light','dark'}


def test_settings_save_failure_restores_selection(app,populated,monkeypatch):
    w=MainWindow(populated[0]);w.show();w.nav.setCurrentRow(5);flush(app)
    old=w.theme.mode;errors=[];monkeypatch.setattr(w,'error',errors.append)
    def fail(mode):raise OSError('模拟不可写目录')
    monkeypatch.setattr(w.theme,'set_mode',fail)
    target='light' if old!='light' else 'dark';w.theme_combo.setCurrentIndex(w.theme_combo.findData(target))
    assert errors and w.theme_combo.currentData()==old
    w.close();w.deleteLater();flush(app)


@pytest.mark.parametrize('system',['light','dark'])
@pytest.mark.parametrize('mode',['light','dark','system'])
def test_real_import_export_and_enlarge_dialogs(app,populated,tmp_path,monkeypatch,mode,system):
    from babel.excel import Preview
    from conftest import make_question
    store,bank=populated;w=MainWindow(store);w.theme._reader=lambda:system;w.theme.set_mode(mode);w.show();flush(app)
    effective=system if mode=='system' else mode;c=COLORS[effective];seen=[]
    def inspect_dialog(dialog):
        dialog.show();flush(app)
        assert dialog.palette().color(QPalette.ColorRole.Window).name()==c['window'].lower()
        for cls in (QTextBrowser,QTableWidget,QCheckBox,QPushButton):
            for control in dialog.findChildren(cls):
                if control.isVisible():
                    group=QPalette.ColorGroup.Active if control.isEnabled() else QPalette.ColorGroup.Disabled
                    role=QPalette.ColorRole.ButtonText if isinstance(control,QPushButton) else QPalette.ColorRole.Text if isinstance(control,(QTextBrowser,QTableWidget)) else QPalette.ColorRole.WindowText
                    expected=c['text'] if control.isEnabled() else c['disabled_text']
                    assert control.palette().color(group,role).name()==expected.lower(),type(control).__name__
        seen.append(dialog.windowTitle());dialog.grab().save(str(tmp_path/f'dialog-{len(seen)}.png'));dialog.close()
        return QDialog.DialogCode.Rejected
    monkeypatch.setattr(QDialog,'exec',inspect_dialog)
    try:
        q=make_question();preview=Preview(questions=[q],rows=[2],errors=[{'row':3,'reason':'答案无效'}],duplicates=[0])
        w.preview_import(bank,'input.xlsx',preview)
        w.export_excel();w.enlarge('答案解析\n'*30)
        assert len(seen)==3
    finally:w.close();w.deleteLater();flush(app)


@pytest.mark.parametrize('system',['light','dark'])
@pytest.mark.parametrize('mode',['light','dark','system'])
def test_tooltip_and_context_menu(app,tmp_path,mode,system):
    from PySide6.QtWidgets import QMenu,QToolTip
    from PySide6.QtCore import QPoint
    manager=ThemeManager(app,tmp_path/'settings.json',system_reader=lambda:system);manager.set_mode(mode)
    c=COLORS[system if mode=='system' else mode];w=QWidget();w.show();menu=QMenu(w);menu.addAction('复制');menu.addAction('不可用').setEnabled(False)
    try:
        menu.popup(QPoint(50,50));app.processEvents();menu.ensurePolished()
        assert menu.palette().color(QPalette.ColorRole.Window).name()==c['surface'].lower()
        assert menu.palette().color(QPalette.ColorRole.WindowText).name()==c['text'].lower()
        menu.close();QToolTip.showText(QPoint(50,50),'主题提示',w);app.processEvents()
        labels=[x for x in app.topLevelWidgets() if x.objectName()=='qtooltip_label']
        assert labels
        for label in labels:
            assert label.palette().color(QPalette.ColorRole.WindowText).name()==c['text'].lower()
        QToolTip.hideText()
    finally:menu.close();w.close();w.deleteLater();manager.shutdown();flush(app)
