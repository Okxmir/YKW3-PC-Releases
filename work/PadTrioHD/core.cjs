const {fs,PNG,Resvg}=require('../ShortcutHD/Preview-5/hud.cjs')
const {zstdDecompressSync:unzip,crc32}=require("node:zlib")
const assert=require("node:assert/strict")
const path="D:/YoKaiWatch3-1080p/Test-HUD-HD/Assets/Languages/fr/"
const names=['Journal','Inventaire','Quetes'],cells=[4,3,0]
const read=n=>PNG.sync.read(fs.readFileSync(n+'.png'))
const save=(n,p)=>fs.writeFileSync(n+'.png',PNG.sync.write(p))
const create=(width,height)=>new PNG({width,height})
const base=(lg,num)=>read('../HUDPreview/PadSource/'+lg+'-local-00'+num)
function crop(p,x0,y0,w,h,s=1){
 const dst=create(w*s,h*s)
 for(let y=0;y<dst.height;y++)for(let x=0;x<dst.width;x++){
 let k=4*((y0+Math.floor(y/s))*p.width+x0+Math.floor(x/s))
 p.data.copy(dst.data,(y*dst.width+x)*4,k,k+4)
 }
 return dst
}
function rgb(im,x,y){return im.data.subarray(4*(y*im.width+x),4*(y*im.width+x+1)).toString("hex")}
function raw(){
 const file=fs.readFileSync(path+'Graphics.yhp'),buf=unzip(file.subarray(16))
 const n=file.readUInt32LE(8),r=file.readUInt32LE(12);let o=0,hashes={}
 for(let i=0;i<n;i++){
 let hash=buf.readBigUInt64LE(o).toString(16),[tw,th,fmt,k,x,y,w,h]=Array.from({length:8},(_,j)=>buf.readUInt16LE(o+8+j*2))
 let source=buf.subarray(o+r,o+r+4*w*h)
 assert.equal(crc32(source),buf.readUInt32LE(o+r-4))
 if(!hashes[hash])hashes[hash]=[tw,th,fmt,k,x,y,w,h,0]
 hashes[hash][8]++
 if(hash==='45beca816b589dd8' && y===0 && cells.includes(x/224)){
  const im=create(w,h)
  for(let u=0;u<w;u++)for(let v=0;v<h;v++)im.data.writeUInt32LE(source.readUInt32LE((u*h+v)*4),(v*w+u)*4)
  save('before/'+names[cells.indexOf(x/224)],im)
 }
 o+=r+4*w*h
 }
 console.log(n,o,buf.length,hashes)
}
if(require.main===module){
 for(let f of ['base','before','after','proof','svg'])fs.mkdirSync(f,{recursive:true})
 let page=create(168,56)
 for(let i=0;i<3;i++){
  const p=crop(base('fr',2),56*cells[i],0,56,56)
  save('base/'+names[i],p);PNG.bitblt(p,page,0,0,56,56,i*56,0)
 }
 save('base/native',page);save('proof/reference',crop(page,0,0,168,56,9))
 raw()
}
module.exports={fs,PNG,Resvg,read,save,create,crop,rgb,names,cells,base,path,assert}
