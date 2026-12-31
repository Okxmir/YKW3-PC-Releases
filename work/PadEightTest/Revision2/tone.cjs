const {read,rgb}=require('../base.cjs')
const ref=read('source')
for(const y of [16,20,24,30,38,44,48,53,60,67,73,78,88,98,105,110,120,125,133,141,148,155,161,167,173,177]){
 let colors=[]
 for(let x=15;x<174;x+=5){
 const v=rgb(ref,x,y)
 if(v.endsWith('ff'))colors.push(x+':'+v.slice(0,6))
 } console.log(y,colors.filter((t,i)=>i%Math.max(1,Math.floor(colors.length/9))===0).join(' '))
}
