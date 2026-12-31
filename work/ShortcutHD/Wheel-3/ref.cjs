const {fs,PNG,Resvg,xy,svg,put,rect}=require('./source.cjs')
const data=fs.readFileSync('../fr-144b14858c60b24a.png').toString('base64')
const hd=(i)=>'<image x="'+(-4*xy[i][0])+'" y="'+(-4*xy[i][1])+'" width="1024" height="1024" href="data:image/png;base64,'+data+'"/>'
const clip='<clipPath id="disc"><circle cx="96" cy="96" r="96"/></clipPath>'
const box=(x,y,n,g)=>'<g transform="translate('+x+' '+y+') scale('+n/192+')" clip-path="url(#disc)">'+g+'</g>'
if(require.main===module)put('source',svg(1176,396,rect(0,0,1176,396,0,'172238')+xy.map((_,i)=>box(392*i+4,6,384,hd(i))).join(''),clip))
module.exports={clip,box,hd}
