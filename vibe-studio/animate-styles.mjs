// Native Animate style IDs are piece-wide, not per-frame rendering claims.
export const ANIMATE_STYLES=Object.freeze([
 ['cut-paper','剪纸动画','叙事、历史、人物；纸张层次与形态变换'],
 ['crosshatch','交叉排线','机械原理、科学解释；墨线与阴影'],
 ['riso','复古印刷','品牌、文化；三色网点与套印'],
 ['sketchbook','手绘速写','教程、故事；铅笔线条与单色强调'],
 ['math','数学科普','公式、曲线、精确知识表达'],
 ['pixel','像素动画','游戏、复古科技；低分辨率像素美学'],
 ['isometric','等距立体','产品、系统结构；空间与几何']
].map(([id,label,description])=>Object.freeze({id,label,description})));
export function normalizeAnimateStyle(value){return ANIMATE_STYLES.some(s=>s.id===value)?value:'cut-paper';}
export function recommendAnimateStyle(mode){return ({animation:'cut-paper',knowledge:'math',story:'sketchbook',brand:'isometric'})[mode]||'cut-paper';}
export function createAnimateBrief(project){
 if(!project||typeof project.prompt!=='string'||!project.prompt.trim()||!Array.isArray(project.shots)||!project.shots.length||project.shots.length>24)throw Error('请先完成创意与分镜');
 const style=normalizeAnimateStyle(project.animateStyle??recommendAnimateStyle(project.mode));
 let cursor=0;
 const shots=project.shots.map((s,i)=>{
  if(!Number.isInteger(s.duration)||s.duration<1||s.duration>120)throw Error('无效镜头时长');
  const start=cursor;cursor+=s.duration;
  return {id:String(s.id??i+1),start,end:cursor,title:String(s.title??''),visual:String(s.visual??''),motion:String(s.motion??''),narration:String(s.narration??''),sourceIds:s.sourceIds??[],characterIds:s.characterIds??[]};
 });
 if(cursor<15||cursor>120)throw Error('Animate 工程时长必须为 15–120 秒');
 const landscape=project.format==='landscape';
 return {schemaVersion:1,engine:'animate',status:'awaiting-piece-authoring',style,brief:project.prompt,format:{width:landscape?1920:1080,height:landscape?1080:1920,fps:24,duration:cursor,frames:cursor*24},shots,sources:project.sources??[],claims:project.claims??[],characters:project.characters??[],acceptance:['approve-style-frames','approve-storyboard','native-build-export','media-qa','visual-audio-review']};
}
