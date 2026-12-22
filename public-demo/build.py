"""Build a separate deployment from the public client, exercises and reviewed public documents."""
from pathlib import Path
import base64, hashlib, html, json, os, subprocess, sys, tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'backend'))
from core import logic

tasks, hints = {}, {}
for lang in ('kk','ru'):
    items = [{**{k:(v[lang] if isinstance(v,dict) else v) for k,v in row.items()},'id':idx}
             for idx,row in enumerate(logic.demo_tasks(),1)]
    tasks[lang] = items
    hints[lang] = {q['slug']:logic.self_check(q,dict(solution='test',reason='test',check='test'),lang)['text'] for q in items}
for ru, kk in zip(tasks['ru'], tasks['kk'], strict=True):
    terms = logic.search_terms(ru['slug'], {'ru': ru, 'kk': kk})
    ru['search'] = kk['search'] = terms
types = {'.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.woff2':'font/woff2',
         '.html':'text/html; charset=utf-8','.svg':'image/svg+xml','.webp':'image/webp','.txt':'text/plain; charset=utf-8'}
assets={}
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(['node','node_modules/vite/bin/vite.js','build','--outDir',tmp],cwd=ROOT/'frontend',
                   env={**os.environ,'VITE_PUBLIC_DEMO':'1'},check=True)
    for f in sorted(Path(tmp).rglob('*')):
        if not f.is_file():continue
        name=f.relative_to(tmp).as_posix()
        # Archived WebP illustrations are unused by the SVG interface.
        if name in ('bell.webp','spot-bell.webp','spot-teaching.webp','spot-law.webp','spot-translation.webp'):
            continue
        if f.is_symlink() or f.suffix not in types or not (
            name in ['index.html','brand.svg','flight.svg','THIRD-PARTY-NOTICES.txt']
            or name.startswith('assets/') and f.suffix in ('.woff2','.css','.js')):
            raise SystemExit('Unexpected build output: '+name)
        assets['/'+name]=[types[f.suffix],base64.b64encode(f.read_bytes()).decode()]
# Export only the reviewed public deck and anonymized paraphrases. Fail closed
# when a source changes, including when new interview notes are added.
def approved(name, digest):
    file = ROOT / name
    data = file.read_bytes()
    # Canonical Git text on Windows. Binary assets must match byte for byte.
    if file.suffix == ".md":
        data = data.replace(b"\r\n", b"\n")
    if file.is_symlink() or hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit(f'Review privacy and update the public digest before publishing {name}')
    return data

pdf = approved('docs/presentation/JASYRYN.pdf', '63d31c2e39976c01040bc10b19ad82324dfd749730bc3d6faa698508a34f1d31')
summary = approved('docs/custdev/README.md', '1d0746b8754d92d6d8c5ad1f57b5bc2781a84a450b1139b08829aac09e47b4e4')
records = []
for row in summary.decode().split('## Гипотезы')[0].splitlines():
    if not row.startswith(('| И', '| П1', '| Э1')):
        continue
    code, date, role, channel, finding, feature = [html.escape(cell.strip()) for cell in row.strip('|').split('|')]
    records.append(f'<article><h2>{code} · {role}</h2><p>{finding}.</p><p><b>В продукте</b> · {feature}.</p></article>')
if len(records) != 5:
    raise SystemExit('Expected five approved summaries')
journal = f"""<!doctype html>
<html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Журнал интервью · JASYRYN</title>
<style>
body{{background:#f8f5ed;color:#202c27;font:18px/1.52 system-ui,sans-serif;max-width:44rem;margin:0 auto;padding:2rem 1.2rem}}
nav{{display:flex;gap:1rem;flex-wrap:wrap;justify-content:space-between}}
a,b{{color:#26735b;font-weight:650;text-underline-offset:.18em}}
h1,h2{{color:#123d32;font-family:Georgia,serif;line-height:1.15}}h1{{font-size:clamp(34px,7vw,56px);margin:1em 0 .3em}}
h2{{font-size:1.45rem}}article{{border-top:1px solid #c6a66b;padding:.6rem 0;break-inside:avoid}}
</style><nav><a href="/">← JASYRYN</a><a href="/JASYRYN.pdf">Презентация онлайн-этапа PDF</a></nav>
<main><h1>Журнал интервью</h1>
<p>Три школьницы и педагог из Елтоқ, один внешний специалист из Астаны. Ниже пять обезличенных пересказов команды TIGRESSES.</p>
<p>13 декабря 2026 года — дата сводки. Даты и способы проведения отдельных бесед пока не подтверждены. Дословные цитаты не публикуем.</p>
<p>Все три школьницы уже назвали интересующие профессии. Поэтому на главной можно сразу выбрать «Знаю профессию». Лишь одна участница прямо сообщила, что ей не хватало занятий со специалистом.</p>
{''.join(records)}</main>
<p>Эти беседы не подтверждают партнёрство со школой. Результаты знакомства с продуктом приведены на <a href="/JASYRYN.pdf#page=7">седьмом слайде презентации</a>. В открытом демо обе роли учебные.</p></html>"""
assets['/JASYRYN.pdf'] = ['application/pdf', base64.b64encode(pdf).decode()]
assets['/interviews'] = [types['.html'], base64.b64encode(journal.encode()).decode()]

target = HERE/'dist/server'
target.mkdir(parents=True,exist_ok=True)
app=(HERE/'worker.mjs').read_text(encoding='utf-8')
origin=os.environ.get('SITE_ORIGIN','https://localhost')
prefix=''.join('const '+k+'='+json.dumps(v,ensure_ascii=False,separators=(',',':'))+';\n'
               for k,v in dict(ASSETS=assets,TASKS=tasks,HINTS=hints,WHOLE_WORDS=sorted(logic._WHOLE_WORDS),PUBLIC_ORIGIN=origin).items())
(target/'index.js').write_text(prefix+app,encoding='utf-8',newline='\n')
print(len(assets),'public assets')
