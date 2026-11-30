import test from 'node:test';
import assert from 'node:assert/strict';
import {ANIMATE_STYLES,normalizeAnimateStyle,recommendAnimateStyle,createAnimateBrief} from '../vibe-studio/animate-styles.mjs';
import {projectSnapshot} from '../vibe-studio/timeline.mjs';
const sample={mode:'knowledge',prompt:'How DNS works',format:'landscape',animateStyle:'isometric',shots:[{id:'a',duration:5,title:'Start'},{id:'b',duration:10,title:'Finish'}]};
test('seven native IDs and safe recommendations',()=>{
 assert.deepEqual(ANIMATE_STYLES.map(s=>s.id),['cut-paper','crosshatch','riso','sketchbook','math','pixel','isometric']);
 assert.equal(normalizeAnimateStyle('../other'),'cut-paper');
 assert.equal(recommendAnimateStyle('knowledge'),'math');
});
test('project snapshot keeps chosen style and brief timing',()=>{
 const snapshot=projectSnapshot(sample);
 assert.equal(snapshot.animateStyle,'isometric');
 const brief=createAnimateBrief(snapshot);
 assert.equal(brief.style,'isometric');assert.equal(brief.status,'awaiting-piece-authoring');
 assert.deepEqual(brief.format,{width:1920,height:1080,fps:24,duration:15,frames:360});
 assert.deepEqual(brief.shots.map(s=>[s.start,s.end]),[[0,5],[5,15]]);
 assert.equal(projectSnapshot({...sample,animateStyle:undefined}).animateStyle,undefined);
});
test('brief rejects short and invalid timelines',()=>{
 assert.throws(()=>createAnimateBrief({...sample,shots:[{duration:5}]}),/15/);
 assert.throws(()=>createAnimateBrief({...sample,shots:[{duration:15.5}]}),/时长/);
 assert.throws(()=>createAnimateBrief({...sample,prompt:''}),/创意/);
});
