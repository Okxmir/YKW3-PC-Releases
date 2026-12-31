const {fs,PNG,read,save,create,crop,names,cells,base,assert}=require('./core.cjs')
const {render,group,img,text,L,P}=require('./draw.cjs')
const {pack}=require('./preview.cjs')
const {error}=require('./qa.cjs')
let sheet=create(672,224)
for(let i=0;i<3;i++){
 const n=names[i],a=read('base/'+n),b=read('before/'+n),d=read('HD/'+n)
 for(const lg of ['fr','en','it','de','es']){
   let atlas=base(lg,2)
   for(let id of i===1?[3,9,19]:[cells[i]]){
     const u=crop(atlas,id%8*56,Math.floor(id/8)*56,56,56)
     assert(u.data.equals(a.data),n+' '+lg+' '+id)
   }
 }
 assert.equal(d.width,224);assert.equal(d.height,224)
 for(let k=3;k<d.data.length;k+=4)assert.equal(b.data[k],d.data[k])
 PNG.bitblt(d,sheet,0,0,224,224,224*i,0)
 const score=p=>+((error(a,p)[1].slice(0,3).reduce((s,v)=>s+Number(v),0))/3).toFixed(2)
 assert(score(d)<score(b))
 console.log(n,'average absolute RGB error at native size, before and after',score(b),score(d))
}
save('HD/Trio',sheet)
const rect=(x,y,w,h,c)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="#'+c+'"/>'
const tag=(s,x,y,sz,c)=>text(s,x,y,sz,c,'middle')
const w=948,h=940
let art=rect(0,0,w,h,'d6e4e6')+rect(0,0,w,75,'132535')
for(let [k,d] of ['base','before','HD'].entries()){
 let x=k*316
 art+=tag(['Texture de base','Avant','Après'][k],x+158,32,21,k===2?'78f4d0':'ffffff')
 art+=tag(['56 × 56  ·  agrandie','224 × 224  ·  actuelle','224 × 224  ·  proposée'][k],x+158,56,14,'cad8e6')
 for(let [i,n] of names.entries()){
   let ref=d+'/'+n
   if(!k){ref='proof/raw'+i;save(ref,crop(read(d+'/'+n),0,0,56,56,5))}
   art+=img(ref,x+18,79+286*i,280,280)
 }
 if(k) art+=rect(x-1,75,1,865,'b7cbd0')
}
for(let t of [361,647])art+=rect(0,t,948,1,'b7cbd0')
render('Comparatif',w,h,art,'',1)
let comp=rect(0,0,792,486,'387e78')+rect(0,0,120,486,'163444')
for(let k=0;k<2;k++){
 comp+=tag(k?'Après':'Avant',60,127+243*k,21,k?'78f4d0':'ffffff')
 comp+=group('translate(124 '+(k*243+1)+')',pack(k?'HD':'before'))
}
comp+=rect(0,242,792,2,'285b60')
render('Apercu',792,486,comp,'',4)
render('Selection',664,735,rect(0,0,664,735,'387e78')+[0,1,2].map(i=>group('translate(0 '+245*i+')',pack('HD',i))).join(''),'',3)
