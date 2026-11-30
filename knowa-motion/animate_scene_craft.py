"""KNOWA Science Scenes V2 — semantic, drawable subject-dependent visual grammar.

Only original Canvas/JS scene instructions; Animate upstream style hooks provide
the actual medium (paper, ink, math, pixels etc.). No external video model.
"""
SCIENCE_DOMAINS={
 "nutrition":(("吃饭","食物","营养","消化","膳食","代谢","蛋白质","能量摄入","血糖"),"食物→消化吸收→身体活动"),
 "math":(("数学","公式","函数","三角","几何","圆周","概率","导数","微积分","统计"),"变量→变化规律→结果"),
 "computing":(("算法","编程","计算机","数据库","网络","缓存","数据","ai agent","人工智能"),"输入→传递处理→输出"),
 "mechanics":(("机械","工程","齿轮","机器","马达","发动机","结构","建筑","芯片","施工"),"结构→动力传递→结果"),
 "nature":(("植物","树","叶片","光合作用","生态","森林","水循环","天气","降雨","海洋","动物"),"自然现象→过程→环境结果"),
 "physics":(("物理","重力","弹簧","轨道","光学","力学","牛顿","引力","电磁","电流","电场"),"作用→运动与变化→规律"),
 "history":(("历史","发展","演变","起源","发明","进化","年代"),"起点→转变→现在"),
}

def science_domain(topic:str, scenes:list)->str:
 t=(str(topic)+" "+" ".join(str(s.get("title",""))+" "+str(s.get("subtitle","")) for s in scenes)).lower()
 for key,(words,_) in SCIENCE_DOMAINS.items():
  if any(word in t for word in words):return key
 return "process"

