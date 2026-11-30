import test from 'node:test';
import assert from 'node:assert/strict';
import {normalizeDiagram,prepareStructuredFilm,createStructuredHtml} from '../vibe-studio/structured-film.mjs';
import {projectSnapshot} from '../vibe-studio/timeline.mjs';
const shot={duration:15,title:'DNS',narration:'中文',diagram:{kind:'flow',labels:['浏览器','解析器','IP地址']}};
test('structured timeline compiles deterministic 15s and 17s films',()=>{
 assert.equal(prepareStructuredFilm({shots:[shot]}).frames,360);
 assert.equal(prepareStructuredFilm({shots:[{...shot,duration:17}]}).frames,408);
 assert.deepEqual(prepareStructuredFilm({shots:[{...shot,duration:5},{...shot,duration:10}]}).shots.map(s=>[s.start,s.end]),[[0,5],[5,15]]);
});
test('explicit diagram required; invalid or empty labels rejected',()=>{
 assert.throws(()=>prepareStructuredFilm({shots:[{duration:15}]}),/图解/);
 assert.throws(()=>normalizeDiagram({kind:'flow',labels:['a','b']}),/标签/);
 assert.throws(()=>normalizeDiagram({kind:'compare',labels:['a','']}),/标签/);
 assert.throws(()=>prepareStructuredFilm({shots:[{...shot,duration:14}]}),/15/);
});
test('project metadata survives snapshot and HTML escapes embedded script closing tags',()=>{
 const p=projectSnapshot({mode:'knowledge',prompt:'DNS',shots:[shot]});
 assert.deepEqual(p.shots[0].diagram,shot.diagram);
 const html=createStructuredHtml({shots:[{...shot,title:'</script><script>attack()</script>'}]});
 assert.ok(html.includes('window.renderFrame'));
 assert.ok(!html.includes('<script>attack()'));
});
