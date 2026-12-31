# Converter — экспериментальный переводчик Java → Rust на Blood 0.0.29

Этот пакет переносит часть **реальной** логики `core/src/convert/` Hopper в Blood. Результат — **Rust-код для Horizon/Sunrise**, а не самостоятельная Blood-модификация. Пакет не заменяет полный штатный Rust-конвертер: каждое JSON-значение содержит `complete: false`; использование должно быть явным, полноценный `hopper port` пока оставляет старый конвертер fallback. Не выдавать частичный результат за готовый мод.

## Запуск

Зависимость только от стандартной библиотеки Blood. Компилятор закреплён на 0.0.29. Из каталога пакета:

```sh
blood --version
blood check
blood test --engine vm
blood test --engine native --release
blood build converter.main --release -o hopper-converter
printf '%s\n' '[{"path":"A.java","text":"import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents; class A { void init() { ClientTickEvents.END_CLIENT_TICK.register(client -> { client.player.sendSystemMessage(Component.literal(\"Hi\")); }); } }"}]' | ./hopper-converter
```

Программа читает массив JSON объектов со строковыми полями `path`, `text` из stdin. Выдаёт один JSON-объект в stdout; malformed request, превышение 32 MiB stdin или ошибка I/O → stderr и код 1. Внутренняя структура соответствует исходному Converted (hooks, sunrise, key_defaults, key_ids, keys, variables, settings, classes, statements, converted, kept), дополнены warnings и complete. Rust CLI печатает только шесть полей (classes как список файлов, hooks, key_defaults, statements, converted, kept). Для сравнения и адаптера необходима соответствующая проекция; не удаляйте предупреждения без отдельной сигнализации.

Публичные API `converter.convert(files: Vec<converter.JavaFile>) -> converter.Converted`, `converter.snake`, `converter.variable`, `converter.key_id`, `converter.glfw_key_name`, `converter.version`, `converter.span`, `converter.holds`, `converter.one_of_each(files, game, loader)`; последняя функция выбирает версии исходников по образцу copies.rs, если номер Minecraft известен вызывающему. CLI по-прежнему принимает массив уже выбранных файлов. Дополнительно можно передать объект {"files":[...],"game":"26.4","loader":"fabric"}: для максимум 4096 файлов выполняется one_of_each до конвертации; остальные поля прежнего формата не меняются.

## Матрица фактического покрытия

| Компонент исходного Hopper | В Blood |
|---|---|
| Java lexer, tree-sitter-java заменён | Ограниченный токенизатор: строки, char literals, комментарии, парные скобки и byte offsets; неоднозначные Unicode escapes, Java text blocks, незакрытые конструкции и превышение лимитов отклоняются. Это не полная грамматика Java. |
| Fabric event listeners | 9 известных событий (tick pre/post, HUD render, chat GAME/ALLOW_GAME, join/disconnect, setup/stopping), import-based discovery; lambda expression/block, уникальный this::method, простые параметры. |
| HudElementRegistry | addFirst/Last и attachElementBefore/After у известных слоёв; guard для привязки к слою, Horizon и Sunrise раздельно. |
| NeoForge listeners | @SubscribeEvent с импортом/явным типом; addListener с class argument или типизированной lambda; tick, render, gui layers, chat, login/logout. Подписки через неразрешённые method references не переводятся. |
| Механика key mappings | Прямое поле KeyMapping/KeyBinding; GLFW/InputConstants имена; базовые id с коллизиями, сортировка lang keys; while consumeClick/wasPressed; сторонние разновидности регистраций не покрыты. |
| Java statements | Простые if/else, null checks ролей, return, Flow::Cancel для allow_game и конечной NeoForge cancellation; key-click while; узкий int/++/compound-assignment subset; изменённые параметры, неразрешимые условия, неизвестные выходы и неоднозначные ссылки остаются TODO. |
| Known game calls | Базовые host.chat_line/show_action_bar, send_chat/command, close_screen, is_paused, local_player guard; literal/translatable/empty Text/Component; простая строка + известный int; draw.fill/text c ограниченными literal args/цветом; прямые Minecraft.getInstance/getGuiGraphics aliases с проверкой изменения имени; эффекты unknown не исполняются. |
| Версии исходников | Версия/span/holds/one_of_each, учитываются диапазоны, ближайшая предыдущая версия, loader/source-folder rank, класс+package. |
| commands.rs | Регистрации Brigadier распознаны, сохраняются как TODO с guard; полноценная компиляция Brigadier command tree **не реализована**. |
| classes.rs / writer / kept / game | Произвольные собственные классы, методы, граф владения, полевая семантика, lifetime и auto-generated class modules **не перенесены**. classes пустой, не означает отсутствие Java-классов. |
| config.rs, state.rs, mixin.rs, own.rs, Library matching | Полный анализ конфигураций/settings, полей состояния, mixin injection, cross-file method resolution, symbol table, Library-only events и сопоставление не реализованы. variables/settings остаются пустыми; неизвестные mixins дают предупреждение. |
| Сложные expressions | Не поддерживаются произвольные parser AST, casts, числовая Java promotion/overflow полностью, Java escape strings, generic types, arbitrary loops, style formatting, unsafe/static imports, aliasing, interprocedural mutation, dataflow. |

