const {fs,PNG,Resvg,read,save,create,crop,rgb,names,cells,base,path,assert}=require('./core.cjs')
const {P,O,L,G,group,svg,img,text,render}=require('./draw.cjs')
const words=read('before/Words')
for(const [i,n] of names.entries()){
 for(let j=0;j<2;j++)save('proof/'+n+j,crop(words,[512,0,256][i],j?0:384,256,128))
}
function pack(dir,select=0,badge=true){
 let g=''
 for(let [i,x] of [108,330,550].entries()){
   let y=112,active=i==select,k=active?3.04:3.04
   g+=img('before/part-'+(active?0:272)+'-160',x-k*(active?31.48:27.29),y-k*(active?31.48:27.29),k*(active?66:57),k*(active?66:57))
   g+=img(dir+'/'+names[i],x-28*k,y-28*k,k*56,k*56)
   g+=img('proof/'+names[i]+Number(active),x-31.46*k,active?129:131,k*64,k*32)
 }
 if(badge)g+=img('before/part-1920-896',214,2,96,96)
 return g
}
function row(dir,select=0){return '<rect width="664" height="245" fill="#397f79"/>'+pack(dir, select)}
if(require.main===module){
 let groups=process.argv.slice(2)
 render('proof/look',664,groups.length*245,groups.map((dir,i)=>group('translate(0 '+(245*i)+')',row(dir))).join(''),'',3)
}
module.exports={pack,row}