def visual_source()->str:
 return r'''
// KNOWA Scene Craft V2: domain-specific original procedural drawings.
// Upstream Animate STYLE hooks supply ink, paper, riso, math, pixel,
// isometric look, native morph and deterministic renderFrame(t).
const KNO_COL=KNOWA.palette;
const KNO_DOMAIN=KNOWA.scienceDomain;
const ku=Math.min(W/540,H/720);
const kx=(v)=>v*W,ky=(v)=>v*H;
const clampK=(v)=>Math.max(0,Math.min(1,v));
const easeK=(v)=>{let k=clampK(v);return k*k*(3-2*k)};
function knoText(str,x,y,size,maxW,color,weight=700){
 ctx.save();ctx.fillStyle=color;ctx.font=String(weight)+" "+Math.round(size)+"px "+HAND;
 ctx.textAlign="left";ctx.textBaseline="middle";
 let line="",rows=[];
 for(const ch of String(str||"")){if(line&&ctx.measureText(line+ch).width>maxW){rows.push(line);line=ch}else line+=ch}
 if(line)rows.push(line);
 rows.slice(0,2).forEach((row,i)=>ctx.fillText(row,x,y+i*size*1.41));
 ctx.restore()
}
function knoLine(A,B,col,width=4){
 ctx.save();ctx.strokeStyle=col;ctx.lineWidth=width;ctx.lineJoin="round";ctx.lineCap="round";
 ctx.beginPath();ctx.moveTo(A[0],A[1]);ctx.lineTo(B[0],B[1]);ctx.stroke();ctx.restore();
}
function knoStroke(points,col,width=4,close=false){
 if(points.length<2)return;ctx.save();ctx.strokeStyle=col;ctx.lineWidth=width;ctx.lineJoin="round";ctx.lineCap="round";ctx.beginPath();
 ctx.moveTo(points[0][0],points[0][1]);for(const q of points.slice(1))ctx.lineTo(q[0],q[1]);
 if(close)ctx.closePath();ctx.stroke();ctx.restore()
}
function knoBlob(x,y,rx,ry,col,key){
 STYLE.blob(ellipsePts(x,y,rx,ry,0,48),col,key,1)
}
function knoCard(x,y,w,h,color){
 ctx.save();ctx.fillStyle=color;ctx.beginPath();ctx.roundRect(x,y,w,h,11*ku);ctx.fill();ctx.restore();
}
function knoArrow(x,y,endX,endY,t,c){
 const z=easeK(t);
 knoLine([x,y],[x+(endX-x)*z,y+(endY-y)*z],c,4*ku);
 if(z>.7){const ax=x+(endX-x)*z,ay=y+(endY-y)*z;
  knoStroke([[ax-10*ku,ay-7*ku],[ax,ay],[ax-10*ku,ay+7*ku]],c,3*ku)}
}
function knoHalo(x,y,r,t,col){
 ctx.save();ctx.strokeStyle=col;ctx.lineWidth=3*ku;ctx.globalAlpha=.4+.25*Math.sin(t*2.2);
 ctx.beginPath();ctx.arc(x,y,r+5*ku*Math.sin(t*1.3),0,Math.PI*2);ctx.stroke();ctx.restore()
}
function knoGrid(x,y,w,h,nx,ny){
 ctx.save();ctx.lineWidth=1.5*ku;ctx.strokeStyle=KNO_COL[1];ctx.globalAlpha=.28;
 for(let i=0;i<=nx;i++)knoLine([x+w*i/nx,y],[x+w*i/nx,y+h],KNO_COL[1],1*ku);
 for(let i=0;i<=ny;i++)knoLine([x,y+h*i/ny],[x+w,y+h*i/ny],KNO_COL[1],1*ku);
 ctx.restore()
}
function knoNutrition(i,p){
 const ax=kx(.50),cy=ky(.43),c=KNO_COL[2],other=KNO_COL[1];
 if(i%3===0){
  // physical input: a plate of food, not labels floating above three circles
  knoBlob(ax,cy,132*ku,87*ku,other,"plate-"+i);
  knoBlob(ax-37*ku,cy-8*ku,40*ku,33*ku,c,"grain-"+i);
  for(let q=0;q<6;q++){
   const X=ax+42*ku+Math.cos(q*2.4)*(22+3*Math.sin(TT))*ku;
   const Y=cy+Math.sin(q*2.4)*30*ku;
   knoBlob(X,Y,13*ku,9*ku,other,"vegetable-"+i+"-"+q)}
  knoLine([ax-38*ku,cy-80*ku],[ax-12*ku,cy-120*ku],c,5*ku);
  knoText("一餐饭",ax-46*ku,cy+112*ku,24*ku,150*ku,other);
 }else if(i%3===1){
  // digestive pathway as a recognizable stomach and intestinal loops
  knoStroke([[ax-96*ku,cy-96*ku],[ax-69*ku,cy-40*ku],[ax-55*ku,cy+13*ku],
   [ax-9*ku,cy+49*ku],[ax+62*ku,cy+32*ku],[ax+80*ku,cy-11*ku],
   [ax+58*ku,cy-47*ku],[ax+14*ku,cy-34*ku],[ax,cy-58*ku]],c,10*ku);
  knoBlob(ax-3*ku,cy+38*ku,73*ku,44*ku,other,"digestive-"+i);
  for(let n=0;n<7;n++){
   const v=(n/7+p*.35)%1;
   knoBlob(ax-68*ku+v*145*ku,cy+30*ku+20*ku*Math.sin(v*10),7*ku,7*ku,c,"nutrient-"+i+"-"+n)
  }
  knoText("消化与吸收",ax-88*ku,cy+113*ku,23*ku,190*ku,other)
 }else{
  // tissue energy: cell organelle + motion, labeled explicitly as illustration
  knoBlob(ax,cy,104*ku,78*ku,other,"cell-"+i);
  knoBlob(ax,cy,71*ku,39*ku,c,"cell-center-"+i);
  for(let n=0;n<5;n++){
   knoStroke([[ax-49*ku+n*19*ku,cy-21*ku],[ax-37*ku+n*19*ku,cy],
       [ax-49*ku+n*19*ku,cy+23*ku]],other,2*ku)
  }
  knoHalo(ax,cy,126*ku,TT,c);
  knoText("支持生命活动",ax-98*ku,cy+121*ku,22*ku,225*ku,other)
 }
}
function knoMath(i,p){
 const x=kx(.13),y=ky(.25),w=kx(.72),h=ky(.33),col=KNO_COL[2],fg=KNO_COL[1];
 knoLine([x,y+h],[x+w,y+h],fg,2*ku);knoLine([x,y],[x,y+h],fg,2*ku);knoGrid(x,y,w,h,8,4);
 const curve=[];
 for(let n=0;n<75;n++){const t=n/74;curve.push([x+t*w,y+h*.5-Math.sin(t*Math.PI*2)*h*.31])}
 knoStroke(curve.slice(0,Math.max(2,Math.floor(75*easeK(p)))),col,4*ku);
 const v=easeK(p),dot=[x+v*w,y+h*.5-Math.sin(v*Math.PI*2)*h*.31];
 knoBlob(dot[0],dot[1],10*ku,10*ku,fg,"math-dot"+i);
 knoText("y = sin(x)",x+18*ku,y+20*ku,29*ku,w*.8,fg);
 knoText("自变量改变 → 函数值变化",x+4*ku,y+h+68*ku,19*ku,w,fg)
}
function knoCode(i,p){
 const cy=ky(.42),xs=[kx(.20),kx(.50),kx(.80)],fg=KNO_COL[1],col=KNO_COL[2];
 ["输入","处理","输出"].forEach((label,j)=>{
  knoCard(xs[j]-49*ku,cy-52*ku,98*ku,101*ku,j===1?col:fg);
  knoText(label,xs[j]-40*ku,cy-7*ku,23*ku,90*ku,KNO_COL[0]);
  if(j<2)knoArrow(xs[j]+56*ku,cy,xs[j+1]-60*ku,cy,p*2-j*.25,col)
 });
 const moving=kx(.21)+(kx(.59)*((TT*.22)%1));
 knoBlob(moving,cy-85*ku,7*ku,7*ku,col,"packet"+i);
 knoText("信息在系统中流动",kx(.25),ky(.62),24*ku,kx(.62),fg)
}
function knoGears(i,p){
 const ax=kx(.41),ay=ky(.42),fg=KNO_COL[1],col=KNO_COL[2],spin=TT*.5;
 function gear(cx,cy,r,n,c){
   ctx.save();ctx.strokeStyle=c;ctx.lineWidth=8*ku;
   ctx.beginPath();ctx.arc(cx,cy,r*.75,0,2*Math.PI);ctx.stroke();
   for(let j=0;j<n;j++){const a=j*2*Math.PI/n+spin*(n===8?1:-1);
    knoLine([cx+Math.cos(a)*r*.78,cy+Math.sin(a)*r*.78],
     [cx+Math.cos(a)*r*1.07,cy+Math.sin(a)*r*1.07],c,9*ku)}
   knoBlob(cx,cy,15*ku,15*ku,KNO_COL[0],"axle-"+i+"-"+n);ctx.restore()
 }
 gear(ax,ay,90*ku,8,col);gear(ax+150*ku,ay+45*ku,64*ku,6,fg);
 knoArrow(ax-116*ku,ay,ax-88*ku,ay,p,col);
 knoText("动力传递与运动",kx(.20),ky(.63),24*ku,kx(.7),fg);
}
function knoNature(i,p){
 const ax=kx(.48),cy=ky(.44),fg=KNO_COL[1],c=KNO_COL[2];
 knoLine([ax,cy+95*ku],[ax,cy-76*ku],fg,9*ku);
 for(let j=0;j<6;j++){
  const a=-1.2+j*.48,ry=cy-60*ku+(j%3)*53*ku;
  knoBlob(ax+(j%2===0?-1:1)*45*ku,ry,50*ku,19*ku,c,"leaf-"+i+"-"+j);
  knoLine([ax,ry+10*ku],[ax+(j%2===0?-1:1)*50*ku,ry],fg,4*ku)
 }
 knoHalo(ax-119*ku,cy-121*ku,38*ku,TT,c);
 for(let n=0;n<5;n++)knoBlob(ax+115*ku,cy-93*ku+n*31*ku,6*ku,12*ku,fg,"water-"+n);
 knoText("环境中的能量与物质",kx(.13),ky(.65),23*ku,kx(.78),fg);
}
function knoPhysics(i,p){
 const x=kx(.15),ground=ky(.55),c=KNO_COL[2],fg=KNO_COL[1];
 knoLine([x,ground],[kx(.86),ground],fg,3*ku);
 const dx=(p*.6),cx=x+dx*kx(.7),cy=ground-55*ku-25*ku*Math.sin(TT*3);
 knoBlob(cx,cy,43*ku,43*ku,c,"moving-mass"+i);
 knoArrow(cx,cy-67*ku,cx+55*ku,cy-67*ku,p,fg);
 for(let j=0;j<6;j++)knoLine([x+j*20*ku,ground+10*ku],[x+(j-1)*20*ku,ground+22*ku],fg,1.5*ku);
 knoText("观察作用与运动",kx(.26),ky(.65),24*ku,kx(.6),fg);
}
function knoHistory(i,p){
 const x=kx(.20),cy=ky(.44),fg=KNO_COL[1],c=KNO_COL[2];
 knoLine([x,cy],[kx(.82),cy],fg,5*ku);
 for(let j=0;j<3;j++){
  const mx=x+j*kx(.31);knoBlob(mx,cy,17*ku,17*ku,j===i%3?c:fg,"epoch-"+j);
  if(j===i%3)knoHalo(mx,cy,42*ku,TT,c);
  knoText(["起点","转变","结果"][j],mx-33*ku,cy+69*ku,18*ku,120*ku,fg)
 }
 knoText("阶段相连，推动变化",kx(.16),ky(.65),22*ku,kx(.7),fg)
}
function knoGeneric(i,p){
 const x=kx(.23),cy=ky(.42),fg=KNO_COL[1],c=KNO_COL[2];
 for(let n=0;n<4;n++){
  const h=(35+65*((n*0.19+p*.5)%1))*ku;
  knoCard(x+n*72*ku,cy+70*ku-h,45*ku,h,n%2===0?fg:c)
 }
 knoArrow(x,cy+110*ku,x+kx(.45),cy+110*ku,p,c);
 knoText("从问题到科学解释",kx(.22),ky(.64),23*ku,kx(.7),fg)
}
function drawKnowaScene(i){
 const sc=KNOWA.scenes[i],p=clampK((TT-sc.t0)/(sc.t1-sc.t0));
 STYLE.backdrop(KNO_COL[0]);
 // Distinct diagrams and movement for different scientific subjects;
 // they are illustrations, not simulation data or real footage.
 if(KNO_DOMAIN==="nutrition")knoNutrition(i,p);
 else if(KNO_DOMAIN==="math")knoMath(i,p);
 else if(KNO_DOMAIN==="computing")knoCode(i,p);
 else if(KNO_DOMAIN==="mechanics")knoGears(i,p);
 else if(KNO_DOMAIN==="nature")knoNature(i,p);
 else if(KNO_DOMAIN==="physics")knoPhysics(i,p);
 else if(KNO_DOMAIN==="history")knoHistory(i,p);
 else knoGeneric(i,p);
 // A small recurring host, consistent across beats.
 STYLE.hero(kx(.78),ky(.67),31*ku,{key:"knowa-hero",mood:i===0?"focus":i===KNOWA.scenes.length-1?"happy":"wow"});
 knoText(KNOWA.topic,kx(.08),ky(.12),21*ku,kx(.8),KNO_COL[1],700);
 knoText(sc.title,kx(.08),ky(.78),26*ku,kx(.81),KNO_COL[2],750);
 knoText(sc.subtitle,kx(.08),ky(.85),17*ku,kx(.83),KNO_COL[1],480);
}
'''
