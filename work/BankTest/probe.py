exec(open('counter.py').read().split('def mod')[0])
q=seq(raw('seq/prog_menu_00501.xq'))
for n in ['Common_SelectTalk_PadCsrMove','Common_SelectTalk_FadeEx','__Common_SelectTalk_SetOffAnm']:
 print(n)
 for i,(op,args) in enumerate(q[n]):
  if n=='Common_SelectTalk_FadeEx' and (i<58 or i>98):continue
  print(i,op,' '.join(('$' if t==4 else '')+str(x) for t,x in args))
