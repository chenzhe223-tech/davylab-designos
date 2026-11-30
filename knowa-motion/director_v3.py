"""KNOWA Scene Director V3. Frame-addressed mixed media; zero generative-video models."""
import base64, hashlib, json, os, pathlib, re, subprocess, tempfile, urllib.request
from playwright.sync_api import sync_playwright

STAGE = pathlib.Path(__file__).with_name("stage_v3.html")
ASSETS = {
 "cc0-meal-prep": {
  "source": "https://www.flickr.com/photos/alabama_extension/50167728882/",
  "license": "CC0 claimed on Wikimedia Commons; independent Flickr license review pending",
  "creator": "Alabama Extension / Devontae Lindsey",
  "title": "Cooking Chicken and Rice",
  "media_url": "https://upload.wikimedia.org/wikipedia/commons/2/2b/Cooking_Chicken_and_Rice.webm",
 }
}
VISUALS={"live-action","character-host","science-flow","summary-kinetic"}
PALETTES={
 "documentary":{"bg1":"#0c2431","bg2":"#163b48","primary":"#82c6c1","accent":"#f4c57d","text":"#f7fafc"},
 "editorial":{"bg1":"#102338","bg2":"#263d54","primary":"#7fbeda","accent":"#f2b777","text":"#ffffff"},
 "playful":{"bg1":"#30224a","bg2":"#573365","primary":"#ea91c6","accent":"#ffd27f","text":"#ffffff"},
}
DURATIONS={5,15,30,45}

def validate_v3(obj):
 if not isinstance(obj,dict):raise ValueError("Storyboard must be an object")
 D=int(obj.get("durationSec",0));ch=obj.get("channel","xiaohongshu")
 if D not in DURATIONS:raise ValueError("Duration must be 5, 15, 30 or 45 seconds")
 if ch not in {"wechat","xiaohongshu","douyin"}:raise ValueError("Unsupported target channel")
 mode=obj.get("mode","mixed");style=obj.get("style","editorial")
 if style not in PALETTES:style="editorial"
 sc=obj.get("scenes")
 if not isinstance(sc,list) or not 3<=len(sc)<=8:raise ValueError("Requires 3-8 scenes")
 out=[]
 for i,s in enumerate(sc):
  if not isinstance(s,dict):raise ValueError("Invalid scene")
  a=float(s.get("startSec",0));d=float(s.get("durationSec",0))
  if a<0 or d<=0 or a+d>D+.1:raise ValueError("Scene timeline out of bounds")
  visual=s.get("visualType")
  if visual not in VISUALS:raise ValueError("Unsupported V3 visualType")
  asset=s.get("assetId","")
  if visual=="live-action" and asset not in ASSETS:raise ValueError("Use only licensed, preapproved assetId")
  clean=lambda k,n:re.sub(r"[\x00-\x1f]"," ",str(s.get(k,"")))[:n]
  out.append({"id":"S"+str(i+1),"tag":clean("tag",24),"title":clean("title",70),"subtitle":clean("subtitle",150),"role":clean("role",25),"visualType":visual,"assetId":asset if visual=="live-action" else "", "startSec":a,"durationSec":d})
 if out[0]["startSec"]>.05 or abs(out[-1]["startSec"]+out[-1]["durationSec"]-D)>.2:raise ValueError("Timeline must cover full video")
 for i in range(1,len(out)):
  if out[i]["startSec"]>out[i-1]["startSec"]+out[i-1]["durationSec"]+.02:raise ValueError("Black-frame gap in storyboard")
 return {"storyboardVersion":3,"projectId":str(obj.get("projectId","knowa-director-v3"))[:70],"topic":str(obj.get("topic",""))[:100],
 "mode":mode,"style":style,"durationSec":D,"fps":18 if D==15 and os.getenv("KNOWA_V3_QUALITY")=="hd" else 12,
 "width":720 if D==15 and os.getenv("KNOWA_V3_QUALITY")=="hd" else 540,
 "height":1280 if ch=="douyin" and D==15 and os.getenv("KNOWA_V3_QUALITY")=="hd" else 960 if ch=="douyin" else 960 if D==15 and os.getenv("KNOWA_V3_QUALITY")=="hd" else 720,
 "channel":ch,"palette":PALETTES[style],"scenes":out}

def download_verified_asset(asset_id, target):
 asset=ASSETS[asset_id];req=urllib.request.Request(asset["media_url"],headers={"User-Agent":"KNOWA-Motion/0.3 (+https://davylab-knowa-p0.chenzhe223.workers.dev/)"})
 with urllib.request.urlopen(req,timeout=24) as resp,open(target,"wb") as out:
  length=0
  while True:
   chunk=resp.read(1024*64)
   if not chunk:break
   length+=len(chunk)
   if length>25*1024*1024:raise ValueError("Licensed sample asset exceeded 25MB")
   out.write(chunk)
 if pathlib.Path(target).stat().st_size<20000:raise ValueError("Video footage download incomplete")
 return {"assetId":asset_id,**{k:v for k,v in asset.items() if k!="media_url"},"bytes":length}