Ограничения: до 1 MiB на source-файл, 150000 токенов и 256 уровней парных delimiters, 64 уровня преобразования конструкций, 16 MiB суммарного Java source. Подлинная Java семантика разрешения имени не доказана. Строки ограничены литералами без Java escape sequences; невыведенный Unicode и сложные символы остаются в оригинале. Не использовать на произвольном недоверенном крупном corpus без внешнего CPU/timeout и memory ограничений; процедура выбора файлов и поиска регистраций имеет квадратичные худшие случаи. Исходники никогда не изменяются. Только известные операции генерируют Rust; остальные в распознанных listener-блоках остаются `// TODO (Java):`, в т.ч. внешние conditional guards. При неизвестном выходе последующие операции также могут остаться TODO (это намеренно консервативнее Rust upstream).

## Проверка

Linux x86-64; Blood 0.0.29. `blood check`: OK. `blood test --engine vm`: 19 из 19. `blood test --engine native --release`: 19 из 19. `blood build converter.main --release`: OK. Дополнительно CLI реально запущен, а результаты сравнены с собранным оригинальным Rust CLI на 16 именованных исходных fixtures.

Файл `differential-results.json` — сохранённый фактический результат, а `differential.py` — повторяемый локальный скрипт (требуется исходное дерево Hopper, оригинальный бинарник и бинарник Blood, сеть не нужна). Запуск:

```sh
python3 differential.py --rust /path/to/rust/hopper --blood ./hopper-converter --upstream /path/to/original/hopper
```

**12/16** фактических полных совпадений по шести полям вывода Rust CLI: classes, hooks, key_defaults, statements, converted, kept. Четыре отличия перечислены в JSON: hud_elements_by_layer (TODO после неизвестного выхода вместо активного вызова), more_client_rules (сложные bool/alias/styles/time), neoforge_add_listener_draws (method-reference resolution), neoforge_chat_cancel_and_guard (локальный boolean и сложная cancellation). Сравнение намеренно не считает частичную конверсию совпадением. Sunrise-specific HUD checks отдельно входят в 19 Blood-тестов. Не проверялись рабочие Java моды целиком, запускаемость результирующих Rust модов, сеть, macOS и Windows. Сгенерированные Rust фрагменты проверены против вывода существующего конвертера, а не скомпилированы на реальные игровые SDK.

Вместо рискованной замены исходного Hopper оставляйте оригинальные Java исходники и Rust converter для неподдержанных сценариев. Именно это требуется до полноценного паритета.
