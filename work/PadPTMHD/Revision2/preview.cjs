const {read,assert,crop}=require('../base.cjs')
const {error}=require('../../PadTrioHD/qa.cjs')
const {P,L,group,img,text,render}=require('../../PadTrioHD/draw.cjs')
const items=[require('./med.cjs'),require('./param.cjs')]
let defs='',row=''
for(const [i,name] of ['Medailles','Parametres'].entries()){
 const {s,defs:gradient}=items[i],base=read('../'+name+'-original'),v1=read('../'+name+'-HD'),v2=read(name+'-HD')
 assert.deepStrictEqual(read('../'+name+'-pixels').data,crop(base,0,0,56,56,8).data)
 assert.equal(v2.width,224);assert.equal(v2.height,224)
 const delta=p=>error(base,p)[1].slice(0,3).map(Number)
 console.log(name,delta(v1),delta(v2))
 assert(delta(v2).every((v,k)=>v<delta(v1)[k]))
 const back='<rect width="100%" height="100%" fill="#b0c8c8"/>'
 let comp=back+P('M0 0H1344V58H0Z','172337')
 for(const [j,label] of ['Original  ·  56 × 56','Premier essai HD','Correction HD  ·  224 × 224'].entries()){
   const x=j*448
   comp+=text(label,x+224,36,21,j===2?'9af5d9':'f7faff')
   if(j)comp+=L('M'+x+' 16V431','62798a',1,.6)
   comp+=img(['../'+name+'-pixels','../'+name+'-zoom',name+'-zoom'][j],x,39,448,448)
 }
 render(name+'-Comparatif',1344,456,comp,'',1)
 const cx=114+222*i,cy=109,k=3.04
 defs+=gradient
 row+=img('../../PadTrioHD/before/part-272-160',cx-k*27.29,cy-k*27.29,k*57,k*57)+group('translate('+(cx-k*28)+' '+(cy-k*28)+') scale('+k+')',s)+img('../texte-'+name,cx-31.46*k,128,k*64,k*32)
}
row+=img('../../PadTrioHD/before/part-1920-896',0,0,96,96)
render('Apercu',450,226,'<rect width="450" height="226" fill="#52958d"/>'+row,defs,4)

