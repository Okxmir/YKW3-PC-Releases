const {fs,PNG,Resvg}=require('./hud.cjs')
const {measure}=require('./metric.cjs')
const {data,group,art,defs,mark,lettering}=require('./native_test.cjs')
const size=192
let stage='<svg xmlns="http://www.w3.org/2000/svg" width="192" height="192" viewBox="0 0 192 192"><defs>'+defs+'<clipPath id="round"><circle cx="96" cy="96" r="96"/></clipPath></defs><g stroke-linejoin="round" stroke-linecap="round"><g clip-path="url(#round)">'
let result=[]
for(let i=0;i<5;i++){
 let g=[0,0,1,1],p=art[i](),suffix=mark(i)+'</g></svg>'
 let orig=structuredClone(data[i])
 let coords=[]
 function knob(array,key,limit,weight,scale=1){coords.push({array,key,limit,weight,init:array[key],scale})}
 knob(g,0,2,.055);knob(g,1,2,.055);knob(g,2,.036,290,.01);knob(g,3,.036,290,.01)
 knob(data[i],2,1.3,.013,.5)
 for(let row of data[i][3]){
   knob(row,0,1.45,.006);knob(row,1,1.45,.006);knob(row,2,1.6,.005);knob(row,3,1.6,.005)
 }
 function evaluate(){
   let [x,y,a,b]=g
   const frame=stage+'<g transform="translate('+(96-96*a+x)+' '+(60-60*b+y)+') scale('+a+' '+b+')">'+p+'</g></g>'+lettering(i)+suffix
   const render=new Resvg(frame,{font:{loadSystemFonts:false}}).render()
   return measure(render.pixels,size,i)[0]+coords.reduce((s,{array,key,init,weight})=>s+weight*(array[key]-init)**2,0)
 }
 let score=evaluate(),initial=score
 for(let step of [1,.5,.5,.25,.25])for(let q of coords){
    let val=q.array[q.key],best=val
    for(let d of [-step,step]){
      let v=val+d*q.scale
      if(Math.abs(v-q.init)>q.limit)continue
      q.array[q.key]=v
      let loss=evaluate()
      if(loss<score){score=loss;best=v}
    }
    q.array[q.key]=best
 }
 console.log(data[i][0],initial.toFixed(2),score.toFixed(2),g,data[i][2])
 result.push({g,text:data[i]})
}
fs.writeFileSync('fit-fast.json',JSON.stringify(result,null,2))


