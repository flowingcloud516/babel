"""Optional packaging integration test, skipped until the Windows build exists."""
import os
from pathlib import Path
import sqlite3
import subprocess
import pytest

EXE=Path(os.environ.get('BABEL_TEST_EXE',Path(__file__).resolve().parents[1]/'dist-soft/Babel/Babel.exe'))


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
        assert db.execute("SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0]==5
