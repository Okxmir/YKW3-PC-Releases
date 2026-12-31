const fs=require('node:fs'),z=require('node:zlib'),assert=require('node:assert/strict')
const {PNG}=require('../ShortcutHD/Preview-5/hud.cjs')
const exe=fs.readFileSync('FirstInstall/Engine.exe')
const pack=fs.readFileSync('wheel.inc','utf8')
for(const lang of ['fr','en','de','it','es']){
 for(const key of ['search','cleaner','drill']){
  const name=lang+key
  const p=pack.split(name+'[]={')[1].split('};')[0].trim().slice(0,-1).split(',').map(Number)
  const index=exe.indexOf(Buffer.from(p));assert(index>=0)
  const rgba=z.inflateSync(exe.subarray(index,index+p.length))
  const {data}=PNG.sync.read(fs.readFileSync('../ShortcutHD/Wheel-3/'+(key==='cleaner'?'sprites':'revision')+'/'+lang+'-'+key+'.png'))
  for(let n=0;n<192*192;n++)assert.equal(data.readUInt32LE(4*n),rgba.readUInt32LE(4*((n%192)*192+Math.floor(n/192))))
 }
 console.log(lang+' verified directly in packaged Engine.exe')
}
