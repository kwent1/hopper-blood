"""Создаёт снимок API build/library из неизменённого checkout Hopper."""
import json, sys, pathlib, collections, tomllib
root=pathlib.Path(sys.argv[1])
here=pathlib.Path(__file__).parent
# Один источник правды для алгоритмов каталога CLI.
for f in ("catalog.blood","catalog_data.blood"):
    source=(here.parent/"cli"/f).read_text()
    (here/f).write_text("// Скопировано из ../cli посредством generate_snapshot.py\n"+source.replace("namespace hopper.cli", "namespace hopper.server",1))
counts=collections.Counter()
for file in root.glob("library/**/*.toml"):
    data=tomllib.loads(file.read_text(encoding="utf-8"))
    status=data["info"]["status"]
    if status not in {"direct","partial","missing"}: raise ValueError(status)
    counts[status]+=1
survey=json.loads((root/"survey/all/survey.json").read_text())
stats={"entries":sum(counts.values()),"mods_checked":sum(v for v in survey["verdicts"].values() if type(v) is int and v>=0), **{k:counts[k] for k in ("direct","partial","missing")}}
payload=json.dumps(stats,separators=(",",":"))
(here/"snapshot.blood").write_text("// Сгенерированный публичный снимок; это не живые данные.\nnamespace hopper.server\n\npub fn library_stats_json() -> str { "+json.dumps(payload)+" }\n")
print(stats)
