const {fs,PNG,save,read,crop,create,rgb}=require('../base.cjs')
const ref=read('source')
const x0=94.4,y0=80.5
let out=''
for(let y=-22;y<22;y+=.8){
 let s=''
 for(let x=-20;x<20;x+=.5){
 let i=4*(Math.floor(y0+y-.27*x)*192+Math.floor(x0+x+.546*y)),d=ref.data
 s+=' ._+=ox#@'[Math.max(0,Math.min(8,Math.floor((d[i+1]-86)/17)))]
 }out+=s+'\n'
}
console.log(out)
for(let y=15;y<180;y+=4){let row='';for(let x=14;x<180;x++){let k=4*(y*192+x),d=ref.data;if((d[k+3]>=128)!=(d[k-1]>=128))row+=' '+x} console.log(y,row)}

