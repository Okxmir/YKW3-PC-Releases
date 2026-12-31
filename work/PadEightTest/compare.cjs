const {P,L,img,text,render}=require('../PadTrioHD/draw.cjs')
const {crop,save,read,PNG,create,assert}=require('./base.cjs')
const names=['Aide','Medallium']
let body=P('M0 0H840V478H0Z','aec8ca')+P('M0 0H840V54H0Z','182536')
body+=text('Jeu original · 56 × 56',155,33,18)+text('Ancien rendu HD',420,33,18)+text('Nouveau tracé · 224 × 224',685,33,18,'89f4dd')
body+=L('M287.5 0V478M552.5 0V478M0 266H840','566c78',1,.4)
for(let i=0;i<2;i++){
const src=read(names[i]+'-original')
save(names[i]+'-compare',crop(src,0,0,56,56,4))
for(let [j,file] of [names[i]+'-compare','ref-'+(1120+i*224)+'-0',names[i]+'-HD'].entries())body+=img(file,43+265*j,48+212*i,224,224)
}
render('Comparatif',840,478,body,'',1)
if(require('fs').existsSync('TestFR/pad.png')){
const prev=read('../PadSixTest/TestFR/pad'),now=read('TestFR/pad')
assert.equal(now.width,1920)
let out=create(480,480)
for(let [j,a] of [prev,now].entries()) PNG.bitblt(a,out,1640,238,240,480,240*j,0)
save('TestFR/details',out)
}
