"""Build and inspect seven official Animate style kits without changing KNOWA's existing V3 jobs."""
import hashlib, pathlib, tempfile
from playwright.sync_api import sync_playwright
from animate_bridge import STYLES, create_piece, build_piece, SKILL_ROOT

TOPIC="人为什么需要吃饭？"
SCENES=[
 {"title":"为什么需要食物？","subtitle":"食物帮助人体获得营养与能量","startSec":0,"durationSec":1.5},
 {"title":"消化与吸收","subtitle":"食物经过消化系统被分解和吸收","startSec":1.5,"durationSec":1.75},
 {"title":"身体获得能量","subtitle":"营养支持生命活动及身体修复","startSec":3.25,"durationSec":1.75},
]
with tempfile.TemporaryDirectory(prefix="knowa-animate-") as tmp:
 root=pathlib.Path(tmp)
 pieces={}
 for style in STYLES:
  path=root/style
  man=create_piece({"topic":TOPIC,"durationSec":5,"channel":"xiaohongshu","animateStyle":style,"scenes":SCENES,
     "sources":[{"title":"MedlinePlus Nutrition","url":"https://medlineplus.gov/nutrition.html"}]},path)
  built=build_piece(path,skill_root=SKILL_ROOT)
  assert built["htmlBytes"]>20000,built
  assert 'src' not in built
  pieces[style]=path
  print("KNOWA_ANIMATE_STYLE_BUILD_PASS",style,built["htmlBytes"],flush=True)
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path="/usr/bin/chromium",headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--allow-file-access-from-files"])
  for style in ("cut-paper","math"):
   page=browser.new_page(viewport={"width":560,"height":760},device_scale_factor=1)
   errors=[]
   page.on("pageerror",lambda e:errors.append(str(e)))
   page.goto(pieces[style].joinpath("index.html").as_uri()+"?export=1",wait_until="domcontentloaded",timeout=20000)
   page.wait_for_function("typeof window.renderFrame==='function'",timeout=10000)
   frames=[]
   for t in (0.5,1.5,3.8,1.5):
    page.evaluate("t=>window.renderFrame(t)",t)
    frames.append(page.evaluate("document.getElementById('c').toDataURL('image/png').slice(-1200)"))
   assert not errors,{"style":style,"pageErrors":errors}
   assert frames[1]==frames[3],style+" non-deterministic"
   assert len(set(frames[:3]))>=2,style+" frames identical"
   print("KNOWA_ANIMATE_STYLE_CANVAS_PASS",style,len(set(frames[:3])),"sampleHashes",[hashlib.sha256(x.encode()).hexdigest()[:12] for x in frames[:3]],flush=True)
   page.close()
  browser.close()
print("KNOWA_ANIMATE_BRIDGE_SMOKE_PASS",len(STYLES),"official styles, 2 real browser render checks",flush=True)
