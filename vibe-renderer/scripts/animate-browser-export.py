#!/usr/bin/env python3
"""Local compatibility exporter for trusted self-contained Animate HTML. Not upstream export.mjs. Never expose to untrusted input."""
import argparse, base64, hashlib, json, shutil, subprocess, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

def export(html, output, chromium, silent=False):
    html=Path(html).resolve(strict=True); output=Path(output).absolute()
    if not html.is_file() or output.exists(): raise ValueError('Use compiled HTML and a new output directory')
    qa_script=Path(__file__).with_name('qa-video.mjs')
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        root=Path(scratch); video=root/'video.mp4'; final=root/'final.mp4'
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=chromium,headless=True)
            try:
                ctx=browser.new_context(offline=True,service_workers='block')
                ctx.route('**/*',lambda r:r.abort())
                page=ctx.new_page(); errors=[]
                page.on('pageerror',lambda exc:errors.append(str(exc)))
                page.goto('about:blank?export=1',wait_until='load',timeout=30000)
                page.set_content(html.read_text(encoding='utf-8'),wait_until='load',timeout=30000)
                page.wait_for_function('window.TIMELINE && typeof window.renderFrame === "function"',timeout=15000)
                meta=page.evaluate('''()=>{const t=window.TIMELINE,c=document.getElementById('c');return [t.width||c.width,t.height||c.height,t.fps,t.frames]}''')
                w,h,fps,n=meta
                if not all(type(v) is int for v in meta) or not(320<=w<=1920 and 320<=h<=1920 and w%2==h%2==0 and 1<=fps<=30 and 15<=n/fps<=120): raise ValueError('Unsupported timeline')
                page.set_viewport_size({'width':w,'height':h})
                with (root/'ffmpeg.log').open('wb') as log:
                    proc=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-f','image2pipe','-framerate',str(fps),'-vcodec','png','-i','pipe:0','-an','-c:v','libx264','-threads','2','-pix_fmt','yuv420p',str(video)],stdin=subprocess.PIPE,stderr=log)
                    try:
                        for i in range(n):
                            data=page.evaluate('''([i,fps,w,h])=>{const c=document.getElementById('c');window.renderFrame(i/fps);if(c.width!==w||c.height!==h)throw Error('Canvas mismatch');return c.toDataURL('image/png').split(',')[1]}''',[i,fps,w,h])
                            if errors: raise RuntimeError(errors[0])
                            proc.stdin.write(base64.b64decode(data,validate=True))
                        proc.stdin.close()
                        if proc.wait(timeout=60): raise RuntimeError('FFmpeg failed')
                    finally:
                        if proc.poll() is None: proc.kill();proc.wait()
                if silent: video.rename(final)
                else:
                    wav=page.evaluate('''async()=>{if(typeof window.renderAudioWav!=='function')throw Error('Missing audio; use --silent intentionally');return await window.renderAudioWav()}''')
                    (root/'audio.wav').write_bytes(base64.b64decode(wav,validate=True))
                    subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(video),'-i',str(root/'audio.wav'),'-c:v','copy','-c:a','aac','-af','apad','-t',str(n/fps),'-movflags','+faststart',str(final)],check=True,timeout=90)
                if errors: raise RuntimeError(errors[0])
            finally: browser.close()
        qa=json.loads(subprocess.check_output(['node',str(qa_script),str(final),str(n/fps)],text=True,timeout=310))
        if (qa['width'],qa['height'])!=(w,h): raise RuntimeError('Unexpected dimensions')
        receipt={'engine':'animate-compatible-browser','status':'media-qa-passed','artisticReview':'pending','audio':'silent' if silent else 'rendered','frames':n,'fps':fps,'sha256':hashlib.sha256(final.read_bytes()).hexdigest(),'qa':qa}
        output.mkdir()
        try:
            shutil.copyfile(final,output/'final.mp4'); (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
        except BaseException: shutil.rmtree(output);raise
        return receipt

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('html');ap.add_argument('output');ap.add_argument('--chromium',default=shutil.which('chromium'));ap.add_argument('--silent',action='store_true');a=ap.parse_args()
    print(json.dumps(export(a.html,a.output,a.chromium,a.silent),indent=2))
