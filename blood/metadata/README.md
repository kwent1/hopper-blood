# Метаданные Hopper на Blood 0.0.29

Четыре нативных модуля; порт чистой логики из `core/src/license.rs`, `reach.rs`, `branches.rs`, `meta.rs` и нужной части `convert/copies.rs`. Исходная программа не изменена. Модуль не вызывает внешних сервисов, компилятор установлен отдельно; `caps: []`.

## Границы API

| Namespace | Содержимое |
|---|---|
| `hopper_metadata.license` | `check(spdx)`, `closed_text(text)`, `conflict(stated,typed)`; `LicenseCheck`, `Verdict` |
| `hopper_metadata.reach` | `Links.new/class/start/plugin/service/entry_point/give_up/only_optional`, `reads_annotations(refs)`, `started_by_mixin(refs,mixin)`. На входе имена классов, а не Rust `ClassInfo`; адаптация производится при чтении classfile. |
| `hopper_metadata.branches` | `fitting(refs,version_of_mod,game,loader)`, `Ref`, `Refs`; `version`, `Span.holds`, `span`, `wanted`. Возвращаемая `Option<Ref>` владеет отдельной записью; оригинальный Rust возвращает ссылку. Набор версий и ранжирование тегов и веток сохранены. |
| `hopper_metadata.meta` | `Loader`, `Files.add/of/wants/licenses`, `read(files)`, `fabric_requires`, `lenient`, `one_line`, `Starts`, `starts`, `mixin_plugin`, `fabric_api`, `BundlePaths`, `bundled_ids`, `Bundled`, `Minecraft.holds/versions/named`, `Parts.of/of_for/read`, `maybe_part_of`, `accepts`, `in_range`, `loader_in(names)`. |

Имя поля Rust `requires` в Blood записывается `r#requires`, это ключевое слово. `Parts.of` использует Horizon 26.4.1 и Sunrise 26.3 из закреплённого каталога. Для актуального каталога сборок передавать упорядоченные newest game versions через `Parts.of_for`. `loader_in(names)` не открывает неограниченный ZIP. Его должен вызывать JAR-ридер, который проверил лимиты, прочитал список имён и передал здесь; функция Rust `loader_of(bytes)` на границе ZIP/limits остаётся обязанностью checker, не имитируется.

Лицензии: сохранены точные списки SPDX, тексты причин, консервативные правила conflict/private. Поиск фрагментов разрешительных формулировок теперь KMP по словам без копирования всего файла. Это эвристика исходного Hopper, не правовая консультация.

JSON: перед парсингом Fabric заменяются управляющие C0/C1 и убирается BOM. Строгий JSON Pull с `.Reject` выбран после проверки, что `Value.parse` по умолчанию принимает изолированный Unicode-суррогат; это поведение отличалось от serde_json. При повторном ключе значение последнее, как в исходнике. TOML: настоящий first-party `toml` с фиксированным tag v0.0.29, commit e81cbcb1b714fe58b5f7105029795fb684385674 (см. lock). Для унификации используется TOML->JSON encoding. Не претендуем на побайтовое совпадение сообщений парсеров Rust для любого некорректного ввода; крайние TOML-типы даты/NaN/Inf и версия грамматики 1.0 vs 1.1 отдельно не сверялись.

В Reach сохранены пороги MAX_LINKS и MAX_NAMES, 75% / 50%, при недостатке сведений результат false; имена в BTreeMap (не hash untrusted text); связи и множества номеров используют Map/Set с числовыми ключами.

## Проверка

В каталоге пакета с установленным Blood 0.0.29:

```sh
blood pkg fetch
blood --all-errors check
blood test --engine vm
blood test --engine native
blood lint
```

Нативный backend требует совместимый LLVM/Clang. `license_parity_tests.blood` — проверенные ожидаемые результаты из оригинального Rust oracle: 43 случая точного совпадения id/verdict/private/reason и 559 точных conflict (включая Unicode, составные выражения, права и противоречия). Они генерировались исполнением исходного license.rs (для standalone запуска убраны только serde-атрибуты/Serialize); проверка не требует Rust во время исполнения Blood.

Дополнительно перенесены оригинальные fixture-кейсы веток, диапазонов Maven, Fabric predicates, метаданных обоих загрузчиков, work of bundle paths, подстановка из manifest, версии без точек, Unicode и контрольные символы; написаны тесты достижимости. Проверены точные диагностические результаты лицензий, но не байт-в-байт все сообщения и все поля сериализации исходного общего отчёта. Нативные генерируемые моды Horizon и Sunrise остаются Rust.
