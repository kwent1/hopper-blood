#!/usr/bin/env python3
"""Read-only current ledger triage: exact source draftability, never parity."""
import argparse,csv,json,pathlib,collections,subprocess
p=argparse.ArgumentParser();p.add_argument('--assistant',required=True,type=pathlib.Path);p.add_argument('--root',required=True,type=pathlib.Path);p.add_argument('--ledger',required=True,type=pathlib.Path);p.add_argument('--out',required=True,type=pathlib.Path);a=p.parse_args();group=collections.defaultdict(list)
for r in csv.DictReader(a.ledger.open(),delimiter='\t'):
 if r['status'] in ('partial','unverified','not-ported'):group[r['rust_file']].append(r)
found=[];rows=[];missing=[];issues=collections.Counter()
for path,rs in group.items():
 if not (a.root/path).is_file():missing.extend({'rust_file':path,'rust_symbol':r['rust_symbol'],'reason':'source_missing'} for r in rs);continue
 q=subprocess.run([a.assistant,'draft-all',a.root,path,'hopper.drafts'],capture_output=True,text=True,timeout=30)
 if q.returncode:missing.extend({'rust_file':path,'rust_symbol':r['rust_symbol'],'reason':q.stderr[:240]} for r in rs);continue
 mapping=collections.defaultdict(list)
 for x in json.loads(q.stdout):mapping[x['rust_symbol']].append(x)
 for r in rs:
  matches=mapping.get(r['rust_symbol'],[])
  if len(matches)!=1:missing.append({'rust_file':path,'rust_symbol':r['rust_symbol'],'reason':f'{len(matches)} exact symbol matches'});continue
  x=matches[0];d=x['draft'];issues.update(i['construct'] for i in d['issues']);row={'ledger_id':x['ledger_id'],'rust_file':path,'rust_symbol':r['rust_symbol'],'ledger_status':r['status'],'draft_status':d['status'],'start_line':x['start_line'],'issues':d['issues'][:3],'issue_count':len(d['issues'])};rows.append(row)
  if d['status']=='draft':found.append({**row,'blood':d['blood']})
result={'classification':'draftability only, no parity claims','matched':len(rows),'unmatched':missing,'draftable':found,'issue_classes':issues,'records':rows};a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'matched':len(rows),'draftable':len(found),'unmatched':len(missing),'issue_classes':issues},indent=2))
