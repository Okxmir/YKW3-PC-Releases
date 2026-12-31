const {P,L,O,G,group,img,text,render}=require('../PadTrioHD/draw.cjs')
const {read,save,assert,crop}=require('./base.cjs')
function pen(name){
 let s='',defs=''
 const f=(c,d,stroke='none',w=0,o=1)=>s+=P(d,c,o,stroke,w)
 const l=(c,w,d,o=1)=>s+=L(d,c,w,o)
 const g=(id,colors,dir)=>defs+=G(id,colors,dir)
 function finish(){
  for(const [suffix,scale,aa] of [['-HD',4,5],['-zoom',8,3]])render(name+suffix,56*scale,56*scale,s,defs,aa,'0 0 56 56')
  return {s,defs}
 }
 const e=(x,y,rx,ry,c,o=1)=>s+=O(x,y,rx,c,o,ry)
 const add=x=>s+=x
 return {f,l,g,e,add,finish}
}
module.exports=pen
