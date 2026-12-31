// 56 texels per menu entry, 4-bit components. The game swizzles Y bits first.
const {fs,PNG,Resvg}=require('../ShortcutHD/Preview-5/hud.cjs')
const assert=require('node:assert/strict')
const {base,crop,read,save,rgb,create}=require('../PadTrioHD/core.cjs')
function original(root){
 const row=fs.readFileSync(root+'/Index/textures.tsv','utf8').split(/\r?\n/).map(x=>x.split('\t')).find(a=>a[11]==='data/menu/mm_top_d00_fr.xa/002.xi'&&a[9]==='0')
 const f=fs.openSync(root+'/tiles.bin','r'),src=Buffer.alloc(+row[7])
 try{assert.equal(fs.readSync(f,src,0,src.length,+row[6]),src.length)}finally{fs.closeSync(f)}
 assert.equal(require('node:crypto').createHash('sha256').update(src).digest('hex'),'a8f94e540521a0fe566e5b225142560905137f979068edcebcccb5ff11cf6f69')
 for(const [name,cell] of [["Parametres",7],["Trophees",8],["Medailles",2]]){
 const orig=create(56,56)
 for(let j=0;j<56;j++)for(let u=0;u<56;u++){
  const x=u+cell%8*56,y=j+(cell>>3)*56
  const p=(y>>3)*512*8+(x>>3)*64 + (y&1)+2*(x&1)+2*(y&2)+4*(x&2)+4*(y&4)+8*(x&4)
  const v=src.readUInt16LE(2*p)
  for(let i=0;i<4;i++)orig.data[4*(56*j+u)+i]=17*((v>>(12-4*i))&15)
 }
 for(let lang of ['fr','en','it','de','es']){
  let atlas=base(lang,2)
  for(let [x,y] of [[56*(cell%8),56*(cell>>3)]])assert.deepEqual(orig.data,crop(atlas,x,y,56,56).data)
 }
 save(name+'-original',orig)
 save(name+'-pixels',crop(orig,0,0,56,56,8))
 let zoom=crop(orig,0,0,56,56,16)
 let body='<rect width="100%" height="100%" fill="#90aaaf"/><image width="896" height="896" href="data:image/png;base64,'+PNG.sync.write(zoom).toString('base64')+'"/>'
 for(let i=0;i<56;i+=2){
  body+='<path stroke="#bfffff" opacity=".23" stroke-width="'+(i%4?0.6:1)+'" d="M'+i*16+' 0v896M0 '+i*16+'h896"/>'
  body+='<g font-family="Arial" font-size="12" fill="#ecffff"><text x="'+i*16+'" y="14">'+i+'</text><text x="1" y="'+(i*16+12)+'">'+i+'</text><text x="'+i*16+'" y="790">'+i+'</text></g>'
 }
 fs.writeFileSync(name+'-repere.png',new Resvg('<svg xmlns="http://www.w3.org/2000/svg" width="896" height="896">'+body+'</svg>').render().asPng())
 console.log(name,'matches all 5 atlases')
 }
}
if(require.main===module)original(process.argv[2])
module.exports={fs,PNG,Resvg,assert,base,crop,read,save,create,rgb}




