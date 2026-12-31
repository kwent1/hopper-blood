# Генератор Hopper → Blood 0.0.29

## Границы переноса

Пакет частично переносит `core/src/generate.rs` и `core/src/port.rs` Hopper. Blood генерирует файлы; Rust и инструментарий Horizon/Sunrise **сохраняются для нативных модов**. Пустые обработчики не выдаются за исправный мод.

- `generate.blood`: идентификаторы (horizon_id, key_id, assign_key_ids), TOML-экранирование, контентный/нативный manifest и Cargo.toml, проверка pins, путей и коллизий.
- `pack.blood`: ограниченный детерминированный ZIP32 Store (CRC-32, ASCII пути, обычные файлы 0644, лимит 4096 файлов, 16 МиБ/файл, 64 МиБ содержимого), демонстрационный блок, Rust starter ZIP, публикация без замены существующего файла через hard-link полностью записанного временного файла. Проверено на Linux; другие ОС требуют проверки.
- `port.blood`: нормализация lang JSON с комментариями, сопоставление имени Java-файла с классом в JAR, ограниченный перенос явно выбранных shaped-рецептов. Сверяет SHA-512 с переданным доверенным хешем публичной публикации, проверяет метаданные Fabric, запрещает классы, JAR, native binaries, mixins и неожиданные зависимости; требует MIT и оригинальную лицензию. Исходные JSON и лицензия сохраняются byte-for-byte. Используем SHA-512 для сверки публичного артефакта, не для production security. Поддерживаются только явно перечисленные известные vanilla IDs, без tags, custom serializers, arbitrary components или чужих namespace.
- `starter` создаёт только .zip с явно обозначенным НЕПОЛНЫМ Rust-проектом и списком сигнатур из таблицы. Он не .hmod/.smod, не компилировался нативным SDK, не реализует поведение исходного мода и не готов к установке.

Не перенесены полностью: поиск/получение данных Modrinth, выбор Java source/branches и определение происхождения из port.rs; сбор всех ресурсов и [[jar]]-режимы, адаптация всех hooks/parts, registrations/settings/variables/converted blocks and Java source из generate.rs. Все Java-моды и все версии игры не поддержаны. .smod не создан: Sunrise admission/game не проверялись.

## Формат

