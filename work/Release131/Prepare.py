from pathlib import Path
src=Path('../Release130')
def edit(name,fn):
    s=(src/name).read_text(encoding="utf-8-sig")
    out=fn(s)
    assert s!=out
    Path(name).write_text(out,encoding='utf-8')
def setup(s):
    first=s.index("        // Decimal GB")
    last=s.index('        string disk=',first)
    s=s[:first]+'        var pack=new PackSpace(lang,n);\n'+s[last:]
    first=s.index("        space.Text=pack+")
    last=s.index('        settings.IsEnabled=',first)
    s=s[:first]+'''        space.Text=pack.Summary+"     ·     "+disk;
        workspaceHint.Text=pack.Details;
        space.ToolTip=workspaceHint.ToolTip=pack.Hint;

'''+s[last:]
    old='Trait(p);Section(p,"Graphics installed");Placer(p,Titre(Modes[profil.Mode],22),4);'
    assert s.count(old)==1
    return s.replace(old,'''Trait(p);Section(p,"Graphics installed");
        var pack=new PackSpace(profil.Selection,profil.Mode);
        var graphics= Titre(Modes[profil.Mode]+(profil.Mode==2?"":"   ·   "+pack.Summary),22);
        graphics.ToolTip=pack.Details+"\\n"+pack.Hint;
        Placer(p,graphics,4);''')
edit('Setup.cs',setup)
edit('Launcher.ps1',lambda s:s.replace('$refs+="/resource:$PSScriptRoot\\Engine.exe,PC.Game"',r'''$files+="$PSScriptRoot\Storage.cs"
$refs+="/resource:$PSScriptRoot\catalog.json,PC.Storage"
$refs+="/resource:$PSScriptRoot\Engine.exe,PC.Game"'''))

