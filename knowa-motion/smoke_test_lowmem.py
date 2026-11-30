"""No-browser compositing smoke check; proves raw RGB + FFmpeg + AAC dual track."""
import tempfile
from lowmem_v3 import direct_render
from director_v3 import validate_v3
story=validate_v3({
"projectId":"knowa-lowmem-test","topic":"为什么要吃饭？","durationSec":5,
"channel":"xiaohongshu","style":"editorial","scenes":[
{"title":"身体需要能量","subtitle":"从每天的食物获取","visualType":"character-host","startSec":0,"durationSec":1.8},
{"title":"消化与吸收","subtitle":"营养进入身体","visualType":"science-flow","startSec":1.65,"durationSec":1.9},
{"title":"均衡膳食","subtitle":"为生命供能","visualType":"summary-kinetic","startSec":3.4,"durationSec":1.6}
]})
with tempfile.TemporaryDirectory(prefix="knowa-v3-lowmem-") as path:
 result=direct_render(story,path,{},[])
 assert result["qa"]=="PASS",result
 assert result["renderer"]=="PIL-rawRGB-FFmpeg",result
 assert result["duration"]==5.0,result
 assert set(result["codecs"])=={"h264","aac"},result
 print("KNOWA_V3_LOWMEM_SMOKE_PASS",result,flush=True)
