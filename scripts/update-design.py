from pathlib import Path
import sqlite3
root=Path(__file__).resolve().parent.parent
p=root/'docs/design.md'
s=p.read_text(encoding='utf-8-sig').replace('首版建议采用 React 浏览器界面、FastAPI 本地服务与 SQLite，面向本地单用户；当前交付是设计材料，完整应用待设计确认后开发。','首版采用 Windows 本地桌面客户端：Python + PySide6 窗口，业务层直接通过 sqlite3 读写 SQLite 文件。发布为包含运行依赖的便携程序包，解压后双击 Babel.exe 启动，无需安装 Python、部署服务或使用浏览器。当前交付仍是设计材料。').replace('交卷前服务端不返回答案和解析。','交卷前答题视图不加载或展示答案和解析。纯本地客户端不能防止用户直接查看数据库，不作为防作弊考试平台。').replace('考试保存绝对截止时间，刷新不重置，到时自动交卷；交卷接口幂等。','考试保存 UTC 绝对截止时间，重新打开不重置，到时自动交卷；交卷操作幂等。每次选择与可疑标记立即落库，启动时恢复未完成会话，已超时则先交卷。运行中结合单调时钟计时；关闭和休眠期间仍计入时限，系统时钟改动无法提供可信防作弊保障。')
s+='\n\n## 桌面数据与发布\n\n主窗口使用 PySide6 Widgets。Excel 导入、导出等耗时任务在工作线程执行，通过信号回传进度，各线程独立数据库连接。默认数据库位于 %LOCALAPPDATA%\\Babel\\babel.db，独立于程序目录，升级不会覆盖。首次运行自动建库并按 PRAGMA user_version 迁移。限制同一数据目录同时运行一个实例。\n\n备份使用 SQLite 备份机制，不直接复制运行中的 WAL 数据文件。恢复前校验数据库和版本并自动备份现库，存在进行中会话时禁止恢复。首版仅针对 Windows 发布，打包前验证 PySide6 及其依赖的分发要求。\n\n技术依据：[Qt for Python 打包说明](https://doc.qt.io/qtforpython-6/deployment/index.html)、[Python sqlite3 文档](https://docs.python.org/3/library/sqlite3.html)。\n'
p.write_text(s,encoding='utf-8')
p=root/'docs/plan.md';s=p.read_text(encoding='utf-8-sig').replace('建立 React、FastAPI、SQLite 工程与迁移，完成题库 CRUD 和备份恢复。','建立 Python + PySide6 Widgets 桌面工程，业务层直接访问 SQLite；完成自动建库、版本迁移、单实例检查、题库 CRUD 与备份恢复。').replace('刷新续考','重新打开续考').replace('考试前 API 无答案','考试交卷前界面不显示答案').replace('刷新不延时','重新打开不延时').replace('完成打包和使用说明','完成 Windows 便携包与使用说明，在未安装 Python 的干净环境中验证解压启动和离线运行');s+='\n桌面专项验收：软件目录只读时仍能写入用户数据目录；长时间导入不冻结窗口；强制关闭后恢复答题；关闭期间到期后重新打开自动交卷；数据库迁移失败回滚；备份恢复包含历史记录；升级不覆盖数据。\n';p.write_text(s,encoding='utf-8')
labels={
'banks':('题库','id:题库主键|name:题库名称|created_at:创建时间|deleted_at:软删除时间，空表示有效'),
'imports':('导入记录','id:导入批次主键|bank_id:所属题库，外键 banks.id|filename:源 Excel 文件名|dedupe:是否启用去重，0 否 1 是|accepted:实际导入题数|skipped:跳过题数|errors_json:错误行列表，包含行号与原因|created_at:导入时间'),
'questions':('题目','id:题目主键|bank_id:所属题库，外键 banks.id|import_id:来源导入批次，手动创建可为空|category1:一层知识分类|category2:二层知识分类|type:题型 boolean / single / multiple|stem:原始题干|options_json:选项列表，含稳定 ID、原标记和文本|answer_json:正确选项 ID 列表|explanation:答案解析|remark:备注|fingerprint:规范化题干、排序选项及正确答案的 SHA-256|version:题目版本，编辑后递增|created_at:创建时间|deleted_at:软删除时间'),
'sessions':('练习或考试会话','id:会话主键|bank_id:固定所属题库，外键 banks.id|mode:sequential 顺序 / random 抽题 / exam 考试|status:active 进行中 / submitted 已提交|config_json:题型数量、单题分值、时限、自动下一题设置|started_at:开始时间|deadline_at:考试截止时间，练习为空|submitted_at:交卷或结束时间|elapsed_seconds:累计有效耗时，秒|pass_score:考试及格线，练习为空|total_score:配置的试卷总分，练习为 0|earned_score:交卷后得分，未交卷为空'),
'session_items':('会话内逐题作答','id:明细主键|session_id:所属会话，外键 sessions.id|question_id:原题主键，外键 questions.id|position:本次固定题序，从 1 开始|snapshot_json:完整题目快照，含版本、分类、题干、选项、正确答案、解析|selected_json:用户选择的选项 ID，未答为空列表|flagged:可疑标记，0 否 1 是|answered_at:首次提交答案时间，未答为空|is_correct:计分后 0 错 1 对，未判分为空|possible_score:此题满分|earned_score:此题实际得分，未判分为空|elapsed_seconds:本题累计耗时，秒')}
c=sqlite3.connect(':memory:');c.executescript((root/'docs/schema.sql').read_text(encoding='utf-8-sig'))
out=['# 数据库字段设计','', 'SQLite 存在客户端本机，无需数据库服务器。所有字段与 `schema.sql` 一致。时间统一使用 UTC ISO 8601，界面转换为本地时间。INTEGER 主键由 SQLite 分配；JSON 均以 TEXT 保存，写入前由业务层校验。','', '关系：题库包含题目、导入记录和会话；会话包含逐题作答。删除使用软删除，保留历史外键。','']
for table,(title,items) in labels.items():
    meanings=dict(x.split(':',1) for x in items.split('|'))
    out += [f'## {title}（{table}）','', '| 字段 | 类型 | 必填 | 默认值 | 含义 |','| --- | --- | --- | --- | --- |']
    for _,name,typ,nn,default,pk in c.execute(f'PRAGMA table_info({table})'):
        out.append(f'| {name} | {typ}{" / 主键" if pk else ""} | {"是（自动分配）" if pk else "是" if nn else "否"} | {default if default is not None else "自动分配" if pk else "无"} | {meanings[name]} |')
    out.append('')
