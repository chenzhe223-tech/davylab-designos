import {test,expect} from '@playwright/test';
import {execFileSync} from 'node:child_process';
import {mkdtemp,rm,stat} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

// Explicitly enabled in the dedicated free P0 CI; ordinary DesignOS UI tests do not require system FFmpeg.
test.skip(process.env.VIBE_MEDIA_E2E!=='true','Dedicated media acceptance requires FFmpeg/FFprobe');

test('real Canvas recording exports a complete 15-second WebM, not MP4',async({page})=>{
 test.setTimeout(45000);
 await page.goto('/vibe-studio/');
 await page.locator('#format').selectOption('landscape');
 await page.locator('#create').click();
 await expect(page.locator('#timeline-duration')).toHaveText('15 秒');
 const pending=page.waitForEvent('download',{timeout:30000});
 await page.locator('#record').click();
 await expect(page.locator('#record')).toBeDisabled();
 const download=await pending;
 expect(download.suggestedFilename()).toBe('davylab-vibe-15s-preview.webm');
 const path=await download.path();
 expect((await stat(path)).size).toBeGreaterThan(10000);
 const probe=JSON.parse(execFileSync('ffprobe',['-v','error','-select_streams','v:0','-show_streams','-show_packets','-show_format','-of','json',path],{encoding:'utf8',maxBuffer:8*1024*1024}));
 expect(probe.format.format_name).toContain('webm');
 expect(['vp8','vp9']).toContain(probe.streams[0].codec_name);
 expect([probe.streams[0].width,probe.streams[0].height]).toEqual([960,540]);
 const timestamps=probe.packets.map(p=>Number(p.pts_time)).filter(Number.isFinite);
 expect(timestamps.length).toBeGreaterThan(100);
 const duration=Math.max(...timestamps)-Math.min(...timestamps)+1/30;
 expect(duration).toBeGreaterThanOrEqual(14.5);
 expect(duration).toBeLessThanOrEqual(16.5);
 console.log('VIBE_WEBM',JSON.stringify({duration,frames:timestamps.length,codec:probe.streams[0].codec_name,bytes:(await stat(path)).size}));
 await expect(page.locator('#record')).toBeEnabled();
 await expect(page.locator('#status')).toContainText('此文件不是 MP4');
});

test('recorder error discards partial output and releases controls',async({page})=>{
 await page.addInitScript(()=>{
  const Original=window.MediaRecorder;
  window.MediaRecorder=class extends Original{constructor(...args){super(...args);window.__vibeTestRecorder=this;}};
 });
 let downloads=0;page.on('download',()=>downloads++);
 await page.goto('/vibe-studio/');
 await page.locator('#create').click();
 await page.locator('#record').click();
 await expect(page.locator('#record')).toBeDisabled();
 const stopped=await page.evaluate(()=>new Promise(resolve=>{
  const recorder=window.__vibeTestRecorder;
  recorder.addEventListener('stop',()=>resolve(true),{once:true});
  recorder.dispatchEvent(new Event('error'));
  setTimeout(()=>resolve(false),3000);
 }));
 expect(stopped).toBe(true);
 await expect(page.locator('#record')).toBeEnabled();
 await expect(page.locator('#status')).toContainText('已丢弃不完整的视频');
 expect(downloads).toBe(0);
});

test('real H264 MP4 imports and plays, then returns to Canvas',async({page})=>{
 const dir=await mkdtemp(join(tmpdir(),'vibe-browser-media-'));
 try{
  const file=join(dir,'fixture.mp4');
  execFileSync('ffmpeg',['-v','error','-f','lavfi','-i','testsrc2=size=320x320:rate=24','-t','3','-c:v','libx264','-threads','2','-pix_fmt','yuv420p',file]);
  await page.goto('/vibe-studio/');
  await page.locator('#render-file').setInputFiles(file);
  await expect(page.locator('#status')).toContainText('本地 MP4 已加载：3 秒');
  const video=page.locator('#rendered-video');
  await expect(video).toBeVisible();
  await video.evaluate(v=>{v.muted=true;return v.play()});
  await expect.poll(()=>video.evaluate(v=>v.currentTime)).toBeGreaterThan(.2);
  await expect(page.locator('#status')).toContainText('尚未执行成片 QA');
  await page.locator('#play').click();
  await expect(video).toBeHidden();
  await expect(page.locator('#scene')).toBeVisible();
 }finally{await rm(dir,{recursive:true,force:true})}
});
