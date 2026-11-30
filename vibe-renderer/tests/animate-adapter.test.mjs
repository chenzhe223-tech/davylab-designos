import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,mkdir,writeFile,readFile,rm,access} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {renderAnimatePiece} from '../scripts/animate-adapter.mjs';

// Local fixture tools exercise the orchestration and actual FFmpeg QA, not native Animate.
test('Animate adapter: real media QA, stale artifact rejection and nonzero exit',async()=>{
 const root=await mkdtemp(join(tmpdir(),'vibe-animate-test-'));
 try{
  const skillRoot=join(root,'skill'),pieceDir=join(root,'piece');
  await mkdir(join(skillRoot,'tools'),{recursive:true});await mkdir(join(pieceDir,'renders'),{recursive:true});
  await writeFile(join(pieceDir,'piece.json'),JSON.stringify({format:{duration:15,width:320,height:320}}));
  await writeFile(join(pieceDir,'renders','final.mp4'),'stale');
  await writeFile(join(skillRoot,'tools','build.mjs'),"import {writeFileSync,existsSync} from 'node:fs';import {join} from 'node:path';if(existsSync(join(process.argv[2],'renders')))process.exit(9);writeFileSync(join(process.argv[2],'index.html'),'fixture');");
  const exporter=join(skillRoot,'tools','export.mjs');
  await writeFile(exporter,"import {mkdirSync} from 'node:fs';import {join} from 'node:path';import {spawnSync} from 'node:child_process';const p=join(process.argv[2],'renders');mkdirSync(p);const r=spawnSync('ffmpeg',['-v','error','-f','lavfi','-i','testsrc2=size=320x320:rate=24','-t','15','-c:v','libx264','-threads','2','-pix_fmt','yuv420p',join(p,'final.mp4')]);process.exit(r.status??1);");
  const outputDir=join(root,'out'),base={skillRoot,pieceDir,expectedSeconds:15};
  const receipt=await renderAnimatePiece({...base,outputDir});
  assert.equal(receipt.status,'media-qa-passed');assert.equal(receipt.artisticReview,'pending');assert.equal(receipt.qa.durationSeconds,15);
  assert.deepEqual(JSON.parse(await readFile(join(outputDir,'receipt.json'),'utf8')),receipt);
  assert.equal(await readFile(join(pieceDir,'renders','final.mp4'),'utf8'),'stale');
  await assert.rejects(renderAnimatePiece({...base,outputDir:join(root,'bad-duration'),expectedSeconds:16}),/duration differs/);
  await writeFile(exporter,'process.exit(7);');
  const failed=join(root,'failed');await assert.rejects(renderAnimatePiece({...base,outputDir:failed}),/exited 7/);await assert.rejects(access(failed));
  await writeFile(exporter,'');
  const stale=join(root,'stale');await assert.rejects(renderAnimatePiece({...base,outputDir:stale}),/ENOENT/);await assert.rejects(access(stale));
 }finally{await rm(root,{recursive:true,force:true});}
});
