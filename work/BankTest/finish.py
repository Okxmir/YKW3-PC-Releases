from pathlib import Path
p=Path('shop.cpp')
s=p.read_text(encoding="utf-8").replace('RectF(float(x),float(y),float(w),float(h))','RectF(float(x)-(center?float(1300-w)*.5f:0.f),float(y),1300.f,float(h))').replace('bb.Width<=w-2','bb.Width<=w-6').replace('y+49,243,37,21','y+49,293,37,21')
s=s.replace('if(now>checkAt){checkAt=now+300;persist();}','if(now>checkAt){checkAt=now+125;persist();}').replace('if(delta){page=', 'if(delta){message.clear();page=').replace('tab=(n+3)%3;page=sel=0;', 'tab=(n+3)%3;page=sel=0;message.clear();')
p.write_text(s,encoding='utf-8')
p=Path('guest.inc')
s=p.read_text().replace('if(c->r[3]==2 && c->r[2]>0x08000000','if(target==0x53b558 && c->r[3]==2 && c->r[2]>0x08000000')
s=s.replace('if(pending.load(std::memory_order_relaxed)<0','if(pending.load()<0')
p.write_text(s)
p=Path('Launcher.cs')
s=p.read_text(encoding='utf8').replace('static void Main()','static void Main(string[] args)').replace('app.RedirectStandardError=true;', '''if(args.Length==1 && args[0]=="--check" && File.Exists(Path.Combine(here,"cmd")))
        app.EnvironmentVariables["YW2_CONTROL"]=here;
    app.RedirectStandardError=true;''')
p.write_text(s,encoding='utf8')

