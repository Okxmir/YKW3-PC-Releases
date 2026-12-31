const {fs,PNG,Resvg}=require('./hud.cjs')
const {measure}=require('./metric.cjs')
const {data,group,art,defs,mark,lettering}=require('./native_test.cjs')
const regions=[
[[1,1,96,88],[2,2,96,56],[3,3,59,58],[4,4,77,25],[5,5,116,29],[6,6,128,45],[7,7,125,72],[8,9,115,23],[10,13,98,56],[14,15,97,82],[16,18,95,80]],
[[1,1,96,88],[2,2,96,60],[3,3,125,26],[4,7,96,69],[8,8,96,69],[9,9,88,49],[10,10,121,59],[11,11,72,78],[12,12,105,90],[13,13,85,51],[14,16,96,59]],
[[1,1,96,88],[2,4,96,54],[5,7,96,76],[8,13,96,72],[14,15,96,86],[16,22,96,16]],
[[1,1,96,84],[6,6,96,120],[7,8,96,120],[10,10,96,24],[11,11,96,20]],
[[1,1,96,88],[2,2,104,39],[3,3,94,71],[4,8,60,67],[9,13,132,67],[14,15,97,44],[16,16,96,70],[17,18,120,27]]
]
const stage='<svg xmlns="http://www.w3.org/2000/svg" width="192" height="192" viewBox="0 0 192 192"><defs>'+defs+'<clipPath id="round"><circle cx="96" cy="96" r="96"/></clipPath></defs><g stroke-linejoin="round" stroke-linecap="round"><g clip-path="url(#round)">'
function arrange(i,parameters){
 let el=art[i]().match(/<[^>]+>/g)
 regions[i].forEach(([a,b,c,d],k)=>{
  let [tx,ty,sx,sy]=parameters[k]
  el[a]='<g transform="translate('+(tx-c*sx/100)+' '+(ty-d*sy/100)+') scale('+(1+sx/100)+' '+(1+sy/100)+')">'+el[a]
  el[b]+='</g>'
 })
 return el.join('')
}
module.exports={arrange}
if(require.main===module){
 let res=[]
 for(let i=0;i<5;i++){
 let params=regions[i].map(u=>[0,0,0,0])
 let suffix='</g>'+lettering(i)+mark(i)+'</g></svg>'
 function cost(){
   const pix=new Resvg(stage+arrange(i,params)+suffix,{font:{loadSystemFonts:false}}).render().pixels
   const reg=params.reduce((s,[x,y,u,v])=>s+.004*(x*x+y*y)+.00045*(u*u+v*v),0)
   return measure(pix,192,i)[0]+reg
 }
 let best=cost(),before=best
 for(let step of [1,1,.5,.5,.25])for(let [n,row] of params.entries())for(let j of [0,1,2,3]){
    let val=row[j],opt=val
    for(let d of [-step,step]){
      let v=val+d*(j>=2?2:1)
      if(Math.abs(v)>(j>=2?5:3))continue
      row[j]=v
      let loss=cost()
      if(loss<best){best=loss;opt=v}
    }
    row[j]=opt
 }
 console.log(data[i][0],before.toFixed(2),best.toFixed(2),JSON.stringify(params))
 res.push(params)
 }
 fs.writeFileSync('contours.json',JSON.stringify(res))
}
