# Blood CLI / граница сервера Hopper

Пакет `hopper.cli`, версия Blood 0.0.29. Нативные команды:
- `builds` — вывод всех сборок Horizon/Sunrise, реконструированный из оригинальных TOML на том же commit. Проверяются полный текст, порядок, метки newest и семантическое равенство JSON.
- `api-builds` — нативное тело JSON, соответствующее форме upstream `GET /api/builds` (без HTTP).
- `routes`, `route-probe GET /api/builds` — диагностика границ переноса. HTTP-preview реализован в отдельном Blood-пакете server (см. ../server/README.ru.md). Кэш/лимитер/lookup, браузерный WASM и полный оригинальный HTTP остаются за Rust backend.
- Парсер `check`/`port`/`convert`/`worker`, Horizon/Sunrise и идентификаторы сборок, обязательный --out, локальный файл и лимит 200 MiB, проверка существующего output; настоящее сканирование/публикация результатов остаются оригинальному Rust backend до доказанной функциональной эквивалентности.

## Сборка и проверка

В корне пакета или workspace с корректным pin Blood 0.0.29:

```sh
blood check
blood test --engine vm
blood test --engine native
blood lint
blood build hopper.cli.main --release -o ./hopper-blood
./hopper-blood builds
./hopper-blood api-builds
python3 cli/smoke_cli.py ./hopper-blood /path/to/pinned/hopper
```

Если запускаете из каталога самого пакета, путь к smoke_cli.py — `./smoke_cli.py`. Кэш Blood должен быть за пределами checkout. Снимок сборок обновляется отдельно с `python3 generate_catalog.py /path/to/pinned/hopper`; повторная генерация в изменившемся upstream требует актуализировать тесты каталога.

## Действительные команды через явный backend

```sh
# Не производим shell-интерполяцию: каждый аргумент передается отдельным raw argv.
export HOPPER_RUST_BIN=/absolute/path/to/upstream/target/release/hopper
export HOPPER_RUST_SERVER_BIN=/absolute/path/to/upstream/target/release/hopper-server
./hopper-blood check sodium --json
./hopper-blood port modrinth-slug --out ./new-port --target sunrise
./hopper-blood convert ./java-source --json
./hopper-blood server --listen 127.0.0.1:8080 --library ./library
```

Передаём stdin/stdout/stderr напрямую, а не захватываем их, чтобы не ломать интерактивный вопрос о лицензии, JSON STDOUT, рабочий NDJSON или долгоживущий сервер. Диагностика делегирования пишется только в stderr. Код выхода ребёнка передаётся родителю; сигналы переводятся в conventional 128+signal. Путь должен быть абсолютным, симлинк на сам Blood CLI отвергается. При неустановленном/недоступном backend выводится ошибка и возвращается 69; никаких модов не скачивается, отчёт не фальсифицируется, `port` не пишет output.

Экспериментальные отдельные Blood-режимы требуют собранных native-пакетов. Не заменяют полноценные semantics upstream:
```sh
export HOPPER_BLOOD_CHECKER_BIN=/absolute/path/to/hopper-checker
export HOPPER_BLOOD_CONVERTER_BIN=/absolute/path/to/hopper-converter
export HOPPER_BLOOD_GENERATOR_BIN=/absolute/path/to/hopper-generator
export HOPPER_BLOOD_SERVER_BIN=/absolute/path/to/hopper-server-blood
./hopper-blood inspect-mapping LIBRARY_PATH CLASS [MEMBER] [TARGET]
./hopper-blood check-blood LIBRARY_PATH --jar MOD.jar SPDX [--private]
# JSON list of {path,text} через stdin
./hopper-blood convert-subset < java-files.json
./hopper-blood generate-demo ID NAME OUTPUT.hmod
./hopper-blood server-native /path/to/pinned/hopper 8080
```
Команда check-blood обрабатывает локальный JAR в нативном checker без сетевых обращений, но структура JSON и анализ ещё не полностью эквивалентны оригинальному check. Данные SPDX должен сообщить пользователь; это не проверка Modrinth. В проверках CLI используются контролируемые fake backend процессы для точной проверки argv/stdin/stdout/stderr/exit code. Они доказывают транспортный контракт, а не полноту Rust или Blood модулей. Full end-to-end parity check/port/convert/HTTP не утверждается. Исходники нативных модов, Rust API и launcher по назначению не переводятся.

Дополнительная реальная проверка (прошла на собранных оригинальных Rust 1.101.0):
```sh
python3 smoke_rust.py ./hopper-blood /path/to/rust/hopper /path/to/rust/hopper-server /path/to/pinned/hopper
```
Проверяет байтовое совпадение текста нативной команды builds с Rust, семантическое совпадение JSON оригинального `convert` и делегированной команды на маленьком Java-файле, совпадение JSON `GET /api/builds` настоящего Rust-сервера под локальной обёрткой с нативным Blood API. Это локальный интеграционный тест, не вызывающий Modrinth.