def build_frames(project,folder):
 manifest={};sources=[]
 for scene in project["scenes"]:
  if scene["visualType"]!="live-action":continue
  aid=scene["assetId"]
  if aid in manifest:continue
  asset=ASSETS[aid]
  folder=pathlib.Path(folder);folder.mkdir(exist_ok=True,parents=True)
  outdir=folder/aid;outdir.mkdir(exist_ok=True)
  seconds=min(5.5,max(1,scene["durationSec"]))
  print("KNOWA_V3_ASSET_EXTRACT_START",aid,"seconds",seconds,flush=True)
  command=["ffmpeg","-hide_banner","-loglevel","error","-y",
   "-rw_timeout","18000000","-user_agent","KNOWA-Motion/0.3 (science video renderer)",
   "-i",asset["media_url"],"-t",str(seconds),
   "-vf","fps="+str(project["fps"])+",scale="+str(project["width"])+":"+str(project["height"])+":force_original_aspect_ratio=increase,crop="+str(project["width"])+":"+str(project["height"]),
   "-q:v","5",str(outdir/"f_%04d.jpg")]
  try:
   subprocess.run(command,check=True,timeout=85,capture_output=True)
  except subprocess.CalledProcessError as ex:
   raise RuntimeError("Real footage remote FFmpeg extraction failed: "+ex.stderr.decode(errors="replace")[-380:]) from ex
  frames=sorted(outdir.glob("f_*.jpg"))
  if len(frames)<project["fps"]:raise RuntimeError("Not enough extracted footage frames")
  manifest[aid]=["assets/"+aid+"/"+frame.name for frame in frames]
  sources.append({"assetId":aid,"source":asset["source"],"creator":asset["creator"],"title":asset["title"],"license":asset["license"],"frames":len(frames)})
  print("KNOWA_V3_ASSET_EXTRACT_PASS",aid,"frames",len(frames),flush=True)
 return manifest,sources

def render_v3(project,target):
 project=validate_v3(project)
 outdir=pathlib.Path(target);outdir.mkdir(exist_ok=True,parents=True)
 manifest,sources=build_frames(project,outdir/"assets")
    if any(s["visualType"]=="live-action" for s in project["scenes"]):
        from lowmem_v3 import direct_render
        return direct_render(project,outdir,manifest,sources)
 html=STAGE.read_text(encoding="utf-8").replace("__KNOWA_PROJECT_JSON__",json.dumps(project,ensure_ascii=False).replace("<","\\u003c")).replace("__KNOWA_FRAME_MANIFEST__",json.dumps(manifest,ensure_ascii=False))
 pagefile=outdir/"stage_v3.html";pagefile.write_text(html,encoding="utf-8")
 D,W,H,F=project["durationSec"],project["width"],project["height"],project["fps"]
 frames=int(D*F);raw=outdir/"visual.mp4";final=outdir/"knowa_science.mp4"
 ff=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","image2pipe","-framerate",str(F),
  "-vcodec","png","-i","pipe:0","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",str(raw)],stdin=subprocess.PIPE,stderr=subprocess.PIPE)
 errors=[];digests=[];png_sizes=[]
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--allow-file-access-from-files"])
   page=browser.new_page(viewport={"width":W,"height":H},device_scale_factor=1)
   page.on("pageerror",lambda error:errors.append(str(error)))
   page.goto(pagefile.as_uri(),wait_until="domcontentloaded",timeout=30000)
   page.wait_for_function("typeof window.__hyperSeek==='function'")
   for i in range(frames):
    if i % max(1,F*2)==0:print("KNOWA_V3_FRAME_PROGRESS",i,"/",frames,flush=True)
    page.evaluate("t => window.__hyperSeek(t)",i/F)
    data=base64.b64decode(page.evaluate("document.querySelector(\'#stage\').toDataURL(\'image/png\').split(\',\')[1]"))
    ff.stdin.write(data)
    if i in {max(1,int(frames*.06)),int(frames*.45),frames-2}:
     digests.append(hashlib.sha256(data).hexdigest()[:14]);png_sizes.append(len(data))
   browser.close()
  ff.stdin.close();err=ff.stderr.read().decode();rc=ff.wait(timeout=50)
  if rc or errors:raise RuntimeError("Chromium/FFmpeg failure: "+err[-400:]+" "+str(errors)[:300])
  if len(set(digests))!=3 or min(png_sizes)<12000:raise RuntimeError("QA failed: static/blank frames")
  audio=["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(raw),"-f","lavfi",
   "-i","sine=frequency=196:sample_rate=44100:duration="+str(D),"-filter:a",
   "volume=0.06,afade=t=in:st=0:d=0.3,afade=t=out:st="+str(max(.1,D-.7))+":d=0.7,loudnorm=I=-14:TP=-1.5:LRA=11",
   "-c:v","copy","-c:a","aac","-b:a","192k","-ar","44100","-shortest","-movflags","+faststart",str(final)]
  subprocess.run(audio,check=True,timeout=85,capture_output=True)
  info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(final)],timeout=20))
  codecs={s["codec_name"] for s in info["streams"]}
  duration=float(info["format"]["duration"])
  if codecs!={"h264","aac"} or abs(duration-D)>.6:raise RuntimeError("ffprobe QA rejected video/audio/timing")
  return {"storyboardVersion":3,"duration":duration,"codecs":sorted(codecs),"fps":F,"resolution":str(W)+"x"+str(H),
   "bytes":final.stat().st_size,"frameHashes":digests,"realFootage":bool(sources),"licensedSources":sources,
   "visualTypes":sorted({x["visualType"] for x in project["scenes"]}),"qa":"PASS"}
 finally:
  if ff.poll() is None:ff.kill()
  try:ff.stdin.close()
  except Exception:pass
  try:raw.unlink(missing_ok=True)
  except Exception:pass
