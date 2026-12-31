const glyphs=require('./glyphs.cjs')
const {path,rect,oval}=require('./source.cjs')
Object.assign(glyphs,{
 C:'M96 4Q100 5 99 10L95 27Q94 31 89 30C27 20 24 83 88 69Q95 67 96 73L100 90Q101 95 94 97C-30 123 -29 -18 96 4Z',
 S:'M95 4Q101 5 99 10L92 26Q91 30 83 29C60 25 48 31 68 41C131 74 85 109 10 98Q2 97 4 91L10 73Q12 69 20 70C43 75 55 69 34 58C-27 28 11 -10 95 4Z',
 F:'M1 7Q1 1 7 1H93Q100 1 99 7L97 22Q97 27 89 27H49V40H80Q85 40 85 46V60Q85 67 76 67H46V94Q46 99 39 99H8Q1 99 1 94Z',
 L:'M1 7Q1 1 7 1H37Q44 1 44 7V69H93Q100 69 99 75L97 94Q97 99 89 99H7Q1 99 1 94Z',
 A:'M1 93L29 7Q31 1 39 1H60Q68 1 70 7L99 93Q101 99 93 99H72Q66 99 64 94L61 84H38L35 95Q34 99 27 99H6Q0 99 1 93ZM42 61H57L49 35Z',
 B:'M1 6Q1 2 9 2C70 -5 109 6 86 43C116 64 102 105 13 99Q1 99 1 92ZM41 24V40C64 40 64 22 41 24ZM41 56V76C70 79 70 55 41 56Z',
 D:'M1 7Q1 2 9 2C133 -15 131 114 9 99Q1 99 1 94ZM40 27V73C74 73 74 26 40 27Z',
 g:'M90 1Q99 1 99 8V66Q99 105 20 99Q11 98 11 95L14 82Q15 79 24 80Q57 81 59 69C-14 76 -21 0 42 1ZM52 22C32 22 32 48 52 48C72 48 72 22 52 22Z',
 b:'M1 7Q1 1 8 1H33Q39 1 39 7V28C122 23 119 99 45 99H9Q1 99 1 93ZM39 52V76C68 78 68 50 39 52Z'
})
const labels={
 fr:[['Chercher',6.6,[16,39,62,81,100,119,143,166,181]],['Aspirateur',6.3,[11,34,50,70,83,98,118,132,150,170,184]],['Foreuse',6.7,[24,43,69,85,108,132,151,175]]],
 en:[['Search',7,[16,39,68,99,118,146,174]],['Cleaner',7,[16,46,59,84,110,139,164,181]],['Drill',7,[36,81,102,123,144,160]]],
 de:[['Suche',7,[16,44,80,112,148,177]],['Sauger',7,[20,43,72,103,129,156,176]],['Bohrer',7,[20,50,80,108,128,154,173]]],
 es:[['Lente',7,[24,50,84,119,144,173]],['Aspiradora',6,[17,40,53,72,81,92,111,128,148,158,177]],['Barrena',6.5,[17,47,72,89,106,129,154,178]]],
 it:[['Lente',7,[24,50,84,119,144,173]],['Aspirapolvere',5.7,[11,27,39,55,64,76,92,107,123,131,147,160,171,184]],['Trivella',6.5,[16,43,58,74,99,119,132,146,175]]]
}
const inks=['b91e85','053d12','073e5a']
function layout(lang,i){
 const [word,r,starts]=labels[lang][i]
 const bottom=i===1?(lang==='fr'?130:lang==='it'?132:134):135
 const top=i===1?(lang==='fr'?92:96):96
 const gap=word.length>10?1.75:word.length>7?2.1:3.3
 return {word,r,boxes:[...word].map((c,k)=>{
  let cap=/[A-Zhldb]/.test(c), tail=c==='p'||c==='g'
  let a=cap?top:(c==='i'?top-1:c==='t'?top+4:bottom-(word.length>8?25:27))
  if(word==='Lente'&&cap)a+=4
  if(word==='Aspirapolvere'&&c==='l')a=96
  let end=tail?bottom+11:bottom
  return [starts[k],a,starts[k+1]-starts[k]-(k<word.length-1?gap:0),end-a]
 })}
}
const elements={}
function letter(ch,x,y,w,h){
 const key=ch+'-'+[x,y,w,h].join()
 if(elements[key])return elements[key]
 const num=v=>Math.round(v*1000)/1000
 const d=glyphs[ch].replace(/(-?\d+) (-?\d+)/g,(_,a,b)=>' '+num(x+a*w/100)+' '+num(y+b*h/100)+' ').replace(/H(-?\d+)/g,(_,a)=>'H'+num(x+a*w/100)+' ').replace(/V(-?\d+)/g,(_,a)=>'V'+num(y+a*h/100)+' ')
 return elements[key]=[d.split('Z').slice(0,ch==='i'?2:1).join('Z')+'Z',d]
}
function text(i,{word,r,boxes}){
 const ink=inks[i]
 let out=rect(boxes[0][0]+10,112,boxes.at(-1)[0]-boxes[0][0]-7,12,3,ink),fg=''
 for(let [k,ch] of [...word].entries()){
   if(ch==='i'){
    let [x,y,w,h]=boxes[k]
    if(word==='Aspiradora'){x=71.5;w=6.7}
    const cx=x+w/2
    for(const border of [r,0]){
      const ink2=border?ink:'ffffff'
      let parts=oval(cx,y+.144*h,.47*w+border,ink2,.131*h+border)+rect(cx-.427*w-border,y+.36*h-border,.854*w+border*2,.63*h+border*2,1.3+border,ink2)
      if(border)out+=parts;else fg+=parts
    }
    continue
   }
   const [outline,d]=letter(ch,...boxes[k])
   out+=path(outline,ink,ink,2*r)
   fg+='<path d="'+d+'" fill="#fff" fill-rule="evenodd"/>'
 }
 return out+fg
}
module.exports={layout,labels,text}
