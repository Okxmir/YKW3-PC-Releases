const {fs,PNG}=require('../ShortcutHD/Preview-5/hud.cjs')
const {deflateSync,inflateSync}=require('node:zlib')
const assert=require('node:assert/strict')
const side=192,langs=['fr','en','de','it','es']
let source='// Generated from the two revised controls and the approved cleaner.\n'
for(const lang of langs){
  const cells=[fs.readFileSync('../ShortcutTrial/'+lang+'.expected')]
  for(const name of ['search','cleaner','drill']){
    const dir=name==='cleaner'?'sprites':'revision'
    const image=PNG.sync.read(fs.readFileSync('../ShortcutHD/Wheel-3/'+dir+'/'+lang+'-'+name+'.png'))
    assert.equal(image.width,side);assert.equal(image.height,side)
    const raw=Buffer.alloc(side*side*4)
    for(let x=0;x<side;x++)for(let y=0;y<side;y++)raw.writeUInt32LE(image.data.readUInt32LE((y*side+x)*4),(x*side+y)*4)
    cells.push(raw)
    const z=deflateSync(raw,{level:9})
    assert.deepEqual(inflateSync(z),raw)
    source+='static constexpr unsigned char '+lang+name+'[]={\n'
    for(let k=0;k<z.length;k+=32)source+=z.subarray(k,k+32).join(',')+',\n'
    source+='};\n'
  }
  fs.writeFileSync(lang+'.expected',Buffer.concat(cells))
}
source+='struct Wheel {std::span<const unsigned char> search,cleaner,drill;};\ninline constexpr Wheel wheels[]={\n'
for(const p of langs)source+='{'+p+'search,'+p+'cleaner,'+p+'drill},\n'
fs.writeFileSync('wheel.inc',source+'};\nstatic_assert(std::size(wheels)==std::size(shortcuts::sheets));\n')

