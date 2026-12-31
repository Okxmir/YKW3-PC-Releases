const {fs,PNG,Resvg,xy,sheet}=require('./hud.cjs')
const native=(i,x,y)=>sheetCache[i](xy[i][0]+x,xy[i][1]+y)
const sheetCache=xy.map((_,i)=>sheet(true,i))
const hex=c=>c.subarray(0,3).toString('hex')
function grid(i,x,y,X,Y){
 console.log("cell",i)
 for(let b=y;b<Y;b++){
   let l=[b*4+2]
   for(let a=x;a<X;a++){let n=native(i,a,b);l.push(n[3]<100?'------':hex(n))}
   console.log(l.join(' '))
 }
}
function make(){
 const size=12, cols=[2,3,4], h=48
 let ss='<svg xmlns="http://www.w3.org/2000/svg" width="1728" height="576"><rect width="100%" height="100%" fill="#1d2534"/>'
 for(let i=0;i<cols.length;i++){
 for(let x=0;x<48;x++)for(let y=0;y<h;y++){
 const v=native(cols[i],x,y)
 if(v[3]>90)ss+='<rect x="'+(x+i*48)*size+'" y="'+y*size+'" width="12" height="12" fill="#'+hex(v)+'"/>'
 }
 for(let x=0;x<48;x+=4)ss+='<path d="M'+(x+i*48)*size+' 0v576" stroke="#111" stroke-opacity="0.35"/><text x="'+((x+i*48)*size+3)+'" y="12" font-family="Arial" font-size="12" fill="white" stroke="black" stroke-width="0.3">'+x*4+'</text>'
 for(let y=0;y<h;y+=4)ss+='<path d="M'+i*48*size+' '+y*size+'h576" stroke="#111" stroke-opacity="0.35"/><text x="'+(i*48*size+1)+'" y="'+(y*size+12)+'" font-family="Arial" font-size="12" fill="white" stroke="black" stroke-width="0.3">'+y*4+'</text>'
 }
 fs.writeFileSync('gridB.png',new Resvg(ss+'</svg>').render().asPng())
}
module.exports={native,hex,grid};if(require.main===module)make()

