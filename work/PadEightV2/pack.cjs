const {fs,PNG,read,base,crop,assert}=require('../PadTrioHD/core.cjs')
const {deflateSync,inflateSync}=require('node:zlib')
const entries=[
  ['Aide','PadEightTest/Revision2/Aide-HD',[5]],
  ['Medallium','PadEightTest/Revision2/Medallium-HD',[6]],
  ['Quetes','JournalQuestsHD/Quetes-HD',[0]],
  ['Medailles','PadPTMHD/Revision2/Medailles-HD',[2]],
  ['Inventaire','InventoryHD/Inventaire-HD-v2',[3,9,19]],
  ['Journal','JournalQuestsHD/Journal-HD',[4]],
  ['Parametres','PadPTMHD/Revision2/Parametres-HD',[7]],
  ['Trophees','PadPTMHD/Trophees-HD',[8]]
]
const atlas=base('fr',2), cells=Array.from({length:23},(_,i)=>crop(atlas,56*(i%8),56*(i>>3),56,56).data)
for(const lang of ['fr','en','it','es','de'])assert.deepStrictEqual(base(lang,2).data,atlas.data)
const data=[], slots=[]
for(const [id,path,expected] of entries){
 const tile=read('../'+path)
 assert.equal(tile.width,224);assert.equal(tile.height,224)
 const native=read('../'+path.replace(/-HD(-v2)?$/,'-original').replace('/Revision2/','/'))
 assert.deepStrictEqual(cells.flatMap((c,i)=>native.data.equals(c)?[i]:[]),expected)
 for (const index of expected) slots.push([index,data.length])
 const raw=Buffer.alloc(224*224*4)
 for(let y=0;y<224;y++)for(let x=0;x<224;x++)
    raw.writeUInt32LE(tile.data.readUInt32LE(4*(y*224+x)),4*(x*224+y))
 data.push(raw)
 console.log(id,expected)
}
const pixels=Buffer.concat(data),packed=deflateSync(pixels,{level:9})
assert.deepStrictEqual(inflateSync(packed),pixels)
const lines=['// Eight icons shared by all five editions.','constexpr Slot slots[]={'+slots.map(s=>'{'+s.join(',')+'}').join(',')+'};','constexpr unsigned char packed[]={']
for(let at=0;at<packed.length;at+=32)lines.push(packed.subarray(at,at+32).join(',')+',')
fs.writeFileSync('pad_eight.inc',lines.join('\n')+'\n};\n')


