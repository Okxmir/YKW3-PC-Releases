from pathlib import Path
p=Path('menus.py')
s=p.read_text()
a=s.index("    op(501,label")
b=s.index('   if j<len(lines)-1:mark',a)
s=s[:a]+"""jmp('zero'+str(row),2002) op(501,label+' × %d',R(2002),d=2003) jmp('set'+str(row)) mark('zero'+str(row)) op(100,label+' × 0',d=2003) mark('set'+str(row)) op(100,R(2003),j,d=2000) select(len(lines) for j,row in enumerate(lines): if j<len(lines)-1: op(130,R(2001),j) jmp(key+'next'+str(j),1001) if is instance(row,tuple):jmp(row[1]) else: query(200+ids[row]) jmp(key,2002) op(130,R(2002),1) jmp('full'+str(row),1001) op(100,'Stock out',d=2003) jmp('msg'+str(row)) mark('full'+str(row)) op(100,'Inventory full or object already received',d=2003) mark('msg'+str(row)) op(530.2,d=2000) op(100,R(2003),0,d=2000) op(100,'Back',1,d=2000) select(2) jmp(key)"""+s[b:]
s=s.replace("    jmp('zero'+str(row),2002)\n","")
s=s[:s.index("    jmp('set'")]+s[s.index('    op(100,R(2003),j'):]
p.write_text(s)

