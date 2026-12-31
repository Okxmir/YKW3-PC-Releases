from pathlib import Path
p=Path('shop.cpp')
s=p.read_text(encoding="utf-8")
s=s.replace('static void filter(int n){','''static int paired[175];
static int stock(int i){
    int n=int(list[i].stock)-used[i];
    int q=paired[i];
    return n+((!tab && q>=0)?int(list[q].stock)-used[q]:0);
}
static void filter(int n){''')
s=s.replace('for(int i=0;i<175;i++)if(!tab||list[i].source==tab-1)rows.push_back(i);','''for(int i=0;i<175;i++){
    paired[i]=-1;
    if(!tab && i+1<175 && list[i].id==list[i+1].id && list[i].quantity==list[i+1].quantity){
        paired[i]=i+1;rows.push_back(i);++i;paired[i]=-1;continue;
    }
    if(!tab||int(list[i].source)==tab-1)rows.push_back(i);
 }''')
s=s.replace('if(used[n]>=int(list[n].stock))','if(!tab && paired[n]>=0 && used[n]>=int(list[n].stock))n=paired[n];\n    if(used[n]>=int(list[n].stock))')
s=s.replace('int left=int(it.stock)-used[idx];','int left=stock(idx);')
s=s.replace('wstring src=it.source?', 'wstring src=(!tab&&paired[idx]>=0)?L"QR code + mot de passe":it.source?')
s=s.replace('Point(120,720)','Point(0,720)').replace('L"Restant"','L"Stock"')
s=s.replace('if(panel==0 && hot && field && now>quiet)panel=1;','if(panel==0 && hot && field && now>quiet)panel=1;\n if(panel==1&&!field && waiting==-1 && now-opened>450){panel=0;quiet=now+200;}')
s=s.replace('if(take){','if(take){')
s=s.replace('waiting=n;dirty=true;', 'persist();waiting=n;dirty=true;')
p.write_text(s,encoding='utf-8')
p=Path('guest.inc');s=p.read_text(encoding='utf-8')
s=s.replace('static bool event',Path('check.inc').read_text()+'static bool event').replace('auto fits=','int before=quantity(*c,g);\n    auto fits=').replace('    inside=false;', '    LOG("banque: verification avant=%d apres=%d",before,quantity(*c,g));\n    inside=false;')
p.write_text(s,encoding='utf-8')

