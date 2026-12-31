const {s,defs}=require('./bag.cjs')
const {P,L,O,G,group,img,text,render}=require('../PadTrioHD/draw.cjs')
const fond=(color)=>'<rect width="100%" height="100%" fill="#'+color+'"/>'
const header= fond('b0c8c8')+P('M0 0H920V54H0Z','172337')+L('M460 14V465','6d898e',1,.6)
render('Comparatif',920,480,header+text('Original pixelisé  ·  56 × 56',230,34,19,'f7faff')+text('Nouveau dessin HD  ·  224 × 224',690,34,19,'9af5d9')+img('Inventaire-pixels',6,49,448,448)+img('Inventaire-zoom',466,49,448,448),'',1)
const k=3.04,cx=100,cy=119,part='../PadTrioHD/'
const card=img(part+'before/part-272-160',cx-k*27.29,cy-k*27.29,k*57,k*57)+group('translate('+(cx-k*28)+' '+(cy-k*28)+') scale('+k+')',s)+img(part+'proof/Inventaire0',cx-31.46*k,138,k*64,k*32)+img(part+'before/part-1920-896',-16,9,96,96)
render('Apercu',207,241,fond('377f78')+card,defs,5)

