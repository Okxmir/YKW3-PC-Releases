const {read,save,assert,crop,fs}=require('./base.cjs')
const {error}=require('../PadTrioHD/qa.cjs')
const {P,L,group,img,text,render}=require('../PadTrioHD/draw.cjs')
const all=[require('./param.cjs'),require('./troph.cjs'),require('./med.cjs')]
let cards='',defs=''
for(let [i,name] of ['Parametres','Trophees','Medailles'].entries()){
 let {s,defs:grad}=all[i],ref=read(name+'-original'),hd=read(name+'-HD')
 let [bias,mae,iou]=error(ref,hd)
 assert.equal(hd.width,224)
 assert.equal(hd.height,224)
 assert.deepEqual(read(name+'-pixels').data,crop(ref,0,0,56,56,8).data)
 console.log(name,bias,mae,iou)
 const fond=(color)=>'<rect width="100%" height="100%" fill="#'+color+'"/>'
 const header=fond('b0c8c8')+P('M0 0H920V54H0Z','172337')+L('M460 14V465','6d898e',1,.6)
 render(name+'-Comparatif',920,480,header+text('Original pixelisé  ·  56 × 56',230,34,19,'f7faff')+text('Nouveau dessin HD  ·  224 × 224',690,34,19,'9af5d9')+img(name+'-pixels',6,49,448,448)+img(name+'-zoom',466,49,448,448),'',1)
 const k=3.04,cx=124+i*220,cy=110,part='../PadTrioHD/before/'
 cards+=img(part+'part-272-160',cx-k*27.29,cy-k*27.29,k*57,k*57)+group('translate('+(cx-k*28)+' '+(cy-k*28)+') scale('+k+')',s)+img('texte-'+name,cx-31.46*k,129,k*64,k*32)
 defs+=grad
}
cards+=img('../PadTrioHD/before/part-1920-896',450,1,96,96)
render('Apercu',688,228,'<rect width="688" height="228" fill="#52958d"/>'+cards,defs,5)

