#!/usr/bin/env python3
"""Generate a list of explicitly missing APIs from the pinned Hopper revision."""
import argparse
import collections
import csv
import json
from pathlib import Path
import tomllib

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('repo',type=Path,help='Root of the original Hopper repository')
    ap.add_argument('output',type=Path,help='Report directory')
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
            rows.append({'target':target,'id':id,'loader':fr['loader'],'class_or_member':name,'aliases':';'.join(fr.get('aliases',[])),'minor': 'yes' if info.get('minor',False) else 'no','horizon_request':to.get('missing','') if target=='Horizon' else '', 'horizon_survey_occurrences':impact.get(id,0) if target=='Horizon' else '', 'original_note':sun.get('notes',info['notes']) if target=='Sunrise' else info['notes'], 'source':p.relative_to(a.repo).as_posix()})
    rows.sort(key=lambda x:(x['target'], -(x['horizon_survey_occurrences'] or 0), x['id']))
    with (a.output/'missing-api.tsv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t');w.writeheader();w.writerows(rows)
    (a.output/'missing-api.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    with (a.output/'unknown-symbols.tsv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['category','symbol','mod_count'])
        for k,label in [('unknown_classes','unknown class'),('unknown_members','unknown member'),('unknown_mixins','unknown mixin target'),('other_code','third-party library'),('required_mods','mod dependency')]:
            for symbol,count in survey.get(k,[]):w.writerow([label,symbol,count])
    lines=['# Register of missing and unverified APIs','',f"Original data: hopper-rust/hopper, commit `188929e16228e38e2281a41d85bcfc52fd59d6f8`. Modrinth survey dated {survey['date']}: {len(survey['mods'])} mods.",'','These are the original Hopper records, not a new SDK audit. `missing` denotes an explicit library entry; unknown symbols are not treated as proven missing. The minor flag belongs to the original entry and does not guarantee it can safely be ignored in every mod.','', '| Target | direct | partial | missing | Names including aliases for missing entries |','|---|---:|---:|---:|---:|']
    for target in ('Horizon','Sunrise'):
        lines.append(f"| {target} | {tally[(target,'direct')]} | {tally[(target,'partial')]} | {tally[(target,'missing')]} | {aliases[target]} |")
    lines+=['','## Most frequent confirmed missing Horizon APIs','','| Entry ID | Number of mods in survey |','|---|---:|']
    lines += [f"| `{k}` | {n} |" for k,n in sorted(impact.items(),key=lambda r:-r[1])[:30]]
    lines+=['','## Files','','- `missing-api.tsv`, `missing-api.json`: exact records for both targets with aliases, original notes and source paths.', '- `unknown-symbols.tsv`: unknown names and third-party dependencies, not evidence of a missing API.', '', 'Do not add empty hooks or claim a mod is ready based on a single status. Every actual mod port requires verification of its license, source code, selected SDK, compilation and in-game behavior.']
    (a.output/'MISSING-API.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({'entries_by_target':{t:{s:tally[(t,s)] for s in ('direct','partial','missing')} for t in ('Horizon','Sunrise')},'missing_rows':len(rows),'survey_mods':len(survey['mods'])},ensure_ascii=False))
if __name__=='__main__':main()
