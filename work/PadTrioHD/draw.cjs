const {fs,PNG,Resvg,read,save,create,crop,rgb,names,cells,base,path,assert}=require('./core.cjs')
const paint=c=>c.startsWith('@')?'url(#'+c.slice(1)+')':c==='none'?'none':'#'+c
const P=(d,c,o=1,stroke='none',w=0)=>'<path d="'+d+'" fill="'+paint(c)+'" opacity="'+o+'" stroke="'+paint(stroke)+'" stroke-width="'+w+'" stroke-linecap="round" stroke-linejoin="round" fill-rule="evenodd"/>'
const L=(d,c,w,o=1)=>P(d,'none',o,c,w)
const O=(x,y,r,c,o=1,ry=r)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+r+'" ry="'+ry+'" fill="'+paint(c)+'" opacity="'+o+'"/>'
const G=(id,colors,a='0 0 0 1')=>{let [x,y,u,v]=a.split(' ');return '<linearGradient id="'+id+'" x1="'+x+'" y1="'+y+'" x2="'+u+'" y2="'+v+'">'+colors.split(' ').map((stop,i,arr)=>{const [col,offset]=stop.split(':');return '<stop offset="'+(offset??i/(arr.length-1))+'" stop-color="#'+col+'"/>'}).join('')+'</linearGradient>'}
const group=(s,content)=>'<g transform="'+s+'">'+content+'</g>'
const svg=(w,h,defs,s,dim='0 0 '+w+' '+h)=>'<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="'+dim+'"><defs>'+defs+'</defs>'+s+'</svg>'
const img=(file,x,y,w,h)=>'<image x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" href="data:image/png;base64,'+fs.readFileSync(file+'.png').toString('base64')+'"/>'
const text=(msg,x,y,z=15,c='ffffff',a='middle')=>'<text font-family="Segoe UI" text-anchor="'+a+'" font-size="'+z+'" font-weight="600" fill="#'+c+'" x="'+x+'" y="'+y+'">'+msg+'</text>'
function render(name,w,h,body,defs='',scale=3,dim=undefined){
 const src=svg(w,h,defs,body,dim)
 fs.writeFileSync(name+'.svg',src)
 const frame=new Resvg(src,{fitTo:{mode:'zoom',value:scale}}).render(),pixels=frame.pixels,data=Buffer.alloc(w*h*4)
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
   const k=4*(y*w+x);let a=0,r=0,g=0,b=0
   for(let j=0;j<scale;j++)for(let q=0;q<scale;q++){
    let p=4*((y*scale+j)*w*scale+x*scale+q)
    r+=pixels[p];g+=pixels[p+1];b+=pixels[p+2];a+=pixels[p+3]
   }
   if(a){
    for(let [c,v] of [r,g,b].entries())data[k+c]=Math.min(255,Math.round(255*v/a))
    data[k+3]=Math.round(a/(scale*scale))
   }
 }
 save(name,{width:w,height:h,data})
}
if(require.main===module){
 let s='<rect width="100%" height="100%" fill="#bdcccf"/>'+img('proof/reference',0,0,1512,504)
 for(let k=0;k<3;k++){
  for(let i=0;i<56;i+=4){s+=L('M'+(k*504+i*9)+' 0v504M'+k*504+' '+(i*9)+'h504','b0ffee',.85,.29)+text(i,k*504+i*9,13,12,'162641')+text(i,k*504+7,i*9+4,11,'293b52')}
 }
 render('proof/grid',1512,504,s,'',1)
}
module.exports={P,O,L,G,group,svg,img,text,render}
