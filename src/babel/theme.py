"""Complete application-owned themes; system appearance only selects a theme."""
import json
from pathlib import Path
from PySide6.QtCore import QObject,Signal,Qt,QTimer,QEvent,QSaveFile,QIODevice
from PySide6.QtGui import QColor,QPalette
from PySide6.QtWidgets import QApplication

COLORS={
 'light':dict(window='#F3F6FB',surface='#FFFFFF',alternate='#EEF3F7',text='#253956',muted='#5D6D82',border='#CBD8E2',accent='#456C80',accent_hover='#36596C',selected='#D9EAF1',selected_text='#163B50',disabled='#E4E9F1',disabled_text='#718096',nav='#263F4B',nav_text='#F1F6FA',track='#DDE8EC',progress='#9CBCCB',success='#086344',success_bg='#DAF6E6',error='#9F1C31',error_bg='#FFE4E6',warning='#845C12'),
 'dark':dict(window='#17212B',surface='#222F3C',alternate='#2B3B4B',text='#E4EDF5',muted='#A8BBCB',border='#506477',accent='#8EBCCB',accent_hover='#A6D1DF',selected='#3D6073',selected_text='#FFFFFF',disabled='#293643',disabled_text='#96A6B5',nav='#111B24',nav_text='#E4EDF5',track='#3D5263',progress='#3D6073',success='#96F2C4',success_bg='#16463B',error='#FFB8BE',error_bg='#562D39',warning='#E9CE8E')}
ASSETS=Path(__file__).with_name('assets')


