"""Official Animate skill bridge for KNOWA's verified science storyboards.

Does not reimplement Animate style kits. Generates native piece.json + src/ files
for the pinned upstream MIT skill's own tools/build.mjs. Remote real footage
stays in KNOWA V3; its native skill is procedural-only by default.
"""
from __future__ import annotations
import json, math, os, pathlib, re, subprocess
from typing import Any

UPSTREAM_REPO="https://github.com/cth9191/animate"
UPSTREAM_COMMIT="7e5eb56feb2dd573f890e1b7b34748af43d58263"
SKILL_ROOT=pathlib.Path(os.getenv("KNOWA_ANIMATE_SKILL_ROOT","/opt/animate-source/plugins/animate/skills/animate"))
STYLES={
 "cut-paper":{"title":"纸片故事","domains":["生命科学","儿童科学","动物","日常科普"],"proven":"full-piece"},
 "crosshatch":{"title":"钢笔排线","domains":["机械","工程","科学史"],"proven":"short-pieces"},
 "riso":{"title":"复古孔版印刷","domains":["趣味知识","发明史","趣味实验"],"proven":"limited"},
 "sketchbook":{"title":"手绘科学笔记","domains":["自然观察","实验步骤","生物"],"proven":"one-explainer"},
 "math":{"title":"数学动画","domains":["数学","物理","统计","金融计算"],"proven":"two-explainers"},
 "pixel":{"title":"像素科学世界","domains":["科技史","计算机","游戏化"],"proven":"short-pieces"},
 "isometric":{"title":"等距工程解剖","domains":["建筑","工业","系统架构"],"proven":"demo-only"},
}
CHANNELS={
 "douyin":"9:16",
 "xiaohongshu":"3:4",
 "wechat":"3:4",
 "shorts":"9:16",
 "bilibili":"16:9",
}
FORMATS={"9:16":[540,960],"3:4":[540,720],"4:5":[540,675],"1:1":[540,540],"16:9":[960,540]}
PALETTES={
 "cut-paper":["#193d4a","#cce2cf","#f3b65b"],
 "crosshatch":["#efe7d2","#254c64","#cb7f46"],
 "riso":["#eee4d4","#218080","#eb759e"],
 "sketchbook":["#f1ede4","#555d61","#c87842"],
 "math":["#0e0e10","#58c4dd","#f7d96f"],
 "pixel":["#14263e","#64d4ad","#f0c55a"],
 "isometric":["#f4f8f7","#3a6377","#c58549"],
}
FORMAT_CHOICES=("F1","F2","F3","F4","F5","F6","F7","F8")

def choose_style(topic:str,asked:str="auto")->str:
 if asked in STYLES:return asked
 if asked not in ("auto","",None):raise ValueError("Unknown Animate style")
 t=str(topic).lower()
 for tokens,style in (
  (("数学","几何","公式","函数","概率","统计","三角","导数","力学","轨道"),"math"),
  (("工程","建筑","施工","机械","芯片","电路","系统架构"),"isometric"),
  (("编程","代码","计算机","操作系统","算法","数据库"),"pixel"),
  (("科学史","历史","工业革命","发明"),"crosshatch"),
  (("实验","观察","植物","手绘","生态"),"sketchbook"),
  (("漫画","趣味","儿童","幽默"),"cut-paper"),
 ):
  if any(token in t for token in tokens):return style
 return "cut-paper"

def choose_story_grammar(topic:str)->str:
 t=str(topic)
 if any(x in t for x in ("历史","发展","演变","进化")):return "F2"
 if any(x in t for x in ("如何","怎么","过程","消化","循环")):return "F1"
 if any(x in t for x in ("为什么","怎样","原因")):return "F4"
 return "F5"

def _clean(value:Any,size:int)->str:
 return re.sub(r"[\x00-\x1f\u2028\u2029]"," ",str(value or ""))[:size].strip()

