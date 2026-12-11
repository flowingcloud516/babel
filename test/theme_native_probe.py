"""Native Windows Qt appearance probe; changes only this process's hints."""
import json,sys
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from babel.theme import ThemeManager
app=QApplication([]);manager=ThemeManager(app,Path(sys.argv[1])/'settings.json')
hints=app.styleHints();results=[]
for mode in ('light','dark','system'):
    manager.set_mode(mode)
    for value in (Qt.ColorScheme.Light,Qt.ColorScheme.Dark):
        hints.setColorScheme(value);QTest.qWait(100);app.processEvents()
        observed='dark' if hints.colorScheme()==Qt.ColorScheme.Dark else 'light'
        expected=observed if mode=='system' else mode
        assert manager.effective==expected,(mode,value,observed,manager.effective)
        results.append({'mode':mode,'observed_system':observed,'effective':manager.effective})
manager.shutdown();hints.unsetColorScheme();print(json.dumps(results))
