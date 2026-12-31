// Standalone icon proof. Reference coordinates from ep_bg01 (wheel and soul)
// and battle_blaster_d00 (needle), measured against mm_icon_fr's 48-pixel dial.
const {group,defs,mark,lettering}=require('./native_test.cjs')
const {fs,PNG,Resvg}=require('./hud.cjs')
const {native,hex}=require('./probe.cjs')
const {path,oval,line,rect}=require('./symbols.cjs')
const {measure}=require('./metric.cjs')
const color=(x,y)=>hex(native(1,x,y))
const d=defs+'<clipPath id="round"><circle cx="96" cy="96" r="96"/></clipPath>'+
'<linearGradient id="glass" x1="0" x2="0.84" y1="0.55" y2="0"><stop stop-color="#dfbb6a"/><stop offset=".46" stop-color="#bea24b"/><stop offset="1" stop-color="#c59229"/></linearGradient>'+
'<linearGradient id="edge" x1="0" x2=".95" y1="0" y2=".6"><stop stop-color="#ecddec"/><stop offset=".5" stop-color="#e0e3db"/><stop offset="1" stop-color="#abc2c4"/></linearGradient>'
function layer(x,y,scale,dx,dy,p){return '<g transform="translate('+x+' '+y+') scale('+scale+') translate('+(-dx)+' '+(-dy)+')">'+p+'</g>'}
const green=path('M3.3 45C4.8 23.8 21.7 5.3 42.1 5.3C49.2 5.3 52.9 9.2 52.9 15.3C52.9 21.7 47.8 23.8 41.8 23.8C22.5 23.8 13.2 27.1 3.3 45Z',color(22,10))
const blue=path('M47.4 3.9C70.3 4.1 89.2 23.6 89.2 42.4C89.2 49.6 85 53 79.4 53C73.5 53 70.7 49.5 70.7 43.1C70.7 23.4 64.7 13.9 47.4 3.9Z',color(30,17))
const violet=path('M90.2 48.4C88.1 70.7 70.9 87.6 51.2 88.1C45.2 88.1 41.7 83.8 41.7 79C41.7 73.1 45.4 70.5 52.4 70.5C69.8 70.5 82.4 66.6 90.2 48.4Z',color(26,22))
const rose=path('M45.7 90.1C24 88.8 5.8 71.8 5.8 52.4C5.8 45.9 9.3 41.5 15.9 41.5C21.7 41.5 23.6 45.6 23.6 52.8C23.6 70.9 29 81.9 45.7 90.1Z',color(17,17))
const white='fffef8',dark='271f25'
const needle=path('M121 54L115 43C112 38 106 29 104 26Q103 25 103 29C104 35 112 46 117 54Z',white,dark,1.65)
const soul=path('M155 16C150 13 147 16 145.8 21C144.2 28.1 145.4 33.3 139 37.2Q136 38.8 135 41.8C133.2 48.7 128 53.1 121 53.1C113.3 53.1 108 45.8 108 37C108 26.6 115.3 19.5 125 19.5C130.5 19.5 132.9 20.7 136.2 19.7C138.4 19 139.8 12.2 144.1 11.6Q151 10.1 155 16Z',white,dark,1.5)
const curl=path('M135 40.1C134 32.5 130.7 29.7 126.9 29.7C122.9 29.7 119.5 32.9 119.5 37.1C119.5 42.7 124.3 46.3 129.5 43.4C124.6 49.2 115.6 44.7 115.6 37.1C115.6 31.7 120.1 27.5 125.8 27.5C131.8 27.5 136 33.3 135 40.1Z','584e4c')
function icon(p){
 let [cx,cy,r,sc,x,y,hw,hx,hy]=p
 const shell=require('./align.cjs').arrange(1,require('./contours.json')[1])
 const anchor=shell.indexOf('fill="url(#gilt)"')
 if(anchor<0)throw Error('Missing watch bezel')
 let bg=shell.slice(0,shell.indexOf('</g>',anchor)+4)+oval(cx,cy,r,'@inner')
 bg+=layer(x,y,sc,46.6,46.6,'<g transform="rotate('+(p[9]||0)+' 46.6 46.6)">'+green+blue+violet+rose+'</g>')
 bg+=layer(cx,cy,.98,120.8,52.4,needle)
 bg+=layer(hx,hy,hw,126,37,'<g transform="rotate('+(p[10]||0)+' 126 37)">'+soul+curl+'</g>')
 return '<g stroke-linejoin="round" stroke-linecap="round"><g clip-path="url(#round)">'+bg+lettering(1)+'</g>'+mark(1)+'</g>'
}
const params=[96.5,67.5,36,.762125,95.75,68.625,.78125,96.8,69.525,2.5]
function svg(w,h,k,g){return '<svg xmlns="http://www.w3.org/2000/svg" width="'+w*k+'" height="'+h*k+'" viewBox="0 0 '+w+' '+h+'"><defs>'+d+'</defs>'+g+'</svg>'}
function render(s){return new Resvg(s,{font:{loadSystemFonts:false}}).render()}
function save(name,w,h,k,g){
 let s=svg(w,h,k,g)
 fs.writeFileSync(name+'.svg',s)
 fs.writeFileSync(name+'.png',render(s).asPng())
}
function publish(p){
 const fresh=icon(p)
 save('Revolutions',192,192,3,fresh)
 const bg=rect(0,0,667,386,0,'15242a')
 let g=bg
 for(let [i,[x,y]] of [[112,33],[292,33],[472,33],[202,213],[381,213]].entries())g+=layer(x,y,142/192,0,0,i===1?fresh:group(i))
 save('Raccourcis',667,386,2,g)
 save('Taille-jeu',667,386,1,g)
 const before=rect(0,0,468,242,0,'15242a')+rect(233.5,28,1,186,0,'43525b')+layer(21,25,1,0,0,group(1))+layer(255,25,1,0,0,fresh)
 save('Revolutions-avant-apres',468,242,2,before)
 const original=fs.readFileSync('../native-fr-256.png').toString('base64')
 const ori='<clipPath id="source"><circle cx="96" cy="96" r="96"/><circle cx="22" cy="38" r="18"/></clipPath><g clip-path="url(#source)"><image x="-384" y="-480" width="1024" height="1024" xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="data:image/png;base64,'+original+'"/></g>'
 save('Revolutions-comparaison',690,240,1.5,rect(0,0,690,240,0,'15242a')+layer(18,24,1,0,0,ori)+layer(249,24,1,0,0,group(1))+layer(480,24,1,0,0,fresh))
 const raw=f=>measure(render(svg(192,192,1,f)).pixels,192,1)
 console.log('before',raw(group(1)),'after',raw(fresh))
 const prep=s=>PNG.sync.read(fs.readFileSync(s+'.png')).data
 for(let [zoom,file] of [[1,'Taille-jeu'],[2,'Raccourcis']]){
 let a=prep('natif-'+zoom),b=prep(file),outside=0
 for(let u=0;u<a.length;u++)if(a[u]!==b[u]){
 const x=(u>>2)%(667*zoom), y=Math.floor((u>>2)/(667*zoom))
 if(x<292*zoom || x>=434*zoom || y<33*zoom || y>=175*zoom)outside++
 }
 console.log('outside',outside)
 if(outside)throw Error('non-local change')
 }
}
module.exports={icon,params,publish,render,svg}
if(require.main===module)publish(params)

