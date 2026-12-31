# 数据库字段设计

SQLite 存在客户端本机，无需数据库服务器。所有字段与 `schema.sql` 一致。时间统一使用 UTC ISO 8601，界面转换为本地时间。INTEGER 主键由 SQLite 分配；JSON 均以 TEXT 保存，写入前由业务层校验。

关系：题库包含题目、导入记录和会话；会话包含逐题作答。删除使用软删除，保留历史外键。

## 题库（banks）

| 字段 | 类型 | 必填 | 默认值 | 含义 |
| --- | --- | --- | --- | --- |
| id | INTEGER / 主键 | 是（自动分配） | 自动分配 | 题库主键 |
| name | TEXT | 是 | 无 | 题库名称 |
| created_at | TEXT | 是 | CURRENT_TIMESTAMP | 创建时间 |
| deleted_at | TEXT | 否 | 无 | 软删除时间，空表示有效 |

## 导入记录（imports）

| 字段 | 类型 | 必填 | 默认值 | 含义 |
| --- | --- | --- | --- | --- |
| id | INTEGER / 主键 | 是（自动分配） | 自动分配 | 导入批次主键 |
| bank_id | INTEGER | 是 | 无 | 所属题库，外键 banks.id |
| filename | TEXT | 是 | 无 | 源 Excel 文件名 |
| dedupe | INTEGER | 是 | 无 | 是否启用去重，0 否 1 是 |
| accepted | INTEGER | 是 | 0 | 实际导入题数 |
| skipped | INTEGER | 是 | 0 | 跳过题数 |
| errors_json | TEXT | 是 | '[]' | 错误行列表，包含行号与原因 |
| created_at | TEXT | 是 | CURRENT_TIMESTAMP | 导入时间 |

## 题目（questions）

| 字段 | 类型 | 必填 | 默认值 | 含义 |
| --- | --- | --- | --- | --- |
| id | INTEGER / 主键 | 是（自动分配） | 自动分配 | 题目主键 |
| bank_id | INTEGER | 是 | 无 | 所属题库，外键 banks.id |
| import_id | INTEGER | 否 | 无 | 来源导入批次，手动创建可为空 |
| category1 | TEXT | 否 | 无 | 一层知识分类 |
| category2 | TEXT | 否 | 无 | 二层知识分类 |
| type | TEXT | 是 | 无 | 题型 boolean / single / multiple |
| stem | TEXT | 是 | 无 | 原始题干 |
| options_json | TEXT | 是 | 无 | 选项列表，含稳定 ID、原标记和文本 |
| answer_json | TEXT | 是 | 无 | 正确选项 ID 列表 |
| explanation | TEXT | 否 | 无 | 答案解析 |
| remark | TEXT | 否 | 无 | 备注 |
| fingerprint | TEXT | 是 | 无 | 规范化题干、排序选项及正确答案的 SHA-256 |
| version | INTEGER | 是 | 1 | 题目版本，编辑后递增 |
| created_at | TEXT | 是 | CURRENT_TIMESTAMP | 创建时间 |
| deleted_at | TEXT | 否 | 无 | 软删除时间 |

## 练习或考试会话（sessions）

| 字段 | 类型 | 必填 | 默认值 | 含义 |
| --- | --- | --- | --- | --- |
| id | INTEGER / 主键 | 是（自动分配） | 自动分配 | 会话主键 |
| bank_id | INTEGER | 是 | 无 | 固定所属题库，外键 banks.id |
| mode | TEXT | 是 | 无 | sequential 顺序 / random 抽题 / exam 考试 |
| status | TEXT | 是 | 无 | active 进行中 / submitted 已提交 |
| config_json | TEXT | 是 | 无 | 抽题方式、总题数、题型比例与实际数量、单题分值、时限、自动下一题设置 |
| started_at | TEXT | 是 | 无 | 开始时间 |
| deadline_at | TEXT | 否 | 无 | 考试截止时间，练习为空 |
| submitted_at | TEXT | 否 | 无 | 交卷或结束时间 |
| elapsed_seconds | INTEGER | 是 | 0 | 累计有效耗时，秒 |
| pass_score | REAL | 否 | 无 | 考试及格线，练习为空 |
| total_score | REAL | 是 | 0 | 配置的试卷总分，练习为 0 |
| earned_score | REAL | 否 | 无 | 交卷后得分，未交卷为空 |

## 会话内逐题作答（session_items）

| 字段 | 类型 | 必填 | 默认值 | 含义 |
| --- | --- | --- | --- | --- |
| id | INTEGER / 主键 | 是（自动分配） | 自动分配 | 明细主键 |
| session_id | INTEGER | 是 | 无 | 所属会话，外键 sessions.id |
| question_id | INTEGER | 是 | 无 | 原题主键，外键 questions.id |
| position | INTEGER | 是 | 无 | 本次固定题序，从 1 开始 |
| snapshot_json | TEXT | 是 | 无 | 完整题目快照，含版本、分类、题干、选项、正确答案、解析 |
| selected_json | TEXT | 是 | '[]' | 用户选择的选项 ID，未答为空列表 |
| flagged | INTEGER | 是 | 0 | 存疑标记，0 否 1 是 |
| answered_at | TEXT | 否 | 无 | 首次提交答案时间，未答为空 |
| is_correct | INTEGER | 否 | 无 | 计分后 0 错 1 对，未判分为空 |
| possible_score | REAL | 是 | 0 | 此题满分 |
| earned_score | REAL | 否 | 无 | 此题实际得分，未判分为空 |
| elapsed_seconds | INTEGER | 是 | 0 | 本题累计耗时，秒 |

