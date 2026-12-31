# Итоговая проверка интеграции

Проверено 31 декабря 2026, Linux x86_64, Blood 0.0.29, Clang/LLD 19, Rust 1.101.0. Исходная база Hopper: 188929e16228e38e2281a41d85bcfc52fd59d6f8.

| Проверка | Результат |
|---|---|
| Rust `cargo test --locked --workspace` | 338 прошли, 0 ошибок |
| Blood `blood --frozen --all-errors check` | успешно |
| Blood `blood --frozen test`, кэш verdict отключён | 139/139 выполнены, 0 ошибок, пропусков/отказов |
| Blood `blood --frozen lint` | код 0, 0 warning; остаются style advice |
| Blood `blood/build.sh` | пять release backend успешно собраны |
| JVM / ZIP | 41/41 VM/native; 22 дифференциальных класса |
| Метаданные / лицензии | 43/43 VM/native; 602 результата в Rust-матрице лицензий |
| Checker | 17/17; независимое сравнение 39 синтетических JAR: 39/39 одинаковых exit, 27 полных отчётов, 4 точных отказа, 6 отличий текста ошибки, 2 намеренно более строгие локальные лицензионные проверки |
| Java converter | 19/19 VM и native, 12/16 исходных fixtures дают точное совпадение общих выбранных полей с Rust |
| Generator | 11/11 VM/native, три `.hmod` приняты официальным `Package::read` и `Content::read` Horizon |
| CLI | 6/6 VM/native, нативный `builds` совпадает побайтно с Rust, реальные child-process backend и synthetic JAR |
| HTTP preview | 2/2 native; 1/1 VM для чистой части; live loopback smoke пройден |
| Финальный smoke workspace | реальный Classic Notch Apple Recipe JAR даёт теоретический fully_portable, converter JSON с complete=false, HTTP и CLI smoke прошли |

Полный протокол сравнительного checker и воспроизводимые скрипты находятся в [qa/](../qa/README.md). Отличия Java-конвертера зафиксированы в [converter/](../converter/README.md). Готовые архивы и ограничения в [artifacts/](../artifacts/README.md).

Проверки не означают полной функциональной эквивалентности всех 26 738 строк исходного Rust, не являются покрытием всех публичных функций и не доказывают игровой запуск .hmod. Неперенесённые маршруты остаются за явным Rust fallback, а неизвестные мод API и функциональные расхождения перечислены отдельно. Windows/macOS и внешний production HTTP не проверялись.
