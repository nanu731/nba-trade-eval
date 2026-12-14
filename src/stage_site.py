"""Prepare a private Astro build against a pinned NSL checkout. No deployment."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
SITE = Path(os.environ.get('NSL_SITE','~/Documents/GitHub/portfolio')).expanduser()
REVISION = 'f2fbf7e32a417b83193f42cac0e91c51375a075a'
SLUG = 'nba-trade-lab'
LINK = 'https://www.nslanalytics.com/projects/'+SLUG+'/'
DESC = 'Compare projected NBA rotations and player destinations using historical team ratings.'


def sha(value):
    return hashlib.sha256(value).hexdigest()


def csp(code):
    return 'sha256-'+base64.b64encode(hashlib.sha256(code.encode()).digest()).decode()


def prepare(source):
    style = source.split('<style>')[1].split('</style>')[0]
    # Isolate standalone styles from the portfolio navigation, shell and footer.
    style = style.replace(':root{',':scope{').replace('body{',':scope{')
    style = re.sub(r'\bheader\b','.trade-nav',style)
    fonts = ''.join(f'@font-face{{font-family:"{name}";src:url("/projects/tennis-shots-and-errors/assets/{file}.woff2");font-display:swap;font-weight:100 900}}'
                   for name,file in [('Fraunces','fraunces'),('Source Serif 4','serif'),('IBM Plex Mono','mono')])
    style = 'body{margin:0;background:#f2e9ce}'+fonts+'@scope (.trade-lab){'+style+'}'
    script = source.split('<script>')[1].split('</script>')[0]
    nav = source.split('<header>')[1].split('</header>')[0]
    nav = nav[nav.index('<nav'):nav.index('</nav>')+6]
    body = source.split('<main id="main" tabindex="-1">')[1].split('<footer>')[0]
    # PreparedProject.astro replaces the placeholder header and footer.
    body = ('<header></header><div class="trade-lab"><div class="trade-nav"><div class="wrap">'+
            nav+'</div></div><main id="main-content" tabindex="-1">'+body+
            '</main></div><footer></footer><script>'+script+'</script>')
    head = ('<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+
            '<title>NBA Trade Lab · NSL Analytics</title><meta name="description" content="'+DESC+'">'+
            '<link rel="canonical" href="'+LINK+'"><style>'+style+'</style>')
    return dict(kind='trade',slug=SLUG,title='NBA Trade Lab',description=DESC,head=head,body=body,
                bodyClass='trade-page',scriptHashes=[csp(script)],styleHashes=[csp(style)])


def stage():
    target=Path(tempfile.mkdtemp(prefix='nsl-trade-'))
    print('Staging in',target,flush=True)
    with tempfile.TemporaryFile() as fh:
        subprocess.run(['git','-C',str(SITE),'archive',REVISION],check=True,stdout=fh)
        fh.seek(0)
        subprocess.run(['tar','-xf','-','-C',str(target)],check=True,stdin=fh)
    subprocess.run(['npm','ci','--offline','--ignore-scripts','--no-audit','--no-fund'],cwd=target,check=True)
    # Only the isolated preview uses local CSS fonts. The native font loader
    # starts an HTTP server even for local files, unavailable in restricted builds.
    config=target/'astro.config.mjs'
    cfg=config.read_text()
    config.write_text(cfg.split('\n\tfonts: [')[0]+'\n});\n')
    head=target/'src/components/BaseHead.astro'
    head.write_text(re.sub('<Font [^>]*?/>','',head.read_text()))
    style=target/'src/styles/global.css'
    css=':root{--font-fraunces:Fraunces;--font-serif:"Source Serif 4";--font-mono:"IBM Plex Mono"}'
    for family,name in [('Source Serif 4','serif'),('IBM Plex Mono','mono'),('Fraunces','fraunces')]:
        css+='@font-face{font-family:"'+family+'";src:url("/projects/tennis-shots-and-errors/assets/'+name+'.woff2");font-display:swap;font-weight:100 900}'
    style.write_text(style.read_text()+'\n'+css+'\n')
    source=(ROOT/'TradeLab.html').read_bytes()
    page=prepare(source.decode())
    folder=target/'src/prepared-projects'
    path=folder/(SLUG+'.json')
    assert not path.exists()
    path.write_text(json.dumps(page,ensure_ascii=False,separators=(',',':')))
    manifest=folder/'manifest.json'
    data=json.loads(manifest.read_text())
    data['projects'].append(dict(slug=SLUG,sourceSha256=sha(source),pageSha256=sha(path.read_bytes())))
    manifest.write_text(json.dumps(data,indent=2))
    (target/'src/content/projects'/(SLUG+'.mdx')).write_text(f'''---
title: NBA Trade Lab
description: {DESC}
question: What return would make an NBA trade worthwhile for both teams?
dataset: ESPN box scores and historical trade records
method: Regularized regression and rotation comparisons
seasons: "2021–26"
---
''')
    env={**os.environ,'ASTRO_TELEMETRY_DISABLED':'1','VERCEL_ENV':'development','HOME':str(target/'local-home')}
    subprocess.run(['npm','run','build'],cwd=target,env=env,check=True)
    output=target/'dist/projects'/SLUG/'index.html'
    built=output.read_text()
    assert all(h in built for h in page['styleHashes']+page['scriptHashes'])
    assert '<main id="main-content"' in built and 'id="labTab"' in built
    assert all(csp(s) in built for s in re.findall('<script>(.*?)</script>',built,flags=re.S) if 'const ARCHIVE=' in s)
    print('Verified',output,sha(output.read_bytes()))


if __name__ == '__main__':
    stage()
