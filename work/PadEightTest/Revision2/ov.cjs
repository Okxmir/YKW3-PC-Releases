const {read,save,create,crop}=require('../base.cjs')
const a=read('../Aide-original'),b=read('Aide-large'),z=create(448,448)
for(let y=0;y<448;y++)for(let x=0;x<448;x++){
let i=4*(448*y+x),k=4*(56*(y>>3)+(x>>3))
let alpha=a.data[k+3]/255,beta=b.data[i+3]/255
for(let c=0;c<3;c++)z.data[i+c]=beta*b.data[i+c]*.88+(1-alpha)*(1-beta)*175+alpha*(1-beta)*[240,20,20][c]+(1-alpha)*beta*[0,20,66][c]
z.data[i+3]=255
}
save('overlay',z)
