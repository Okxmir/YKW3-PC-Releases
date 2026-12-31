const {fs,PNG,save,read,crop,create,rgb}=require('../base.cjs')
const ref=PNG.sync.read(fs.readFileSync('C:/ExampleUser/AppData/Local/Temp/reference-image.png'));console.log(ref.width,ref.height)
save('source',ref)
const zoom=crop(ref,0,0,ref.width,ref.height,5)
save('loupe',zoom)
let r=create(700,900)
for(let y=0;y<900;y++)for(let x=0;x<700;x++){
 let v=y/900,u=x/700,px=Math.floor(35+68*u+49*v+8*u*v),py=Math.floor(45-19*u+96*v-4*u*v)
 let i=4*(py*ref.width+px)
 ref.data.copy(r.data,4*(700*y+x),i,i+4)
}
save('cover',r)
for(let [x,y] of [[11,10],[34,42],[45,54],[70,55],[103,37],[100,69],[113,101],[98,120],[86,111],[101,137],[55,119],[102,153],[103,143],[70,34],[128,132],[84,29],[90,163],[89,177]])console.log(x,y,rgb(ref,x,y))
