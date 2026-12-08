"""Entry point for source and packaged desktop application."""
import argparse
import os
from pathlib import Path
import sys
from PySide6.QtCore import QLockFile,QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication,QMessageBox
from .store import Store
from .ui import MainWindow


def main():
    parser=argparse.ArgumentParser(description='Babel 本地练题客户端')
    parser.add_argument('--data-dir',type=Path,default=Path(os.environ.get('LOCALAPPDATA',Path.home()/'.local/share'))/'Babel')
    parser.add_argument('--smoke-test',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args()
    app=QApplication(sys.argv[:1]);app.setWindowIcon(QIcon(str(Path(__file__).with_name('assets')/'babel.ico')));app.setApplicationName('Babel');app.setOrganizationName('Babel')
    args.data_dir.mkdir(parents=True,exist_ok=True)
    lock=QLockFile(str(args.data_dir/'babel.lock'));lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        QMessageBox.warning(None,'Babel','该数据目录已由另一个 Babel 实例使用。');return 1
    try:window=MainWindow(Store(args.data_dir/'babel.db'))
    except Exception as exc:QMessageBox.critical(None,'启动失败',str(exc));return 1
    window.show()
    if args.smoke_test:QTimer.singleShot(750,app.quit)
    result=app.exec();lock.unlock();return result


if __name__=='__main__':
    raise SystemExit(main())
