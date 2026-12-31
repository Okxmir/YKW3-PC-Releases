const {fs,PNG,Resvg,xy,svg,put,rect,col,path,oval,line}=require('./source.cjs')
const {hd}=require('./ref.cjs')
const src=PNG.sync.read(fs.readFileSync('../fr-144b14858c60b24a.png')).data
const pix=(id,x,y)=>{let ix=((xy[id][1]*4+y)*1024+xy[id][0]*4+x)*4;return src.subarray(ix,ix+3)}
const band=(x0,x1,f)=>{
 let v=[],prev=null,b=x0
 for(let x=x0;x<=x1;x++){
 const s=x===x1?null:f(x)
 if(s!==prev||x===x1){
 if(prev!==null)v.push([b,x,prev])
 b=x;prev=s
 }
 }
 return v
}
if(require.main===module){
 let g=''
 for(let i of [0,2]){
 let s=''
 for(let x=0;x<=192;x+=8)s+='<path d="M'+x+' 0v112M0 '+x+'h192" stroke="black" stroke-opacity=".3" stroke-width=".25"/><g fill="#fff" font-family="Arial" font-size="2.7" stroke-width=".22" stroke="black"><text x="'+x+'" y="6">'+x+'</text><text x="0" y="'+x+'">'+x+'</text></g>'
 g+='<g transform="translate(0 '+(300*i)+') scale(5)" clip-path="url(#crop)">'+hd(i)+s+'</g>'
 }
 put('mesures',svg(960,1160,g,'<clipPath id="crop"><rect width="192" height="112"/></clipPath>'))
 for(let x of [18,23,28,34,40,47,51,141,148,154,160,165,170,174])console.log(x,band(0,108,y=>{const [r,g,b]=pix(0,x,y);return g<81?'-':g>190?'*':'+'}).map(v=>v[0]+v[2]).join(' '))
}
module.exports={pix,band}
