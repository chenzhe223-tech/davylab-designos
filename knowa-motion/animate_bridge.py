"""Official Animate skill bridge for KNOWA's verified science storyboards.

Does not reimplement Animate style kits. Generates native piece.json + src/ files
for the pinned upstream MIT skill's own tools/build.mjs. Remote real footage
stays in KNOWA V3; its native skill is procedural-only by default.
"""
from __future__ import annotations
import json, math, os, pathlib, re, subprocess
from typing import Any
from animate_scene_craft import science_domain, visual_source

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
  "scienceDomain":science_domain(topic,scene_rows),
  "transitionMode":"morph-chain" if choose_story_grammar(topic)=="F2" else "beat-cut",
  "narrativeMode":"history" if choose_story_grammar(topic)=="F2" else "process" if choose_story_grammar(topic)=="F1" else "mission" if choose_story_grammar(topic)=="F4" else "journey",
  "format":CHANNELS[channel],"formats":FORMATS,"palette":PALETTES[style],
  "scenes":scene_rows,"sources":sources,
  "productionReady":False,  # requires story/look/storyboard checks and QA
 }

def _script_json(data:dict)->str:
 return json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")

def _head(man:dict)->str:
 # Upstream build forbids all URLs and data URIs inside the self-contained stage.
 # Provenance and web research remain in brief.md and knowa-manifest.json.
 allowed=('topic','durationSec','fps','format','formats','palette','scenes','animateStyle','scienceDomain','transitionMode','storyGrammar','narrativeMode')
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
 format:KNOWA.transitionMode,aspect:FORMAT,
 shots:KNOWA.scenes.map((s,i)=>({id:i+1,key:s.id,era:i,t0:s.t0,t1:s.t1,title:s.title})),
 cuts:KNOWA.transitionMode==="morph-chain"?[]:KNOWA.scenes.slice(1).map(s=>s.t0),
 morphs:KNOWA.transitionMode==="morph-chain"?KNOWA.scenes.slice(1).map(s=>s.t0):[],cues:{},
 acts:KNOWA.scenes.map((s,i)=>({name:s.title,role:i===KNOWA.scenes.length-1?"gift":"journey",t0:s.t0,t1:s.t1})),
 board:KNOWA.scenes.map(s=>({t:s.t0+(s.t1-s.t0)*.5,title:s.title,sound:"original procedural score",next:s.subtitle})),
 narration:[],
};
window.TIMELINE=TIMELINE;
"""

def _scenes()->str:
 return visual_source()

def _bridges()->str:
 return """
// Real upstream Animate morph.js (shrink -> shape morph -> new world grow).
const ERA_BG = KNOWA.scenes.map(()=>KNO_COL[0]);
function pieceCam(era,t){return null}
const BRIDGES=KNOWA.transitionMode==="morph-chain"?
 KNOWA.scenes.slice(1).map((scene,i)=>({
  tc:scene.t0,d:0.28,m:0.09,
  A:()=>({P:ellipsePts(W*.50,H*.43,(67-i*8)*ku,(62-i*5)*ku,0,64),c:KNO_COL[2]}),
  B:()=>({P:ellipsePts(W*.50,H*.43,(90+i*6)*ku,(74+i*4)*ku,0,64),c:KNO_COL[1]})
 })):[];
"""

def _score()->str:
 return """
  // Native Animate OfflineAudioContext synth, not a static sine test tone.
  const T=TIMELINE;
  const reveal=Math.max(1.0,KNOWA.scenes[KNOWA.scenes.length-1].t0);
  to='m';
  pad(0,Math.max(0.6,reveal-.38),['D3','A3','Fs4'],0.026,
      {type:'triangle',cut:930,att:0.12,rel:0.18});
  // A deliberate moment of near-silence preceding the answer
  // (the sustain above ends before the final reveal).
  chime(reveal,[nz('D5'),nz('Fs5'),nz('A5')],0.12);
  sub(reveal,0.42);
  pad(reveal+.12,DURATION+.08,['D3','A3','D4','Fs4'],0.033,
      {type:'triangle',cut:1380,att:0.12,rel:0.25});
  to='s';
  for(const sc of KNOWA.scenes.slice(1)){
    if(sc.t0!==reveal)noiseHit(sc.t0,0.09,'bandpass',1700,1.5,0.06,0);
    pluck(sc.t0,nz('A4'),0.14,0,0.28,2500,0.17);
  }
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
  "style":man["animateStyle"],"formats":list(FORMATS),"storyFormat":man["transitionMode"],
  "review":{"safe":{"top":110,"bottom":190,"right":65},"refs":{}},
 },ensure_ascii=False,indent=2),encoding="utf-8")
 for path,body in {"src/head.html":_head(man),"src/scenes.js":_scenes(),
                   "src/bridges.js":_bridges(),"src/score.js":_score()}.items():
  (folder/path).write_text(body,encoding="utf-8")
 refnotes="\n".join("- "+s["title"]+": "+s["url"] for s in man["sources"]) or "No sources submitted; science fact-check required."
 brief="# KNOWA procedural science brief\n\nTopic: "+man["topic"]+"\nStyle: "+man["animateStyle"]+" (original upstream Animate)\n"
 brief+="Recommended story grammar: "+man["storyGrammar"]+"; implemented transition: "+man["transitionMode"]+". Domain: "+man["scienceDomain"]+".\n\n"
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
