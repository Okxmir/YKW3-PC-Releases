const {fs,PNG}=require('./hud.cjs')
for(let l of fs.readFileSync('tiles.txt','utf8').trim().split(/\r?\n/)){
 let [score,x,y,r,w,h,hash]=l.split(' ')
 if(+score>=55 && r>10 || /mm_icon\.xa/.test(l)){
 let data=fs.readFileSync(hash+'.tile')
 fs.writeFileSync(hash+'.png',PNG.sync.write({width:+w,height:+h,data}))
 }
}
