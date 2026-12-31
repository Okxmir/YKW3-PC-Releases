const {fs,PNG,Resvg,read,save,create,crop,rgb,names,cells,base,path,assert}=require('./core.cjs')
const {P,O,L,G,group,svg,img,text,render}=require('./draw.cjs')
function error(A,B){
 let d=[0,0,0,0],ad=[0,0,0,0],den=0,inter=0,union=0
 const avg=(img,x,y,k)=>{let f=img.width/56,s=0
 for(let j=0;j<f;j++)for(let i=0;i<f;i++){let p=((y*f+j)*img.width+x*f+i)*4;s+=k==3?img.data[p+3]:img.data[p+k]*img.data[p+3]/255}return s/f/f}
 for(let y=0;y<56;y++)for(let x=0;x<56;x++){
  const a=avg(A,x,y,3),b=avg(B,x,y,3)
  den+=a/255
  inter+=(a>=128&&b>=128);union+=(a>=128||b>=128)
  for(let k=0;k<4;k++){
   let v=avg(B,x,y,k)-avg(A,x,y,k);d[k]+=v;ad[k]+=Math.abs(v);
  }
 }
 return [d.map(v=>(v/den).toFixed(1)),ad.map(v=>(v/den).toFixed(1)),(inter/union).toFixed(4)]
}
function proof(list){
 const size=280,step=310,h=list.length*step+14
 let content='<rect width="100%" height="100%" fill="#9eb8b6"/>'
 for(let i=0;i<3;i++){
  let a=read('base/'+names[i])
  for(let [row,dir] of list.entries()){
   const ref=dir+'/'+names[i],b=read(ref)
   console.log(ref,...error(a,b))
   let file=ref
   if(dir=='base'){file='proof/zoom'+i;save(file,crop(b,0,0,56,56,5))}
   content+=img(file,15+step*i,12+row*step,size,size)
  }
 }
 render('proof/inspection',step*3,h,content,'',1)
}
if(require.main===module) proof(process.argv.slice(2))
module.exports={error,proof}
