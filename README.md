# Babel 本地练题客户端

第一版 Windows 桌面程序：PySide6 界面、Python 业务层和 SQLite 本地文件，不使用浏览器或 HTTP 服务。

## 直接试用

本机已生成 `dist/Babel/Babel.exe`，可以双击仓库根目录的 `start.bat` 启动。移动到其他 Windows 电脑时，需复制完整的 `dist/Babel` 文件夹，不能只复制 exe。打包产物不提交 Git，其他电脑可以按下文重新构建。

首次启动后创建题库，再导入 `examples/Babel-示例题库.xlsx` 体验三种题型。也可以在界面下载八列空模板。默认数据库位于 `%LOCALAPPDATA%\Babel\babel.db`，程序升级时保留该目录。使用 `Babel.exe --data-dir D:\MyBabelData` 可指定其他数据目录；同一目录只允许一个实例。

## 从源码运行

需要 Python 3.12 或更新版本。PowerShell 中执行：

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
.venv\Scripts\babel-trainer.exe
```

无需安装包的运行方式：

```powershell
$env:PYTHONPATH = 'src'
.venv\Scripts\python.exe -m babel
```

本次使用的依赖版本记录于 `requirements-dev.lock.txt`。默认安装按 `pyproject.toml` 的兼容范围解析；需要复现本次环境时先安装锁定文件，再以 `--no-deps` 安装本项目。

## 源码与测试

- `src/babel/domain.py`：题目解析、选项规范化、去重指纹、最大余数比例分配。
- `src/babel/excel.py`：Excel 导入校验与预览、文本安全导出和模板。
- `src/babel/store.py`：题库、导入日志、答题会话、历史快照、计分、统计、备份恢复。
- `src/babel/ui.py`：桌面界面和后台文件任务。
- `src/babel/__main__.py`：启动入口、数据目录与单实例锁。
- `src/babel/schema.sql`：随客户端打包的数据库结构，与 `docs/schema.sql` 保持一致。
- `src/babel/demo.py`：可重复生成 Excel 示例题库。
- `test/`：解析、Excel、SQLite 集成和真实 Qt 控件交互测试。

运行测试：

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Qt 测试使用离屏模式，不会占用当前桌面。测试数据全部存入临时目录，不修改真实题库。

构建 Windows 便携程序：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build.ps1
```

## 已实现流程

题库创建、改名与软删除；八列 Excel 导入预览、重复候选复核、逐项保留与整批去重开关、导入日志；必选及可选字段导出；顺序练习、数量抽题、比例抽题；即时反馈、长解析滚动与放大阅读、判断/单选自动下一题；模拟考试分值/及格线/时限、可疑标记、未答/已答状态、自动交卷、关闭后恢复；浏览内考试及练习回顾；按题库与模式统计覆盖率、正确率、逐次对错未答数量和分类表现；完整数据库备份恢复。

比例抽题按题型的题目数量分配，总题数乘比例后向下取整，尾数按最大余数分配。合计必须为 100%，不足时阻止开始，不用其他题型补齐。模拟考试在交卷前不显示正确答案和解析。

## 第一版边界

- 支持 `.xlsx`，旧 `.xls` 请先转换；YAML/JSON 输入尚不实现。
- 导入存在错误时整批不提交，界面列出 Excel 行号与原因；当前未单独提供错误报告文件下载。
- 统计趋势目前以逐次明细表呈现，日期范围筛选和图形趋势后续完善。
- 应用内支持题库改名，暂未提供题目逐条编辑界面。
- 程序离线运行，不提供防作弊保障。关闭/休眠期间计入考试时限，系统时间被修改后无法保证可信计时。
- 练习选择会保存为草稿，只有点击提交或启用自动下一题才算完成该题。结束时尚未提交的草稿计为未答。
- 便携包尚未在另一台干净 Windows 电脑上验证，也未做代码签名。

## 设计材料

最新设计稿为 `docs/Babel-桌面客户端设计-修订版.pptx`。初步设计、开发计划、数据库字段表见 `docs/`；实际界面截图见 `docs/screenshots/`。原始需求保留于 `requirements.md`，补充要求及聊天记录持续保存在 `talk/`。本项目不做知识库沉淀。

## 2026-12-08 更新

- 测试文件：`examples/Babel-500道测试题.xlsx`，共 500 道，判断 170、单选 170、多选 160；生成命令为 `python -m babel.testbank`。
- exe、窗口和任务栏使用应用图标，资源保存在 `src/babel/assets`。
- 练习点击提交后保留答案和解析 3 秒再下一题；判断/单选开启自动下一题时，点击即提交并等待 3 秒。最后一题停留供回顾或结束。手动切题、结束或关闭会取消待跳转任务。
- 比例即使暂时不合计 100% 也可继续修改；仅在有效时允许开始。顺序练习默认全题，也可切换按比例，按各题型的原始导入顺序取前 N 道。
- 所有新会话固定按判断、单选、多选排列。随机练习和考试在各题型内随机抽取，答题卡及回顾列表按题型分隔。历史会话保留原题序。

## 题库默认配置

练习和考试共享各题库最近一次成功开始时的配置，包含题数、分值、抽题方式、比例、总题数、及格线、时限和自动下一题。下次进入配置页、切换题库或重启软件时自动恢复。仅修改但未成功开始不会覆盖旧配置；无历史会话的题库仍使用初始默认值。题量变化导致配置无效时保留配置并提示修改。配置复用 sessions.config_json，不新增表或迁移已有数据库。
