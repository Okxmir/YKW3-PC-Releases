const path=require('node:path')
const {fs,read,assert}=require('../PadTrioHD/core.cjs')
const {execFileSync}=require('node:child_process')
const kit=path.resolve('Fresh'),dest=path.resolve('FirstBuild')
fs.mkdirSync(dest)
const langs=['fr','en','es','de','it']
const cells={0:'JournalQuestsHD/Quetes-HD',2:'PadPTMHD/Revision2/Medailles-HD',3:'InventoryHD/Inventaire-HD-v2',4:'JournalQuestsHD/Journal-HD',5:'PadEightTest/Revision2/Aide-HD',6:'PadEightTest/Revision2/Medallium-HD',7:'PadPTMHD/Revision2/Parametres-HD',8:'PadPTMHD/Trophees-HD',9:'InventoryHD/Inventaire-HD-v2',19:'InventoryHD/Inventaire-HD-v2'}
const atlasId='45beca816b589dd8'
for(const lg of langs){
 const root=path.resolve('../SingleROM/Proof/'+lg)
 const records=fs.readFileSync(root+'/Index/textures.tsv','utf8').split(/\r?\n/).map(x=>x.split('\t')).filter(r=>r[9]=='0'&&r[10]=='yw_lg_'+lg+'.fa'&&r[11]=='data/menu/mm_top_d00_'+lg+'.xa/002.xi')
 assert.equal(records.length,1)
 assert.equal(require('./Fresh/Builder/layout.json').editions[lg].roles[atlasId],atlasId)
 let file=dest+'/'+lg+'.art'
 execFileSync(kit+'/Builder.exe',['--pad-icons',root+'/tiles.bin',records[0][6],file],{cwd:kit,windowsHide:true,timeout:30000})
 const art=fs.readFileSync(file),buf=Buffer.alloc(2048*1024*4)
 assert.equal(art.readUInt32LE(0),25)
 let off=4
 for(let i=0;i<25;i++){
  const [x,y,w,h]=[0,4,8,12].map(j=>art.readUInt32LE(off+j))
  assert.deepEqual([x,y,w,h],i<23?[224*(i%8),224*(i>>3),224,224]:[1792+128*(i-23),896,128,128])
  off+=16
  for(let u=0;u<w;u++)art.copy(buf,4*(1024*(x+u)+y),off+4*u*h,off+4*(u+1)*h)
  off+=4*w*h
 }
 assert.equal(off,art.length)
 fs.writeFileSync(dest+'/'+lg+'.bin',buf)
 console.log(lg,'25 generated records OK')
}
execFileSync(path.resolve('../PadEightV2/test.exe'),[],{cwd:dest,windowsHide:true,env:{...process.env,Path:kit+';'+process.env.Path}})
for(const lg of langs){
 let a=fs.readFileSync(dest+'/'+lg+'.bin')
 for(const [i,name] of Object.entries(cells)){
 const tile=read('../'+name)
 for(let x=0;x<224;x++)for(let y=0;y<224;y++)a.writeUInt32LE(tile.data.readUInt32LE(4*(y*224+x)),4*((x+224*(i%8))*1024+224*(i>>3)+y))
 }
 assert(a.equals(fs.readFileSync(dest+'/'+lg+'.after')))
 console.log(lg,'all 8 approved icons exact on fresh Pad, 10 slots, others unchanged')
}
