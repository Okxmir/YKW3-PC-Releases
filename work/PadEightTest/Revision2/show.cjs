const {fs,PNG,read,save,crop,create}=require('../base.cjs')
const {P,L,O,img,text,render}=require('../../PadTrioHD/draw.cjs')
const paper='bed2d2',divider='8ba6a9'
let s=P('M0 0H840V552H0Z',paper)+P('M0 0H840V52H0Z','142338')
for (let [i,t] of ['Références','Premier essai','Nouveau tracé SVG'].entries())s+=text(t,140+i*280,33,18,i===2?'86ffdf':'ffffff')
s+=L('M280 52V552M560 52V552M0 302H840',divider,1,.75)
let help=create(109,109)
PNG.bitblt(read('sn'),help,0,0,94,91,6,0)
PNG.bitblt(read('point'),help,0,0,30,17,52,88)
for(let y=31;y<38;y++)for(let x=6;x<10;x++)help.data.writeUInt32LE(0,(109*y+x)*4);save('help',crop(help,0,0,109,109,2))
s+=img('help',33,69,201,201)
s+=img('source',40,320,205,205)
for(const [i,n] of ['Aide','Medallium'].entries()){
 s+=img('../'+n+'-HD',308,65+i*250,224,224)+img(n+'-HD',588,65+i*250,224,224)
}
render('Comparaison',840,552,s,'',2)
if(fs.existsSync('../../PadEightV2/TestFR/pad.png')){
let out=create(480,480)
for(let [i,p] of ['../TestFR/pad','../../PadEightV2/TestFR/pad'].entries())PNG.bitblt(read(p),out,1640,238,240,480,240*i,0)
save('EnJeu',out)
}

