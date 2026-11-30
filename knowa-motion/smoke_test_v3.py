"""Small V3 regression, deterministic frame addressing and actual MP4 H264/AAC; no network required."""
import tempfile
from director_v3 import render_v3
scenes=[
 {"title":"科普问题","subtitle":"为什么身体需要能量","tag":"HOOK","visualType":"character-host","startSec":0,"durationSec":1.8},
 {"title":"消化和吸收","subtitle":"食物通过消化提供营养","tag":"PROCESS","visualType":"science-flow","startSec":1.65,"durationSec":1.9},
 {"title":"均衡膳食","subtitle":"摄入多种营养很重要","tag":"SUMMARY","visualType":"summary-kinetic","startSec":3.4,"durationSec":1.6}
]
with tempfile.TemporaryDirectory(prefix="knowa-v3-smoke-") as target:
 result=render_v3({"storyboardVersion":3,"projectId":"qa-v3","topic":"为什么要吃饭","durationSec":5,
    "channel":"xiaohongshu","style":"editorial","scenes":scenes},target)
 assert result["qa"]=="PASS",result
 assert "h264" in result["codecs"] and "aac" in result["codecs"],result
 assert not result["realFootage"]
 assert result["duration"]==5.0
 print("KNOWA_V3_SMOKE_PASS",result,flush=True)
