const {fs,PNG,Resvg,xy,svg,put,rect,col,path,oval,line}=require('./source.cjs')
const {clip,box}=require('./ref.cjs')
const {ref,names}=require('./languages.cjs')
const {art,defs}=require('./art.cjs')
const {icon,langs}=require('./icons.cjs')
const {strict:assert}=require('node:assert')
const langNames=['Français','English','Deutsch','Español','Italiano']
const bg='172238'
const title=(x,y,msg,size=15)=>'<text x="'+x+'" y="'+y+'" font-family="Segoe UI" text-anchor="middle" font-weight="600" font-size="'+size+'" fill="#dbe5f6">'+msg+'</text>'
function render(name,w,h,body,defs,scale=3){
 const src=svg(w,h,body,defs)
 fs.writeFileSync(name+'.svg',src)
 const frame=new Resvg(src,{fitTo:{mode:'zoom',value:scale}}).render()
 const pixels=frame.pixels
 const data=Buffer.alloc(w*h*4)
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
   const k=4*(y*w+x)
   let a=0,r=0,g=0,b=0
   for(let j=0;j<scale;j++)for(let q=0;q<scale;q++){
    let p=4*((y*scale+j)*w*scale+x*scale+q)
    r+=pixels[p];g+=pixels[p+1];b+=pixels[p+2];a+=pixels[p+3]
   }
   if(a){
    for(let [c,v] of [r,g,b].entries())data[k+c]=Math.min(255,Math.round(255*v/a))
    data[k+3]=Math.round(a/(scale*scale))
   }
 }
 const png=PNG.sync.write({width:w,height:h,data})
 fs.writeFileSync(name+'.png',png)
 return data
}
fs.mkdirSync('sprites',{recursive:true})
const common=[]
for(let i=0;i<3;i++)for(let lang of langs){
 const data=render('sprites/'+lang+'-'+['search','cleaner','drill'][i],192,192,box(0,0,192,icon(lang,i)),defs,4)
 let count=0
 for(let y=0;y<192;y++)for(let x=0;x<192;x++){
   const k=(y*192+x)*4,d=Math.hypot(x-95.5,y-95.5)
   if(d<95)assert.equal(data[k+3],255)
   if(d>97)assert.equal(data[k+3],0)
   if(lang!=='fr'&&(y<82||y>=156)){
    for(let c=0;c<4;c++)assert.equal(data[k+c],common[i][k+c])
   }
   if(y>92&&y<140&&data[k]===255&&data[k+1]===255&&data[k+2]===255)count++
 }
 if(lang==='fr')common[i]=data
 assert(count>700)
}
let g=rect(0,0,1080,720,0,bg)
for(let i=0;i<3;i++)g+=box(360*i+12,12,336,ref('fr',i))+box(360*i+12,372,336,icon('fr',i))
render('Detail',1080,720,g,defs)
g=rect(0,0,900,570,0,bg)
for(let [n,lang] of langs.entries()){
  g+=title(90+180*n,34,langNames[n],17)
  for(let i=0;i<3;i++)g+=box(n*180+15,55+i*175,150,icon(lang,i))
}
render('Langues',900,570,g,defs)
g=rect(0,0,1072,380,0,bg)+rect(535,16,1,348,0,'36435a')
for(let k=0;k<2;k++){
 for(let [i,[x,y]] of [[193,26],[18,201],[368,201]].entries()){
   g+=box(536*k+x,y,150,k?icon('fr',i):ref('fr',i))
 }
}
render('Taille-jeu',1072,380,g,defs)
console.log('Validated 15 RGBA cells, 192x192, shared backgrounds and transparent edges')
