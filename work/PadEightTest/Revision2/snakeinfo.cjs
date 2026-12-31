const {fs,PNG,save,read,crop,create,rgb}=require('../base.cjs')
const help=read('atlas/mm_help_u00.xa-000.xi')
let sn=crop(help,139,165,94,91)
let out=create(94,94)
for(let y=0;y<91;y++){
 let row=''
 for(let x=0;x<94;x++){
 let i=(94*y+x)*4,v=sn.data[i+3]
 if(x<8&&y>35){sn.data.writeUInt32LE(0,i); continue}
 if(v>=128!==(sn.data[i-1]>=128))row+=' '+x
 if(v&&x>4)sn.data.copy(out.data,4*(94*(93-x)+y),i,i+4)
 }
 if(y%2===0)console.log(y,row)
}
save('sn',sn);save('head',crop(out,0,0,94,94,6))
const dot=crop(help,115,100,30,17)
for (let y=0;y<dot.height;y++){for(let x=0;x<3;x++)dot.data.writeUInt32LE(0,4*(y*30+x))}
save('point',dot)
for(const [x,y] of [[43,15],[41,17],[43,19],[47,32],[50,35],[74,12],[80,21],[59,25],[65,24],[67,23],[75,25],[62,38],[69,42],[61,54],[62,66],[64,72],[63,81],[15,30],[20,33],[30,30],[23,24],[34,22],[38,20],[35,14],[32,20],[34,26],[28,14]]) console.log(x,y,rgb(sn,x,y))
