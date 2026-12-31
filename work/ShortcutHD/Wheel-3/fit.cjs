const {fs,PNG,Resvg,xy,svg,put,rect,col,path,oval,line}=require('./source.cjs')
const {clip,box}=require('./ref.cjs')
const {art,defs}=require('./art.cjs')
const {layout,text}=require('./text.cjs')
const {icon,langs}=require('./icons.cjs')
const config={}
for(const lang of langs){
 const raw=fs.readFileSync('../native-'+lang+'-256.rgba')
 config[lang]=[]
 for(let i=0;i<3;i++){
 let t=layout(lang,i)
 let points=[]
 for(let y=21;y<39;y++)for(let x=0;x<48;x++){
   if(Math.hypot(x-23.5,y-23.5)>23)continue
   const off=4*((xy[i][1]+y)*256+xy[i][0]+x)
   points.push([4*((4*y-84)*192+4*x),...raw.subarray(off,off+3)])
 }
 let prefix='<svg xmlns="http://www.w3.org/2000/svg" width="192" height="72" viewBox="0 84 192 72"><defs>'+defs+'</defs><g stroke-linejoin="round" stroke-linecap="round">'+art(i)
 let knobs=[]
 function add(o,k,h,lim,pen){knobs.push({o,k,h,orig:o[k],lim,pen})}
 add(t,'r',.5,1.3,1)
 for(let row of t.boxes){
   add(row,0,1.5,2.25,.25);add(row,1,1.5,2.5,.15)
   add(row,2,1.5,2.5,.25);add(row,3,1.5,2.5,.12)
 }
 function evaluate(){
   let reg=0
   for(let j=1;j<t.boxes.length;j++){
    const [x,y,w,h]=t.boxes[j-1],gap=t.boxes[j][0]-x-w
    if(gap<(t.word.length>10?1.5:2)||gap>5.5)return Infinity
    reg+=Math.pow(gap-(t.word.length>10?1.75:t.word.length>7?2.45:3.3),2)*.05
   }
   for(let q of knobs)reg+=q.pen*Math.pow(q.o[q.k]-q.orig,2)
   const p=new Resvg(prefix+text(i,t)+'</g></svg>',{font:{loadSystemFonts:false}}).render().pixels
   let sum=0
   for(const a of points)for(let k=0;k<3;k++){
     let c=0
     for(let v=0;v<4;v++){let b=a[0]+v*768+k;c+=p[b]+p[b+4]+p[b+8]+p[b+12]}
     sum+=Math.abs(c/16-a[1+k])
   }
   return sum/(3*points.length)+reg/8
 }
 let best=evaluate(),initial=best
 for(let step of [1,1,.5,.5,.25,.25])for(const q of knobs){
   let last=q.o[q.k],choice=last
   for(let d of [-step,step]){
    let val=last+d*q.h;if(Math.abs(val-q.orig)>q.lim)continue
    q.o[q.k]=val
    let loss=evaluate()
    if(loss<best){choice=val;best=loss}
   }
   q.o[q.k]=choice
 }
 console.log(lang,t.word,initial.toFixed(2),best.toFixed(2));config[lang].push(t)
 }
}
fs.writeFileSync('fit.json',JSON.stringify(config,null,2))
