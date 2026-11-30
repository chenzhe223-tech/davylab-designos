// DAVYLAB structured Canvas renderer. This is independent of the upstream Animate style kits.
export const DIAGRAMS = Object.freeze(['flow','network','compare']);
export function normalizeDiagram(raw){
 if(raw==null)return undefined;
 if(!DIAGRAMS.includes(raw.kind)||!Array.isArray(raw.labels))throw Error('无效图解类型');
 const labels=raw.labels.map(x=>String(x).trim());
 const expected=raw.kind==='compare'?2:3;
 if(labels.length!==expected||labels.some(x=>!x||x.length>16))throw Error('图解需要 '+expected+' 个非空标签，每项最多16字');
 return {kind:raw.kind,labels};
}
export function prepareStructuredFilm(project,{width=960,height=540}={}){
 if(!project||!Array.isArray(project.shots)||!project.shots.length||project.shots.length>24)throw Error('请先完成分镜');
 if(!Number.isInteger(width)||!Number.isInteger(height)||width<320||height<320||width>1920||height>1920||width%2||height%2)throw Error('无效画幅');
 let cursor=0;
 const shots=project.shots.map(s=>{const diagram=normalizeDiagram(s.diagram);if(!diagram)throw Error('每个镜头需要明确图解类型和标签');if(!Number.isInteger(s.duration)||s.duration<1||s.duration>120)throw Error('无效镜头时长');const start=cursor;cursor+=s.duration;return {start,end:cursor,title:String(s.title||'').slice(0,60),narration:String(s.narration||'').slice(0,150),diagram};});
 if(cursor<15||cursor>120)throw Error('影片必须为15–120秒');
 return {engine:'davylab-structured-canvas',width,height,fps:24,frames:cursor*24,duration:cursor,shots};
}
function renderer(T){
 const c=document.getElementById('c'),g=c.getContext('2d');
 const W=c.width,H=c.height,portrait=H>W,X=portrait?540:960,Y=portrait?960:540;
 window.TIMELINE=T;
 const ease=p=>1-Math.pow(1-Math.max(0,Math.min(1,p)),3);
 const rect=(x,y,w,h,r,fill,stroke)=>{g.beginPath();g.roundRect(x,y,w,h,r);g.fillStyle=fill;g.fill();if(stroke){g.strokeStyle=stroke;g.lineWidth=1.5;g.stroke();}};
 const line=(x,y,a,b,color='#aac0ce',width=2)=>{g.strokeStyle=color;g.lineWidth=width;g.beginPath();g.moveTo(x,y);g.lineTo(a,b);g.stroke()};
 const text=(s,x,y,size,color='#102b40',align='left',weight=500,max=X-64)=>{g.fillStyle=color;g.textAlign=align;g.font=weight+' '+size+'px "Noto Sans CJK SC", "Microsoft YaHei", sans-serif';g.fillText(s,x,y,max);};
 const wrap=(s,x,y,max,size,color)=>{let lineText='',row=0;g.font='500 '+size+'px "Noto Sans CJK SC", "Microsoft YaHei", sans-serif';for(const ch of s){if(g.measureText(lineText+ch).width>max&&lineText){if(/[，。！？；：、）】》]/.test(ch)){text(lineText+ch,x,y+row++*(size+9),size,color,'left',500,max);lineText='';if(row===3)return;continue;}text(lineText,x,y+row++*(size+9),size,color,'left',500,max);lineText='';if(row===3)return;}lineText+=ch;}if(lineText)text(lineText,x,y+row*(size+9),size,color,'left',500,max);};
 const dot=(x,y,r,color)=>{g.fillStyle=color;g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fill()};
 function node(x,y,label,i,p,w=portrait?164:190){g.save();g.globalAlpha=.22+.78*p;rect(x-w/2,y-33,w,66,12,'#ffffff','#c4d6df');rect(x-w/2+12,y-18,36,36,9,'#d9eeea');text(String(i+1).padStart(2,'0'),x-w/2+30,y+5,13,'#137b78','center',700);text(label,x+15,y+6,19,'#102b40','center',650,w-60);g.restore();}
 function link(a,b,p){line(a[0],a[1],b[0],b[1],'#8ba8bb',2);let q=ease(p);line(a[0],a[1],a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q,'#138e84',4);dot(a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q,5,'#138e84')}
 window.renderFrame=function(t){t=Math.max(0,Math.min(T.duration-.00001,t));const i=T.shots.findIndex(s=>t<s.end),s=T.shots[i],local=t-s.start,p=local/(s.end-s.start);g.setTransform(W/X,0,0,H/Y,0,0);g.fillStyle='#f2f6f8';g.fillRect(0,0,X,Y);for(let x=0;x<X;x+=24)line(x,0,x,Y,'#e7eef2',.6);for(let y=0;y<Y;y+=24)line(0,y,X,y,'#e7eef2',.6);rect(24,24,X-48,Y-48,18,'#ffffff','#d4e0e6');text('DAVYLAB  /  KNOWLEDGE MOTION',46,57,12,'#137b78','left',700);text('0'+(i+1)+' / '+String(T.shots.length).padStart(2,'0'),X-46,57,12,'#547082','right',700);text(s.title,46,104,portrait?30:36,'#102b40','left',700,X-92);line(46,122,X-46,122,'#d9e5eb');const top=portrait?210:168,mid=portrait?456:274,low=portrait?680:365;
 const labels=s.diagram.labels,kind=s.diagram.kind;
 if(kind==='flow'){const pts=portrait?[[X/2,top],[X/2,mid],[X/2,low]]:[[180,mid],[480,mid],[780,mid]];link(pts[0],pts[1],p*3);link(pts[1],pts[2],p*3-1);pts.forEach((a,j)=>node(...a,labels[j],j,ease(p*3-j)));}
 if(kind==='network'){const pts=portrait?[[X/2,top+55],[142,mid+80],[398,mid+80]]:[[480,top+35],[240,low-24],[720,low-24]];link(pts[0],pts[1],p*3);link(pts[0],pts[2],p*3-1);pts.forEach((a,j)=>node(...a,labels[j],j,ease(p*3-j)));}
 if(kind==='compare'){const bw=portrait?X-128:350,bh=portrait?160:178;labels.forEach((label,j)=>{let x=portrait?64:75+j*460,y=portrait?top+j*225:top+12;g.save();g.globalAlpha=.25+.75*ease(p*3-j*.8);rect(x,y,bw,bh,15,j?'#e4f3ef':'#e8f0f8');text(j?'B':'A',x+24,y+42,22,j?'#137b78':'#3567a0','left',700);text(label,x+bw/2,y+bh/2+20,24,'#102b40','center',650,bw-35);g.restore()});}
 const cap=portrait?Y-174:Y-111;line(46,cap-20,X-46,cap-20,'#d9e5eb');wrap(s.narration,46,cap+5,X-92,portrait?19:17,'#38576a');rect(46,Y-46,X-92,4,2,'#dce8eb');rect(46,Y-46,(X-92)*t/T.duration,4,2,'#138e84');};
 if(!new URLSearchParams(location.search).has('export')){const start=performance.now();function tick(now){window.renderFrame(((now-start)/1000)%T.duration);requestAnimationFrame(tick);}requestAnimationFrame(tick);}
}
export function createStructuredHtml(project,options){const T=prepareStructuredFilm(project,options);const data=JSON.stringify(T).replace(/</g,'\\u003c');return '<!doctype html><meta charset="utf-8"><title>DAVYLAB Structured Film</title><style>body{margin:0;background:#152536;display:grid;place-items:center;height:100vh}canvas{max-width:100vw;max-height:100vh;object-fit:contain}</style><canvas id="c" width="'+T.width+'" height="'+T.height+'"></canvas><script>('+renderer.toString()+')('+data+');</script>';}
