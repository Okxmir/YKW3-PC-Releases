const fs=require('fs'),{PNG}=require('pngjs'),{Resvg}=require('@resvg/resvg-js')
const xy=[[0,0],[96,120],[0,24],[0,120],[144,72]]
function sheet(nat,k){
  const n=k?256:64
  let data=fs.readFileSync('../'+(nat?'native-fr-'+n:'fr-'+(k?'144b14858c60b24a':'9d29518f002ec449'))+'.rgba')
  return (x,y)=>{const a=nat?y*n+x:(x*4+2)*n*4+y*4+2;return data.subarray(a*4,a*4+4)}
}
function proof(){
 const grid=new PNG({width:5*300,height:2*300});for(let i=0;i<5;i++)for(let row=0;row<2;row++){
  const get=sheet(row==0,i)
  for(let y=0;y<288;y++)for(let x=0;x<288;x++)get(xy[i][0]+Math.floor(x/6),xy[i][1]+Math.floor(y/6)).copy(grid.data,4*((300*row+y)*1500+300*i+x))
 }fs.writeFileSync('reference.png',PNG.sync.write(grid))
}
if(require.main===module)proof();
module.exports={fs,PNG,Resvg,xy,sheet}
