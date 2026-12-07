"""Generate a small editable Excel bank for first-run exploration."""
import argparse
from .domain import parse_question
from .excel import write_excel


def create_demo(path):
    questions=[]
    for i in range(1,5):
        questions.append(parse_question(['软件学习','基础概念','判断题',f'示例 {i}：SQLite 数据库可以保存在本地文件中。','','正确','SQLite 可以直接以文件形式保存数据。这是一道用于体验操作的示例题。','示例数据']))
        questions.append(parse_question(['软件学习','基础操作','单选题',f'示例 {i}：结束一次模拟考试后，应在哪里查看历史试卷？','A. 浏览中的考试回顾\nB. 只看题库名称\nC. 只能重新考试','A','通过“浏览 → 考试回顾”选择历史记录。交卷结果页也可直接打开本次回顾。','示例数据']))
        questions.append(parse_question(['软件学习','数据维护','多选题',f'示例 {i}：以下哪些属于本软件的本地数据操作？','A. 导入 Excel 题库\nB. 备份 SQLite 数据库\nC. 修改其他网站账号密码','A,B','导入题库和备份数据库属于本地数据操作。\n\n这段示例解析用于体验较长内容：右侧解析区可独立滚动，点击“放大阅读解析”可在大窗口阅读。\n\n备份时请保留完整数据库副本，避免误删原始文件。','示例数据']))
    write_excel(path,[q.to_dict() for q in questions])


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('output',nargs='?',default='Babel-示例题库.xlsx');args=parser.parse_args();create_demo(args.output)
