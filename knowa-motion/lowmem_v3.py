"""KNOWA cinematic low-memory renderer: PIL raw RGB frames -> FFmpeg. No Chromium on mixed media."""
import hashlib, json, math, pathlib, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
BOLD="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
def ff(size,bold=False):
    return ImageFont.truetype(BOLD if bold else FONT,max(12,int(size)))

def clip(v):return max(0.,min(1.,v))
def smooth(v):
    v=clip(v)
    return v*v*(3-2*v)

def rgb(hexcolor):
    h=str(hexcolor).lstrip("#")
    return tuple(int(h[i:i+2],16) for i in (0,2,4))

def gradient(w,h,c1,c2):
    top,bottom=rgb(c1),rgb(c2)
    # small stripe image stretched to full height
    im=Image.new("RGB",(1,256))
    pix=im.load()
    for y in range(256):
        a=y/255
        pix[0,y]=tuple(int(top[i]*(1-a)+bottom[i]*a) for i in range(3))
    return im.resize((w,h))

def paragraph(draw,text,x,y,max_width,font,fill,max_lines=3,spacing=8):
    lines=[];current=""
    for char in str(text):
        if current and draw.textbbox((0,0),current+char,font=font)[2]>max_width:
            lines.append(current);current=char
        else: current+=char
    if current:lines.append(current)
    lineheight=font.size+spacing
    for i,line in enumerate(lines[:max_lines]):
        draw.text((x,y+i*lineheight),line,font=font,fill=fill)
    return min(len(lines),max_lines)*lineheight

def prep_bg(w,h,palette):
    bg=gradient(w,h,palette["bg1"],palette["bg2"])
    return bg

