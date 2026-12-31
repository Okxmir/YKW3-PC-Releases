const {read,save,create,crop}=require('../base.cjs')
const {error}=require('../../PadTrioHD/qa.cjs')
const A=read('source'),B=read('Medallium-match')
function area(a,b,x1,y1,x2,y2,step){
let delta=[0,0,0,0],abs=[0,0,0,0],den=0,inter=0,union=0
for(let y=y1;y<y2;y++)for(let x=x1;x<x2;x++){
 let k=4*(a.width*y+x),aa=a.data[k+3],bb=b.data[k+3]
 if(aa>127&&bb>127)inter++
 if(aa>127||bb>127)union++
 den+=aa/255
 for(let c=0;c<4;c++){let d=c==3?bb-aa:(b.data[k+c]*bb-a.data[k+c]*aa)/255; delta[c]+=d;abs[c]+=Math.abs(d)}
}
console.log([delta,abs].map(a=>a.map(v=>(v/den).toFixed(1))),inter/union)
}
area(A,B,0,0,192,192)
area(A,B,55,47,125,110)
for(const name of ['Medallium','Aide'])for(const pre of ['../',''])console.log(pre+name,error(read('../'+name+'-original'),read(pre+name+'-HD')))

