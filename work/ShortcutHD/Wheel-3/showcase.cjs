const {fs,PNG,Resvg,xy,svg,put,rect,col,path,oval,line}=require('./source.cjs')
const {clip,box}=require('./ref.cjs')
const {ref,names}=require('./languages.cjs')
const {art,defs}=require('./art.cjs')
const {icon,langs}=require('./icons.cjs')
const bg='172238'
let g=rect(0,0,1080,720,0,bg)
for(let i=0;i<3;i++)g+=box(360*i+12,12,336,ref('fr',i))+box(360*i+12,372,336,icon('fr',i))
put('Detail',svg(1080,720,g,defs))
