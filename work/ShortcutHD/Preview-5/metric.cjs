const {fs,PNG,Resvg}=require('./hud.cjs')
const {native}=require('./probe.cjs')
const names=['Radar','Révolutions','Yo-kai Pad','Télémir','Vélo']
function measure(pixels,size,i){
 const sum=[0,0,0,0],num=[0,0,0,0],span=size/48
 for(let y=0;y<48;y++)for(let x=0;x<48;x++){
 const d=Math.hypot(x-23.5,y-23.5),e=Math.hypot(x-5,y-9)
 if(d>22.95&&e>4.5)continue
 const n=native(i,x,y)
 if(n[3]<250)continue
 const g=e<4.5?0:y<[23,24,26,15,24][i]?1:y<[35,35,45,35,36][i]?2:3
 for(let c=0;c<3;c++){
 let acc=0
 for(let v=y*span;v<(y+1)*span;v++)for(let u=x*span;u<(x+1)*span;u++)acc+=pixels[(v*size+u)*4+c]
 sum[g]+=Math.abs(acc/span/span-n[c]);num[g]++
 }
 }
 return [sum.reduce((s,n)=>s+n,0)/num.reduce((s,n)=>s+n,0),...sum.map((n,k)=>n/num[k])]
}
function check(){
 for(let i=0;i<5;i++){
 let data=[]
 for(let version of ['hud','cell']){
 let {data:p,width}=PNG.sync.read(fs.readFileSync(version+i+'.png'))
 data.push(measure(p,width,i).map(z=>z.toFixed(2)))
 }
 console.log(names[i],data.map(e=>e.join(' ')).join('  ->  '))
 }
}
if(require.main===module)check()
module.exports={measure}
