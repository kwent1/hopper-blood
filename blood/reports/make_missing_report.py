#!/usr/bin/env python3
"""Создаёт список явно отсутствующих API из зафиксированного Hopper."""
import argparse
import collections
import csv
import json
from pathlib import Path
import tomllib

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('repo',type=Path,help='Корень исходного репозитория Hopper')
    ap.add_argument('output',type=Path,help='Каталог отчёта')
    a=ap.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
    lib=a.repo/'library'
    survey=json.loads((a.repo/'survey/all/survey.json').read_text(encoding='utf-8'))
    impact=dict(survey['missing_apis'])
    rows=[]
    tally=collections.Counter(); aliases=collections.Counter()
    for p in sorted(lib.rglob('*.toml')):
        e=tomllib.loads(p.read_text(encoding='utf-8'))
        if 'from' not in e or 'info' not in e: continue
        id=p.relative_to(lib).with_suffix('').as_posix()
        fr=e['from']; info=e['info']; to=e['to']; sun=e.get('sunrise',{})
        name=fr['class']+('#'+fr['member'] if fr.get('member') else '')
        names=[name,*fr.get('aliases',[])]
        for target in ['Horizon','Sunrise']:
            status=info['status'] if target=='Horizon' else sun.get('status',info['status'])
            tally[(target,status)]+=1
            if status!='missing': continue
            aliases[target]+=len(names)
            rows.append({'цель':target,'id':id,'загрузчик':fr['loader'],'класс_или_член':name,'алиасы':';'.join(fr.get('aliases',[])),'незначительное': 'да' if info.get('minor',False) else 'нет','запрос_Horizon':to.get('missing','') if target=='Horizon' else '', 'встречаемость_в_опросе_Horizon':impact.get(id,0) if target=='Horizon' else '', 'оригинальная_заметка':sun.get('notes',info['notes']) if target=='Sunrise' else info['notes'], 'источник':p.relative_to(a.repo).as_posix()})
    rows.sort(key=lambda x:(x['цель'], -(x['встречаемость_в_опросе_Horizon'] or 0), x['id']))
    with (a.output/'missing-api.tsv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t');w.writeheader();w.writerows(rows)
    (a.output/'missing-api.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    with (a.output/'unknown-symbols.tsv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['категория','символ','число_модов'])
        for k,label in [('unknown_classes','неизвестный класс'),('unknown_members','неизвестный член'),('unknown_mixins','неизвестная цель mixin'),('other_code','сторонняя библиотека'),('required_mods','зависимость от мода')]:
            for symbol,count in survey.get(k,[]):w.writerow([label,symbol,count])
    lines=['# Реестр отсутствующих и неподтверждённых API','',f"Данные оригинала: hopper-rust/hopper, commit `188929e16228e38e2281a41d85bcfc52fd59d6f8`. Опрос Modrinth от {survey['date']}: {len(survey['mods'])} модов.",'','Это исходные записи Hopper, не новый аудит SDK. `missing` означает явную запись в библиотеке; неизвестные символы не считаем доказанно отсутствующими. Пометка minor относится к исходной записи, не обещает безопасное игнорирование в каждом моде.','', '| Цель | direct | partial | missing | Имена с алиасами для missing |','|---|---:|---:|---:|---:|']
    for target in ('Horizon','Sunrise'):
        lines.append(f"| {target} | {tally[(target,'direct')]} | {tally[(target,'partial')]} | {tally[(target,'missing')]} | {aliases[target]} |")
    lines+=['','## Наиболее частые подтверждённые отсутствующие API Horizon','','| ID записи | Число модов в опросе |','|---|---:|']
    lines += [f"| `{k}` | {n} |" for k,n in sorted(impact.items(),key=lambda r:-r[1])[:30]]
    lines+=['','## Файлы','','- `missing-api.tsv`, `missing-api.json`: точные записи по двум целям с алиасами, исходными замечаниями, ссылками/путями.', '- `unknown-symbols.tsv`: неизвестные имена и сторонние зависимости, не доказательство отсутствия API.', '', 'Не делайте пустые хуки и не заявляйте мод «готовым» на основе одного статуса. Для каждого реально переносимого мода нужно подтвердить лицензию, исходный код, выбранный SDK, компиляцию, игровое поведение.']
    (a.output/'MISSING-API-RU.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({'entries_by_target':{t:{s:tally[(t,s)] for s in ('direct','partial','missing')} for t in ('Horizon','Sunrise')},'missing_rows':len(rows),'survey_mods':len(survey['mods'])},ensure_ascii=False))
if __name__=='__main__':main()
