const {fs,PNG,save,read,crop,create,rgb}=require('../base.cjs')
const help=read('atlas/mm_help_u00.xa-000.xi')
save('snake',crop(help,139,165,94,91,9))
save('dot',crop(help,115,100,30,17,9))
const d=read('atlas/dictionary_d00.xa-004.xi')
save('crest',crop(d,110,56,94,70,6))
const ref=read('source')
const grid=create(960,960)
for(let y=0;y<960;y++)for(let x=0;x<960;x++){
let i=4*(192*Math.floor(y/5)+Math.floor(x/5)),o=4*(y*960+x)
ref.data.copy(grid.data,o,i,i+4)
if(y%50===0||x%50===0)grid.data.writeUInt32LE(0x779ef4ff,o)
}
save('grid',grid)
