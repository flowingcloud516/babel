import fs from 'node:fs/promises';
import path from 'node:path';
import {Presentation,PresentationFile} from 'file:///C:/Users/gu_ru/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
import {finalizePresentation} from 'file:///C:/Users/gu_ru/.codex/plugins/cache/openai-primary-runtime/presentations/26.1208.11412/skills/presentations/container_tools/artifact_tool_utils.mjs';
const p=Presentation.create({slideSize:{width:1600,height:1000}});p.theme.defaultFont='Microsoft YaHei';
const s=p.slides.add();s.background.fill='#F3F6FB';
function shape(name,x,y,w,h,text='',fill='none',size=18,color='#172B4D',bold=false,border='none'){
 const o=s.shapes.add({name,geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:border,width:border==='none'?0:1}});o.text=text;o.text.style={typeface:'Microsoft YaHei',fontSize:`${size}pt`,color,bold,insets:8,verticalAlignment:'middle'};return o;
}
function input(name,x,y,w,h,text,spin=false){shape(name,x,y,w,h,text,'#FFFFFF',18,'#172B4D',false,'#D6DFEC');shape(name+' arrow',x+w-38,y+4,30,h-8,spin?'▴\n▾':'▾','none',14);}

shape('Sidebar',0,0,230,1000,'','#263F4B');
['题库管理','练习','模拟考试','浏览','统计','设置与备份'].forEach((v,i)=>shape('Nav '+v,18,66+i*76,194,58,v,i===2?'#527C91':'none',18,'#FFFFFF'));
shape('Brand',275,35,250,60,'BABEL','none',30,'#263F4B',true);
shape('Title',275,111,600,62,'模拟考试配置','none',28,'#263F4B',true);
input('Bank',1120,43,430,55,'测试题库（500 道）');
shape('Exam intro',275,185,1275,48,'调整题型数量和分值，系统实时计算题量与总分。','none',18,'#6C818B');
shape('Table background',275,265,1275,300,'','#FFFFFF');
const cols=[290,485,690,910,1350];
['题型','可用题数','抽取数量','拖动调整数量','每题分值'].forEach((t,i)=>shape('Column '+t,cols[i],277,[180,180,190,410,180][i],44,t,'none',17,'#6C818B'));
function slider(scope,name,x,y,w,ratio,leftLabel,rightLabel){
 const track=scope.shapes.add({name:name+' track',geometry:'rect',position:{left:x,top:y+16,width:w,height:8},fill:'#E1EAF0',line:{style:'solid',fill:'none',width:0}});
 scope.shapes.add({name:name+' fill',geometry:'rect',position:{left:x,top:y+16,width:w*ratio,height:8},fill:'#7BA6B4',line:{style:'solid',fill:'none',width:0}});
 scope.shapes.add({name:name+' knob',geometry:'ellipse',position:{left:x+w*ratio-12,top:y+8,width:24,height:24},fill:'#527C91',line:{style:'solid',fill:'#FFFFFF',width:2}});
 function label(t,l){const o=scope.shapes.add({name:name+' label '+t,geometry:'textbox',position:{left:l,top:y+43,width:100,height:30},fill:'none',line:{style:'solid',fill:'none',width:0}});o.text=t;o.text.style={typeface:'Microsoft YaHei',fontSize:'12pt',color:'#71818B',insets:0};}
 label(leftLabel,x);label(rightLabel,x+w-70);
}
['判断题','单选题','多选题'].forEach((t,i)=>{const y=337+i*72;shape('Type '+t,290,y,180,48,t,'none',19);shape('Available '+t,485,y,180,48,i<2?'170':'160','none',19);input('Count '+t,690,y,160,48,['10','20','30'][i],true);slider(s,'Count slider '+t,930,y,350,[10/170,20/170,30/160][i],'0',i<2?'170 道':'160 道');input('Score '+t,1350,y,175,48,['2.00','4.00','8.00'][i],true);});
shape('Synchronization hint',290,566,1220,40,'拖动滑条或直接输入数量，另一处同步更新；每种题型独立调整。','none',15,'#6C818B');
shape('Proportional panel',275,628,620,150,'','#EAF2F4');shape('Proportional title',292,638,570,40,'统一按当前比例调整','none',18,'#263F4B',true);slider(s,'Proportional slider',310,689,525,.3,'缩小','放大');
shape('Equal panel',930,628,620,150,'','#EAF2F4');shape('Equal title',947,638,570,40,'统一按相同数量调整','none',18,'#263F4B',true);slider(s,'Equal slider',965,689,525,.5,'每类减少','每类增加');
shape('Exam settings',275,795,1275,77,'','#FFFFFF');
shape('Pass label',290,809,125,45,'及格分数','none',17);input('Pass score',420,809,160,45,'204',true);
shape('Time label',680,809,150,45,'考试时限','none',17);input('Time limit',845,809,170,45,'30',true);shape('Minutes',1020,809,100,45,'分钟','none',17);
shape('Summary',275,882,1275,40,'共 60 道 / 总分 340 分    判断 20 分、单选 80 分、多选 240 分','none',18,'#263F4B',true);
const start=shape('Start exam',275,935,1275,55,'开始考试','#527C91',20,'#FFFFFF');start.text.style={alignment:'center'};
s.speakerNotes.text='模拟考试沿用已认可的题型数量滑条与统一比例、数量调整控件。保留分值、及格线和时限。PPT为可编辑设计稿，未修改软件代码。';
const rules=p.slides.add();rules.background.fill='#F3F6FB';
function rule(text,y,size=21,bold=false){const o=rules.shapes.add({name:bold?'Panel heading':'Rule',geometry:'textbox',position:{left:85,top:y,width:1430,height:95},fill:'none',line:{style:'solid',fill:'none',width:0}});o.text=text;o.text.style={typeface:'Microsoft YaHei',fontSize:`${size}pt`,color:'#263F4B',bold,insets:8};}
rule('考试配置交互说明（待确认）',55,30,true);
rule('题型数量与分值',155,22,true);
rule('题型数量滑条与输入框双向同步，范围为 0 至可用题量。每题分值独立修改，不随数量缩放。',220);
rule('统一按当前比例调整',325,22,true);
rule('按下滑条时，以当时各题型数量为基准，整体缩放；整数数量使用最大余数法分配。\n例如 10 / 20 / 30 放大 2 倍，得到 20 / 40 / 60。',390);
rule('统一按相同数量调整',510,22,true);
rule('按下滑条时，以当时各题型数量为基准，所有题型同时加减相同整数。\n例如 10 / 20 / 30 各加 5，得到 15 / 25 / 35。',575);
rule('总分、及格线与时限',695,22,true);
rule('总分 = 各题型数量 × 对应每题分值之和，数量或分值改变后实时更新。\n及格分数保持用户输入，不自动缩放；超过总分时提示修改，并禁用开始考试。时限必须大于 0。',760);
rule('统一调整触及任一题型上下限即整体停止；松开后回到中性位置。成功开始后按题库记住配置。',890,18);
rules.speakerNotes.text='上述规则为本轮建议，等待用户确认。不对原始软件代码进行修改。';
const temp=path.resolve('.presentation-draft/exam-slider-design');await fs.mkdir(temp,{recursive:true});
for(let i=0;i<p.slides.items.length;i++)await fs.writeFile(path.join(temp,`page-${i+1}.png`),new Uint8Array(await(await p.export({slide:p.slides.items[i],format:'png',scale:.8})).arrayBuffer()));
const candidate=path.join(temp,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);
const skill='C:/Users/gu_ru/.codex/plugins/cache/openai-primary-runtime/presentations/26.1208.11412/skills/presentations';
await finalizePresentation({requestedSlideCount:2,coverOmissionRequestQuote:'给我新生成一个UI设计',workspaceDir:process.cwd(),candidatePath:candidate,finalPath:path.resolve('docs/模拟考试配置页-滑条方案-待确认.pptx'),pythonExecutable:'C:/Users/gu_ru/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--cover-role','none'],fontPolicy:{basis:'design',families:['Microsoft YaHei']},verifyArtifactToolImport:true,receiptPath:path.join(temp,'validation.json')});
