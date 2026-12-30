# Revelation · Основа

Общие настройки, тема, команды Quickshell. Без окон и фонового опроса. Другие модули не нужны.

Для отдельных функций в Arch Linux используются пакеты `quickshell`.

## Установка без Control

Для начала нужны Git и Python 3.12 или новее. Запусти из клона этого репозитория в сеансе Wayland с Quickshell.

```bash
./install.sh --plan
./install.sh
~/.local/bin/revelation start
```

Одна основа работает без окон. Чтобы собрать несколько компонентов сразу, положи репозитории рядом и выполни, например, `./install.sh --offline bar widgets`. Для такого набора нужны `revelation-bar`, `revelation-widgets` и `revelation-services`.

Обычная установка выполняется от пользователя. На Arch Linux `./install.sh --deps` дополнительно предложит установить пакеты через sudo и pacman, включая Rust с Cargo. Для локальных модулей используется последний коммит. Повторный запуск обновляет модуль и его зависимости, сохраняя другие выбранные компоненты. Для переноса старого цельного профиля сначала проверь `./install.sh --migrate --plan`. Вариант `--migrate` заменит его этим набором. Для возврата выполни `~/.local/bin/revelation rollback` и снова `~/.local/bin/revelation start`.

## Настройки

Открой [пример common.toml](profile/defaults/common.toml) или редактируй свою копию. Изменения подхватываются после сохранения. При ошибке сохраняются рабочие значения.

```bash
~/.local/bin/revelation config edit common
~/.local/bin/revelation config check common
```

Общие параметры находятся в `common.toml`. Команда `revelation config show common` выводит действующие значения, `revelation config apply common` повторно применяет все указанные поля. Обновление сохраняет файлы пользователя. Удаление через `revelation remove core` доступно, пока модуль не нужен другим компонентам.

## Как устроен запуск

Команда `revelation` формирует `shell.qml` из `profile/shell.qml.in` и точек входа выбранных модулей. `ModuleSet.js` содержит фактический набор компонентов, `Modules.qml` предоставляет доступ к их объектам. Для проверки IPC после запуска используй `qs -c kiroshi ipc call kiroshi modules`. Окна появятся при установке соответствующих компонентов.

## Устройство модуля

В `module.json` хранится контракт версии 1. Точка входа — `SessionActions.qml`. Содержимое `profile/` попадает в общий профиль Quickshell только после выбора модуля. Для общего выпуска обнови каталог и установщики командой `tools/repos.py commit` в репозитории Control.

Исходная версия выделена из [dogma03/Revelation-shell](https://github.com/dogma03/Revelation-shell) на коммите `de6e0cf`. Там сохранена история до разделения.
