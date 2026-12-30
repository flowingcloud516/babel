"""Optional packaging integration test, skipped until the Windows build exists."""
import os
import json
from pathlib import Path
import sqlite3
import subprocess
import tomllib
import pytest

ROOT=Path(__file__).resolve().parents[1]
VERSION=tomllib.loads((ROOT/'pyproject.toml').read_text(encoding='utf-8'))['project']['version']
EXE=Path(os.environ.get('BABEL_TEST_EXE',ROOT/'dist'/f'Babel-v{VERSION}-windows-x64.exe'))


@pytest.mark.skipif(not EXE.is_file(),reason='Run scripts/build.ps1 first to verify the packaged application')
def test_windows_package_starts_without_source_path(tmp_path):
    env=os.environ.copy()
    env.pop('PYTHONPATH',None)
    env['QT_QPA_PLATFORM']='offscreen'
    data=tmp_path/'standalone-data'
    result=subprocess.run([str(EXE),'--data-dir',str(data),'--smoke-test'],env=env,timeout=25)
    assert result.returncode==0
    with sqlite3.connect(data/'babel.db') as db:
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert db.execute('PRAGMA user_version').fetchone()[0]==1
        tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {'banks','imports','questions','sessions','session_items','favorites'}<=tables


@pytest.mark.skipif(not EXE.is_file(),reason='Build first')
@pytest.mark.parametrize('mode',['light','dark','system'])
def test_packaged_theme_configuration(tmp_path,mode):
    from babel.theme import COLORS
    data=tmp_path/'theme-data';data.mkdir()
    (data/'settings.json').write_text(json.dumps({'theme':mode}),encoding='utf-8')
    env=os.environ.copy();env.pop('PYTHONPATH',None);env['QT_QPA_PLATFORM']='offscreen'
    result=subprocess.run([str(EXE),'--data-dir',str(data),'--smoke-test'],env=env,timeout=25)
    assert result.returncode==0
    evidence=json.loads((data/'smoke-theme.json').read_text())
    assert evidence['mode']==mode
    expected=evidence['system'] if mode=='system' else mode
    assert evidence['effective']==expected
    colors=COLORS[expected]
    assert evidence['base']==evidence['popup_base']==colors['surface'].lower()
    assert evidence['text']==evidence['popup_text']==colors['text'].lower()
