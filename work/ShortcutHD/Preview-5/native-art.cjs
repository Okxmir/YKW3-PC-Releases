// Prototype only. Source coordinates are native mm_icon texels.
const {native,hex}=require('./probe.cjs')
const {path,oval,line,paint,rect}=require('./symbols.cjs')
const pick=(i,x,y)=>hex(native(i,x,y))
const radarAt=(x,y)=>pick(0,x,y)
const dpad=(i)=>{
 let dark=pick(i,5,8),s=oval(22,38,18,'ffffff')
 if(i===1)return s+line('M12.5 28.5L22 38L31.5 28.5M22 38V48',pick(1,5,10),3.7)
 if(i===2)return s+line('M13.5 29.5L30.5 46.5M13.5 46.5L30.5 29.5',pick(2,5,9),3.7)
 s+=path('M18 24H26Q28 24 28 26V32H34Q36 32 36 34V42Q36 44 34 44H28V50Q28 52 26 52H18Q16 52 16 50V44H10Q8 44 8 42V34Q8 32 10 32H16V26Q16 24 18 24Z',dark)
 if(i===0)s+=rect(20,28,4,4,.65,radarAt(5,7))
 if(i===3)s+=path('M10 32H16V44H10Q8 44 8 42V34Q8 32 10 32Z',pick(i,2,9))+rect(12,36,4,4,.65,pick(i,3,9))
 if(i===4)s+=path('M16 40H28V50Q28 52 26 52H18Q16 52 16 50Z',pick(i,5,10))+rect(20,44,4,4,.65,pick(i,5,11))
 return s
}
const ramp=(id,stops,xy='x1="0%" y1="0%" x2="0%" y2="100%"')=>'<linearGradient id="'+id+'" '+xy+'>'+stops.map(([offset,c])=>'<stop offset="'+offset+'%" stop-color="#'+c+'"/>').join('')+'</linearGradient>'
let defs=ramp('bevel',[[0,'e7e8eb'],[33,'d3d5d4'],[58,'a1a299'],[66,'c3c4c4'],[100,'d7d1d1']])+ramp('metal',[[0,pick(1,24,6)],[45,pick(1,32,12)],[56,'a69467'],[72,'c19d44'],[100,'c09139']])+ramp('rad',[[0,radarAt(38,12)],[32,radarAt(9,14)],[51,radarAt(39,22)],[77,radarAt(25,36)],[92,radarAt(25,38)],[100,radarAt(25,41)]])
+ ramp('outer',[[0,'f152b8'],[38,pick(1,7,17)],[68,pick(1,42,23)],[84,'fac1e5'],[92,pick(1,24,38)],[100,'f8d7f0']])
+ ramp('gilt',[[0,pick(1,22,6)],[35,pick(1,32,12)],[60,pick(1,33,20)],[100,pick(1,14,20)]],'x1="80%" y1="10%" x2="15%" y2="75%"')
+ ramp('inner',[[0,'242617'],[62,pick(1,26,18)],[100,'451941']])
+ ramp('blue',[[0,pick(4,13,8)],[31,pick(4,9,12)],[50,pick(4,6,22)],[82,pick(4,22,37)],[100,pick(4,24,40)]])
+ ramp('tube',[[0,pick(4,21,3)],[51,pick(4,19,10)],[98,pick(4,23,17)]])
+ ramp('pocket',[[0,pick(3,14,9)],[32,pick(3,13,12)],[43,pick(3,6,16)],[55,pick(3,6,22)],[85,pick(3,30,36)],[100,pick(3,20,41)]])
+ ramp('flash',[[0,pick(3,38,15)],[36,pick(3,42,22)],[71,'d8d1d1'],[81,pick(3,20,38)],[100,pick(3,20,38)]])
+ ramp('pad',[[0,pick(2,9,12)],[35,pick(2,7,15)],[53,pick(2,6,21)],[78,'df9bff'],[100,'f3b4ff']])
+ ramp('gold',[[0,pick(2,20,10)],[17,pick(2,22,13)],[43,pick(2,24,16)],[70,pick(2,22,23)],[100,pick(2,20,25)]])
const disc=(ink,gr,cy=88,r=80)=>oval(96,96,96,ink)+oval(96,cy,r,'@'+gr)
function radar(){
 const orange=radarAt(20,8),brown=radarAt(5,9)
 let s=disc(orange,'rad')
 // Outer orange arc, then the native tapered blue sliver and six insets.
 s+=path('M69 80C53 50 80 28 103 41L105 60L113 101C152 92 171 30 127 4L92 -3C48 0 29 52 59 89C64 96 76 90 69 80Z',orange)
 s+=path('M60.2 80Q49 59 56.9 38.1Q58 35.1 60.2 36L64.8 39.5Q65.7 40.2 64.9 41.8Q57.9 55 60.2 80Z',radarAt(14,11))
 const green=radarAt(22,5), yellow=radarAt(26,5)
 s+=path('M61 31.7Q66 24.7 74.2 19.8Q75.5 19 76 20L81 28.2Q81.7 29 80 30L71 36Q70 37 68 36Z M79.7 17.5Q86.5 12.6 95.1 12L95.1 27.1L86 28Q85 28 84.4 27Z',green)
 s+=path('M99.6 12Q110.5 12.6 118 16L109.5 28.3L100.3 27.6Z M123 20Q131 24 135.7 31.1L115 43Z',yellow)
 s+=path('M138 34Q144.3 42 144.3 54H113L114.4 47.8Z',radarAt(32,11))
 s+=path('M111 57.6H144.5Q144.2 68 138.9 77.5L111.1 64.2Z M108 65L137.5 80Q131 89 119 95L108 85Z',radarAt(32,15))
 s+=path('M89 53L121 6Q124 2 128.2 6Q132 8 130 12L106 56Z',brown)
 s+=line('M105.5 42L125 10',radarAt(26,10),5.6)
 s+=oval(98,56,13.8,'b35e0d',11.3)+oval(98,56,10,'d8cec4',7.9)+oval(98,56,5.4,'baafa9',6)+rect(96.4,52,3.2,7.2,1.6,'e3ded9')
 s+=oval(97.5,83,17.8,brown,18)+oval(97.5,82.5,14.4,'f7cba3',14.2)+oval(95,79.8,8.35,'d72d21')+oval(94,79.3,6.6,'0b0202')+oval(89.3,75.2,4.7,'edd0bd')
 return s
}
function revolutions(){
 let s=disc(pick(1,7,42),'outer')
 s+=path('M41 94Q29 88 35 60C36 32 66 8 96 9Q105 9 119 12Q133 15 145 15Q147 16 147 19C144 52 172 76 145 106L44 106Z','c61d85')
 s+=path('M70 20Q89 8 116 17L143 20L146 58Z','f5fff4')
 s+=oval(96,68,56.5,'b0a1a1')+oval(96,68,54,'@bevel')+oval(96,68,50,'@metal')+oval(96,68,48,'@gilt')
 s+=oval(96,69,37.7,'@inner')
 s+=path('M62 61Q71 39 94 37Q100 36 108 41L105 49C86 48 78 46 62 61Z',pick(1,22,10))
 s+=path('M116 47Q131 55 129 72Q121 78 115 73Q113 70 114 64Z',pick(1,30,17))
 s+=path('M62 64Q68 62 74 64C75 77 76 81 82 95Q63 86 62 64Z',pick(1,17,17))
 s+=path('M85 88C98 91 112 90 129 78Q116 101 91 105Z',pick(1,26,22))
 s+=path('M80 49Q84 47 89 48L85.7 55Z','fbfff3')
 s+=path('M103 42Q111 42 117 46L108 61L102 69Q100 82 90 81C76 80 76 57 90 56Q97 55 103 60L108 52L104 50Z','fffef6')
 s+=oval(91,67,5.1,'d8d0ca')+oval(92,69,3.8,'fffff6')
 return s
}
function pad(){
 let s=disc(pick(2,45,19),'pad')
 s+=rect(44,14,104,101,6,'6062a4')+rect(48,30,96,81,4,pick(2,12,16))+rect(56,32,80,80,4,pick(2,19,9))
 s+=rect(59,39,74,75,5,'@gold')+line('M65 41H127','fff0c1',2)+line('M61.5 47V43Q61.5 41 65 41M130.5 47V43Q130.5 41 127 41','ffffff',2.4)
 for(let x of [76,116]){
   s+=rect(x-10.6,63,21.2,19,4,'f9e360')+oval(x,72,8.6,'fffef2')+oval(x,72,4.5,pick(2,18,18))
 }
 s+=line('M70 86H122',pick(2,23,21),4.3)+rect(69,89,14,3.4,1.7,'fffbd8')
 for(let x of [52,112])s+=rect(x+3,8,20,6,3,'7770ab')+rect(x,16,28,4,2,pick(2,15,4))+rect(x-4,24,36,4,2,pick(2,16,6))
 s+=path('M72 12Q96 4 120 12L112 24H80Z',pick(2,23,4))
 return s
}
function pocket(){
 let rim=pick(3,4,37)
 let s=disc(rim,'pocket',84,79.5)
 s+='<clipPath id="mirror"><circle cx="96" cy="86" r="77.5"/></clipPath><g clip-path="url(#mirror)">'
 s+=path('M18 184L159 45L171 69L59 181Z','@flash')+path('M77 172L179 76L178 92L95 172Z','@flash')+line('M83 163L105 142','bfb8b8',2.5)+'</g>'
 s+=path('M56 11Q70 2 96 1Q120 2 136 12Q133 36 115 36Q102 36 96 24Q87 37 74 36Q58 35 56 11Z',rim)
 s+=path('M86 8Q85 23 76 28Q71 29 66 22Q78 23 81 8Z M106 8Q108 23 116 28Q121 29 126 22Q114 23 111 8Z',pick(3,20,5))
 return s
}
function bike(){
 let s=disc(pick(4,7,40),'blue')
 const edge=pick(4,23,8),deep=pick(4,14,22),rim=pick(4,13,12)
 s+=path('M56 52L75 11Q77 8 80 8H100Q105 8 103 20H130Q145 20 145 31Q143 38 135 41L134 55L116 85L78 91Z',deep,edge,4)
 s+=path('M85 60L124 63L122 79L111 79Q95 91 86 85Z',deep,edge,5)
 for(let x of [61,132]){
   s+=oval(x+5,73,25,deep)+oval(x,67,24.5,edge)+oval(x,67,21.6,rim)+oval(x,67,12,edge)+oval(x,67,9.3,'0f658b')
 }
 const frame='M60 67L79 14H98M72 36H115L132 66L96 70V62L74 36M96 62L119 31'
 s+=line(frame,edge,9)+line(frame,'@tube',5.9)+oval(96,70,7.4,pick(4,24,17))
 s+=rect(101,20,39,15,7,deep)+rect(104,24,32,8,4,rim)
 return s
}
module.exports={defs,mark:dpad,art:[radar,revolutions,pad,pocket,bike],path,oval,line,paint,rect}

