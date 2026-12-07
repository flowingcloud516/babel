# Babel

当前交付为 Windows 本地桌面练题客户端的设计材料，尚未开发可运行软件。

架构采用 Python + PySide6 Widgets + SQLite，窗口内直接调用业务层，打包后解压双击运行，无需部署服务。数据默认保存在 %LOCALAPPDATA%\Babel\babel.db。

- [最新可编辑 UI 与架构 PPT](docs/Babel-桌面客户端设计-修订版.pptx)：15 页，包含比例抽题、左右布局长解析和浏览内考试回顾列表与详情。文字、按钮、布局均可直接修改。
- [初步设计](docs/design.md)、[开发计划](docs/plan.md)
- [架构位图](docs/architecture.png)
- [数据库字段表格](docs/database.md)、[配套 SQL](docs/schema.sql)
- requirements.md、image.png：原始需求与草图，补充要求见 talk/2026-12-07.md。
- docs/ui/：首轮旧版静态草图，仅供历史参考，当前方案以 PPT 为准。
- talk/：本聊天可见消息记录，持续追加，不包含内部推理和工具原始输出。本项目不做知识库沉淀。

PPT 中数字均为示例。设计和开发计划均少于 2000 字。数据库字段说明不受此字数限制。

scripts/build-design.mjs 用于在 Codex bundled artifact-tool 环境重新生成 PPT，需设置 RUNTIME_NODE_MODULES。这属于设计材料构建工具，不是客户端实现。

原文件 docs/Babel-桌面客户端设计.pptx 保留用户本轮修改，继续评审请使用修订版。回顾入口在修订版第 11 页，逐题详情第 12 页，题库浏览第 13 页。scripts/revise-ui.mjs 基于用户保存的原 PPT 生成本次修订，避免使用首轮构建脚本覆盖用户布局。
