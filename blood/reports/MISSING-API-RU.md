# Реестр отсутствующих и неподтверждённых API

Данные оригинала: hopper-rust/hopper, commit `188929e16228e38e2281a41d85bcfc52fd59d6f8`. Опрос Modrinth от 2026-12-30: 17404 модов.

Это исходные записи Hopper, не новый аудит SDK. `missing` означает явную запись в библиотеке; неизвестные символы не считаем доказанно отсутствующими. Пометка minor относится к исходной записи, не обещает безопасное игнорирование в каждом моде.

| Цель | direct | partial | missing | Имена с алиасами для missing |
|---|---:|---:|---:|---:|
| Horizon | 732 | 4902 | 46 | 717 |
| Sunrise | 746 | 4843 | 91 | 871 |

## Наиболее частые подтверждённые отсутствующие API Horizon

| ID записи | Число модов в опросе |
|---|---:|
| `missing/gpu-backends` | 159 |
| `missing/data-fixers-add-fixers` | 156 |
| `missing/gpu-device-get-device-info` | 152 |
| `types/entity-set-id` | 141 |
| `missing/chunk-storage` | 111 |
| `missing/light-engine-internals` | 104 |
| `types/baked-glyph` | 101 |
| `types/entity-move-function` | 96 |
| `missing/vanilla-structure-pieces` | 91 |
| `missing/user-get-access-token` | 90 |
| `missing/noise-chunk` | 82 |
| `types/entity-is-pushable` | 82 |
| `types/texture-filtering-method` | 78 |
| `types/user-api-service` | 69 |
| `missing/data-fixer-builder` | 68 |
| `missing/connection-pipeline` | 64 |
| `missing/device-limits` | 60 |
| `missing/datafix-schemas` | 57 |
| `types/server-pack-manager` | 56 |
| `types/cloud-status` | 53 |
| `types/blender-empty` | 50 |
| `gui/pack-selection-model` | 44 |
| `types/world-loader` | 44 |
| `missing/realms` | 40 |
| `types/profile-key-pair-manager` | 40 |
| `missing/file-fixes` | 34 |
| `missing/empty-light-engine` | 27 |
| `types/profile-key` | 26 |
| `mixins/command-suggestions-list-extract-render-state` | 25 |
| `missing/material-rule-context` | 24 |

## Файлы

- `missing-api.tsv`, `missing-api.json`: точные записи по двум целям с алиасами, исходными замечаниями, ссылками/путями.
- `unknown-symbols.tsv`: неизвестные имена и сторонние зависимости, не доказательство отсутствия API.

Не делайте пустые хуки и не заявляйте мод «готовым» на основе одного статуса. Для каждого реально переносимого мода нужно подтвердить лицензию, исходный код, выбранный SDK, компиляцию, игровое поведение.
