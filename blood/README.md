# Hopper Blood — экспериментальная миграция

Это отдельная реализация в форке Hopper. Исходный Rust сохранён как работающий эталон и явный backend. Порт не называется 100%-ным: оригинал содержит существенно больше правил Java/Kotlin, сетевых и игровых интеграций, чем сейчас реализовано на Blood. **Мы не считаем сгенерированный starter с TODO готовым модом.**

- База: [hopper-rust/hopper, 188929e](https://github.com/hopper-rust/hopper/tree/188929e16228e38e2281a41d85bcfc52fd59d6f8).
- Blood: [0.0.29](https://github.com/anomalyco/blood/releases/tag/v0.0.29), commit `e81cbcb1b714fe58b5f7105029795fb684385674`. Ранняя pre-alpha; закреплённые зависимости в workspace.
- Все оригинальные лицензионные материалы сохраняются. Никакой декомпиляции, отправки исходников модели при исполнении Hopper или выдуманных SDK API.

## Что уже реализовано

| Компонент | Путь | Статус |
|---|---|---|
| JVM classfile и ограниченное чтение ZIP/JAR | [classfile](classfile/README.md) | Нативный Blood, проверка границ и Rust-оракул |
| Лицензии, metadata, branches, reach | [metadata](metadata/) | Нативный Blood; явно описанные расхождения парсеров |
| Библиотека TOML, lookup, классификация и локальный JAR | [checker](checker/) | Нативный Blood, теоретический verdict, не результат готового порта |
| Конверсия Java в Rust | [converter](converter/README.md) | Детерминированный поднабор, `complete:false`; unsupported остаётся TODO |
| Генерация content-only и Rust starter | [generator](generator/) | Реальное создание ZIP-совместимых .hmod для поддержанного контента; неполный native starter только ZIP |
| CLI | [cli](cli/README.ru.md) | Нативные команды + явный fallback исходного Rust |
| HTTP preview | [server](server/README.ru.md) | Реальный локальный HTTP, ограниченные endpoint; production и браузерный WASM не перенесены |
| Отсутствующий/неизвестный API | [reports](reports/MISSING-API-RU.md) | 46 записей Horizon и 91 Sunrise из оригинальной базы, отдельный список неизвестных символов |

## Установка и сборка

Установите официальный Blood **0.0.29** и совместимый Clang/LLD по официальной инструкции. Проверенные команды выполнялись в Linux x86_64. Windows и macOS требуют самостоятельной проверки. Из корня форка:

```sh
blood --version
bash blood/verify.sh
bash blood/build.sh
bash blood/run.sh builds
```

Скрипты не меняют исходники и не публикуют моды. Первый запуск `blood pkg fetch` получает только закреплённые first-party зависимости. Бинарники по умолчанию в `blood/bin/` (игнорируются git). Для другого пути задайте абсолютный `HOPPER_BLOOD_OUT`. При конфликтах кэша задайте `BLOOD_CACHE_DIR` вне checkout.

## Локальный checker и преобразование

```sh
bash blood/run.sh check-blood ./library --jar /path/to/mod.jar MIT
bash blood/run.sh inspect-mapping ./library net.minecraft.world.entity.player.Player getUUID horizon
bash blood/run.sh convert-subset < java-files.json
bash blood/run.sh generate-demo hopper_demo "Демонстрация" ./hopper_demo.hmod
bash blood/run.sh server-native "$PWD" 8080
```

JSON-вход конвертера — массив объектов `{"path":"Example.java","text":"..."}` с легально доступным исходным кодом. `check-blood` использует локальный JAR, не ищет по Modrinth и останавливается при запрещённой/конфликтующей лицензии. Выход — экспериментальная схема Blood и теоретическая классификация, не готовый мод. Для `server-native` открыт только loopback.

## Генерация настоящего .hmod

Для поддерживаемого data-only мода генератор формирует архив с `horizon-mod.toml`, допустимыми файлами ресурсов и исходными правами/атрибуцией. Не копирует исполняемый Java-код. Ограниченный режим recipes требует явный SHA-512 исходного JAR, MIT и перечисление реальных поддержанных файлов; неизвестные или несовместимые рецепты не объявляются портированными. Документация и готовые проверочные архивы находятся в [artifacts/](artifacts/).

Для нативного мода Horizon/Sunrise Rust остаётся языком SDK. Blood может генерировать Rust starter, но в нём необходимо заполнить реально переносимые hooks и проверить целевой SDK. Неполный starter — это `.zip`, а не `.hmod`. Компиляцию выполняет официальный Rust toolchain/лаунчер после проверки и явного доверия пользователя к исходникам. Не подменяем Rust ABI нативным Blood без подтверждённой интеграции.

## Полная функциональность оригинала (в том числе сеть и неперенесённые правила)

```sh
cargo build --locked -p hopper-cli -p hopper-server
export HOPPER_RUST_BIN="$PWD/target/debug/hopper"
export HOPPER_RUST_SERVER_BIN="$PWD/target/debug/hopper-server"
bash blood/run.sh check modrinth-slug --json
bash blood/run.sh convert /path/to/public/java --json
bash blood/run.sh port modrinth-slug --out /path/to/starter
```

Эти команды **явно** делегируют исходной Rust-реализации, а не имитируют полноценный Blood-порт. Без настроенного backend CLI откажется, а не фальсифицирует отчёт или готовый мод.

## Контроль качества и границы

- Rust исходник не удалён, эталонный `cargo test --locked --workspace` прошёл 338 тестов.
- Общая проверка workspace и воспроизводимые нативные/VM тесты. Отдельные проверки сравнивают результаты с Rust, а не только проверяют успешную компиляцию.
- Нет заявления, что каждая функция, все платформы, все сторонние API и все моды эквивалентны. Оставшиеся расхождения и неиспользуемые API описаны в отдельных README и отчётах. Результаты компиляции и проверка admission не заменяют запуск Horizon/Sunrise и функциональное игровое тестирование.
