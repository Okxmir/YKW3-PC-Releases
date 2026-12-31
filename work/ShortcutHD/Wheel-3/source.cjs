const {fs,PNG,Resvg}=require('../Preview-5/hud.cjs')
const {oval,path,line,rect}=require('../Preview-5/symbols.cjs')
const xy=[[192,24],[48,120],[144,120]]
const a=fs.readFileSync('../native-fr-256.rgba')
const sample=(i,x,y)=>{const off=4*((xy[i][1]+y)*256+xy[i][0]+x);return a.subarray(off,off+4)}
const col=(i,x,y)=>sample(i,x,y).toString('hex',0,3)
function svg(w,h,body,defs=''){return '<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'"><defs>'+defs+'</defs>'+body+'</svg>'}
function put(f,s){fs.writeFileSync(f+'.svg',s);fs.writeFileSync(f+'.png',new Resvg(s).render().asPng())}
if(require.main===module){
 let g=''
 for(let i=0;i<3;i++){
 let hist={}
 for(let y=0;y<48;y++)for(let x=0;x<48;x++){
 let c=col(i,x,y)
 if(Math.hypot(x-23.5,y-23.5)<23.5)hist[c]=(hist[c]||0)+1
 g+=rect(i*576+x*12,y*12,12,12,0,c)
 }
 for(let p=0;p<48;p+=4)g+='<path d="M'+(i*576+p*12)+' 0v576M'+i*576+' '+p*12+'h576" stroke="#111" stroke-opacity=".28"/><g font-family="Arial" font-size="12" fill="white" stroke="black" stroke-width=".4"><text x="'+(i*576+p*12+1)+'" y="12">'+p*4+'</text><text x="'+(i*576+1)+'" y="'+(p*12+11)+'">'+p*4+'</text></g>'
 console.log(i,Object.entries(hist).sort((a,b)=>b[1]-a[1]).slice(0,12))
 }
 put('grille',svg(1728,576,g))
}
module.exports={fs,PNG,Resvg,xy,sample,col,svg,put,oval,path,line,rect}