def stylesheet(theme):
 c=COLORS[theme];arrow=(ASSETS/f'{theme}-down.svg').as_posix();up=(ASSETS/f'{theme}-up.svg').as_posix()
 return f'''
 QWidget {{font-family: "Microsoft YaHei"; font-size:16px; color:{c['text']}; background-color:{c['window']};}}
 QMainWindow,QDialog,QMessageBox,QProgressDialog,QFileDialog,QInputDialog {{background-color:{c['window']};}}
 QLabel {{background:transparent;}}
 QLabel#heading {{font-size:25px;font-weight:bold;padding:8px 0;color:{c['text']};}}
 QLabel#muted,QLabel#field {{color:{c['muted']};}}
 QLabel#field {{font-size:14px;padding-top:6px;}}
 QLabel#help {{background:{c['alternate']};padding:12px;border-radius:9px;color:{c['muted']};}}
 QWidget#configCard {{background:{c['surface']};border-radius:14px;}}
 QLineEdit,QSpinBox,QDoubleSpinBox,QComboBox,QTextEdit,QPlainTextEdit,QTextBrowser {{background:{c['surface']};color:{c['text']};border:1px solid {c['border']};border-radius:9px;padding:7px;selection-background-color:{c['selected']};selection-color:{c['selected_text']};}}
 QLineEdit,QSpinBox,QDoubleSpinBox,QComboBox {{min-height:26px;}}
 QWidget#configCard QSpinBox, QWidget#configCard QDoubleSpinBox {{padding:4px 7px;}}
 QLineEdit:focus,QSpinBox:focus,QDoubleSpinBox:focus,QComboBox:focus,QTextBrowser:focus {{border:1px solid {c['accent']};}}
 QLineEdit:hover,QSpinBox:hover,QDoubleSpinBox:hover,QComboBox:hover {{border-color:{c['accent']};}}
 QComboBox::drop-down {{border:none;width:26px;background:transparent;}}
 QComboBox QAbstractItemView {{background:{c['surface']};color:{c['text']};border:1px solid {c['border']};selection-background-color:{c['selected']};selection-color:{c['selected_text']};outline:0;}}
 QComboBox QAbstractItemView::item {{min-height:30px;padding:5px;}}
 QComboBox QAbstractItemView::item:selected {{background:{c['selected']};color:{c['selected_text']};}}
 QComboBox QAbstractItemView::item:disabled {{color:{c['disabled_text']};background:{c['disabled']};}}
 QComboBox::down-arrow,QSpinBox::down-arrow,QDoubleSpinBox::down-arrow {{image:url({arrow});width:12px;height:10px;}}
 QSpinBox::up-arrow,QDoubleSpinBox::up-arrow {{image:url({up});width:12px;height:10px;}}
 QSpinBox::up-button,QDoubleSpinBox::up-button {{border:none;background:{c['alternate']};border-top-right-radius:8px;width:22px;}}
 QSpinBox::down-button,QDoubleSpinBox::down-button {{border:none;background:{c['alternate']};border-bottom-right-radius:8px;width:22px;}}
 QPushButton {{background:{c['surface']};color:{c['text']};border:1px solid {c['border']};padding:9px 16px;border-radius:10px;}}
 QPushButton:hover {{background:{c['alternate']};border-color:{c['accent']};}}
 QPushButton:pressed {{background:{c['selected']};}}
 QPushButton:focus {{border:2px solid {c['accent']};}}
 QPushButton#primary {{background:{c['accent']};color:{c['window']};border:1px solid {c['accent']};}}
 QPushButton#primary:hover {{background:{c['accent_hover']};}}
 QPushButton#primary:pressed {{background:{c['selected']};color:{c['selected_text']};}}
 QPushButton#drawStrategy {{padding:7px 5px;font-size:18px;}}
 QPushButton#drawStrategy:checked {{background:{c['accent']};color:{c['window']};border-color:{c['accent']};font-weight:bold;}}
 QWidget:disabled {{color:{c['disabled_text']};}}
 QPushButton:disabled,QPushButton#primary:disabled,QLineEdit:disabled,QSpinBox:disabled,QDoubleSpinBox:disabled,QComboBox:disabled {{background:{c['disabled']};color:{c['disabled_text']};border:1px solid {c['border']};}}
 QAbstractItemView {{background:{c['surface']};alternate-background-color:{c['alternate']};color:{c['text']};border:1px solid {c['border']};selection-background-color:{c['selected']};selection-color:{c['selected_text']};outline:0;}}
 QAbstractItemView::item:selected {{background:{c['selected']};color:{c['selected_text']};}}
 QAbstractItemView::item:hover {{background:{c['alternate']};}}
 QAbstractItemView::item:selected:hover {{background:{c['selected']};}}
 QTextBrowser#questionStem, QTextBrowser#explanation, QWidget#optionRow QLabel, QLabel#answerResult {{
   font-family:"Microsoft YaHei UI","Microsoft YaHei";font-size:18px;
 }}
 QTextBrowser#questionStem {{font-size:22px;font-weight:bold;padding:12px;}}
 QTextBrowser#explanation {{padding:12px;}}
 QScrollArea#options {{border:none;}}
 QWidget#optionRow {{background:{c['surface']};border-radius:8px;}}
 QWidget#optionRow QLabel#answerTag {{font-size:16px;}}
 QLabel#answerResult {{font-size:22px;padding:12px 16px;border-radius:8px;}}
 QWidget#optionRow[resultState="success"], QLabel#answerResult[resultState="success"] {{background:{c['success_bg']};}}
 QWidget#optionRow[resultState="error"], QLabel#answerResult[resultState="error"] {{background:{c['error_bg']};}}
 QWidget#optionRow[resultState="success"] QLabel, QLabel#answerResult[resultState="success"] {{color:{c['success']};font-weight:bold;}}
 QWidget#optionRow[resultState="error"] QLabel, QLabel#answerResult[resultState="error"] {{color:{c['error']};font-weight:bold;}}
 QHeaderView {{background:{c['alternate']};color:{c['text']};border:0;}}
 QHeaderView::section,QTableCornerButton::section {{background:{c['alternate']};color:{c['text']};border:0;padding:8px;}}
 QTableWidget {{gridline-color:{c['border']};}}
 QWidget#questionBrowse QTableWidget, QWidget#questionBrowse QHeaderView,
 QWidget#questionBrowse QTextBrowser, QWidget#questionBrowse QPushButton,
 QWidget#questionBrowse QComboBox, QWidget#questionBrowse QLineEdit,
 QWidget#questionBrowse QCheckBox {{font-size:18px;}}
 QWidget#questionBrowse QHeaderView::section {{padding:7px 4px;border-right:1px solid {c['border']};border-bottom:1px solid {c['border']};font-weight:bold;}}
 QWidget#questionBrowse QTextBrowser {{padding:12px;}}
 QSplitter#browseSplit::handle {{background:{c['window']};}}
 QSplitter#browseSplit::handle:hover {{background:{c['border']};}}
 QListWidget#nav {{background:{c['nav']};color:{c['nav_text']};border:0;padding:14px;font-size:17px;}}
 QListWidget#nav::item {{padding:15px 8px;border-radius:9px;background:transparent;color:{c['nav_text']};}}
 QListWidget#nav::item:selected {{background:{c['selected']};color:{c['selected_text']};}}
 QListWidget#nav::item:hover {{background:{c['track']};}}
 QListWidget#nav::item:selected:hover {{background:{c['selected']};}}
 QCheckBox,QRadioButton {{background:transparent;padding:8px;spacing:8px;}}
 QCheckBox::indicator,QRadioButton::indicator {{width:18px;height:18px;background:{c['surface']};border:1px solid {c['border']};}}
 QRadioButton::indicator {{border:0;background:transparent;image:url({(ASSETS/f'{theme}-radio-off.svg').as_posix()});}}
 QCheckBox::indicator:checked {{image:url({(ASSETS/f'{theme}-check.svg').as_posix()});background:{c['accent']};border-color:{c['accent']};}}
 QRadioButton::indicator:checked {{border:0;background:transparent;image:url({(ASSETS/f'{theme}-radio-on.svg').as_posix()});}}
 QCheckBox::indicator:hover,QRadioButton::indicator:hover {{border-color:{c['accent']};}}
 QCheckBox::indicator:disabled,QRadioButton::indicator:disabled {{background:{c['disabled']};border-color:{c['border']};}}
 QTabWidget::pane {{background:{c['surface']};border:1px solid {c['border']};}}
 QTabBar::tab {{background:{c['alternate']};color:{c['muted']};padding:10px 24px;}}
 QTabBar::tab:selected {{background:{c['surface']};color:{c['text']};}}
 QTabBar::tab:hover {{background:{c['selected']};color:{c['selected_text']};}}
 QSlider::groove:horizontal {{height:8px;background:{c['track']};border-radius:4px;}}
 QSlider::sub-page:horizontal {{background:{c['accent']};border-radius:4px;}}
 QSlider::handle:horizontal {{background:{c['accent']};width:20px;margin:-6px 0;border-radius:10px;}}
 QSlider::handle:horizontal:hover {{background:{c['accent_hover']};}}
 QSlider::handle:horizontal:disabled {{background:{c['disabled_text']};}}
 QScrollBar:vertical {{background:{c['alternate']};width:12px;margin:0;}}
 QScrollBar:horizontal {{background:{c['alternate']};height:12px;margin:0;}}
 QScrollBar::handle {{background:{c['border']};border-radius:5px;min-height:24px;min-width:24px;}}
 QScrollBar::handle:hover {{background:{c['accent']};}}
 QScrollBar::add-line,QScrollBar::sub-line {{width:0;height:0;}}
 QScrollBar::add-page,QScrollBar::sub-page {{background:transparent;}}
 QToolTip,QMenu {{background:{c['surface']};color:{c['text']};border:1px solid {c['border']};padding:6px;}}
 QMenu::item:selected {{background:{c['selected']};color:{c['selected_text']};}}
 QProgressBar {{background:{c['track']};color:{c['text']};border:1px solid {c['border']};border-radius:6px;text-align:center;}}
 QProgressBar::chunk {{background:{c['progress']};border-radius:5px;}}
 QStatusBar {{background:{c['window']};color:{c['muted']};}}
 QSplitter::handle {{background:{c['border']};}}
 QSplitter#stemSplitter::handle:vertical {{background:transparent;}}
 QLabel#stemGrip {{background:{c['border']};border-radius:2px;}}
 QSplitter#stemSplitter::handle:vertical:hover {{background:{c['alternate']};}}
 '''


