# Воспроизводимая проверка архивов официальным валидатором Horizon

Скачайте официальный snapshot `https://codeload.github.com/horizon-rust/horizon/tar.gz/b7fad5b4222906033b3a3621924169e9256b1eee`, извлеките его в соседний каталог `blood/qa/source/` (`--strip-components=1`). Он не включён в наш форк. Использовали Rust 1.101.0.

Из корня checkout:

```sh
cd blood/qa/horizon-admission
cargo run --locked -- ../../artifacts/*.hmod
```

Rust wrapper вызывает неизменённые `horizon_mod_package::Package::read` и `Content::read` для каждого файла. Он не запускает игру, не компилирует нативные расширения и не регистрирует моды. Ожидаемый результат — три успешных приёма. Контент-пакеты не содержат нативного кода.
