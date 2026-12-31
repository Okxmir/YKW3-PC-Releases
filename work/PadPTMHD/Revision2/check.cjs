const {read}=require('../base.cjs')
const {error}=require('../../PadTrioHD/qa.cjs')
for(let n of process.argv.slice(2)){
let orig=read('../'+n+'-original')
for(let path of ['../','./']){
let p=read(path+n+'-HD')
console.log(n,path,error(orig,p))
}
}
