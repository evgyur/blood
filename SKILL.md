---
name: blood
description: Use when a task involves the Blood programming language, .blood files, package.blood, workspace.blood, Blood compiler errors, porting code to Blood, or benchmarking Blood binaries.
---

# Blood в DSH

Версию задаёт проект: сначала проверь инструкции, манифест и закреплённый SDK. Для нового эксперимента на Linux x86_64 используй локальный SDK:

```bash
sdk="$HOME/.cache/blood-sdk/0.0.26"
b="$sdk/blood"
"$b" --version
clang --version
```

Сверяй синтаксис с `$sdk/share/skill/SKILL.md`, API с `std.sig`, `pkg.sig` рядом и примерами в `examples/`. Не переноси Rust-синтаксис наугад: `let i: u64 = 0`, `i += 1`, аргументы `mut x` / `move x`, эффекты после результата `needs { ... } fails { ... }`. Если кэш очищен, официальный архив https://github.com/anomalyco/blood/releases/download/v0.0.26/blood-0.0.26-linux-x86_64.tar.gz имеет SHA-256 `48d8559540831112ae35d5699db990eec5176566eee8e3ac29505fd34e62c1e6`. Сверь до распаковки в пустой каталог. Не обновляй проект автоматически.

## Новый CLI с нуля (только новый пустой каталог)

Если задан рабочий каталог, он заменяет **root, не project**. Сразу создай `$root/project` для исходников. При каждом новом вызове bash повтори из исходного HOME:

```bash
# root — ранее выбранный абсолютный путь к рабочему каталогу
b="$HOME/.cache/blood-sdk/0.0.26/blood"
cd "${root:?}/project" || exit 1
export HOME="$root" TMPDIR="$root"
test -f package.blood || exit 1
"$b" check
```

Для нового временного примера с нуля:

```bash
b="$HOME/.cache/blood-sdk/0.0.26/blood"
root=$(mktemp -d) || exit 1
mkdir "$root/project" || exit 1
cd "$root/project" || exit 1
export HOME="$root"
printf '%s\n' 'Package { name: "demo", entry: "demo.main" }' > package.blood
cat > main.blood <<'BLOOD'
namespace demo

pub fn twice(x: u64) -> u64 { x + x }

test "double" { assert twice(21) == 42 }

pub fn main() -> u8 {
    if twice(21) == 42 { return 0 }
    1
}
BLOOD
"$b" test && "$b" check && "$b" lint && "$b" build --release -o "$root/demo" && "$root/demo"
```

Вызовы bash независимы: сохрани фактический root и повторно задай абсолютный путь к SDK **до** смены HOME. Не подменяй HOME существующего проекта без причины.

| Симптом | Проверка |
|---|---|
| Нет package / entry | Запускай из каталога с `package.blood`; `entry` = namespace + `.main`, не путь к файлу и не лишний аргумент build. |
| Ошибка store/cache | HOME абсолютный, без `..`, кэш вне дерева исходников. Не бери чужой `.blood/`. |
| Тесты зелёные, CLI не работает | `test` не обязательно проверяет main. Выполни check, lint, сборку и прогон бинарника с проверкой вывода. |

Для портов сравни результаты с исходной функцией на тех же входах и граничных случаях. Для скорости — release, одинаковый ввод/вывод, прогрев, медиана и peak RSS. Отделяй запуск процесса от времени алгоритма. Pre-alpha: не используй для боевых ключей, криптографии и TLS; эффекты не заменяют песочницу.
