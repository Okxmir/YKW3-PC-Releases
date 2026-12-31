const {fs,PNG,Resvg,xy,svg,put,rect,oval}=require('./source.cjs')
const {box}=require('./ref.cjs')
const {ref,names}=require('./languages.cjs')
const {art,defs}=require('./art.cjs')
const {layout,text}=require('./text.cjs')
const langs=Object.keys(names)
const fit=fs.existsSync('fit.json')?JSON.parse(fs.readFileSync('fit.json')):{}
function icon(lang,i){
 let t=fit[lang]?.[i]||layout(lang,i)
 return '<g stroke-linecap="round" stroke-linejoin="round">'+art(i)+text(i,t)+'</g>'
}
if(require.main===module){
 let all=rect(0,0,1000,600,0,'172238')
 for(const [k,lang] of langs.entries())for(let i=0;i<3;i++)all+=box(k*200+4,i*200+4,192,icon(lang,i))
 put('all',svg(1000,600,all,defs))
}
module.exports={icon,langs}
