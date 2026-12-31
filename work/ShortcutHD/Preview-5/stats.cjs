const {fs,PNG,Resvg}=require('./hud.cjs')
const {native}=require('./probe.cjs')
for(let i of [1,4,3]){
 let p=PNG.sync.read(fs.readFileSync('cell'+i+'.png')),s=12
 console.log(i)
 for(let y=0;y<24;y++){
 let row=''
 for(let x=0;x<48;x++){
 const d=Math.hypot(x-23.5,y-23.5),e=Math.hypot(x-5,y-9)
 if(d>22.95&&e>4.5){row+=' ';continue}
 let err=0
 for(let c=0;c<3;c++){
 let acc=0
 for(let v=y*s;v<(y+1)*s;v++)for(let u=x*s;u<(x+1)*s;u++)acc+=p.data[(v*576+u)*4+c]
 err+=Math.abs(acc/s/s-native(i,x,y)[c])/3
 }
 row+=(err>100?'X':err>65?'#':err>35?'+':err>18?'.':' ')
 }console.log(('   '+(y*4+2)).slice(-3),row)
 }
}
