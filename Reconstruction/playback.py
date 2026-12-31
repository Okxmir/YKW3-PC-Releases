"""Offline HTML copy of the report, with navigation and comparison of measurements."""
from pathlib import Path
from html import escape,unescape
import json,re,shutil,subprocess
from deliver import DIST,PROOF,ROOT,ecrire

SRC=ROOT/'Reconstruction'

def html_du_rapport():
    exe=shutil.which('pwsh')
    if not exe:raise RuntimeError('The layout of the report requires PowerShell 7')
    cmd="""$ErrorActionPreference='Stop' [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false) $m=ConvertFrom-Markdown -LiteralPath 'RAPPORT.md' [Console]::Write($m.Html)"""
    doc=subprocess.check_output([exe,'-NoProfile','-NonInteractive','-Command',cmd],cwd=SRC).decode('utf8')
    if '@@' in doc or doc.count('<table>')<7:raise ValueError('Incomplete report')
    without=re.sub(r'^<h1 [^>]+>[^<]*</h1>\s*<p><strong>[^<]*</strong></p>\s*','',doc,count=1)
    if without==doc or re.search(r'<(script|iframe|style|object|picture|link|form|base)\b',without,re.I):raise ValueError('Structure of report')
    for href in re.findall(r'href="([^"]+)"',without):
        ref=unescape(href)
        if ref.startswith('https://'):continue
        rel=ref.split('#',1)[0]
        if not rel or ':' in rel or chr(92) in rel:raise ValueError(href)
        path=DIST/'Documentation'/rel
        if not path.resolve().is_relative_to(DIST.resolve()) or not path.is_file():raise ValueError(href)
    return without.replace('<table>', '<div class="table" tabindex="0" role="region" aria-label="Tableau du rapport"><table>').replace('</table>', '</table></div>')

def nombre(n,d=0):
    return f'{n:,.{d}f}'.replace(',',' ').replace('.',',')

def valeurs(verification,observations):
    par_id={x['essai']:x['scenario'] for x in verification['resultats']}
    if set(par_id)!={m['essai'] for m in observations}:raise ValueError('Different paths')
    data=[]
    for scene,scenario,caption in [('exploration','route','En ville'),('loupe','battle-start','À la loupe'),('combat','battle-start','En combat')]:
        both=sorted((r for r in observations if par_id[r['essai']]==scenario),key=lambda d:bool(d['interpolation']))
        if [bool(r['interpolation']) for r in both]!=[False,True]:raise ValueError('Deux modes requis '+scene)
        modes=[]
        for r in both:
            numbers=r['presentation']['ecrans'][scene]
            if r['sha256_executable']!=verification['executable'] or not numbers or numbers['n']<10:raise ValueError(r['essai'])
            modes.append(dict(fps=numbers['changements_s'],p95=numbers['intervalle_ms']['p95'],
                              duree=numbers['duree_s'],n=numbers['n']))
        data.append(dict(scene=scene,nom=caption,modes=modes))
    return data

def graphique(data):
    tabs=[]
    for i,series in enumerate(data):
        rows=[]
        for idx,m in enumerate(series['modes']):
            color=' interpol' if idx else ''
            state='Avec interpolation' if idx else 'Rendu normal'
            width=min(100,100*m['fps']/60)
            rows.append(f"""<div class="gauge{color}">
                <div class="cap"><strong>{state}</strong><b>{nombre(m['fps'],2)}<small> / s</small></b></div>
                <div class="track"><div style="width:{width:.2f}%"></div></div>
                <div class="details">{nombre(m['n'])} intervalles sur {nombre(m['duree'],1)} s <span>95ᵉ centile <b>{nombre(m['p95'],2)} ms</b></span></div></div>""")
        tabs.append(f"""<section class="measure" id="mesure-{i}" aria-label="{escape(series['nom'])}"><h4>{escape(series['nom'])}</h4>
        {''.join(rows)}</section>""")
    return ''.join(tabs)

def main():
    report=html_du_rapport()
    def read(name):return json.loads((PROOF/(name+'.json')).read_text('utf8'))
    verification=read('verification')
    graph=graphique(valeurs(verification,read('mesures')))
    html=(SRC/'playback_report.html').read_text('utf8')
    sections=re.findall(r'<h2 id="([^"]+)">([^<]+)</h2>',report)
    if len(sections)!=6:raise ValueError(sections)
    titles=['Jeu Windows','Écran unique','Textures et lettres','Films et son','Essais en jeu','Limites et entretien']
    nav=[]
    for i,((anchor,title),label) in enumerate(zip(sections,titles,strict=True),1):
        if not re.fullmatch('[a-z0-9-]+',anchor):raise ValueError(anchor)
        nav.append(f'<a href="#{anchor}"><span>{i:02d}</span> {label}</a>')
        key=f'<h2 id="{anchor}">{title}</h2>'
        report=report.replace(key,f'<h2 id="{anchor}"><span>{i:02d}</span>{title}</h2>')
    tag='<p data-cadence></p>'
    intro='<h3 id="cadence-memoire-et-son">'
    if report.count(intro)!=1:raise ValueError('Cadence')
    pos=report.index('</p>',report.index(intro))+4
    section=html.split('<!--mesure-->')
    if len(section)!=3:raise ValueError('Gabarit')
    html=section[0]+section[2]
    report=report[:pos]+section[1].replace(tag,graph)+report[pos:]
    replacements={'NAV':''.join(nav),'ARTICLE':report,'SEANCES':nombre(len(verification['resultats'])),
                  'IMAGES':nombre(read('lecteur-textures')['textures']),'FILMS':nombre(read('films-jeu')['films']),
                  'MINUTES':nombre(verification['duree_essais_s']/60,1)}
    for k,value in replacements.items():
        key='@@'+k+'@@'
        if html.count(key)!=1:raise ValueError(k)
        html=html.replace(key,value)
    if '@@' in html or html.count('class="measure"')!=3:raise ValueError('Text not provided')
    ids=re.findall(r'\bid="([^"]+)"',html)
    if len(set(ids))!=len(ids) or set(re.findall(r'href="#([^"]+)"',html))-set(ids):
        raise ValueError('Document links')
    ecrire(DIST/'Documentation/RAPPORT.html',html)
    print('Reading report',len(html),'caractères,',len(sections),'chapitres et trois comparaisons de cadence')

if __name__=='__main__':main()