out += ['## JSON 示例与规则','', '- options_json：`[{"id":"o1","label":"A","text":"切断电源"},{"id":"o2","label":"B","text":"继续使用"}]`。判断题也使用稳定 ID 表达对/错。','- answer_json：`["o1"]`；selected_json：`[]` 或 `["o1"]`。多选按集合完全匹配。','- errors_json：`[{"row":8,"reason":"答案无法匹配选项"}]`。','- config_json：`{"counts":{"boolean":10,"single":10,"multiple":5},"scores":{"boolean":2,"single":4,"multiple":8},"limit_seconds":1800,"auto_next":false}`。','- snapshot_json 保存题目版本和完整内容；编辑题库后不修改已有会话的快照。','', '## 约束和统计口径','', '- 同一会话题序唯一、原题唯一，支持无放回抽题。题库与指纹联合索引不唯一，允许用户关闭去重。','- 外键、题型、模式、状态和可疑标记由 SQL 约束；答案存在性、JSON 结构、分值及数量范围由业务层校验。跨题库关联也必须由业务层验证。','- 提交使用事务，条件更新 active 为 submitted，计分与状态一起提交。答题选择每次保存，练习离开页面时可恢复，考试关闭期间继续计时。','- 练习可更新 selected_json，但统计只计最终提交会话。练习未完成时保留 active，结束时统一提交当次结果。','- 正确率 = 正确的已答次数 / 已答次数。覆盖率 = 当前有效题目中曾作答的不同题数 / 当前有效题数，范围始终限定当前题库。未答单列，考试计零分；无分母时显示暂无数据。','- 错题筛选默认使用最近一次已提交且已作答的结果；分类表现取会话快照分类，覆盖率取当前有效题目。练习/考试趋势可分别筛选。','- 不存重复的累计计数字段，由 sessions 与 session_items 聚合得到正确/错误次数，避免漂移。','- 迁移版本使用 PRAGMA user_version；恢复前校验版本与 integrity_check。备份通过 SQLite 备份机制执行。','']
(root/'docs/database.md').write_text('\n'.join(out),encoding='utf-8')
PY=''
