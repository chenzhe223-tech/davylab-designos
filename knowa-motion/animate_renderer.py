"""Native Animate skill MP4 renderer: pinned upstream build + deterministic Canvas frames.

Single browser, one FFmpeg encoder, 5-second free-tier smoke preview; failed
render jobs never degrade silently to generic card/PIL style. Extend once
memory and visual QA are demonstrated on Render Free.
"""
import base64,hashlib,io,json,pathlib,subprocess
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
from animate_bridge import create_piece,build_piece,SKILL_ROOT

def render_animate(req,folder):
    folder=pathlib.Path(folder);folder.mkdir(parents=True,exist_ok=True)
    piece=folder/"piece"
    manifest=create_piece(req,piece,skill_root=SKILL_ROOT)
    if manifest["durationSec"]!=5:raise ValueError("Native Animate cloud preview is limited to 5 seconds until Render Free resource QA passes")
    info=build_piece(piece,skill_root=SKILL_ROOT)
    width,height=manifest["formats"][manifest["format"]];fps=manifest["fps"];duration=manifest["durationSec"]
    frames=int(fps*duration);raw=folder/"visual.mp4";final=folder/"knowa_science.mp4"
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","image2pipe","-framerate",str(fps),
        "-vcodec","png","-i","pipe:0","-threads","1","-c:v","libx264","-preset","veryfast",
        "-crf","23","-pix_fmt","yuv420p","-movflags","+faststart",str(raw)]
    encoder=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    digests=[];errors=[];keyframes=[]
    keyframe_numbers={min(frames-1,max(0,int((scene['t0']+scene['t1'])*.5*fps))) for scene in manifest['scenes']}
    try:
        print("KNOWA_ANIMATE_RENDER_START",manifest["animateStyle"],frames,flush=True)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,args=[
                "--no-sandbox","--disable-dev-shm-usage","--allow-file-access-from-files"])
            page=browser.new_page(viewport={"width":width,"height":height},device_scale_factor=1)
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto((piece/"index.html").as_uri()+"?export=1",wait_until="domcontentloaded",timeout=20000)
            page.wait_for_function("typeof window.renderFrame==='function'",timeout=10000)
            for i in range(frames):
                page.evaluate("t=>window.renderFrame(t)",i/fps)
                png=base64.b64decode(page.evaluate("document.getElementById('c').toDataURL('image/png').split(',')[1]"))
                encoder.stdin.write(png)
                if i in keyframe_numbers:
                    with Image.open(io.BytesIO(png)) as im:keyframes.append((i,im.convert("RGB").resize((270,int(height*270/width))).copy()))
                if i in (max(1,int(frames*.1)),int(frames*.48),frames-2):
                    digests.append(hashlib.sha256(png).hexdigest()[:14])
                if i%(fps*2)==0:
                    print("KNOWA_ANIMATE_FRAME",i,"/",frames,flush=True)
            audio_b64=page.evaluate("window.renderAudioWav()")
            if not audio_b64 or len(audio_b64)<100000:raise RuntimeError("Native Animate score output missing")
            (folder/"native-audio.wav").write_bytes(base64.b64decode(audio_b64))
            browser.close()
        encoder.stdin.close()
        err=encoder.stderr.read().decode(errors="replace")
        rc=encoder.wait(timeout=40)
        if rc or errors:raise RuntimeError("Canvas frame encoding failed: "+err[-450:]+" "+str(errors)[:300])
        if len(set(digests))!=3:raise RuntimeError("Animate frames appear static")
        # Use the actual upstream Animate procedural score, not a test tone.
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(raw),
            "-i",str(folder/"native-audio.wav"),"-c:v","copy","-c:a","aac",
            "-af","loudnorm=I=-14:TP=-1.5:LRA=9","-b:a","160k","-shortest",
            "-movflags","+faststart",str(final)],
            check=True,capture_output=True,timeout=55)
        if len(keyframes)<2:raise RuntimeError("Animate storyboard keyframes missing")
        cols=len(keyframes);thumbw=270;thumbh=int(height*thumbw/width)
        sheet=Image.new("RGB",(cols*thumbw,thumbh+36),"#162a3a")
        draw=ImageDraw.Draw(sheet)
        for j,(frame_no,img) in enumerate(sorted(keyframes)):
            sheet.paste(img,(j*thumbw,36))
            draw.text((j*thumbw+10,10),f"SHOT {j+1} / {frame_no/fps:.2f}s",fill="#e6eff5")
        sheet.save(folder/"storyboard.webp",format="WEBP",quality=83)
        board_bytes=(folder/"storyboard.webp").stat().st_size
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(final)],timeout=10))
        codecs={row["codec_name"] for row in probe["streams"]}
        total=float(probe["format"]["duration"])
        if codecs!={"h264","aac"} or abs(total-duration)>.5:
            raise RuntimeError("Animate output failed ffprobe validation")
        print("KNOWA_ANIMATE_RENDER_PASS",manifest["animateStyle"],final.stat().st_size,flush=True)
        return {"engine":"animate","upstreamCommit":manifest["sourceCommit"],"storyboardVersion":3,
            "style":manifest["animateStyle"],"duration":total,"codecs":sorted(codecs),
            "fps":fps,"resolution":str(width)+"x"+str(height),"bytes":final.stat().st_size,
            "frameHashes":digests,"qa":"PASS","audioMode":"animate-native-procedural-score",
            "storyboardFrames":len(keyframes),"storyboardBytes":board_bytes,
            "renderMode":"native-animate-style-hooks","nativeBuild":info}
    finally:
        if encoder.poll() is None:encoder.kill()
        try:encoder.stdin.close()
        except Exception:pass
        raw.unlink(missing_ok=True)