def generate_animate_manifest(req:dict)->dict:
 """Create trusted, JSON-serializable Animate runtime input, not executable JS."""
 if not isinstance(req,dict):raise ValueError("Invalid request")
 duration=int(req.get("durationSec",15))
 if duration not in (5,15,30,45):raise ValueError("Unsupported duration")
 channel=req.get("channel","xiaohongshu")
 if channel not in CHANNELS:raise ValueError("Unsupported channel")
 topic=_clean(req.get("topic",""),100)
 if not topic:raise ValueError("Topic required")
 style=choose_style(topic,req.get("animateStyle","auto"))
 input_scenes=req.get("scenes")
 if not isinstance(input_scenes,list) or not 2<=len(input_scenes)<=12:
  raise ValueError("2-12 storyboard scenes required")
 scene_rows=[]
 for i,scene in enumerate(input_scenes):
  if not isinstance(scene,dict):raise ValueError("Bad scene")
  st=float(scene.get("startSec",0))
  d=float(scene.get("durationSec",0))
  if not math.isfinite(st) or not math.isfinite(d) or st<0 or d<=0 or st+d>duration+.01:
   raise ValueError("Scene timing invalid")
  if scene.get("visualType")=="live-action":
   raise ValueError("Real footage must remain in the KNOWA V3 compositor, not the procedural Animate piece")
  scene_rows.append({
   "id":"K"+str(i+1),
   "title":_clean(scene.get("title"),65),
   "subtitle":_clean(scene.get("subtitle"),145),
   "role":_clean(scene.get("role","explain"),32),
   "t0":st,"t1":st+d,
  })
 scene_rows.sort(key=lambda s:s["t0"])
 if abs(scene_rows[0]["t0"])>.02 or abs(scene_rows[-1]["t1"]-duration)>.03:
  raise ValueError("Animate timeline must start at 0 and end at durationSec")
 for a,b in zip(scene_rows,scene_rows[1:]):
  if b["t0"]>a["t1"]+.02:raise ValueError("Uncovered timeline gap")
  if b["t0"]<a["t1"]-.02:raise ValueError("Animate standalone shots must not overlap")
 sources=[]
 for src in (req.get("sources") or []):
  if isinstance(src,dict) and src.get("url"):
   sources.append({"title":_clean(src.get("title","Source"),100),"url":_clean(src.get("url"),350),
    "license":_clean(src.get("license","External source: check terms"),100)})
 return {
  "engine":"animate","engineVersion":"p0-adapter.1","sourceRepo":UPSTREAM_REPO,"sourceCommit":UPSTREAM_COMMIT,
  "topic":topic,"durationSec":duration,"fps":12,"channel":channel,
  "animateStyle":style,"storyGrammar":choose_story_grammar(topic),
  "format":CHANNELS[channel],"formats":FORMATS,"palette":PALETTES[style],
  "scenes":scene_rows,"sources":sources,
  "productionReady":False,  # requires story/look/storyboard checks and QA
 }

def _script_json(data:dict)->str:
 return json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")

def _head(man:dict)->str:
 # Upstream build forbids all URLs and data URIs inside the self-contained stage.
 # Provenance and web research remain in brief.md and knowa-manifest.json.
 allowed=('topic','durationSec','fps','format','formats','palette','scenes','animateStyle')
 data=_script_json({key:man[key] for key in allowed})
 return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>KNOWA Science Animator</title>
