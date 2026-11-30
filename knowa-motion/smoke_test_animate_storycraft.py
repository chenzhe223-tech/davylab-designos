"""Regression: actual native Animate F2 chronology morph video, math-scene, and frame review."""
import tempfile
from animate_bridge import create_piece, build_piece
from animate_renderer import render_animate
from pathlib import Path
with tempfile.TemporaryDirectory(prefix="knowa-f2-test-") as tmp:
 req={"engine":"animate","topic":"计算机发展历史","durationSec":5,"channel":"douyin",
 "animateStyle":"pixel",
 "scenes":[
 {"title":"早期机器","subtitle":"计算装置帮助人们处理信息","startSec":0,"durationSec":1.5},
 {"title":"电子计算机","subtitle":"电子技术提高了计算能力","startSec":1.5,"durationSec":1.75},
 {"title":"现代计算","subtitle":"计算机进入日常生活","startSec":3.25,"durationSec":1.75}
 ]}
 manifest=create_piece(req,Path(tmp)/"piece")
 assert manifest["scienceDomain"]=="computing",manifest
 assert manifest["storyGrammar"]=="F2",manifest
 assert manifest["transitionMode"]=="morph-chain",manifest
 built=build_piece(Path(tmp)/"piece")
 assert built["htmlBytes"]>30000
 result=render_animate(req,Path(tmp)/"movie")
 assert result["qa"]=="PASS",result
 assert result["audioMode"]=="animate-native-procedural-score",result
 assert result["storyboardFrames"]==3,result
 print("KNOWA_ANIMATE_F2_MORPH_PASS",result,flush=True)
with tempfile.TemporaryDirectory(prefix="knowa-math-test-") as tmp:
 req={"topic":"数学函数图像如何变化","durationSec":5,"channel":"xiaohongshu","animateStyle":"math",
 "scenes":[
 {"title":"理解坐标轴","subtitle":"横轴表示自变量","startSec":0,"durationSec":1.5},
 {"title":"函数值随之改变","subtitle":"观察曲线的变化","startSec":1.5,"durationSec":1.75},
 {"title":"发现变化规律","subtitle":"将变化绘制成曲线","startSec":3.25,"durationSec":1.75}
 ]}
 manifest=create_piece(req,Path(tmp)/"math")
 assert manifest["scienceDomain"]=="math",manifest
 assert manifest["transitionMode"]=="beat-cut"
 built=build_piece(Path(tmp)/"math")
 print("KNOWA_ANIMATE_MATH_BUILD_PASS",built,flush=True)
