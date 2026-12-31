const {fs,PNG,read,save,create,crop,rgb,names,cells,base,path,assert}=require('./core.cjs')
const {zstdDecompressSync:unzip,crc32}=require("node:zlib")
const file=fs.readFileSync(path+'Graphics.yhp'),buf=unzip(file.subarray(16))
const n=file.readUInt32LE(8),r=file.readUInt32LE(12);let o=0
const hash='a1d165d921807820',im=create(2048,1024)
for(let i=0;i<n;i++){
 let id=buf.readBigUInt64LE(o).toString(16),[tw,th,fmt,k,x,y,w,h]=Array.from({length:8},(_,j)=>buf.readUInt16LE(o+8+j*2))
 let source=buf.subarray(o+r,o+r+4*w*h)
 assert.equal(crc32(source),buf.readUInt32LE(o+r-4))
 if(id==='45beca816b589dd8'&& (y===896&&x===1920||w===224&&(x===224&&y===224||x===672&&y===448))||id==='d4be6f564e93da62'&&y===160){
  const piece=create(w,h)
  for(let u=0;u<w;u++)for(let v=0;v<h;v++)piece.data.writeUInt32LE(source.readUInt32LE((u*h+v)*4),(v*w+u)*4)
  save('before/part-'+x+'-'+y,piece)
 }
 if(id===hash){
  
  for(let u=0;u<w;u++)for(let v=0;v<h;v++)im.data.writeUInt32LE(source.readUInt32LE((u*h+v)*4),((v+y)*im.width+u+x)*4)
 }
 o+=r+4*w*h
}
save('before/Words',crop(im,0,0,768,512))

