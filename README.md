# Revelation · Основа

Общие настройки, тема, команды Quickshell. Без окон и фонового опроса. Другие модули не нужны.

Для отдельных функций в Arch Linux используются пакеты `quickshell`.

Положи этот Git-репозиторий в общую папку рядом с зависимостями под именем `revelation-core`. Для чистого профиля после установки Control выполни из корня модуля

```bash
~/.local/bin/revelation install --source "$(dirname "$PWD")" core
~/.local/bin/revelation start
```

Если уже есть цельный профиль, сначала открой «Модули» в Control и перенеси его. В локальном режиме устанавливается HEAD. Для обновления и удаления доступны `revelation update core` и `revelation remove core`. Предпросмотр зависимостей и пакетов доступен через `revelation install --plan core`.

## Как устроен запуск

Менеджер Control формирует `shell.qml` из `profile/shell.qml.in` и точек входа выбранных модулей. `ModuleSet.js` содержит фактический набор компонентов, `Modules.qml` предоставляет доступ к их объектам. Для проверки IPC после запуска используй `qs -c kiroshi ipc call kiroshi modules`. Окна появятся при установке соответствующих компонентов.

## Устройство модуля

В `module.json` хранится контракт версии 1. Точка входа — `SessionActions.qml`. Содержимое `profile/` попадает в общий профиль Quickshell только после выбора модуля. Изменения в контракте требуют обновления каталога в репозитории Control.

Исходная версия выделена из [dogma03/Revelation-shell](https://github.com/dogma03/Revelation-shell) на коммите `de6e0cf`. Там сохранена история до разделения.
