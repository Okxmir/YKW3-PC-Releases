const {fs,PNG,Resvg,xy,svg,put,rect}=require('./source.cjs')
const {clip,box}=require('./ref.cjs')
const names={fr:'144b14858c60b24a',en:'db1482cb57756bda',de:'b348df6650ab8e47',es:'833402ccee0d4d92',it:'113189156411ba86'}
let refs={}
for(let [lang,key] of Object.entries(names))refs[lang]=fs.readFileSync('../'+lang+'-'+key+'.png').toString('base64')
const ref=(lang,i)=>'<image x="'+(-4*xy[i][0])+'" y="'+(-4*xy[i][1])+'" width="1024" height="1024" href="data:image/png;base64,'+refs[lang]+'"/>'
if(require.main===module)put('original',svg(1000,600,rect(0,0,1000,600,0,'172238')+Object.keys(names).map((lang,k)=>xy.map((_,i)=>box(200*k+4,200*i+4,192,ref(lang,i))).join('')).join(''),clip))
module.exports={ref,names}
