import fs from 'node:fs/promises';
import path from 'node:path';
import {Presentation,PresentationFile} from 'file:///C:/Users/gu_ru/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
import {finalizePresentation} from 'file:///C:/Users/gu_ru/.codex/plugins/cache/openai-primary-runtime/presentations/26.1208.11412/skills/presentations/container_tools/artifact_tool_utils.mjs';
const p=Presentation.create({slideSize:{width:1922,height:1277}});p.theme.defaultFont='Microsoft YaHei';
const s=p.slides.add();s.background.fill='#F3F6FB';
function shape(name,x,y,w,h,text='',fill='none',size=18,color='#172B4D',bold=false,border='none'){
 const o=s.shapes.add({name,geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:border,width:border==='none'?0:1}});o.text=text;o.text.style={typeface:'Microsoft YaHei',fontSize:`${size}pt`,color,bold,insets:8,verticalAlignment:'middle'};return o;
}
function input(name,x,y,w,h,text,spin=false){shape(name,x,y,w,h,text,'#FFFFFF',18,'#172B4D',false,'#D6DFEC');shape(name+' arrow',x+w-38,y+4,30,h-8,spin?'▴\n▾':'▾','none',14);}
shape('Window title bar',0,0,1922,45,'Babel · 本地练题','#FFFFFF',14);
shape('Window buttons',1730,0,190,45,'—       □       ×','none',16);
shape('Navigation background',0,45,286,1232,'','#172B4D');
['题库管理','练习','模拟考试','浏览','统计','设置与备份'].forEach((v,i)=>shape('Navigation '+v,22,78+i*83,243,82,v,i===1?'#2563EB':'none',21,'#FFFFFF'));
shape('Brand',333,78,300,62,'BABEL','none',30,'#172B4D',true);
shape('Title',333,160,550,68,'练习配置','none',28,'#172B4D',true);
shape('Bank label',1410,78,120,60,'当前题库','none',18);
input('Current bank',1524,79,358,58,'测试题库（500 道）');
input('Practice mode',333,238,1549,58,'抽题练习');
input('Sampling mode',333,307,380,58,'按数量');
shape('Total count label',715,307,300,58,'总题数');input('Total count',1113,307,379,58,'25',true);input('Ratio source',1503,307,379,58,'自定义比例');
const xs=[333,592,853,1113,1371,1633],ws=[220,220,248,248,220,249];
['题型','可用题数','抽取数量','比例 %','实际题数','每题分值'].forEach((v,i)=>shape('Column '+v,xs[i]-8,375,ws[i],37,v));
['判断题','单选题','多选题'].forEach((v,i)=>{const y=418+i*68;shape('Type '+v,325,y,220,57,v);shape('Available '+v,584,y,220,57,i<2?'170':'160');input('Count '+v,853,y,248,57,'5',true);input('Ratio '+v,1113,y,248,57,i<2?'40.00':'20.00',true);shape('Actual '+v,1363,y,220,57,'5');input('Score '+v,1633,y,249,57,['2.00','4.00','8.00'][i],true);});
shape('Auto next checkbox',344,639,20,20,'','#FFFFFF',14,'#172B4D',false,'#172B4D');shape('Auto next description',369,625,1250,48,'判断 / 单选自动下一题（需要阅读解析时可关闭）');
shape('Summary',325,680,1558,45,'实际共 15 道。比例尾数自动分配，题型不足时不会用其他题型补齐。');
const button=shape('Start practice',333,728,1550,60,'开始练习','#2563EB',20,'#FFFFFF');button.text.style={alignment:'center'};
s.speakerNotes.text='按用户提供的练习配置截图还原。所有文字和控件均为PowerPoint原生可编辑对象。此页用于修改逻辑，保留截图原始数值与文案。';
const temp=path.resolve('.presentation-draft/config-single');await fs.mkdir(temp,{recursive:true});
await fs.writeFile(path.join(temp,'preview.png'),new Uint8Array(await(await p.export({slide:s,format:'png',scale:0.75})).arrayBuffer()));
const candidate=path.join(temp,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);
const skill='C:/Users/gu_ru/.codex/plugins/cache/openai-primary-runtime/presentations/26.1208.11412/skills/presentations';
await finalizePresentation({coverOmissionRequestQuote:"这一页，帮我整成PPT格式，我要修改一下这一页的逻辑。",workspaceDir:process.cwd(),candidatePath:candidate,finalPath:path.resolve('docs/练习配置页-可编辑.pptx'),pythonExecutable:'C:/Users/gu_ru/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-count','1','--cover-role','none'],fontPolicy:{basis:'design',families:['Microsoft YaHei']},verifyArtifactToolImport:true,receiptPath:path.join(temp,'validation.json')});
console.log('Editable objects:',s.shapes.items.length);

