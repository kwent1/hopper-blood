# hopper.classfile — анализ JVM ClassFile и лимиты чтения JAR

Перенос для Hopper с Rust на **Anomaly Blood 0.0.29**, без декомпиляции и хранения инструкций Java. Исходная модель поведения: `core/src/classfile.rs`, `core/src/limits.rs` и `meta::one_line` оригинального Hopper; Rust-исходник не изменён. Зависимость `zip` — официальный пакет Blood, закреплённый в `package.lock` на соответствующем теге/коммите.

## Файлы

- `classfile.blood`: checked cursor, константный пул (включая два слота Long/Double, MethodHandle, Dynamic/InvokeDynamic и модульные записи), ссылки на классы и их методы/поля, тексты, сигнатуры параметров NeoForge, видимые и невидимые аннотации, Mixin-инъекторы и целевые классы/методы, Forge/NeoForge startup, интеграционные моды; глубина аннотаций до 32. Пропуск непрочитанных атрибутов по точной длине, а не поиск строк во всём байткоде. `RuntimeVisibleAnnotations` и `RuntimeInvisibleAnnotations` — два читаемых атрибута, как в Rust.
- `limits.blood`: общий остаток на каталог, число файлов, распаковку, метаданные, имена, имена одного класса и отчёт. Каждый вызов `name` взимает длину в байтах UTF-8 + 64, а `class()` обнуляет расход данного класса. Первая ошибка лимита сохраняется. Есть прямой порт `toml_nesting`/сканирования строк и проверка ZIP64 end record.
- `zip_limits.blood`: проверяет размер входного архива, EOCD/ZIP64 и центральные записи до выделения памяти библиотекой; ограничивает количество, размеры имён/комментариев/доп. полей до 4 KiB, суммарный размер каталога, размер отдельной распакованной записи и общий расход. Вложенные архивы следует открывать с **тем же** `Limits`.
- `classfile_tests.blood`: 22 дифференциальных теста с эталоном исходного Rust, включают повреждённые/усечённые входы, пределы имён и вложенности, строковые константы и ссылки, массивы, Mixin, параметры NeoForge, модовые аннотации.
- `limits_tests.blood`: 19 тестов счётчиков, пределов, TOML, ZIP stored/deflated/ZIP64, комментариев и имён, а также текстовых помощников.
- `oracle/regenerate.py`, `oracle/rust_oracle.rs.in`: воспроизводимый локальный генератор класса и ожидаемых результатов. Не требует Cargo или сторонних Rust-зависимостей.

## API для интеграции

Пакет `hopper.classfile`; имена пространства `hopper.classfile` (модель/парсер) и `hopper.limits` (лимиты/ZIP).

```blood
// Данные архива уже прочитаны с внешним ограничением размера.
// Любые ошибки обрабатываются выше; этот код намеренно не проглатывает их.
fn analyze(data: [u8]) -> Vec<hopper.classfile.ClassInfo>
    fails { hopper.limits.LimitError, zip.Error, hopper.classfile.ParseError } {
    let limits = hopper.limits.Limits.default()
    let archive = hopper.limits.open(data, mut limits)?
    let classes: Vec<hopper.classfile.ClassInfo> = []
    let entries = archive.entries()
    for i in 0..entries.len() {
        if entries[i].path.ends_with(".class") {
            let bytes = hopper.limits.extract(archive, i, mut limits, hopper.limits.MAX_FILE)?
            classes.push(hopper.classfile.parse(bytes, mut limits)?)
        }
    }
    limits.check()?
    move classes
}
```

Это минимальный пример интеграции: оригинал пропускает испорченные классы по своей политике и отдельно переводит `ParseError.message == hopper.classfile.TOO_DEEP` в `limits.stop("its annotations nest too deeply")`. Полный сканер отвечает за рекурсивные JAR, фильтрацию имён, метаданные, достижимость классов, сортировку, правила классификации и запрет частичного отчёта. Нельзя возвращать пользователю неполный отчёт, если `limits.check()` отказал.

Методы:
- `Limits.default()`, `Limits.check() fails {LimitError}`, `Limits.stop(mut l, what)`, `Limits.class(mut l)`, `Limits.name(mut l, text) -> bool`, `Limits.report(mut l, length) -> bool`.
- `hopper.limits.open(raw, mut limits) -> zip.Archive`, `extract(archive, index, mut limits, max) -> Vec<u8>`, `extract_metadata(archive, index, mut limits) -> Vec<u8>`; все три объявляют отказы `LimitError` и `zip.Error`.
- `zip.Archive.entries()` возвращает заимствованный срез, `zip.Entry.path` — имя в каталоге, `archive.find(name)` — `Option<u64>` индекса. Сама функция `entry_name(raw)` даёт lossy-UTF-8; см. ограничения ZIP ниже.
- При собственной реализации потока доступны `opening_begin/end`, `check_field`, `end_record`, `finish_open`, `read`, `unpack_ceiling`, `metadata_ceiling`, `unpack` и `metadata`. `unpack`/ `metadata` здесь ожидают **уже ограниченные байты декодера**; `packed` уже вычтено через `read`. Эти функции не читают поток сами.

