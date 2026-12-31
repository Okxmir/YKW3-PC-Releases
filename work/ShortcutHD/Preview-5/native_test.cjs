const {fs,PNG,Resvg,xy}=require('./hud.cjs')
const {defs,art,mark,paint,rect}=require('./native-art.cjs')
const glyphs={
R:'M2 96Q0 76 2 15Q2 3 12 2C70 -9 114 15 89 59Q85 63 81 65L99 89Q103 96 96 98L72 99Q67 100 64 96L43 76L40 95Q40 100 34 100L8 100Q3 100 2 96ZM41 27V55C65 56 66 25 41 27Z',
a:'M90 3Q100 4 99 15V83Q99 100 86 100H45C-14 100 -13 1 43 1ZM53 35C34 35 33 67 53 67C72 67 72 35 53 35Z',
d:'M69 3Q76 -1 94 2Q99 3 99 13V89Q99 99 88 99H47C-14 99 -12 32 45 32H61L62 13Q63 7 69 3ZM51 54C30 54 32 77 51 77C70 77 70 54 51 54Z',
r:'M0 22Q1 4 19 3L89 2Q101 3 99 12L96 26Q93 32 73 35L59 41V92Q59 99 49 99H11Q1 99 1 90Z',
Y:'M3 19Q-1 14 4 9L22 1Q27 -1 31 4L50 31L71 3Q75 -1 80 1L98 10Q102 12 98 18L67 65L67 94Q67 99 61 99H39Q33 99 33 94V65Z',
o:'M50 0C117 0 116 100 50 100C-17 100 -16 0 50 0ZM50 30C27 30 27 70 50 70C74 70 73 30 50 30Z',
k:'M1 7Q1 0 8 0H31Q39 0 39 7V45L65 32Q71 29 77 34L92 45Q96 49 92 53L74 65L99 85Q102 88 96 92L79 99Q73 102 66 98L39 84V94Q39 99 33 99H8Q1 99 1 94Z',
i:'M49 1C110 1 110 29 49 29C-13 29 -15 1 49 1ZM9 41Q9 35 24 35H80Q94 35 94 42V93Q94 99 78 99H23Q9 99 9 92Z',
'-':'M8 5H92Q100 5 100 24V76Q100 95 92 95H8Q0 95 0 76V24Q0 5 8 5Z',
P:'M1 93L1 11Q1 3 11 2C64 -6 99 10 99 38C99 61 73 75 40 74V94Q40 100 32 100H8Q1 100 1 93ZM40 26V50C67 54 67 22 40 26Z',
é:'M24 18L67 1Q72 -1 78 1L90 9Q95 13 89 15L33 25Q25 27 21 24L19 22Q17 20 24 18Z M37 67Q41 81 75 73Q83 70 86 76L91 87Q93 94 78 97C-10 118 -36 32 51 31C89 31 101 49 99 63Q99 66 95 66ZM38 56L64 55C64 44 39 43 38 56Z',
e:'M38 57C43 73 64 73 80 65Q86 61 90 69L96 84Q98 90 92 93C48 114 1 92 1 50C0 -10 103 -22 99 49Q99 54 94 54ZM36 42L66 41C63 23 39 24 36 42Z',
v:'M2 10Q0 3 7 3L34 2Q39 2 40 8L51 53L64 7Q65 1 71 1L94 3Q101 4 99 11L70 93Q68 99 62 99H39Q33 99 31 93Z',
l:'M7 6Q7 0 25 0H79Q95 0 95 6V94Q95 99 80 99H24Q7 99 7 94Z',
u:'M0 7Q0 0 8 0H31Q38 0 38 7V56Q38 71 51 71Q63 71 63 56V7Q63 0 70 0H94Q100 0 100 7V93Q100 99 93 99H40Q0 99 0 61Z',
t:'M22 4Q22 0 31 0H61Q69 0 69 5V24H90Q99 24 99 29V43Q99 48 89 48H69V66Q69 78 87 78Q99 78 99 83V95Q99 100 87 100Q22 100 22 66V48H8Q0 48 0 43V29Q0 24 8 24H22Z',
n:'M0 9Q0 1 7 1H52Q99 1 99 48V94Q99 100 91 100H68Q61 100 61 94V51Q61 34 50 34Q38 34 38 48V94Q38 100 31 100H7Q0 100 0 94Z',
s:'M89 3Q97 4 95 11L89 25Q87 30 80 29C57 24 50 32 65 39C133 68 90 109 11 97Q3 96 5 88L12 72Q13 68 21 70C44 77 54 68 38 61C-32 31 10 -9 89 3Z',
T:'M1 7Q1 1 8 1H93Q99 1 99 7V22Q99 29 92 29H71V95Q71 99 65 99H35Q29 99 29 95V29H8Q1 29 1 22Z',
m:'M1 8Q1 1 7 1H68Q100 1 100 46V94Q100 99 95 99H79Q73 99 73 94V47Q73 35 67 35Q62 35 62 47V94Q62 99 57 99H42Q37 99 37 94V47Q37 35 32 35Q26 35 26 47V94Q26 99 21 99H6Q1 99 1 94Z',
p:'M1 5Q1 1 10 1H55C113 1 109 72 49 72H39V95Q39 99 31 99H8Q1 99 1 94ZM40 24V50Q62 51 62 36Q62 22 40 24Z',
c:'M87 3Q99 5 98 11L93 30Q92 37 84 34C31 20 24 79 82 66Q90 62 92 70L99 89Q100 94 92 96C36 113 1 85 1 51C1 14 41 -8 87 3Z',
h:'M1 6Q1 1 7 1H31Q38 1 38 6V29H55Q99 29 99 65V94Q99 100 91 100H68Q61 100 61 94V68Q61 53 50 53Q38 53 38 64V94Q38 100 31 100H7Q1 100 1 94Z',
V:'M1 14Q-1 9 4 7L24 0Q29 -1 31 4L51 58L72 3Q74 -1 79 1L98 7Q102 9 99 15L67 95Q65 99 59 99H40Q34 99 32 94Z'
}
const data=[
['Radar','ab560e',7.4,[[28,96,28,37],[59,108,26,24],[88,96,28,36],[120,108,27,24],[152,108,16,25]]],
['Révolutions','b01579',5.3,[[13,96,20,39],[35,96,15,40],[52,108,17,26],[70,108,16,29],[88,96,8,40],[98,108,15,27],[115,101,10,34],[127,96,8,40],[137.5,108,14,28],[153,108,16,27],[171,108,14,28]]],
['Yo-kaiPad','7434ad',6.8,[[12,104,35,36],[47,112,26,28],[79,124,16,4],[100,104,28,36],[131,112,28,25],[164,104,13,35],[48,144,31,32],[82,152,29,24],[115,140,29,36]]],
['Télémirdepoche','687979',5.7,[[36,60,21,34],[57,60,19,36],[78,60,8,35],[88,60,16,36],[106,72,24,24],[132,60,9,35],[144,72,13,24],[14,99,23,34],[40,108,18,26],[70,108,21,34],[93,108,19,25],[115,108,17,25],[135,100,18,33],[155,108,19,26]]],
['Vélo','086583',6.5,[[32,96,45,37],[77,97,29,39],[96+16,95,13,40],[130,108,29,29]]]
]
const fit=require('./fit-fast.json')
for(let i=0;i<5;i++)data[i]=fit[i].text;data[1][3][10][0]-=.75;data[1][2]=6.5;data[4][3][1][0]+=.5;data[4][2]=7.3;data[3][2]=6.8;data[3][3][9][0]+=1;data[3][3][9][2]-=.75;data[3][3][8][2]+=.5
function lettering(i){
 let [name,c,w,boxes]=data[i]
 let out=i===2?rect(37,124,116,25,11,c)+rect(78,116,22,18,4,c)+rect(43,130,38,19,7,c):i===3?rect(30,90,126,21,6,c)+rect(49,102,30,26,6,c):i===1?rect(22,102,146,17,5,c):i===4?rect(45,95,77,22,5,c):'',fg=''
 for(let [k,ch] of Array.from(name).entries()){
   const [x,y,a,b]=boxes[k]
   const d=glyphs[ch].replace(/(-?\d+) (-?\d+)/g,(_,u,v)=>' '+(+u*a/100+x)+' '+(+v*b/100+y)+' ').replace(/H(-?\d+)/g,(_,u)=>'H'+(+u*a/100+x)+' ').replace(/V(-?\d+)/g,(_,u)=>'V'+(+u*b/100+y)+' ')
   const tag='<path fill-rule="evenodd" d="'+d+'" '
   out+='<path d="'+d.split('Z').slice(0,ch==='é'||ch==='i'?2:1).join('Z')+'Z" '+'fill="#'+c+'" stroke="#'+c+'" stroke-width="'+w*2+'"/>'
   fg+=tag+'fill="white"/>'
 }
 return out+fg
}
function group(i){return '<g stroke-linejoin="round" stroke-linecap="round"><g clip-path="url(#round)">'+require('./align.cjs').arrange(i,require('./contours.json')[i])+'</g>'+'<g clip-path="url(#round)">'+lettering(i)+'</g>'+mark(i)+'</g>'}
function plate(w,h,g,name,k=1){
 const svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+w*k+'" height="'+h*k+'" viewBox="0 0 '+w+' '+h+'"><defs>'+defs+'<clipPath id="round"><circle cx="96" cy="96" r="96"/></clipPath></defs>'+g+'</svg>'
 fs.writeFileSync(name+'.svg',svg)
 fs.writeFileSync(name+'.png',new Resvg(svg,{font:{loadSystemFonts:false}}).render().asPng())
}
function row(k){let g=rect(0,0,667,386,0,'15242a')
 for(let [i,[x,y]] of [[112,33],[292,33],[472,33],[202,213],[381,213]].entries())g+='<g transform="translate('+x+' '+y+') scale('+142/192+')">'+group(i)+'</g>'
 plate(667,386,g,'natif-'+k,k)
}
module.exports={data,group,art,defs,mark,lettering};if(require.main===module){row(2);row(1)
for(let i=0;i<5;i++)plate(192,192,group(i),'cell'+i,3)
function compare(native){
  let g=rect(0,0,1120,380,0,'15242a')+rect(559.5,0,1,380,0,'34464d')
  for(let i=0;i<5;i++){
    const [u,v]=xy[i],x=[32,210,388,121,299][i],y=i<3?30:208
    const name=native?'native-fr-'+(i?256:64):'fr-'+(i?'144b14858c60b24a':'9d29518f002ec449')
    const img=fs.readFileSync('../'+name+'.png').toString('base64')
    const side=(i?256:64),k=142/48
    g+='<g transform="translate('+x+' '+y+') scale('+142/192+')"><clipPath id="crop'+i+'"><circle cx="96" cy="96" r="96"/><circle cx="21" cy="37" r="18"/></clipPath><g clip-path="url(#crop'+i+')"><image x="'+(-4*u)+'" y="'+(-4*v)+'" width="'+4*side+'" height="'+4*side+'" xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="data:image/png;base64,'+img+'"/></g></g>'
    g+='<g transform="translate('+(x+560)+' '+y+') scale('+142/192+')">'+group(i)+'</g>'
  }
  plate(1120,380,g,native?'natif-comparatif':'natif-comparatif-HD')
}
compare(true);compare(false)}