def palette_for(theme):
 c=COLORS[theme];p=QPalette()
 roles={'Window':'window','WindowText':'text','Base':'surface','AlternateBase':'alternate','Text':'text','Button':'surface','ButtonText':'text','Highlight':'selected','HighlightedText':'selected_text','ToolTipBase':'surface','ToolTipText':'text','PlaceholderText':'muted','Light':'surface','Midlight':'alternate','Mid':'border','Dark':'border','Shadow':'nav','Link':'accent','LinkVisited':'accent'}
 for role,key in roles.items():
  for group in (QPalette.ColorGroup.Active,QPalette.ColorGroup.Inactive,QPalette.ColorGroup.Disabled):p.setColor(group,getattr(QPalette.ColorRole,role),QColor(c[key]))
 for role in ('WindowText','Text','ButtonText','PlaceholderText'):p.setColor(QPalette.ColorGroup.Disabled,getattr(QPalette.ColorRole,role),QColor(c['disabled_text']))
 for role in ('Base','Button'):p.setColor(QPalette.ColorGroup.Disabled,getattr(QPalette.ColorRole,role),QColor(c['disabled']))
 return p


class ThemeManager(QObject):
 changed=Signal(str)
 def __init__(self,app,settings_path,parent=None,system_reader=None):
  super().__init__(parent);self.app=app;self.path=Path(settings_path);self._reader=system_reader;self._applying=False;self._pending=False;self.closed=False;self._system_scheme=app.styleHints().colorScheme()
  self.mode='system'
  try:
   data=json.loads(self.path.read_text(encoding='utf-8'));self.mode=data.get('theme','system')
  except (OSError,ValueError,AttributeError):pass
  if self.mode not in ('light','dark','system'):self.mode='system'
  app.setStyle('Fusion');app.setAttribute(Qt.ApplicationAttribute.AA_DontUseNativeDialogs,True)
  app.styleHints().colorSchemeChanged.connect(self.system_changed);app.installEventFilter(self);self.apply()
 def system_theme(self):
  scheme=self._reader() if self._reader else self._system_scheme
  return 'dark' if scheme in ('dark',Qt.ColorScheme.Dark) else 'light'
 def set_mode(self,mode):
  if mode not in ('light','dark','system'):raise ValueError('无效的主题模式')
  self.path.parent.mkdir(parents=True,exist_ok=True)
  data={}
  try:data=json.loads(self.path.read_text(encoding='utf-8'))
  except (OSError,ValueError):pass
  if not isinstance(data,dict):data={}
  data['theme']=mode;file=QSaveFile(str(self.path))
  if not file.open(QIODevice.OpenModeFlag.WriteOnly):raise OSError('无法保存主题设置：'+file.errorString())
  payload=json.dumps(data,ensure_ascii=False).encode('utf-8')
  if file.write(payload)!=len(payload) or not file.commit():raise OSError('保存主题设置失败')
  self.mode=mode;self.apply()
 def apply(self):
  if self.closed:return
  self._applying=True
  try:
   hints=self.app.styleHints()
   if self.mode=='system':
    hints.unsetColorScheme()
    if not self._reader and self.mode!=getattr(self,'_last_mode',None):self._system_scheme=hints.colorScheme()
   else:hints.setColorScheme(Qt.ColorScheme.Light if self.mode=='light' else Qt.ColorScheme.Dark)
   self.effective=self.system_theme() if self.mode=='system' else self.mode
   self.app.setPalette(palette_for(self.effective));self.app.setStyleSheet(stylesheet(self.effective))
   self._last_mode=self.mode
  finally:self._applying=False
  self.changed.emit(self.effective)
 def system_changed(self,scheme=None):
  if isinstance(scheme,Qt.ColorScheme):self._system_scheme=scheme
  if self.closed or self._pending:return
  self._pending=True;QTimer.singleShot(0,self._apply_pending)
 def _apply_pending(self):
  self._pending=False
  if not self.closed:self.apply()
 def eventFilter(self,obj,event):
  if event.type()==QEvent.Type.ApplicationPaletteChange and not self._applying and not self.closed:
   if self.app.palette().color(QPalette.ColorRole.Base).name()!=COLORS[self.effective]['surface'].lower():self.system_changed()
  return False
 def shutdown(self):
  if self.closed:return
  self.closed=True;self.app.removeEventFilter(self)
  self.app.styleHints().colorSchemeChanged.disconnect(self.system_changed)
