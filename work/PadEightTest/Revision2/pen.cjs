const {P,L,O,G,group,img,text,render}=require('../../PadTrioHD/draw.cjs')
module.exports=function(name){
 let s='',defs=''
 const f=(c,d,stroke='none',w=0,o=1)=>s+=P(d,c,o,stroke,w)
 const l=(c,w,d,o=1)=>s+=L(d,c,w,o)
 const g=(id,colors,dir)=>defs+=G(id,colors,dir)
 function finish(t,orig,size){
  render(name+'-HD',224,224,group(t,s),defs,6,'0 0 56 56')
  render(name+'-large',448,448,group(t,s),defs,3,'0 0 56 56')
  render(name+'-match',size,size,s,defs,5,orig)
 }
 const e=(x,y,rx,ry,c,o=1)=>s+=O(x,y,rx,c,o,ry)
 const add=x=>s+=x
 const start=t=>add('<g transform="'+t+'">'),end=()=>add('</g>')
 return {f,l,g,e,add,start,end,finish}
}
