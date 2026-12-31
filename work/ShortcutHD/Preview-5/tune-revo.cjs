const {icon,params,publish,render,svg}=require('./revolutions.cjs')
const {measure}=require('./metric.cjs')
function loss(p){
 return measure(render(svg(192,192,1,icon(p))).pixels,192,1)[1+1]+p.reduce((s,n,i)=>s+[.10,.10,.045,70,.064,.064,57,.064,.064][i]*(n-params[i])**2,0)
}
let p=[...params]
let best=loss(p)
for(let step of [1,1,.5,.5,.25,.125])for(let i of [0,1,2,4,5,3,7,8,6]){
 let v=p[i],win=v
 for(let d of [-step,step]){
  p[i]=v+(i==3||i==6?d*.025:d)
  if(Math.hypot(p[4]-p[0],p[5]-p[1])+p[3]*43.5>p[2]-.1)continue
  let value=loss(p)
  if(value<best){win=p[i];best=value}
 }
 p[i]=win
}
console.log(p)
publish(p)
