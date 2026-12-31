const {fs,PNG,Resvg,xy,svg,put,rect,col,path,oval,line}=require('./source.cjs')
const {clip,box,hd}=require('./ref.cjs')
const {icon,defs}=require('./exact.cjs')
const first=require('./icons.cjs'),{pix}=require('./measure.cjs')
const prior=require('./art.cjs')
function loss(id,g,d){
 const {pixels:p}=new Resvg(svg(192,192,box(0,0,192,g),d)).render()
 const evaluate=(x0,y0,x1,y1)=>{
 let total=0,n=0
 for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++){
 if((x-95.5)**2+(y-95.5)**2>94**2)continue
 let t=pix(id,x,y)
 for(let c=0;c<3;c++){total+=Math.abs(p[(y*192+x)*4+c]-t[c]);n++}
 }
 return +(total/n).toFixed(2)
 }
 return (id===0?[[16,24,64,90],[131,24,178,101],[66,8,129,95]]:[[43,50,100,101],[80,6,155,83],[84,29,127,72]]).map(v=>evaluate(...v))
}
let g=rect(0,0,1560,1020,0,'162135')
for(let i of [0,2]){
 console.log(i,'first',loss(i,first.icon('fr',i),prior.defs),'new',loss(i,icon('fr',i),defs))
 for(let a=0;a<2;a++)g+='<g transform="translate('+780*a+' '+255*i+')" clip-path="url(#zoom)"><g transform="translate(-60 -8) scale(4.6)">'+(a?box(0,0,192,icon('fr',i)):hd(i))+'</g></g>'
}
put('zooms',svg(1560,1020,g,defs+'<clipPath id="zoom"><rect width="780" height="502"/></clipPath>'))

