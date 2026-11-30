"""Native Animate 5s MP4 production smoke; no network or external generation model."""
import tempfile
from animate_renderer import render_animate
req={"engine":"animate","topic":"人为什么需要吃饭","animateStyle":"cut-paper","durationSec":5,"channel":"xiaohongshu",
"scenes":[
{"title":"早餐是能量的起点","subtitle":"食物带来营养","startSec":0,"durationSec":1.5},
{"title":"消化与吸收","subtitle":"身体吸收并利用营养","startSec":1.5,"durationSec":1.75},
{"title":"维持身体活动","subtitle":"能量与生长修复","startSec":3.25,"durationSec":1.75}
],"sources":[{"title":"MedlinePlus Nutrition","url":"https://medlineplus.gov/nutrition.html"}]}
with tempfile.TemporaryDirectory(prefix="knowa-animate-mp4-") as tmp:
 result=render_animate(req,tmp)
 assert result["qa"]=="PASS",result
 assert result["style"]=="cut-paper",result
 assert result["duration"]==5.0,result
 assert set(result["codecs"])=={"h264","aac"},result
 assert result["bytes"]>20000,result
 assert result["audioMode"]=="animate-native-procedural-score",result
 assert result["storyboardFrames"]>=2,result
 assert result["storyboardBytes"]>2000,result
 print("KNOWA_ANIMATE_MP4_SMOKE_PASS",result,flush=True)
