const {fs,PNG,xy}=require('./hud.cjs')
const grid=new PNG({width:5*384,height:384});for(let i=0;i<5;i++){
  const data=fs.readFileSync('../fr-'+(i?'144b14858c60b24a':'9d29518f002ec449')+'.rgba')
  for(let y=0;y<384;y++)for(let x=0;x<384;x++){let k=((xy[i][0]*4+(x>>1))*(i?1024:256)+xy[i][1]*4+(y>>1))*4;data.copy(grid.data,4*(y*1920+384*i+x),k,k+4)}
}fs.writeFileSync('source.png',PNG.sync.write(grid))
