import {test,expect} from '@playwright/test';
import {readFile} from 'node:fs/promises';

const widths=[{name:'desktop',width:1440,height:900},{name:'tablet',width:820,height:1180},{name:'phone',width:390,height:844}];
for(const viewport of widths){
 test('Vibe P0 real editor and refresh recovery: '+viewport.name,async({page})=>{
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.setViewportSize({width:viewport.width,height:viewport.height});
  await page.goto('/vibe-studio/');
  await expect(page.locator('.entry-card')).toHaveCount(4);
  for(const mode of ['knowledge','story','brand','animation']){
   const entry=page.locator('.entry-card[data-mode="'+mode+'"]');
   await entry.click();
   await expect(entry).toHaveAttribute('aria-current','true');
  }
  await page.locator('#prompt').fill('P0 实际浏览器验收');
  await page.locator('#format').selectOption('landscape');
  await page.locator('#create').click();
  await expect(page.locator('.shot-row')).toHaveCount(3);
  await expect(page.locator('#timeline-duration')).toHaveText('15 秒');
  const duration=page.getByLabel('镜头 2 时长（秒）',{exact:true});
  await duration.fill('7');
  await duration.press('Tab');
  await expect(page.locator('#timeline-duration')).toHaveText('17 秒');
  await page.locator('#save').click();
  await expect(page.locator('#status')).toContainText('已保存在当前浏览器');
  await page.reload();
  await expect(page.locator('#prompt')).toHaveValue('P0 实际浏览器验收');
  await expect(page.locator('#timeline-duration')).toHaveText('17 秒');
  await expect(page.getByLabel('镜头 2 时长（秒）',{exact:true})).toHaveValue('7');
  await expect(page.locator('#format')).toHaveValue('landscape');
  await page.locator('#timeline').getByRole('button',{name:'跳转镜头 2'}).click();
  await expect(page.locator('#status')).toContainText('跳转到镜头 2');
  const event=page.waitForEvent('download');
  await page.locator('#export').click();
  const download=await event;
  const data=JSON.parse(await readFile(await download.path(),'utf8'));
  expect(data.shots.map(s=>s.duration)).toEqual([5,7,5]);
  expect(await page.locator('#scene').evaluate(c=>[c.width,c.height])).toEqual([960,540]);
  const layout=await page.evaluate(()=>({overflow:document.documentElement.scrollWidth-window.innerWidth,controls:[...document.querySelectorAll('#shots .shot-details input')].filter(el=>el.getBoundingClientRect().right>el.closest('.shot-details').getBoundingClientRect().right+1).map(el=>el.getAttribute('aria-label'))}));
  expect(layout.controls,'Every editable control must fit its shot grid').toEqual([]);
  expect(layout.overflow).toBeLessThanOrEqual(2);
  expect(errors).toEqual([]);
 });
}
test('Vibe P0 knowledge project import, diagram editing and actual exported HTML animation',async({page,context})=>{
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.setViewportSize({width:390,height:844});
 await page.goto('/vibe-studio/');
 const input={mode:'knowledge',prompt:'DNS 如何工作',format:'portrait',shots:[
 {title:'解析',duration:5,diagram:{kind:'flow',labels:['浏览器','解析器','IP地址']}},
 {title:'网络',duration:5,diagram:{kind:'network',labels:['解析器','根服务器','权威服务器']}},
 {title:'缓存',duration:5,diagram:{kind:'compare',labels:['命中','未命中']}}]};
 await page.locator('#import-file').setInputFiles({name:'dns.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(input))});
 await expect(page.locator('#timeline-duration')).toHaveText('15 秒');
 const first=page.locator('.shot-row').first();
 await first.getByLabel('镜头图解标签').fill('浏览器 | DNS解析 | IP地址');
 await first.getByRole('button',{name:'应用图解'}).click();
 await expect(page.locator('#status')).toContainText('图解参数已更新');
 const pending=page.waitForEvent('download');
 await page.getByRole('button',{name:'导出图解动画 HTML'}).click();
 const exported=await pending;const html=await readFile(await exported.path(),'utf8');
 expect(html).toContain('DNS解析');expect(html).toContain('window.renderFrame');
 expect(await page.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth)).toBeLessThanOrEqual(2);
 const animation=await context.newPage();
 try{
  animation.on('pageerror',e=>errors.push(e.message));
  await animation.goto('about:blank?export=1');
  await animation.setContent(html);
  const result=await animation.evaluate(()=>{
   const canvas=document.getElementById('c');
   window.renderFrame(0);const a=canvas.toDataURL();
   window.renderFrame(4);const b=canvas.toDataURL();
   return {frames:window.TIMELINE.frames,width:canvas.width,height:canvas.height,changed:a!==b};
  });
  expect(result).toEqual({frames:360,width:540,height:960,changed:true});
  expect(errors).toEqual([]);
 }finally{await animation.close()}
});
