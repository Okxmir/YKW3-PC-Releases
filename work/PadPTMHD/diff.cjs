const {read,assert}=require('./base.cjs')
for(let name of ["Parametres","Trophees","Medailles"]){
const a=read(name+'-original'),b=read(name+'-HD')
let diff=[]
for(let y=0;y<56;y++)for(let x=0;x<56;x++){
let aa=a.data[4*(y*56+x)+3],bb=0
for(let u=0;u<4;u++)for(let v=0;v<4;v++)bb+=b.data[4*((4*y+v)*b.width+4*x+u)+3]/16
if(Math.abs(bb-aa)>100)diff.push((bb>aa?'+':'-')+x+','+y)
}
console.log(name,diff.join(' '))
}