Pinned Horizon SDK, Minecraft 26.4.1, commit b7fad5b4222906033b3a3621924169e9256b1eee:
- [content starter](https://github.com/horizon-rust/horizon/blob/b7fad5b4222906033b3a3621924169e9256b1eee/docs/modding/src/start/first-content-mod.md)
- [manifest/package](https://github.com/horizon-rust/horizon/blob/b7fad5b4222906033b3a3621924169e9256b1eee/docs/modding/src/reference/manifest.md)
- [content rules](https://github.com/horizon-rust/horizon/blob/b7fad5b4222906033b3a3621924169e9256b1eee/docs/modding/src/how-to/content-mods.md)
- [Package admission source](https://github.com/horizon-rust/horizon/blob/b7fad5b4222906033b3a3621924169e9256b1eee/crates/horizon-mod-package/src/manifest.rs), [Content](https://github.com/horizon-rust/horizon/blob/b7fad5b4222906033b3a3621924169e9256b1eee/crates/horizon-mod-package/src/content.rs).

Content-only .hmod — ZIP с horizon-mod.toml **в корне** и файлами assets/..., data/.... Нет [native], Cargo.toml, mod.wasm или исходников. ZIP исходного проекта Hopper, напротив, имеет внешний каталог id.

## Сборка

Из общего Blood workspace с соседними пакетами classfile (hopper.limits) и metadata (hopper_metadata.license), compiler 0.0.29; root workspace.blood объявляет members и toolchain. Локальные deps generator/package.blood: ../classfile, ../metadata; first-party zip package закреплён через .Blood. Бинарная точка входа generator.main.

```sh
blood pkg lock
blood check generator --offline
blood test generator/generate_tests.blood --offline --engine vm
blood test generator/generate_tests.blood --offline --engine native
blood build generator.main -o ./hopper-generator --offline
```

Проверено на Linux x86-64 с Clang 19 и Blood 0.0.29: 11/11 tests VM и 11/11 native, build и запуск.

### 1. Оригинальная демонстрация

```sh
./hopper-generator demo hopper_calcite "Hopper Glowing Calcite" hopper_calcite.hmod
```

Пример добавляет hopper_calcite:glowing_calcite, объявление блока, blockstates/model/item, lang, loot, shapeless recipe (calcite + glowstone dust), pickaxe tag. Это оригинальный демонстрационный мод, а не чужой конвертированный. Структура следует документированному content API, ванильные текстуры используются по ссылкам. Включён MIT notice Hopper.

SHA-256: 39fbfb5857bedf208d524282b66d1c7995a628242ead9b87b99df3eb2d8f23b7.

### 2. Реальный MIT мод, частичный порт

Craftable Items, BadutZY, 1.9.0 (Modrinth заявляет 26.3–26.4.1), [страница](https://modrinth.com/mod/craftable-items-mod), [официальный JAR](https://cdn.modrinth.com/data/5UBsskoI/versions/iiOKh7b4/craftable-items-1.9.0.jar). Проверены MIT на странице, исходный LICENSE.txt (Copyright 2026 BadutZY), SHA-512, отсутствие классов Java. Исходный функциональный набор — 125 рецептов. Перенесены **4/125**, каждый byte-for-byte: saddle, enchanted_golden_apple, totem_of_undying, trident; 121 намеренно исключён.

```sh
./hopper-generator recipes craftable-items-1.9.0.jar \
  1c42ff7e69cfa7b589b0a5bb6a0591cb2e94929fb40d6bc5b250b23bb03a73a3b12a2161b88e06102cb671359a739a5b4b5e54953fe7c78a497904896e68e2f3 \
  "Craftable Items by BadutZY" \
  https://modrinth.com/mod/craftable-items-mod \
  craftable_items_recipe_subset.hmod \
  data/craftable_items/recipe/saddle.json \
  data/craftable_items/recipe/enchanted_golden_apple.json \
  data/craftable_items/recipe/totem_of_undying.json \
  data/craftable_items/recipe/trident.json
```

SHA-256: 5c8b04a7878b84cf25c0c53cd7d0109d9e7f1fd3ca010420d1690bd869272172.

### 3. Реальный мод, весь функциональный набор данных

Classic Notch Apple Recipe, levls, MIT, публикация 1.0.0+26.2 (fabric.mod.json version 1.0.0), [страница](https://modrinth.com/mod/classic-notch-apple-recipe), [официальный JAR](https://cdn.modrinth.com/data/htlRe60h/versions/K4FTGkda/classic-notch-apple-recipe-1.0.0%2Bmc26.2-26.3.jar). Modrinth заявляет 26.2 и 26.3; metadata — minecraft >=26.2. Запуск на Horizon 26.4.1 не проверялся.

Исходные 9 обычных файлов: единственный data/classic_notch_apple_recipe/recipe/enchanted_golden_apple.json (8 золотых блоков + яблоко), icon.png, pack.png (те же байты), LICENSE (Copyright 2024–2026 levls), 5 Java/pack metadata. Перенесён **весь исходный data/asset payload (1/1 recipe)**, идентичная иконка и LICENSE; loader metadata заменены на Horizon manifest. Код Java отсутствует; пользовательская логика не имитируется. Не утверждается, что игра уже проверена.

```sh
./hopper-generator recipes classic-notch-apple.jar \
  e5b510b56664e461a11e14f306e829089448846e0e388767c996276426208d46954420dfee885720719aa68f2923bb60c9bc1ab681c6a178b8b4351e0fe54b23 \
  "Classic Notch Apple Recipe by levls" \
  https://modrinth.com/mod/classic-notch-apple-recipe \
  classic_notch_apple_recipe.hmod \
  data/classic_notch_apple_recipe/recipe/enchanted_golden_apple.json
```

SHA-256: 13dbb2f28e822b49c636f39b6b3ae835248392486987060bc11db8602dada9a7.

### 4. Нативный starter — НЕ устанавливаемый мод

```sh
./hopper-generator starter hopper_stub "Starter demo" horizon 26.4.1 b7fad5b4222906033b3a3621924169e9256b1eee 4b21053b491513f3991272cca1898e39889de06c core/data/hooks.txt starter.zip
```

Оригинальные файлы чужого мода не копируются. Raw hook table upstream обработана и включена как справочный список в PORTING.md, без точного сопоставления hooks с конкретным модом. Написано НЕПОЛНЫЙ (INCOMPLETE). Нужны реальные Rust-реализации, права и точный SDK, затем cargo horizon-mod check/build или cargo sunrise-mod check/build и тест игры.

## Проверки

1. Все 3 финальных .hmod проверены неизменённым официальным Horizon API: Rust 1.101.0, crate horizon-mod-package из закреплённого Horizon b7fad5b..., вызваны Package::read и Content::read. PASS: classic_notch_apple_recipe 1 resource/0 blocks; craftable_items 4/0; hopper_calcite 8/1.
2. Python stdlib: CRC, отсутствие duplicate/case-collision entries и unsafe modes, root manifest parsed via tomllib, JSON parsed; нет native/Wasm/Cargo; MIT notices сохранены byte-for-byte; 4 выбранных и 1 полный recipe совпадают byte-for-byte с JAR; иконка levls совпадает. Повторный output отказался и сохранил SHA старого файла; неверный SHA-512 JAR не создал .hmod. После русификации повторно прошла admission, CRC и byte-for-byte parity всех файлов кроме manifest.
3. Это не запуск игры, не регистрационный/издательский чек, не полный паритет Hopper. Ничего не публиковалось, исходные JAR и remote репозитории не менялись. Установку и игровой тест должен сделать пользователь на подходящей сборке.


Линтер `blood lint generator` повторно выполнен после подключения четырёх вспомогательных функций к CLI: exit 0, только advice (соседние строковые аргументы и best-effort очистка собственного временного файла при ошибке). check, VM/native 11/11, build и реальный запуск повторены.

### Вспомогательные команды CLI

```sh
./hopper-generator normalize-id 'Hopper-TEST ✨'  # hopper_test
./hopper-generator key-ids key.demo.a-b key.demo.a.b key.demo.a_b_2
./hopper-generator source-match src/main/java/pkg/Demo.java pkg/Demo pkg/Another
./hopper-generator normalize-lang input.txt output.json
```

Первая команда сохраняет алгоритм нормализации Hopper, вторая распределяет ID без конфликтов и печатает JSON, третья возвращает true/false для соответствия Java-файла известному имени класса, четвёртая устраняет комментарии/допустимые Minecraft-отклонения lang JSON (при невалидном результате output не создаётся). Все проверены запуском бинарника. Воспроизведённый после добавления этих команд демо .hmod byte-identical предыдущему; три финальных .hmod повторно прошли официальный Horizon admission.
