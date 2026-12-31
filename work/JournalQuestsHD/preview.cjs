const {read,assert,crop}=require('./base.cjs')
const {error}=require('../PadTrioHD/qa.cjs')
const {P,L,group,img,text,render}=require('../PadTrioHD/draw.cjs')
const all=[require('./journal.cjs'),require('./quests.cjs')]
let cards='',defs=''
for(let [i,name] of ['Journal','Quetes'].entries()){
 let {s,defs:grad}=all[i],ref=read(name+'-original'),hd=read(name+'-HD')
 let [bias,mae,iou]=error(ref,hd)
 assert.equal(hd.width,224)
 assert.equal(hd.height,224)
 assert(+iou > .98)
 assert.deepEqual(read(name+'-pixels').data,crop(ref,0,0,56,56,8).data)
 console.log(name, '56 px original zoom and 224 px PNG OK, silhouette IoU',iou)
 const fond=(color)=>'<rect width="100%" height="100%" fill="#'+color+'"/>'
 const header=fond('b0c8c8')+P('M0 0H920V54H0Z','172337')+L('M460 14V465','6d898e',1,.6)
 render(name+'-Comparatif',920,480,header+text('Original pixelisé  ·  56 × 56',230,34,19,'f7faff')+text('Nouveau dessin HD  ·  224 × 224',690,34,19,'9af5d9')+img(name+'-pixels',6,49,448,448)+img(name+'-zoom',466,49,448,448),'',1)
 const k=3.04,cx=110+i*220,cy=112,part='../PadTrioHD/'
 const r=i?27.29:31.48,w=i?57:66
 cards+=img(part+'before/part-'+(i?272:0)+'-160',cx-k*r,cy-k*r,k*w,k*w)+group('translate('+(cx-k*28)+' '+(cy-k*28)+') scale('+k+')',s)+img(part+'proof/'+name+(i?0:1),cx-31.46*k,i?131:129,k*64,k*32)
 defs+=grad
}
render('Apercu',440,245,'<rect width="440" height="245" fill="#397f79"/>'+cards,defs,5)

