const {fs,base,read,assert}=require('../PadTrioHD/core.cjs')
const slots=new Map([[5,'PadEightTest/Revision2/Aide-HD'],[6,'PadEightTest/Revision2/Medallium-HD'],[0,'JournalQuestsHD/Quetes-HD'],[2,'PadPTMHD/Revision2/Medailles-HD'],[3,'InventoryHD/Inventaire-HD-v2'],[4,'JournalQuestsHD/Journal-HD'],[7,'PadPTMHD/Revision2/Parametres-HD'],[8,'PadPTMHD/Trophees-HD'],[9,'InventoryHD/Inventaire-HD-v2'],[19,'InventoryHD/Inventaire-HD-v2']])
const check=process.argv.includes('--verify')
for(const lang of ['en','fr','it','de','es']){
 const a=base(lang,2),output=Buffer.alloc(2048*1024*4)
 for(let y=0;y<1024;y++)for(let x=0;x<2048;x++)output.writeUInt32LE(a.data.readUInt32LE(4*(512*(y>>2)+(x>>2))),4*(1024*x+y))
 if(!check){fs.writeFileSync(lang+'.bin',output);continue}
 for(const [cell,file] of slots){
   const icon=read('../'+file)
   for(let j=0;j<224;j++)for(let i=0;i<224;i++)output.writeUInt32LE(icon.data.readUInt32LE(4*(224*j+i)),4*((224*Math.floor(cell/8)+j)+1024*(224*(cell%8)+i)))
 }
 assert(output.equals(fs.readFileSync(lang+'.after')),lang)
 console.log(lang,'OK: all 10 slots and untouched pixels')
}

