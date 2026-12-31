# Нативный локальный HTTP-preview Hopper на Blood 0.0.29

Не является заменой production-сервера Hopper. Реальный HTTP/1.1 через закреплённый официальный `pkg/http`; запуск только на `127.0.0.1`, без внешнего интерфейса, TLS, Modrinth и других сетевых запросов. Не помещать за публичный reverse proxy.

## Запуск

Сборка в каталоге этого пакета (первый fetch требует доступ к официальному GitHub, затем возможен offline):
```sh
blood pkg fetch
blood --frozen check
blood test --engine vm -k снимок
blood test --engine native
blood lint
blood build hopper.server.main --release -o ./hopper-server-blood
./hopper-server-blood /path/to/pinned/hopper 8080
```
Путь — доверенный checkout upstream, не пользовательские папки с приватными файлами. Разрешена выдача лишь фиксированных публичных файлов в `server/static` и `assets`; путь из URL не используется для доступа к ФС. Размеры ограничены, симлинк на конечный файл отвергается `read_regular_bounded_nofollow`. Оператор не должен подменять родительские каталоги симлинками и произвольными данными.

Проверено на Linux x86_64 (Clang/LLD 19.1.7) реальным TCP:
```sh
python3 smoke_http.py ./hopper-server-blood /path/to/pinned/hopper
```
HTTP-контракт использует host effects и требует native-движок; VM проверяет чистый тест статистики и сборок. Скрипт использует случайный свободный порт loopback и завершает процесс в finally. Проверяет health, builds, library (5680 записей, 17404 модов из снимка опроса), docs, CSS и логотип, отказ от неперенесенного API с 501, 405 при POST, отказ traversal, HEAD без тела, X-Frame-Options. Сервер не обращается к внешним ресурсам.

## Реализовано / не реализовано

- GET /health: `{"status":"ok","mode":"blood-preview"}`
- GET /api/builds: нативное тело JSON по закреплённым TOML.
- GET /api/library: **публичный снимок** агрегированной статистики, не произвольная библиотека оператора. `X-Hopper-Snapshot` фиксирует исходный commit 188929e16228e38e2281a41d85bcfc52fd59d6f8. Снимок пересоздаётся в сочетании с CLI-каталогом `python3 generate_snapshot.py /path/to/pinned/hopper`. В нём суммируются статусы всех TOML и verdicts из survey/all/survey.json, как в upstream. В динамический библиотечный root заголовок не превращается.
- Страницы существующего upstream (`/`, docs, auto-porter, library, survey, roadmap) и CSS/logo/og/security.txt/check-worker.js выдаются с фиксированных путей. Их меню и footer заполнены; заметка предупреждает о неполном функционале. Не обещается полный rendering roadmap, SEO, cache versioning, browser WASM.
- `/ports` возвращает 308. Подмаршруты не перенесены. 501 JSON для /api/check, прочих API library/survey и WASM, вместо имитации отчёта. Нет кэша, limit/resolution Modrinth, TLS, полного graceful shutdown; настоящий server остаётся доступен через явный Rust backend CLI.

В package.lock зафиксированы пять official dependencies http (http, html, schedule, tls, tls.io). Никаких сторонних FFI и динамического запуска кода нет.
