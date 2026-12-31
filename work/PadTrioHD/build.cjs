// Build three high resolution cells from local, unmodified game texels + coordinate outlines.
// The alpha coverage of the validated launcher silhouette is retained byte for byte.
const {PNG,fs,create,read,save,names,assert}=require('./core.cjs')
const {render}=require('./draw.cjs')
const W=56,S=8,N=W*S,K=N*N,D=4
const clamp=(t,m=0,M=255)=>Math.max(m,Math.min(M,t))
const f2=()=>new Float32Array(W*W)
const f4=(n=W)=>new Float32Array(n*n*4)
function at(p,n,x,y,c){
 x=clamp(x,0,n-1);y=clamp(y,0,n-1)
 const a=x|0,b=y|0,f=x-a,g=y-b,k=(b*n+a)*4+c,i=k+(a<n-1?4:0),j=b<n-1?4*n:0
 return (p[k]*(1-f)+p[i]*f)*(1-g)+(p[k+j]*(1-f)+p[i+j]*f)*g
}
function blur(arr,steps){
 let f=arr.slice()
 for(let j=0;j<steps;j++){
  for(let y=1;y<W-1;y++)for(let x=1;x<W-1;x++){let k=y*W+x;f[k]=.5*arr[k]+.25*(arr[k+1]+arr[k-1])}
  for(let y=1;y<W-1;y++)for(let x=1;x<W-1;x++){let k=y*W+x;arr[k]=.5*f[k]+.25*(f[k+W]+f[k-W])}
 }
 return arr
}
function cubic(p,n,x,y){
 const w=t=>t<1?1.5*t*t*t-2.5*t*t+1:t<2?2-4*t+2.5*t*t-.5*t*t*t:0
 let t=0
 for(let b=(y|0)-1;b<=(y|0)+2;b++)
 for(let a=(x|0)-1;a<=(x|0)+2;a++)t+=p[clamp(a,0,n-1)+n*clamp(b,0,n-1)]*w(Math.abs(a-x))*w(Math.abs(b-y))
 return t
}
function solve(src,prior,w){
 const dx=f2(),dy=f2()
 for(let lev of [5,3,2,1.5,1.25,1]){
  const X=f2(),Y=f2()
  for(let y=0;y<W;y++)for(let x=0;x<W;x++){
   let i=y*W+x
   if(!src[i*4+3])continue
   let xx=0,yy=0,xy=0,xb=0,yb=0
   for(let c=0;c<3;c++){
     let rx=(x+.5+dx[i])*S-.5,ry=(y+.5+dy[i])*S-.5
     let sx=0,sy=0,d=0
     for(let v=-1;v<=1;v++)for(let u=-1;u<=1;u++){
      let m=at(prior,N,rx+u*lev*S*.45,ry+v*lev*S*.45,c)
      sx+=u*m;sy+=v*m;d+=m
     }
     sx/=2.7*lev;sy/=2.7*lev;d=src[i*4+c]-d/9
     xx+=sx*sx;yy+=sy*sy;xy+=sx*sy;xb+=sx*d;yb+=sy*d
   }
   let h=xx+yy+1800
   X[i]=clamp(xb/h,-.54,.54);Y[i]=clamp(yb/h,-.54,.54)
  }
  blur(X,lev>=2?4:2);blur(Y,lev>=2?4:2)
  for(let i=0;i<dx.length;i++){dx[i]+=X[i];dy[i]+=Y[i]}
 }
 blur(dx,2);blur(dy,2);return {dx,dy}
}
function rebuild(n,folder,amount,loops){
 const src=read('base/'+n).data,old=read('before/'+n).data
 const art=require('./'+n.toLowerCase()+'.cjs')
 render('svg/'+n,N,N,art.body,art.defs,2,'0 0 56 56')
 const prior=read('svg/'+n).data
 // Register each manually outlined feature against the quantized cartridge grid.
 const {dx,dy}=solve(src,prior)
 if(n==='Journal'){blur(dx,2);blur(dy,2)}
 const hd=f4(N),dest=create(224,224)
 for(let Y=0;Y<N;Y++)for(let X=0;X<N;X++){
  const u=(X+.5)/S-.5,v=(Y+.5)/S-.5,i=4*(Y*N+X)
  const x=X+S*cubic(dx,W,u,v),y=Y+S*cubic(dy,W,u,v)
  const ac=at(prior,N,x,y,3)/255
  for(let c=0;c<3;c++)hd[i+c]=ac*at(prior,N,x,y,c)+(1-ac)*((n==='Quetes'&&u>33)?[0,34,68][c]:34)
  hd[i+3]=old[4*((Y>>1)*224+(X>>1))+3]
 }
 // Reconstruct local shades from the 4-bit native palette using interpolated residuals.
 for(let it=0;it<loops;it++)for(let c=0;c<3;c++){
   const corr=f2()
   for(let y=0;y<W;y++)for(let x=0;x<W;x++){
    let i=y*W+x,t=0,a=0
    for(let j=0;j<S;j++)for(let k=0;k<S;k++){
      const p=4*((y*S+j)*N+x*S+k);t+=hd[p+c]*hd[p+3];a+=hd[p+3]
    }
    if(!a||!src[4*i+3])continue
    corr[i]=src[4*i+c]-t/a
   }
   if(it===0)blur(corr,1)
   for(let Y=0;Y<N;Y++)for(let X=0;X<N;X++){
    const u=(X+.5)/S-.5,v=(Y+.5)/S-.5,i=4*(Y*N+X)
    if(!hd[i+3])continue
    hd[i+c]=clamp(hd[i+c]+(it===0?.91:amount)*cubic(corr,W,u,v))
   }
 }
 // Make the internal outlines legible after the game's final resize. Leave the
 // silhouette, flat areas and the palette of the original gradients unchanged.
 const prev=hd.slice()
 for(let y=8;y<N-8;y++)for(let x=8;x<N-8;x++){
  let idx=(y*N+x)*4
  if(prev[idx+3]<255)continue
  let sum=[0,0,0],lo=[255,255,255],hi=[0,0,0],total=0
  for(let dy=-6;dy<=6;dy+=3)for(let dx=-6;dx<=6;dx+=3){
    let k=idx+4*(dy*N+dx)
    if(!prev[k+3])continue
    let weight=(9-Math.abs(dx))*(9-Math.abs(dy))
    for(let i=0;i<3;i++){sum[i]+=prev[k+i]*weight;lo[i]=Math.min(lo[i],prev[k+i]);hi[i]=Math.max(hi[i],prev[k+i])}
    total+=weight
  }
  for(let i=0;i<3;i++){
    let t=prev[idx+i],deviation=t-sum[i]/total,contrast=Math.min(1,(hi[i]-lo[i])/48)
    hd[idx+i]=clamp(t+deviation*.56*contrast,Math.max(0,lo[i]-3),Math.min(255,hi[i]+3))
  }
 }
 for(let y=0;y<224;y++)for(let x=0;x<224;x++){
  const k=4*(224*y+x),p=4*(2*N*y+2*x)
  for(let c=0;c<4;c++)dest.data[k+c]=Math.round((hd[p+c]+hd[p+c+4]+hd[p+c+4*N]+hd[p+c+4*N+4])*.25)
  assert.equal(dest.data[k+3],old[k+3])
  if(!old[k+3])dest.data.fill(0,k,k+4)
 }
 save(folder+'/'+n,dest)
}
if(require.main===module){
 let folder=process.argv[2]||'HD'
 fs.mkdirSync(folder,{recursive:true})
 for(let n of names)rebuild(n,folder,Number(process.argv[3]||.55),Number(process.argv[4]||2))
}
module.exports={rebuild}
