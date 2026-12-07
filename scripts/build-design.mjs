import fs from 'node:fs/promises';
import path from 'node:path';
import { Presentation, PresentationFile } from 'file:///C:/Users/gu_ru/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
import {defineLayoutSlot,fillLayoutSlot,addSlideNumber} from 'file:///C:/Users/gu_ru/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations/container_tools/native_layout_slots.mjs';
import {finalizePresentation,makeSpeakerNotesParagraphs} from 'file:///C:/Users/gu_ru/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations/container_tools/artifact_tool_utils.mjs';
const root=process.cwd(), tmp=path.join(root,'.presentation-draft'); await fs.mkdir(tmp,{recursive:true});
const p=Presentation.create({slideSize:{width:1280,height:720}}), font='Microsoft YaHei';
p.theme.defaultFont=font;
const C={bg:'#F3F6FB',nav:'#172B4D',blue:'#2563EB',ink:'#23334D',muted:'#63738A',line:'#DCE4EF',green:'#148568',amber:'#B46B00'};
function box(s,x,y,w,h,text='',fill='#FFFFFF',size=16,color=C.ink,bold=false,name='Control') {const o=s.shapes.add({name,geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:C.line,width:1}});o.text=text;o.text.style={typeface:font,fontSize:`${size}pt`,color,bold,insets:12,verticalAlignment:'middle'};return o;}
function txt(s,x,y,w,h,text,size=18,color=C.ink,bold=false,name='Text'){const o=box(s,x,y,w,h,text,'none',size,color,bold,name);o.line={style:'solid',fill:'none',width:0};return o;}
const m=p.masters.add('Desktop master'), l=p.layouts.add('Desktop UI');l.setParentLayoutId(m.id);
const title=defineLayoutSlot(l,{name:'Title',type:'title',index:0,position:{left:40,top:20,width:1150,height:56},style:{typeface:font,fontSize:'26pt',color:C.nav,bold:true}});
addSlideNumber(m,{position:{left:1205,top:682,width:40,height:28},style:{typeface:font,fontSize:'10pt',color:C.muted}});
function notes(s,cue){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[cue],sources:['requirements.md；用户于 2026-12-07 补充的桌面客户端、可编辑 PPT 与字段表格要求']});}
function slide(t,active='题库管理'){const s=p.slides.add({layoutId:l.id});s.background.fill=C.bg;fillLayoutSlot(s,title,t);box(s,32,96,1216,560,'','#FFFFFF');box(s,32,96,1216,48,'BABEL   本地练题客户端',C.nav,14,'#FFFFFF',true);txt(s,1130,99,110,40,'—  □  ×',12,'#FFFFFF');box(s,32,144,180,512,'',C.nav);['题库管理','练习','模拟考试','浏览','统计','设置与备份'].forEach((v,i)=>box(s,44,169+i*62,156,46,v,v===active?C.blue:C.nav,14,'#FFFFFF',v===active));box(s,920,157,306,44,t.startsWith('07')?'题库：安全知识（锁定）':'当前题库：安全知识  ▾','#EEF3FF',13);notes(s,'本页为可编辑静态交互设计，示例数据不代表真实学习记录。');return s;}
let s=p.slides.add();s.background.fill=C.nav;txt(s,76,154,1100,90,'Babel 桌面客户端',42,'#FFFFFF',true,'Title');txt(s,80,270,1050,70,'界面与架构设计',28,'#B9D2FF');txt(s,80,389,1050,70,'本地运行，数据保存在自己的电脑',21,'#FFFFFF');txt(s,80,570,1000,45,'2026-12-07    设计评审版',14,'#B9D2FF');notes(s,'所有界面以原生文本和形状绘制，可直接修改文字、颜色和位置。');
s=p.slides.add({layoutId:l.id});s.background.fill=C.bg;fillLayoutSlot(s,title,'桌面客户端架构');
box(s,70,125,1140,80,'Babel.exe   双击启动 / 本地单用户',C.nav,24,'#FFFFFF',true);
box(s,70,245,1140,90,'PySide6 窗口   题库管理 / 练习 / 模拟考试 / 浏览 / 统计','#E4EDFF',20);
txt(s,600,208,80,36,'↓',20);txt(s,600,338,80,36,'↓',20);
box(s,70,380,1140,90,'Python 业务层   导入校验 / 去重 / 抽题 / 计分 / 会话恢复', '#FFFFFF',20);
txt(s,600,472,80,36,'↓',20);
box(s,70,515,550,80,'SQLite 本地文件\n题库 / 导入日志 / 答题历史','#E8F5EF',18);box(s,660,515,550,80,'本地文件读写\nExcel 导入导出 / 数据库备份', '#FFF3DE',18);
txt(s,70,625,1140,40,'窗口内直接调用业务逻辑，无需浏览器、HTTP 服务或数据库部署',16,C.muted);notes(s,'Python sqlite3 直接访问 SQLite。发布包包含运行依赖，使用端无需安装 Python。');
s=slide('01  题库管理');txt(s,240,157,650,45,'我的题库',22,C.nav,true);box(s,240,220,170,44,'＋ 新建题库',C.blue,14,'#FFFFFF');box(s,430,220,170,44,'导入 Excel', '#EDF3FF',14);box(s,620,220,170,44,'导出题库', '#EDF3FF',14);box(s,810,220,170,44,'下载模板', '#EDF3FF',14);
box(s,240,290,970,42,'题库名称                   题量              创建时间                  操作','#EDF1F7',14);
box(s,240,333,970,64,'安全知识                   120               2026-12-07             改名 / 查看 / 删除', '#FFFFFF',14);box(s,240,397,970,64,'计算机基础                 86                2026-12-06             改名 / 查看 / 删除', '#FFFFFF',14);
txt(s,240,480,950,40,'导入记录',18,C.nav,true);box(s,240,530,970,80,'12-07  题库.xlsx    已导入 30 道 / 跳过 3 道     查看详情\n删除题库需要确认，历史练习记录保留', '#F6F8FC',13);
s=slide('02  Excel 导入预览与去重');txt(s,240,157,650,45,'导入到：安全知识',22,C.nav,true);box(s,240,220,970,50,'文件：安全知识.xlsx      [重新选择]        ☑ 首行为表头        ☑ 启用去重','#EDF3FF',14);box(s,240,290,970,48,'有效 30 行     重复候选 3 行     错误 2 行      [下载错误报告]','#FFF3DE',14);
box(s,240,355,470,150,'Excel 行 8\n答案无法匹配选项\n请修正后重新选择文件', '#FFFFFF',16);box(s,735,355,475,150,'重复候选：Excel 行 12\n原题与新题内容并排复核\n○ 跳过此题    ○ 仍然保留', '#FFFFFF',16);
txt(s,240,520,960,55,'规范化后选项冲突的题目必须修正。默认存在错误时不提交整批。',14,C.muted);box(s,240,585,170,44,'取消', '#FFFFFF',14);box(s,980,585,230,44,'修正错误后导入','#DCE4EF',14,C.muted);
s=slide('03  题库导出');txt(s,240,157,650,45,'选择导出字段',22,C.nav,true);box(s,240,225,970,70,'☑ 题目表述（必选）   ☑ 答案选项（必选）   ☑ 正确答案（必选）','#EDF3FF',16);box(s,240,320,970,120,'☑ 一层知识归类     ☑ 二层知识归类     ☑ 题目类型\n☑ 题目解析          ☑ 备注', '#FFFFFF',16);txt(s,240,462,960,65,'完整八列可再次导入。取消字段后用于阅读，可能无法直接导入。',15,C.muted);box(s,240,552,340,50,'[另存为] 安全知识.xlsx', '#FFFFFF',14);box(s,980,552,230,50,'导出 Excel',C.blue,14,'#FFFFFF');
s=slide('04  练习配置','练习');txt(s,240,157,650,45,'开始一次练习',22,C.nav,true);box(s,240,225,970,55,'○ 顺序练习       ● 抽题练习', '#EDF3FF',17);box(s,240,305,970,150,'题型                 题库可用              本次抽取\n判断题                   40                     [ 10 ]\n单选题                   50                     [ 10 ]\n多选题                   30                     [  5 ]', '#FFFFFF',16);txt(s,240,470,960,50,'顺序练习按题型依次呈现全部题目。抽题数量超过可用题量时提示修改。',14,C.muted);box(s,240,545,970,50,'☑ 判断 / 单选题自动下一题     多选题需要点击提交', '#FFFFFF',15);box(s,980,605,230,40,'开始练习',C.blue,14,'#FFFFFF');
s=slide('05  练习答题与即时反馈','练习');txt(s,240,157,650,45,'第 3 / 25 题   单选题',22,C.nav,true);txt(s,240,218,960,50,'发现电气设备冒烟，首先应该采取哪项措施？',20,C.nav,true);box(s,240,285,970,50,'○ A. 直接用水灭火', '#FFFFFF',16);box(s,240,348,970,50,'● B. 在安全条件下切断电源', '#E8F5EF',16);box(s,240,411,970,50,'○ C. 继续使用设备', '#FFFFFF',16);box(s,240,478,970,80,'回答正确   正确答案：B\n解析：应先确保人员安全，在安全条件下切断电源。', '#E8F5EF',15,C.green);box(s,240,586,180,44,'上一题', '#FFFFFF',14);txt(s,440,585,500,44,'耗时 02:15    ☑ 自动下一题',14,C.muted);box(s,1000,586,210,44,'提交 / 下一题',C.blue,14,'#FFFFFF');
s=slide('06  模拟考试配置','模拟考试');txt(s,240,157,650,45,'组建模拟试卷',22,C.nav,true);box(s,240,223,970,185,'题型                 数量                每题分值              小计\n判断题               [ 10 ]                [ 2 ]                 20\n单选题               [ 10 ]                [ 4 ]                 40\n多选题               [  5 ]                [ 8 ]                 40', '#FFFFFF',17);box(s,240,432,970,60,'总分 100 分         及格线 [ 60 ] 分         考试时限 [ 30 ] 分钟','#EDF3FF',16);txt(s,240,511,960,65,'多选完全匹配得分。关闭软件期间继续计时，重新打开会恢复或到期交卷。',15,C.muted);box(s,980,590,230,44,'开始考试',C.blue,14,'#FFFFFF');
s=slide('07  模拟考试答题','模拟考试');txt(s,240,157,610,45,'第 8 / 25 题   多选题',22,C.nav,true);box(s,240,218,620,48,'剩余 29:18         ☑ 标记可疑', '#FFF3DE',16,C.amber);txt(s,240,284,620,70,'以下哪些属于安全用电行为？',20,C.nav,true);['☑ A. 定期检查电源线','□ B. 湿手插拔电源','☑ C. 超负荷时停止使用','□ D. 私拉电线'].forEach((v,i)=>box(s,240,365+i*53,620,44,v,'#FFFFFF',15));
txt(s,900,226,300,40,'答题卡',18,C.nav,true);for(let i=0;i<25;i++)box(s,900+(i%5)*62,280+Math.floor(i/5)*38,52,32,`${i+1}${(i===2||i===7)?'?':''}`,(i<5||i===7)?'#DDEBFF':'#FFFFFF',13);
txt(s,900,488,300,80,'蓝色：已答   白色：未答\n?：可疑，与是否已答独立',12,C.muted);box(s,240,594,170,42,'上一题','#FFFFFF',14);box(s,430,594,230,42,'保存并下一题',C.blue,14,'#FFFFFF');box(s,900,594,300,42,'交卷（需确认）',C.blue,14,'#FFFFFF');
s=slide('08  交卷确认与成绩','模拟考试');txt(s,240,157,650,45,'交卷确认',22,C.nav,true);box(s,240,225,465,210,'已答 23 / 25\n未答 2 道    可疑 3 道\n[返回检查]     [确认交卷]', '#FFF3DE',20);box(s,735,225,475,210,'交卷后\n80 / 100 分    已通过\n耗时 28:40    [查看回顾]', '#E8F5EF',20,C.green);txt(s,240,465,970,75,'到期自动交卷，不等待确认。未答计零分。\n重复点击交卷不会产生重复记录。',17,C.muted);box(s,240,570,970,55,'回顾筛选：全部 / 错题 / 未答 / 可疑', '#EDF3FF',16);
s=slide('09  分类浏览与考试回顾','浏览');box(s,240,220,970,48,'一层分类 ▾   二层分类 ▾   题型 ▾    □ 仅错题    [搜索题干]', '#EDF3FF',14);box(s,240,290,250,290,'题目列表\n01 电气设备冒烟\n02 灭火器使用\n03 安全用电  ★\n04 紧急疏散', '#F6F8FC',15);box(s,515,290,695,290,'第 3 题    回答错误    ★ 考试时标记可疑\n以下哪些属于安全用电行为？\n你的答案：A、D    正确答案：A、C\n解析：检查电线并避免超负荷使用。\n[上一题]                         [下一题]', '#FFFFFF',16);txt(s,240,595,960,40,'浏览可直接查看解析。考试回顾展示当次题目快照，保留原可疑标记。',14,C.muted);
s=slide('10  题库统计','统计');box(s,240,220,970,48,'统计范围：全部 ▾    时间：最近 30 天 ▾      以下为示例数据','#EDF3FF',14);box(s,240,290,465,80,'覆盖率 60%    72 / 120 道', '#FFFFFF',22,C.nav,true);box(s,735,290,475,80,'已答正确率 80%    160 / 200 次', '#FFFFFF',20,C.nav,true);txt(s,240,389,580,40,'每次正确 / 错误 / 未答数量',16,C.nav,true);
[16,18,14].forEach((n,i)=>{txt(s,240,440+i*45,110,36,`12-${i+1}`,13);box(s,355,444+i*45,n*18,25,'', '#148568');box(s,355+n*18,444+i*45,(20-n)*18,25,'','#D87560');txt(s,730,438+i*45,100,36,`${n} / ${20-n} / 0`,12);});box(s,875,397,335,200,'分类表现\n消防   65%（20 次）\n急救   90%（30 次）\n[打开最近练习记录]', '#F6F8FC',16);txt(s,240,600,970,40,'仅统计已提交会话。覆盖率按不同题计数，正确率按已答次数计数。',13,C.muted);
s=slide('11  数据位置、备份与恢复','设置与备份');txt(s,240,157,650,45,'本地数据',22,C.nav,true);box(s,240,225,970,85,'默认位置：%LOCALAPPDATA%\\Babel\\babel.db\n软件升级保留此目录中的题库与历史记录', '#EDF3FF',16);box(s,240,335,465,115,'[选择位置并备份]\n保存完整数据库副本', '#FFFFFF',17);box(s,735,335,475,115,'[选择备份并恢复]\n校验结构，恢复前自动备份当前库', '#FFFFFF',17);txt(s,240,480,970,65,'恢复仅在没有进行中练习或考试时允许。备份采用 SQLite 备份机制。',15,C.muted);box(s,240,570,970,55,'本地离线运行，无需登录。发布包包含所需运行依赖。', '#E8F5EF',16);
for(let i=0;i<p.slides.items.length;i++){const b=await p.export({slide:p.slides.items[i],format:'png',scale:1});await fs.writeFile(path.join(tmp,`slide-${i+1}.png`),new Uint8Array(await b.arrayBuffer()));}
await fs.copyFile(path.join(tmp,'slide-2.png'),path.join(root,'docs/architecture.png'));
await fs.mkdir(path.join(tmp,'output'),{recursive:true});
const candidate=path.join(tmp,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);
await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:path.join(tmp,'output','validated-'+Date.now()+'.pptx'),pythonExecutable:'C:/Users/gu_ru/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:'C:/Users/gu_ru/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:'C:/Users/gu_ru/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','12192000,6858000'],fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:path.join(tmp,'validation-'+Date.now()+'.json')});
console.log('Created',p.slides.items.length,'editable slides');




await fs.copyFile((await fs.readdir(path.join(tmp,'output'))).filter(x=>x.startsWith('validated-')&&x.endsWith('.pptx')).sort().map(x=>path.join(tmp,'output',x)).at(-1),path.join(root,'docs/Babel-桌面客户端设计.pptx'));


