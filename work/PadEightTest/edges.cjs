let {read}=require('./base.cjs')
for(let n of ['Aide','Medallium']){
let im=read(n+'-original');let rows=[]
for(let y=0;y<56;y++){let s='',prev=0;for(let x=0;x<=56;x++){
let a=x<56?im.data[4*(56*y+x)+3]:0
if(prev<128&&a>=128)s+=' '+(x+(255-a-prev)/255).toFixed(1)+'-'
if(prev>=128&&a<128)s+=(x+(prev+a-255)/255).toFixed(1)
prev=a}if(s)rows.push(y+':'+s)}
console.log(n,rows.join(' / '))}
