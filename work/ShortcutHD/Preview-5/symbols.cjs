// Grid matches 4x mm_icon cells, in UI coordinates.
const paint = (c)=> c==='none'?c:c.startsWith('@')?'url(#'+c.slice(1)+')':'#'+c
const path=(d,c='none',s='',w=0)=>'<path d="'+d+'" fill="'+paint(c)+'" '+(s?'stroke="'+paint(s)+'" stroke-width="'+w+'"':'')+'/>'
const line=(d,s,w)=>path(d,'none',s,w)
const oval=(x,y,r,c,ry=r)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+r+'" ry="'+ry+'" fill="'+paint(c)+'"/>'
function rect(x,y,w,h,r,c){return '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+paint(c)+'"/>'}
const grad=(id,...colors)=>'<linearGradient id="'+id+'" x1="0%" y1="0%" x2="0%" y2="100%">'+colors.map((c,i)=>'<stop offset="'+100*i/(colors.length-1)+'%" stop-color="#'+c+'"/>').join('')+'</linearGradient>'
let defs=grad('rad','ffcb12','ffd43c','ffdf70','fff0b3','fff0b3')+grad('revo','ef42ad','f479c7','f9afde','f6daf3','f6daf3')+grad('pad','9c46ef','b26afd','d697ff','e19ffa')+grad('pocket','3e3d54','4d4b62','888390','c0b7bc','e4dcdc')+grad('bike','8be6ff','9fedff','bcf3ff','e2fcff','e2fcff')+grad('gold','f6e8bc','efd97d','e9c256','e3b483')+grad('tab','a354ea','bd74ff')+grad('goldrim','b29635','d4b75b','e9d596')+grad('steel','5571a9','395a7d','4e608a')
const c0='ffffff'
function mark(i){
 const colors=['aa560f','af1d83','7836b1','64747b','036388'], c=colors[i],x=[22,21,21,22,22][i]
 let s=oval(x,37,18,c0)
 if(i===1)return s+line('M12 28L21 37L30 28 M21 37V47',c,3.1)
 if(i===2)return s+line('M12 28L30 46M30 28L12 46',c,3.1)
 s+=rect(x-14,31,28,12,4,c)+rect(x-6,23,12,28,4,c)
 if(i===0)s+=oval(x,26,1.7,'ffda66')
 if(i===3)s+=path('M10 34H14V40H10Z','ffe3a2','504022',1.8)
 if(i===4)s+=path('M19 44H25V49H19Z','fff0c8','313c36',1.7)
 return s
}
const base=(c,g,y=88)=>oval(96,96,96,c)+oval(96,y,80,'@'+g)
function radar(){
 let p=base('ff7e01','rad')
 p+=line('M64 85C36 53 55 6 96 6C150 6 166 62 122 90','ff8000',14)
 p+=path('M60 79Q49 63 53 47Q55 40 59 36Q61 34 64 36L68 39Q63 45 61 54Z','1eb3fa')
 p+=path('M60 30Q64 23 73 19L80 30L69 36Z','4ae331')
 p+=path('M77 17Q86 12 95 12L96 26Q91 26 86 28Z','4ce234')
 p+=path('M105 34H143V65H105Z','ff8000')+path('M100 12Q112 12 119 16L112 28L100 26Z M119 33L125 20Q132 23 136 29L122 42L116 39Z','ffe230')
 p+=path('M114 44L138 31Q146 41 146 54L112 54Z','f16a15')
 p+=path('M111 56L145 56Q145 67 139 75L112 62Z M110 65L137 79Q131 89 119 93L108 76Z','f01511')
 p+=line('M98 54L124 11','ae5a10',14)+line('M98 54L124 11','fff3df',6)
 p+=oval(98,56,14,'a85612',12)+oval(98,56,10,'d8d1c5',8)+oval(98,55,5,'b8c5d0')+line('M98 52V58','dadce1',2)
 p+=oval(97,82,18,'a6570e',18)+oval(97,82,14,'f0cfad')+oval(96,80,8.6,'ec0f0d')+oval(94,79,7,'190905')+oval(89.5,75,3.75,'fff6ec')
 return p
}
function revolutions(){
 let p=base('bf1b8a','revo')
 p+=path('M41 88C27 61 50 17 81 13C109 6 115 19 141 18Q145 19 144 25C143 40 158 54 150 83L146 102L52 104Z','fef7f7','c62689',4)
 p+=oval(96,70,55,'cdd8dd')+oval(96,71,51,'947334')+oval(96,71,48,'@goldrim')+oval(96,71,38,'282020')
 p+=path('M61 63Q66 40 95 37Q107 38 116 47Q102 51 84 47L88 52Q78 48 61 63Z','a4ee78')
 p+=path('M108 41Q133 50 130 72Q125 78 115 74Q112 70 115 60L113 52Z','76d8ff')
 p+=path('M62 65Q60 79 81 97Q82 91 79 85Q72 76 76 60Z','ff9bea')
 p+=path('M82 91Q106 95 129 77Q118 107 93 105Z','d553e2')
 p+=path('M79 50Q89 45 97 48Q106 51 118 46L105 68Q97 85 87 81C74 78 78 57 91 57Q97 56 104 60L109 52Q96 49 87 52L85 56Z','fffdf3')+oval(92,67,4.4,'ddd5cb')+oval(92.7,68.3,3,'f7f6ec')
 return p
}
function pad(){
 let p=base('7534b0','pad')
 p+=rect(43,15,106,108,8,'5b4b91')+rect(47,18,98,96,4,'@steel')+rect(55,35,82,82,4,'344c68')
 p+=rect(60,40,72,76,4,'@gold')+line('M64 42H128','fffce7',3)+line('M62 45V50M130 45V50','fff9e6',2.2)
 for(let x of [76,116]){
   p+=rect(x-10,63,20,20,4,'f9e360')+oval(x,72,8.6,'fffef2')+oval(x,72,4.4,'5e5c46')
 }
 p+=line('M69 86H121','8a6817',4)+rect(70,89,13,3,1.5,'fffbd8')
 for(let x of [50,111])p+=rect(x,10,31,5,2,'7789bb')+rect(x-2,16,34,4,1.5,'90a2c6')+rect(x-4,24,38,4,2,'899dc8')
 p+=path('M68 9H124L111 25H81Z','@tab','7553b1',1.5)
 return p
}
function pocket(){
 let p=base('cadddc','pocket',84)
 p+=path('M30 125L141 46Q151 56 154 71L65 154Q44 147 30 125Z','@mirrorFlash')+
 path('M82 164L157 89Q156 108 148 121L104 164Z','ecdfdf')
 p+=path('M56 11Q70 2 96 1Q120 2 135 12Q132 35 115 36Q102 36 96 23Q87 37 74 36Q58 35 56 11Z','cadddc')
 p+=path('M84 8Q84 22 75 28Q71 29 67 22Q78 23 81 8Z M108 8Q109 22 117 28Q122 28 125 22Q114 23 111 8Z','3e424b')
 return p
}
defs+=grad('mirrorFlash','878393','b4abba','ded5d5')
function bike(){
 let p=base('006986','bike')
 const edge='08547f', deep='006182',rim='71c5f6',tube='a6d4ff'
 p+=path('M60 54L78 11H101L104 19H130Q145 20 142 34L135 41L130 54L115 86L80 92Z',deep,edge,5)
 p+=path('M85 62L124 62L127 86L85 86Z',deep,edge,6)
 for(let x of [61,132]){
   p+=oval(x+3,72,27,deep)+oval(x,67,25,edge)+oval(x,67,21.5,rim)+oval(x,67,12,edge)+oval(x,67,9,'00658e')
 }
 let frame='M60 68L81 14H99M71 38H115L132 67L96 71V63L74 38M96 63L120 31'
 p+=line(frame,edge,10)+line(frame,tube,5.4)+oval(96,70,7,tube)
 p+=rect(103,23,35,12,6,edge)+rect(105,25,31,8,4,rim)
 return p
}
module.exports={defs,mark,art:[radar,revolutions,pad,pocket,bike],path,oval,line,paint,rect}