<style>html,body{margin:0;width:100%;height:100%;background:#0f2432;overflow:hidden}
body{display:flex;align-items:center;justify-content:center}
canvas{display:block;max-width:100vw;max-height:100vh;width:auto;height:auto}</style>
</head><body><canvas id="c"></canvas><script>
"use strict";
const KNOWA = """+data+""";
const FORMATS = KNOWA.formats;
const FORMAT = new URLSearchParams(location.search).get("format") || KNOWA.format;
const [W,H] = FORMATS[FORMAT] || FORMATS[KNOWA.format];
const FPS = KNOWA.fps, DURATION = KNOWA.durationSec;
const BPM = 120, BEAT = 60/BPM, E8=BEAT/2, E16=BEAT/4;
const NFRAMES = Math.round(DURATION*FPS), LOOP_T=NFRAMES/FPS;
const SAFE = FORMAT==="9:16"?{top:110,bottom:190,right:65}:{top:45,bottom:75,right:40};
const HAND = '"Microsoft Yahei","Noto Sans CJK SC","DejaVu Sans",sans-serif';
const CX = (W-SAFE.right)/2;
{ const cv=document.getElementById("c");cv.width=W;cv.height=H; }
const ERA_LIST = KNOWA.scenes.map((s,i)=>[s.t0,s.t1,()=>drawKnowaScene(i)]);
const TIMELINE = {
 width:W,height:H,fps:FPS,bpm:BPM,duration:DURATION,frames:NFRAMES,loop:LOOP_T,safe:SAFE,
 format:"beat-cut",aspect:FORMAT,
 shots:KNOWA.scenes.map((s,i)=>({id:i+1,key:s.id,era:i,t0:s.t0,t1:s.t1,title:s.title})),
 cuts:KNOWA.scenes.slice(1).map(s=>s.t0),morphs:[],cues:{},
 acts:KNOWA.scenes.map((s,i)=>({name:s.title,role:i===KNOWA.scenes.length-1?"gift":"journey",t0:s.t0,t1:s.t1})),
 board:KNOWA.scenes.map(s=>({t:s.t0+(s.t1-s.t0)*.5,title:s.title,sound:"original procedural score",next:s.subtitle})),
 narration:[],
};
window.TIMELINE=TIMELINE;
"""

def _scenes()->str:
 return r"""
// Scene grammar from upstream Animate; each frame uses its native STYLE hooks.
// Art is original to KNOWA and independently redrawn deterministically for time TT.
const KNO_COL=KNOWA.palette;
const KNO_ITEMS=["食物","营养","能量"];
function knoParagraph(str,x,y,size,maxW,color,weight=700){
 ctx.save();ctx.fillStyle=color;ctx.font=String(weight)+" "+Math.round(size)+"px "+HAND;
 ctx.textAlign="left";ctx.textBaseline="middle";
 let line="",rows=[];
 for(const ch of String(str)){if(line&&ctx.measureText(line+ch).width>maxW){rows.push(line);line=ch}else line+=ch}
 if(line)rows.push(line);
 rows.slice(0,2).forEach((row,i)=>ctx.fillText(row,x,y+i*size*1.43));
 ctx.restore();
}
function drawKnowaScene(i){
 const sc=KNOWA.scenes[i],p=Math.max(0,Math.min(1,(TT-sc.t0)/(sc.t1-sc.t0))),u=Math.min(W/540,H/720);
 STYLE.backdrop(KNO_COL[0]);
 const cx=W*.49,baseY=H*.43;
 // Native textured shape hooks: same script looks different in all seven styles.
 for(let k=0;k<3;k++){
  const x=W*(.19+k*.305),y=baseY+Math.sin(TT*1.65+k*.8)*9*u;
  const rad=(45+9*Math.sin(TT*1.5+k))*u;
  STYLE.blob(ellipsePts(x,y,rad,rad,0,64),k===1?KNO_COL[2]:KNO_COL[1],"knowa-"+i+"-"+k,1);
  knoParagraph(KNO_ITEMS[k],x-32*u,y+67*u,17*u,100*u,KNO_COL[1]);
  if(k<2){
   ctx.save();ctx.lineWidth=4*u;ctx.strokeStyle=KNO_COL[2];ctx.beginPath();
   ctx.moveTo(x+rad+7*u,baseY);ctx.lineTo(x+W*.15*Math.max(.1,p),baseY);
   ctx.stroke();ctx.restore();
  }
 }
 // A recurring character makes the storyboard coherent, rather than text cards.
 STYLE.hero(W*.53,H*.63,74*u,{key:"knowa-hero",mood:i===0?"focus":i===KNOWA.scenes.length-1?"happy":"wow"});
 ctx.save();
 ctx.fillStyle=KNO_COL[1];ctx.fillRect(W*.07,H*.09,W*.86,1*u);
 ctx.restore();
 knoParagraph(KNOWA.topic,W*.075,H*.13,22*u,W*.78,KNO_COL[1],700);
 knoParagraph(sc.title,W*.075,H*.78,28*u,W*.82,KNO_COL[2],750);
 knoParagraph(sc.subtitle,W*.075,H*.85,17*u,W*.81,KNO_COL[1],500);
 if(typeof STYLE.post==="function")STYLE.post();
}
"""

def _bridges()->str:
 return """
const ERA_BG = KNOWA.scenes.map(()=>KNO_COL[0]);
function pieceCam(era,t){return null}
const BRIDGES = [];
"""

def _score()->str:
 return """
  // Native Animate synthesis: no external music licensing.
  const T=TIMELINE;
  to='m';
  pad(0,DURATION+.1,['D3','A3','Fs4'],0.024,{type:'triangle',cut:1000,att:0.08,rel:0.25});
  to='s';
  for(const sc of KNOWA.scenes.slice(1))pluck(sc.t0,nz('D5'),0.09,0,0.35,2000,0.1);
"""

def create_piece(req:dict,directory:pathlib.Path,skill_root:pathlib.Path|None=None)->dict:
 man=generate_animate_manifest(req)
 folder=pathlib.Path(directory)
 folder.mkdir(parents=True,exist_ok=True)
 (folder/"src").mkdir(exist_ok=True)
 (folder/"piece.json").write_text(json.dumps({
  "name":"knowa-animate-"+man["animateStyle"],"title":man["topic"],
  "format":{"width":FORMATS[man["format"]][0],"height":FORMATS[man["format"]][1],
   "fps":man["fps"],"bpm":120,"duration":man["durationSec"],"frames":man["fps"]*man["durationSec"]},
  "style":man["animateStyle"],"formats":list(FORMATS),"storyFormat":"KNOWA "+man["storyGrammar"],
  "review":{"safe":{"top":110,"bottom":190,"right":65},"refs":{}},
 },ensure_ascii=False,indent=2),encoding="utf-8")
 for path,body in {"src/head.html":_head(man),"src/scenes.js":_scenes(),
                   "src/bridges.js":_bridges(),"src/score.js":_score()}.items():
  (folder/path).write_text(body,encoding="utf-8")
 refnotes="\n".join("- "+s["title"]+": "+s["url"] for s in man["sources"]) or "No sources submitted; science fact-check required."
 brief="# KNOWA procedural science brief\n\nTopic: "+man["topic"]+"\nStyle: "+man["animateStyle"]+" (original upstream Animate)\n"
 brief+="Story grammar: "+man["storyGrammar"]+"; rendered as beat-cut prototype pending grammar-specific direction.\n\n"
 brief+="## Scenes\n"+"\n".join("- "+str(s["t0"])+"–"+str(s["t1"])+"s: "+s["title"]+" — "+s["subtitle"] for s in man["scenes"])
 brief+="\n\n## Research sources\n"+refnotes+"\n\n## License\nAnimate MIT (cth9191, 2026).  Upstream commit: "+UPSTREAM_COMMIT
 brief+="\n\nPrototype only until look, story, storyboard, audio and frame QA are approved.\n"
 (folder/"brief.md").write_text(brief,encoding="utf-8")
 (folder/"LOG.md").write_text("# Render/QA log\nPending look and storyboard approval.\n",encoding="utf-8")
 (folder/"knowa-manifest.json").write_text(json.dumps(man,ensure_ascii=False,indent=2),encoding="utf-8")
 return man

def build_piece(folder:pathlib.Path,skill_root:pathlib.Path=SKILL_ROOT):
 path=pathlib.Path(skill_root)/"tools"/"build.mjs"
 if not path.is_file():raise FileNotFoundError("Pinned upstream Animate skill not installed at "+str(skill_root))
 cmd=["node",str(path),str(pathlib.Path(folder))]
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=45)
 if p.returncode:raise RuntimeError("Upstream Animate build failed: "+(p.stderr+p.stdout)[-1400:])
 target=pathlib.Path(folder)/"index.html"
 if not target.is_file():raise RuntimeError("Upstream build reported success without index.html")
 return {"status":"built","stdout":p.stdout.strip(),"htmlBytes":target.stat().st_size,"style":json.loads((pathlib.Path(folder)/"piece.json").read_text())["style"]}