## 题目收藏（favorites）

| 字段 | 类型 | 必填 | 默认值 | 含义 |
| --- | --- | --- | --- | --- |
| question_id | INTEGER / 主键 | 是 | 无 | 关联 questions.id，存在即已收藏，取消收藏时删除该行 |

v0.2.0 打开旧库或恢复旧版五表备份时自动补建收藏表。原来的五张表、主键和历史快照沿用版本 1 的格式。题库归属由题目决定。考试存疑沿用 session_items.flagged，作用范围是一场考试中的一道题。

## 练习偏好与历史兼容

| 位置 | 字段 | 默认值 | 含义 |
| --- | --- | --- | --- |
| sessions.config_json | auto_next_seconds | 3 | 提交后进入下一题的等待秒数，可设 1 至 60 |
| sessions.config_json | draw_strategy | random | 抽题练习策略。random 全随机，less 优先未做或少做，wrong 优先做错过的题 |
| sessions.config_json | prefer_less_practiced | false | 顺序练习的少做优先开关。读取旧版抽题配置时用它推断抽题策略 |
| sessions.config_json | shuffle_single | true | 仅在新建练习时重排单选题选项 |
| session_items.snapshot_json 的 options | original_label | 可省略 | 乱序前的标号，供解析对照 |
| session_items.snapshot_json | shuffle_note | 可省略 | 题目依赖选项顺序时保留原排列的说明 |

乱序时调整快照中选项的位置和显示标号。判分使用选项 ID，继续作答与回顾直接读取快照。题目编辑在原 questions.id 上更新字段并递增 version，已有答题明细继续引用原快照。少做优先只统计已提交会话中 answered_at 有值的明细。

## JSON 示例与规则

- options_json：`[{"id":"o1","label":"A","text":"切断电源"},{"id":"o2","label":"B","text":"继续使用"}]`。判断题也使用稳定 ID 表达对/错。
- answer_json：`["o1"]`；selected_json：`[]` 或 `["o1"]`。多选按集合完全匹配。
- errors_json：`[{"row":8,"reason":"答案无法匹配选项"}]`。
- config_json：`{"sampling":"ratio","total_count":25,"ratio_source":"custom","ratios":{"boolean":40,"single":40,"multiple":20},"counts":{"boolean":10,"single":10,"multiple":5},"scores":{"boolean":2,"single":4,"multiple":8},"limit_seconds":1800,"auto_next":false}`。
- snapshot_json 保存题目版本和完整内容；编辑题库后不修改已有会话的快照。

## 约束和统计口径

- 同一会话题序唯一、原题唯一，支持无放回抽题。题库与指纹联合索引不唯一，允许用户关闭去重。
- 外键、题型、模式、状态和存疑标记由 SQL 约束；答案存在性、JSON 结构、分值及数量范围由业务层校验。跨题库关联也必须由业务层验证。
- 提交使用事务，条件更新 active 为 submitted，计分与状态一起提交。答题选择每次保存，练习离开页面时可恢复，考试关闭期间继续计时。
- 练习可更新 selected_json，但统计只计最终提交会话。练习未完成时保留 active，结束时统一提交当次结果。
- 正确率 = 正确的已答次数 / 已答次数。覆盖率 = 当前有效题目中曾作答的不同题数 / 当前有效题数，范围始终限定当前题库。未答单列，考试计零分；无分母时显示暂无数据。
- “曾经答错”按累计错误次数大于零判断，“上次答错”看最近一次已提交且已作答的结果。分类表现取会话快照分类，覆盖率取当前有效题目。练习/考试趋势可分别筛选。
- 不存重复的累计计数字段，由 sessions 与 session_items 聚合得到正确/错误次数，避免漂移。
- 迁移版本使用 PRAGMA user_version；恢复前校验版本与 integrity_check。备份通过 SQLite 备份机制执行。

## 本轮配置补充

比例抽题保存用户填写比例和最终分配数量，历史会话直接使用固定 session_items，不重新抽题。比例对应题型的题目数量，与分值比例独立。原有 config_json 足以支撑，无需增加数据库列。

考试回顾列表查询当前 bank_id 下 mode=exam 且 status=submitted 的会话；点击后按 session_id 查询快照、selected_json、is_correct、flagged 与得分。题库浏览展示当前题面，回顾展示历史快照。筛选未答由 answered_at 为空识别。

## v0.3.0 浏览与抽题

本次只扩展配置 JSON，原表、索引和数据库版本保持不变。各题库沿用最近成功开始会话的题数和分值，抽题策略与顺序练习的少做优先开关分别从相应练习模式读取。旧抽题配置缺少 draw_strategy 时，根据 prefer_less_practiced 选择 less 或 random。模拟考试始终按题型随机抽取。

题库浏览和优先抽题共用同一份按题目 ID 汇总的作答统计。只计当前题库中 status 为 submitted 且 answered_at 非空的明细。最近一次以提交时间为准，同一时刻按会话 ID、明细 ID 倒序区分。未作答的题目不覆盖之前的有效结果。历史统计不因题面编辑而重置。
