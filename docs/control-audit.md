# 控件交互检查（2026-12-09）

使用独立临时题库和真实 Qt 控件点击检查，不操作用户数据。

| 页面 | 检查范围 | 证据 |
| --- | --- | --- |
| 题库管理 | 新建、改名、删除；表格点击切库；无题库时操作可用性 | test_bank_buttons_create_rename_delete、test_bank_table_click_switches_bank；无题库按钮在代码中明确禁用，保留新建与模板 |
| 文件导入导出 | 模板下载、后台导入、导出实际可重新读取文件；导入预览错误时阻止提交 | test_template_export_backup_restore_buttons、test_import_from_ui_background_worker；Excel错误行与事务测试 |
| 练习/考试配置 | 数量/比例切换、比例无效时继续编辑、模式可见性、分值编辑、恢复配置、及格线验证 | test_ui.py 对应配置测试 |
| 答题 | 选项及长文本点击、提交前隐藏解析、自动下一题延迟、多选提交、导航取消延迟、末题状态 | test_wrapping_option_caption_click、test_auto_next_and_multiple_requires_submit、test_manual_submit_wait_and_cancel_on_navigation、test_last_question_next_disabled |
| 考试 | 可疑标记与答题卡状态同步、超时交卷、交卷前不展示解析、交卷后回顾 | test_exam_review_flag_and_timer 及 store 截止/重复交卷测试 |
| 浏览/回顾 | 搜索无结果、回顾入口、各类筛选、返回列表、无解析时放大操作 | test_browse_filters_and_review_open_buttons、test_empty_review_buttons_disabled |
| 统计 | 全部/仅练习/仅考试切换和数据表渲染 | test_statistics_all_mode_controls，统计隔离测试 |
| 设置与备份 | 点击备份产生文件，点击恢复还原数据库 | test_template_export_backup_restore_buttons，备份损坏/版本/进行中会话保护测试 |

本轮修复：

- 点击题库表格行即可切换题库，后续操作作用于被选题库。
- 无题库时禁用改名、删除、导入、导出，保留新建与模板。
- 最后一题不再保留能点击却不跳转的下一题；考试末题按钮显示保存本题。
- 空历史记录时显示说明并禁用查看回顾；有记录时默认选择第一条。
- 回顾筛选无结果时显示空状态，放大解析会提示当前没有可读解析。

自动化覆盖界面操作与实际文件/数据库结果；不声称可以排除所有硬件、分辨率或人工操作组合的问题。
