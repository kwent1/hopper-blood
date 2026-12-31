#!/usr/bin/env bash
# Тестирование всего workspace. Исполняемые host-effect тесты выбирают native.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
BLOOD="${BLOOD:-blood}"
"$BLOOD" --version | grep -Eq '^blood 0\.0\.29([[:space:]]|$)' || {
  printf >&2 'Требуется Blood 0.0.29\n'; exit 1;
}
"$BLOOD" pkg fetch
"$BLOOD" --frozen --all-errors check
BLOOD_NO_VERDICT_CACHE=1 "$BLOOD" --frozen test
"$BLOOD" --frozen lint