def scene_canvas(project,scene,phase,t,frames,base):
    W,H=project["width"],project["height"]
    pal=project["palette"]
    kind=scene["visualType"]
    if kind=="live-action" and frames:
        index=min(len(frames)-1,max(0,int(phase*len(frames))))
        with Image.open(frames[index]) as raw:
            im=raw.convert("RGB").resize((W,H))
        shade=Image.new("RGBA",(W,H),(4,17,27,0))
        shade.putalpha(Image.new("L",(1,256)).resize((W,H))) if False else None
        # deterministic soft lower scrim; no video-generation model
        overlay=Image.new("RGBA",(W,H),(0,0,0,0));od=ImageDraw.Draw(overlay)
        for y in range(H//3,H):
            alpha=int(190*((y-H/3)/(H*2/3))**1.3)
            od.line((0,y,W,y),fill=(4,18,32,min(alpha,215)))
        im=Image.alpha_composite(im.convert("RGBA"),overlay).convert("RGB")
    else:
        im=base.copy()
    d=ImageDraw.Draw(im)
    cx,cy=W//2,int(H*.42)
    if kind=="character-host":
        bob=int(math.sin(t*2.2)*4);cy+=bob
        # a simple original 2D illustrated science presenter; not a real human likeness
        d.rounded_rectangle((cx-119,cy+45,cx+119,cy+232),radius=45,fill=pal["primary"])
        d.rounded_rectangle((cx-100,cy+72,cx+100,cy+232),radius=40,fill=pal["bg2"])
        d.ellipse((cx-88,cy-156,cx+88,cy+26),fill=(239,191,164))
        d.rounded_rectangle((cx-92,cy-158,cx+92,cy-109),radius=22,fill=(17,42,63))
        d.ellipse((cx-45,cy-56,cx-34,cy-46),fill=(21,43,57));d.ellipse((cx+34,cy-56,cx+45,cy-46),fill=(21,43,57))
        mouth=8+int(abs(math.sin(t*7.5))*13)
        d.ellipse((cx-14,cy-12,cx+14,cy-12+mouth),fill=(139,67,68))
        d.line((cx-108,cy+119,cx-159,cy+27,cx-191,cy+8-int(16*math.sin(t*2))),fill=pal["primary"],width=17)
        d.ellipse((cx-202,cy-10,cx-179,cy+13),fill=(239,191,164))
        d.rounded_rectangle((int(W*.12),int(H*.19),int(W*.88),int(H*.25)),radius=10,fill=(255,255,255),outline=(170,200,223),width=1)
        paragraph(d,"今天的科学问题",int(W*.16),int(H*.197),int(W*.7),ff(20,True),(30,69,94),1)
    elif kind=="science-flow":
        parts=["食物","消化吸收","身体供能"]
        for i,part in enumerate(parts):
            x=int(W*(.18+.32*i))
            y=int(H*.405)
            fill=rgb(pal["accent"]) if i==1 else rgb(pal["primary"])
            d.ellipse((x-44,y-44,x+44,y+44),fill=fill)
            paragraph(d,part,x-54,y+59,112,ff(17,True),(239,248,253),2)
            if i<2:
                ex=x+105
                q=int(36*smooth(phase*2-i*.2))
                d.line((x+45,y,ex+q,y),fill=pal["accent"],width=5)
                d.polygon([(ex+q,y),(ex+q-12,y-7),(ex+q-12,y+7)],fill=pal["accent"])
        for j in range(9):
            x=int(W*(.17+.65*((j*0.1+phase*.5)%1)))
            y=int(H*.35+math.sin(t*2+j)*21)
            d.ellipse((x-3,y-3,x+3,y+3),fill=(227,235,244))
    elif kind=="summary-kinetic":
        takeaways=[("01","维持生命"),("02","摄取营养"),("03","帮助修复")]
        for i,(n,word) in enumerate(takeaways):
            reveal=smooth(phase*2-i*.22)
            x=int(W*.105);y=int(H*(.23+i*.17)+(1-reveal)*26)
            col=tuple(int(v*(.55+.45*reveal)) for v in rgb(pal["primary"]))
            d.rounded_rectangle((x,y,int(W*.9),y+97),radius=16,fill=(35,60,83))
            d.rectangle((x,y,x+7,y+97),fill=rgb(pal["accent"]))
            paragraph(d,n,x+25,y+32,64,ff(29,True),rgb(pal["accent"]),1)
            paragraph(d,word,x+105,y+28,int(W*.54),ff(27,True),(235,246,249),2)
    else:
        d.ellipse((cx-70,cy-70,cx+70,cy+70),outline=pal["primary"],width=6)
    return im

def label_scene(im,project,scene,index,t):
    W,H=im.size
    palette=project["palette"]
    d=ImageDraw.Draw(im)
    d.line((34,43,W-34,43),fill=(106,131,150),width=1)
    d.text((35,54),"KNOWA / SCIENCE FILMS",font=ff(15,True),fill=(235,245,249))
    d.text((W-91,54),f"{index+1:02d}/{len(project['scenes']):02d}",font=ff(14,True),fill=rgb(palette["accent"]))
    bottom=int(H*.695)
    d.rounded_rectangle((29,bottom,W-29,H-72),radius=18,fill=(8,29,47))
    d.text((47,bottom+18),str(scene.get("tag") or "SCIENCE")[:24],font=ff(13,True),fill=rgb(palette["accent"]))
    paragraph(d,scene["title"],47,bottom+49,W-92,ff(27,True),(248,252,255),2)
    paragraph(d,scene["subtitle"],47,bottom+120,W-92,ff(17),(203,223,239),3)
    d.rectangle((34,H-57,W-34,H-54),fill=(76,100,119))
    progress=clip(t/project["durationSec"])
    d.rectangle((34,H-57,34+int((W-68)*progress),H-54),fill=rgb(palette["accent"]))
    d.text((35,H-39),"By DAVYLAB",font=ff(12),fill=(194,217,229))
    return im

def direct_render(project,folder,frames_manifest,sources):
    """Constant-memory pipeline: consume each footage JPEG once, render RGB, write to FFmpeg rawvideo pipe."""
    import os
    folder=pathlib.Path(folder)
    D,W,H,F=project["durationSec"],project["width"],project["height"],project["fps"]
    total=int(D*F)
    base=prep_bg(W,H,project["palette"])
    raw=folder/"visual.mp4";output=folder/"knowa_science.mp4"
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
         "-video_size",str(W)+"x"+str(H),"-framerate",str(F),"-i","pipe:0",
         "-threads","1","-c:v","libx264","-preset","ultrafast","-crf","22",
         "-pix_fmt","yuv420p","-movflags","+faststart",str(raw)]
    ff=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    hashes=[]
    try:
        print("KNOWA_V3_PIL_RENDER_BEGIN",total,"frames",W,H,flush=True)
        for n in range(total):
            t=n/F
            candidates=[]
            for i,scene in enumerate(project["scenes"]):
                progress=(t-scene["startSec"])/scene["durationSec"]
                fade=min(.28,.065*scene["durationSec"])
                a=clip(min((t-scene["startSec"])/fade,(scene["startSec"]+scene["durationSec"]-t)/fade,1))
                if a>0:candidates.append((i,scene,a,progress))
            frame=base.copy()
            if not candidates:
                candidates=[(0,project["scenes"][0],1.,0.)]
            for idx,sc,a,p in candidates:
                sources_jpegs=[folder/f for f in frames_manifest.get(sc.get("assetId",""),[])]
                single=scene_canvas(project,sc,clip(p),t,sources_jpegs,base)
                frame=Image.blend(frame,single,a)
                # label last relevant scene; text is rendered after blend
                scene_index=idx
                current_scene=sc
            frame=label_scene(frame,project,current_scene,scene_index,t)
            payload=frame.tobytes()
            ff.stdin.write(payload)
            if n in (max(1,int(total*.1)),int(total*.45),total-2):hashes.append(hashlib.sha256(payload).hexdigest()[:14])
            if n%(F*2)==0:print("KNOWA_V3_PIL_FRAME_PROGRESS",n,"/",total,flush=True)
        ff.stdin.close()
        stderr=ff.stderr.read().decode(errors="replace")
        rc=ff.wait(timeout=35)
        if rc:raise RuntimeError("ffmpeg video encoder failed: "+stderr[-400:])
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(raw),
                        "-f","lavfi","-i","sine=frequency=196:sample_rate=44100:duration="+str(D),
                        "-filter:a","volume=0.08,afade=t=in:st=0:d=0.3,afade=t=out:st="+str(max(.1,D-.75))+":d=0.75,loudnorm=I=-14:TP=-1.5:LRA=11",
                        "-c:v","copy","-c:a","aac","-b:a","192k","-ar","44100","-shortest","-movflags","+faststart",str(output)],
                        timeout=60,capture_output=True,check=True)
        info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(output)],timeout=12))
        codecs={s["codec_name"] for s in info["streams"]}
        duration=float(info["format"]["duration"])
        if codecs!={"h264","aac"} or abs(duration-D)>.55 or len(set(hashes))!=3:
            raise RuntimeError("Video QA failed: codecs, timeline or motion")
        return {"storyboardVersion":3,"duration":duration,"codecs":sorted(codecs),"fps":F,
                "resolution":f"{W}x{H}","bytes":output.stat().st_size,"frameHashes":hashes,
                "realFootage":bool(sources),"licensedSources":sources,
                "visualTypes":sorted({x["visualType"] for x in project["scenes"]}),"qa":"PASS",
                "renderer":"PIL-rawRGB-FFmpeg"}
    finally:
        if ff.poll() is None:ff.kill()
        try:ff.stdin.close()
        except:pass
        raw.unlink(missing_ok=True)
