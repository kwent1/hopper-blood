# Hopper Checker на Blood 0.0.29

## Сборка и запуск

Пакет `hopper.checker` входит в общий workspace с `hopper.classfile` и `hopper_metadata`. Фиксируется toolchain 0.0.29 и first-party зависимости `toml` / `zip`. Из корня общего workspace:

```sh
blood check
blood test checker
blood test checker --engine native
blood lint checker
blood build hopper.checker.main -o hopper-checker
```

Примеры отдельных команд (`library` — каталог оригинальных TOML-карт):

```sh
./hopper-checker library com.mojang.renderpearl.api.device.GpuDevice getDeviceInfo sunrise
./hopper-checker library --known-classes
./hopper-checker library --classify extracted-input.json
./hopper-checker library --jar example.jar MIT
./hopper-checker library --jar example.jar LicenseRef-Custom --private
```

Вместо каталога TOML можно передать JSON-список формата исходного `/api/library/full`.
Поле `--classify` принимает JSON со списками `refs`, `own_classes`, `mixin_targets` и флагами анализа (см. `Input` в classify.blood); неуказанные поля имеют значения по умолчанию.

**Это статическая оценка, не генерация полноценного мода.** Вердикт reproduces правила upstream Hopper, его английский текст сохранён для дифференциальных тестов. В JSON `basis` обозначает теоретическую оценку, `port_verified: false` прямо указывает, что сборка или игра не проверялись, `note_ru` объясняет ограничение. Даже `fully_portable` не доказывает, что новый Blood-генератор материализовал ресурсы или что .hmod работает. Анализ не исполняет Java-код.

## Реализовано

- Рекурсивная загрузка TOML (первичная библиотека Blood TOML), загрузка JSON; идентификаторы карт, aliases, индекс по классу, приоритет точного члена, правила для mixin, вложённые JVM-классы.
- Маппинг на Horizon/Sunrise с сохранением статуса/переопределения `hook`, `host`, `api`, `rust`; счёт direct/partial/missing и пороги easy/partial/needs_a_person; ресурсы, minor, unknown class, compat mixin, optional code, зависимости.
- Ограниченное чтение ZIP/JVM с парсером из `hopper.classfile`; Fabric/NeoForge метаданные и сборка связей reach из `hopper_metadata`; выбор встроенной части JAR и вложенные id с глубиной до 8; старые intermediary имена и признаки обфускации.
- Проверка лицензии до чтения локального файла; закрытые и неизвестные лицензии без частного разрешения останавливают анализ. После чтения JAR сравнивается заявленная лицензия со SPDX в метаданных и проверяются корневые LICENSE/LICENCE/COPYING (UTF-8/UTF-16), также в прочитанных встроенных частях. Конфликт возвращает `cant_port`, `scan: null`, `classification: null`, `basis: embedded_license_conflict`.

## Границы паритета

- Локальный CLI не обращается к Modrinth, не удостоверяет хеш JAR, принадлежность и опубликованную лицензию, не заменяет подтверждение лицензии пользователем. Настоящий публичный порт требует отдельно проверить те условия, которые проверял оригинальный сетевой CLI.
- Контракт JSON `--jar` новой команды отличается от старого сайта/CLI: данные классификации и Sunrise вложены в `classification`. Нельзя незаметно подменять оригинальный API этим выводом.
- ZIP-адаптер Blood строже Rust: отвергает искусственное ненулевое/нулевое дополнение после EOCD и слишком большой MANIFEST.MF (64 KiB). Синтетические проверки подтверждают это отличие. Внешняя ошибка при повреждённом архиве иногда имеет иной текст.
- Файловый загрузчик библиотечных карт последовательный; Rust использует до 8 читающих потоков. Код не обещает равенства производительности. Ограничение входного JAR 256 MiB, дополнительные ограничения ZIP/JVM задаёт пакет classfile. В этом раннем релизе Blood перенос не объявляется производственным и мультиплатформенным.

## Проверено

- `blood --all-errors check` в отдельном интеграционном workspace.
- 17/17 целевых тестов checker в обычном прогоне, 17/17 с `--engine native`; lint завершился успешно (одна рекомендация о выражении for-else).
- Нативный исполняемый файл загружает настоящие 5680 TOML-карт Hopper. Для `com.mojang.renderpearl.api.device.GpuDevice#getDeviceInfo` Sunrise выдаёт partial и `host.render_capabilities`.
- Нативный анализ реального `craftable-items-1.9.0.jar` (MIT) получил 0 classes, only_files=true, fully_portable (теоретически; port_verified=false).
- Независимый агент сравнил 39 синтетических JAR с Rust core oracle (до локального post-check лицензии): 31 совпадение нормализованного отчёта/ошибки, 37/39 совпадений exit-статуса. Обычные валидные JAR совпали по общим полям, summary и Sunrise. Два расхождения exit-статуса — длинный MANIFEST.MF и trailing ZIP padding; ещё шесть отказов различались формулировкой.
- Финальный CLI отдельно проверен на JAR с введённым MIT и ARR в метаданных/файле LICENSE: оба вернули cant_port, scan=null. Явный All-Rights-Reserved для несуществующего пути не открывает файл. Частная лицензия остаётся отдельной веткой.
