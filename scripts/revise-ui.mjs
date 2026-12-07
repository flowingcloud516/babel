import fs from 'node:fs/promises';
import path from 'node:path';
import { Presentation, PresentationFile, FileBlob } from 'file:///C:/Users/gu_ru/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
import {defineLayoutSlot,fillLayoutSlot,addSlideNumber} from 'file:///C:/Users/gu_ru/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations/container_tools/native_layout_slots.mjs';
import {finalizePresentation,makeSpeakerNotesParagraphs} from 'file:///C:/Users/gu_ru/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations/container_tools/artifact_tool_utils.mjs';
const root=process.cwd(), tmp=path.join(root,'.presentation-draft','revision-3'); await fs.mkdir(tmp,{recursive:true});
const p=await PresentationFile.importPptx(await FileBlob.load(path.join(root,'docs/Babel-桌面客户端设计.pptx'))), font='Microsoft YaHei';
p.theme.defaultFont=font;
const C={bg:'#F3F6FB',nav:'#172B4D',blue:'#2563EB',ink:'#23334D',muted:'#63738A',line:'#DCE4EF',green:'#148568',amber:'#B46B00'};
function box(s,x,y,w,h,text='',fill='#FFFFFF',size=16,color=C.ink,bold=false,name='Control') {const o=s.shapes.add({name,geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:C.line,width:1}});o.text=text;o.text.style={typeface:font,fontSize:`${size}pt`,color,bold,insets:12,verticalAlignment:'middle'};return o;}
function txt(s,x,y,w,h,text,size=18,color=C.ink,bold=false,name='Text'){const o=box(s,x,y,w,h,text,'none',size,color,bold,name);o.line={style:'solid',fill:'none',width:0};return o;}
const original=[...p.slides.items];
async function clearContent(s){const all=await p.inspect({select:'$.slides[*]',include:['id','elements.id','elements.text','elements.position']});const r=all.records.find(r=>p.resolve(r.id)===s);p.delete(r.elements.filter(e=>e.position?.left>=220&&e.position?.top>=210).map(e=>e.id));}
function change(s,old,text){const x=s.shapes.items.find(x=>String(x.text)===old);if(!x)throw Error('Missing '+old);x.text=text;return x;}
function label(s,text){const x=s.shapes.items.find(x=>/^\d\d  /.test(String(x.text)));x.text=text;}
function note(s,cue){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[cue],sources:['requirements.md；用户保存的第 05 页布局；本轮比例抽题与浏览回顾要求']});}
function field(s,x,y,w,text){return box(s,x,y,w,42,text,'#F7F9FD',14);}
for(const s of p.slides.items){for(const x of s.shapes.items){const t=String(x.text);if(['题库管理','练习','模拟考试','浏览','统计','设置与备份'].includes(t)){x.line={style:'solid',fill:'none',width:0};x.text.style={typeface:font,fontSize:'14pt',insets:12};}if(t.startsWith('BABEL')){x.text='BABEL   本地练题';x.text.style={typeface:font,fontSize:'13pt',bold:true,color:'#FFFFFF',insets:12};}}}
let s=original[5];await clearContent(s);
field(s,240,218,970,'○ 顺序练习     ● 抽题练习          ○ 按数量     ● 按比例');
field(s,240,274,970,'总题数 [ 25 ]      比例来源：● 自定义  ○ 沿用题库比例');
box(s,240,332,970,42,'题型                 可用题量             比例                 实际抽取','#EDF3FF',14,C.nav,true);
['判断题                   40                    [ 40% ]                 10 道','单选题                   50                    [ 40% ]                 10 道','多选题                   30                    [ 20% ]                  5 道'].forEach((v,i)=>box(s,240,374+i*44,970,44,v,'#FFFFFF',14));
txt(s,240,510,970,38,'比例合计 100%   实际共 25 道   尾数自动分配，开始前确认数量',13,C.green);
field(s,240,554,970,'☑ 判断 / 单选自动下一题    需要阅读解析时可随时关闭');box(s,1000,606,210,38,'开始练习',C.blue,14,'#FFFFFF');note(s,'按题型比例抽题。总数乘比例后向下取整，余数按小数部分从大到小分配，相同时按判断、单选、多选顺序。数量不足阻止开始并提示调整，不静默改变比例。');
s=original[7];await clearContent(s);
field(s,240,218,970,'○ 按数量     ● 按比例       总题数 [ 25 ]       [沿用题库比例]');
box(s,240,278,970,42,'题型             比例             实际题数           每题分值          小计','#EDF3FF',14,C.nav,true);
['判断题         [ 40% ]              10 道                 [ 2 ]               20','单选题         [ 40% ]              10 道                 [ 4 ]               40','多选题         [ 20% ]               5 道                 [ 8 ]               40'].forEach((v,i)=>box(s,240,320+i*44,970,44,v,'#FFFFFF',14));
field(s,240,470,970,'合计 25 道 / 100%       总分 100 分       及格线 [ 60 ] 分');
field(s,240,524,970,'考试时限 [ 30 ] 分钟       多选完全匹配得分');txt(s,240,579,700,52,'根据最终题数计算总分，数量不足时先调整配置。',13,C.muted);box(s,1000,606,210,38,'开始考试',C.blue,14,'#FFFFFF');note(s,'比例为题型数量比例，分值独立设置。沿用题库比例时可用题量为 40、50、30，总数 25 分配为 8、11、6。比例、最终数量和原始配置一同保存。');
s=original[6];const feedback=s.shapes.items.find(x=>String(x.text).startsWith('回答正确'));feedback.text='回答正确    正确答案：B\n\n解析\n应先确保人员安全，在安全条件下切断电源。\n\n涉及电气设备时，应结合现场条件判断。遇到无法安全处理的情况，应撤离并寻求专业帮助。\n\n长解析在此区域独立滚动，保留题干与选项。';feedback.text.style={typeface:font,fontSize:'15pt',color:C.ink,verticalAlignment:'top',insets:{top:16,left:16,right:28,bottom:16}};const fp=feedback.position;box(s,fp.left+fp.width-14,fp.top+15,4,fp.height-30,'','#D8E5DF');box(s,fp.left+fp.width-14,fp.top+15,4,70,'','#7FAF9F');txt(s,fp.left+10,fp.top+fp.height+4,fp.width-20,30,'长解析独立滚动       [放大阅读]',11,C.muted);note(s,'保留用户设置的左选项、右解析布局与具体尺寸。右侧解析顶部对齐、可滚动，并提供放大阅读。自动下一题开启时可在回顾中阅读长解析。');
s=original[9];change(s,'交卷后\n80 / 100 分    已通过\n耗时 28:40    [查看回顾]','交卷后\n80 / 100 分    已通过\n耗时 28:40    [查看本次回顾]');change(s,'回顾筛选：全部 / 错题 / 未答 / 可疑','查看本次回顾：直接进入“浏览 / 考试回顾”中的当前考试');
s=original[10];await clearContent(s);label(s,'09  浏览：题库与考试回顾');field(s,240,218,970,'○ 题库浏览      ● 考试回顾       仅当前题库');field(s,240,274,970,'时间：最近 30 天 ▾       结果：全部 ▾       [搜索记录]');
box(s,240,334,970,42,'考试时间                 得分           结果         错题 / 未答 / 可疑         操作','#EDF3FF',13,C.nav,true);
box(s,240,376,970,66,'12-07  20:30           80 / 100       通过               4 / 2 / 3              查看回顾','#FFFFFF',14);
box(s,240,442,970,66,'12-06  19:00           52 / 100       未通过             9 / 1 / 5              查看回顾','#FFFFFF',14);
txt(s,240,530,970,70,'先选择考试记录，再查看该次试卷。\n题库浏览保留知识分类、题型、搜索与错题筛选。',15,C.muted);note(s,'交卷结果页的查看本次回顾直接打开对应 session_id。再次进入时在浏览的考试回顾页签选择历史记录。空列表显示暂无已完成考试。');
const detail=p.slides.addCopy(original[10]);await clearContent(detail);label(detail,'09a  考试回顾：逐题结果与长解析');
field(detail,240,218,970,'[返回考试记录]    12-07 20:30    80 / 100 分    已通过    耗时 28:40');field(detail,240,272,970,'● 全部  ○ 错题  ○ 未答  ○ 可疑       可疑标记保留原考试状态');
box(detail,240,330,190,238,'试卷题目\n01  正确\n02  未答\n03  错误  ★\n04  正确\n05  错误','#F7F9FD',14);
box(detail,450,330,360,238,'第 3 题   多选   ★ 原可疑\n哪些属于安全用电行为？\n☑ A. 检查电线\n□ B. 湿手插拔电源\n□ C. 避免超负荷\n☑ D. 私拉电线','#FFFFFF',14);
box(detail,830,330,380,238,'回答错误\n你的答案：A、D\n正确答案：A、C\n\n解析\n检查电源线，避免超负荷用电。\n长解析独立滚动，可放大阅读。','#EAF3FF',14);box(detail,1195,342,4,210,'','#D8E4F4');box(detail,1195,342,4,70,'','#91AFD6');box(detail,450,590,170,42,'上一题','#FFFFFF',14);box(detail,640,590,170,42,'下一题',C.blue,14,'#FFFFFF');txt(detail,840,590,360,42,'[放大解析]    历史答案只读',12,C.muted);note(detail,'展示 session_items 中保存的题目快照、原选择、正确答案、解析和 flagged。筛选未答时明确展示未作答，筛选可疑与对错独立。');
const browse=p.slides.addCopy(original[10]);await clearContent(browse);label(browse,'09b  题库浏览：分类与搜索');field(browse,240,218,970,'● 题库浏览      ○ 考试回顾');field(browse,240,274,970,'一层分类 ▾    二层分类 ▾    题型 ▾    □ 仅错题    [搜索题干]');box(browse,240,334,240,238,'题目列表\n01 电气设备冒烟\n02 灭火器使用\n03 安全用电\n04 紧急疏散','#F7F9FD',14);box(browse,505,334,705,238,'安全用电\n哪些属于安全用电行为？\nA. 检查电线    B. 湿手插拔    C. 避免超负荷\n\n正确答案：A、C\n解析：检查电源线，避免超负荷用电。','#FFFFFF',16);txt(browse,240,590,970,42,'题库浏览展示当前题目，考试回顾展示当次快照。',14,C.muted);note(browse,'题库浏览与考试回顾分别展示，避免当前题目更新后与旧考试记录混淆。');
p.slides.reorder([...original.slice(0,11),detail,browse,...original.slice(11)].map(s=>s.id));
for(let i=0;i<p.slides.items.length;i++){const b=await p.export({slide:p.slides.items[i],format:'png',scale:1});await fs.writeFile(path.join(tmp,`slide-${i+1}.png`),new Uint8Array(await b.arrayBuffer()));}
const stamp=Date.now(),candidate=path.join(tmp,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);
await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:path.join(root,'docs/Babel-桌面客户端设计-修订版.pptx'),pythonExecutable:'C:/Users/gu_ru/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:'C:/Users/gu_ru/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:'C:/Users/gu_ru/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','12192000,6858000','--cover-role','preserve','--expected-slide-count','15'],sourcePresentationPath:path.join(root,'docs/Babel-桌面客户端设计.pptx'),fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:path.join(tmp,`validation-${stamp}.json`)});
console.log('Revised',p.slides.items.length,'slides');