## Проверка

Из каталога пакета, Blood 0.0.29, Clang и LLD 19 для нативного теста:

```sh
blood check
blood lint
BLOOD_NO_VERDICT_CACHE=1 blood test --engine vm
BLOOD_NO_VERDICT_CACHE=1 blood test --engine native
```

Проверено на Linux x86-64: `check` — успешно, `lint` — 0 предупреждений, **41 тест выполнено и прошло на VM**, **41 тест выполнено и прошло нативно**, пропущенных/отказавших 0. Тесты не требуют доступа к сети после получения pinned-зависимости. Для отдельной сверки 22 дифференциальных тестов:

```sh
python3 oracle/regenerate.py /path/to/original/hopper --out /tmp/classfile_tests.generated.blood
cmp classfile_tests.blood /tmp/classfile_tests.generated.blood
```

Эталон использует исходную classfile.rs непосредственно через атрибут модуля. В его минимальной обвязке воспроизведены счётчики класса/имён и `meta::one_line`, без ZIP/Cargo. Вывод эталона превращён в утверждения обо всех 8 публичных полях ClassInfo либо точном сообщении ParseError, а также остатках счётчиков. Повторное генерирование дало **побайтное совпадение**. Требуется Rust 1.88+ (исходник использует стабилизированные let chains); при фактической проверке использовался Rust 1.85.1 с явно включённой только для эталона возможностью let chains (`--legacy-let-chains`). Это не полный запуск оригинального Hopper.

## Различия и оставшиеся ограничения

1. **ZIP-адаптер не эквивалентен Rust Counted<Read+Seek>.** Официальный Blood `zip.Archive` строит каталог и хранит сжатые записи в памяти. Предварительная проверка ограничивает вход 256 MiB и поля до создания архива, затем библиотека проверяет метаданные/CRC. Счётчик каталога здесь взимает размер EOCD, ZIP64 и центрального каталога (а не все фактические `Read`-вызовы Rust ZIP, включая повторные чтения). Расход открытия и некоторые ошибочные пути могут различаться. При ошибке распаковки учитываются уже взятые compressed-байты, а объём частичного неуспешного вывода библиотека не раскрывает.
2. ZIP предварительная проверка требует однозначный EOCD на конце буфера с его объявленным комментарием или перед нулевым дополнением. Однозначное нулевое дополнение после EOCD принимается, его поиск ограничен бюджетом списка; неоднозначные альтернативы не поддержаны. `zip.Archive` строже к невалидным UTF-8-именам, дубликатам, перекрывающимся заголовкам и CRC, чем Rust zip; lossy-помощник `entry_name` работает на переданных сырых байтах, но не может перехватить имя, отвергнутое самой библиотекой. Не поддержанные библиотекой методы сжатия отклоняются. Для точного соответствия требуется отдельный потоковый ZIP-парсер, а не снятие защитных проверок.
3. Большой подписанный `META-INF/MANIFEST.MF` читается префиксом не более 64 KiB: для stored читается нужный срез, для Deflate используется ограниченный декодер `std.compress.deflate.inflate_prefix_into` с учётом реально потреблённых сжатых байтов. Как в Rust `Read::take`, непрочитанный хвост не декодируется и CRC всего хвоста не проверяется. Полная распаковка других метаданных ограничена заявленным размером до декодирования, что строже Rust, который проверяет наблюдаемые байты и читает до границы +1. TOML-глубина сохранена.
4. Нет побайтной полноты сравнения со всеми классами реальных Java/JAR и всеми версиями Unicode. Blood и Rust могут иметь различные таблицы Unicode; библиотечная lossy-UTF-8 соответствует проверенным фикстурам, но не объявлена идентичной на всех повреждённых последовательностях. Сам Rust Hopper не декодирует Modified UTF-8 JVM специальным кодеком — обе реализации читают lossy UTF-8.
5. Не тестировалось на Windows/macOS/Wasm или на уровне целого Hopper CLI. Blood до 1.0 находится в разработке; результаты отдельного интеграционного QA задокументированы в qa/README.md. Нужны также тесты реальных модов.

См. [руководство zip 0.0.29](https://github.com/anomalyco/blood/blob/v0.0.29/pkg/zip/README.md) и [руководство Blood 0.0.29](https://github.com/anomalyco/blood/blob/v0.0.29/docs/guide/language.md).
