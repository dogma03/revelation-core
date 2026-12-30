.pragma library

// The first entry names the panel. Blocks have an ID, two translated
// labels, an optional required flag and an optional hidden-by-default flag.
const panels = {
    power: [
        ["Питание","Power"],
        ["header","Заголовок","Header"],
        ["minimal","Минимализм","Minimal mode"],
        ["privacy","Демонстрация экрана","Presentation mode"],
        ["idle","Снятие паузы заставки","Resume idle"],
        ["actions","Действия сеанса","Session actions",true]
    ],
    actions: [
        ["Кнопки питания","Power buttons"],
        ["lock","Блокировка","Lock",true],
        ["screenshot","Снимок экрана","Screenshot"],
        ["logout","Выход из сеанса","Log out"],
        ["suspend","Сон","Suspend"],
        ["reboot","Перезагрузка","Reboot"],
        ["shutdown","Выключение","Shut down"]
    ],
    battery: [
        ["Батарея","Battery"],
        ["charge","Процент заряда","Charge level",true],
        ["profile","Режим питания","Power mode"],
        ["rate","Мощность и состояние","Power and status"],
        ["time","Время до заряда или разряда","Time to charge or discharge"],
        ["forecast","Прогноз к заданному часу","Target time forecast"],
        ["health","Износ и циклы","Health and cycles"],
        ["capacity","Ёмкость","Capacity"],
        ["history","Графики","Charts"]
    ],
    calendar: [
        ["Календарь","Calendar"],
        ["header","Месяц и навигация","Month navigation"],
        ["week","Дни недели","Weekdays"],
        ["days","Сетка месяца","Dates",true],
        ["today","Дата сегодня","Today's date"]
    ],
    notifications: [
        ["Уведомления","Notifications"],
        ["header","Заголовок и быстрые действия","Title and shortcuts"],
        ["count","Счётчики","Counters"],
        ["list","История и правила","History and rules",true],
        ["footer","Очистка и управление","Clear and manage"]
    ],
    wifi: [
        ["Wi-Fi","Wi-Fi"],
        ["header","Питание и поиск","Power and scan",true],
        ["status","Текущее подключение","Connection details"],
        ["list","Список сетей","Networks"],
        ["footer","Подсказка","Help"]
    ],
    bluetooth: [
        ["Bluetooth","Bluetooth"],
        ["header","Питание и поиск","Power and scan",true],
        ["status","Состояние адаптера","Adapter status"],
        ["list","Устройства","Devices"],
        ["footer","Подсказка","Help"]
    ],
    system: [
        ["Процессы","Processes"],
        ["header","Время работы","Uptime"],
        ["labels","Названия столбцов","Column labels"],
        ["list","Процессы","Process list",true],
        ["footer","Быстрые действия","Quick actions"]
    ],
    wallpaper: [
        ["Обои","Wallpapers"],
        ["header","Количество файлов","File count"],
        ["gallery","Галерея","Gallery",true],
        ["palette","Палитра и фильтры","Palette and filters"],
        ["footer","Дополнительные действия","More actions"]
    ],
    capture: [
        ["Доступ к устройствам","Device access"],
        ["header","Заголовок","Header"],
        ["list","Используемые устройства","Active devices",true],
        ["footer","Подсказка","Help"]
    ],
    audio: [
        ["Микшер","Mixer"],
        ["header","Заголовок и переключение","Title and switch",true],
        ["volume","Громкость и отключение звука","Master volume and mute",false,true],
        ["list","Приложения и выходы","Apps and outputs",true]
    ],
    media: [
        ["Плеер","Player"],
        ["art","ASCII-обложка","ASCII cover"],
        ["title","Название","Title",true],
        ["artist","Исполнитель","Artist"],
        ["seek","Перемотка","Seek bar"],
        ["controls","Воспроизведение","Playback controls"]
    ]
}

function layout(name, saved) {
    const blocks = panels[name].slice(1)
    const ids = blocks.map(block => block[0])
    const order = []
    for (const id of Array.isArray(saved?.order) ? saved.order : []) {
        if (ids.includes(id) && !order.includes(id)) order.push(id)
    }
    const hidden = []
    const savedHidden = Array.isArray(saved?.hidden) ? saved.hidden : null
    for (const block of blocks) {
        const key = block[0]
        const known = order.includes(key)
        if (!known) order.push(key)
        if (block[3]) continue
        // An old profile can have only a visibility list. New optional
        // blocks stay off until they appear in an explicitly saved order.
        if (savedHidden?.includes(key) || (block[4] && (!known || !savedHidden))) hidden.push(key)
    }
    return {order,hidden,compact: saved?.compact === true}
}

function shown(config, key) {
    return config.order.includes(key) && !config.hidden.includes(key)
}

function move(config,key,to) {
    const from = config.order.indexOf(key)
    if (from < 0 || from === to || to < 0 || to >= config.order.length) return config
    const order = config.order.slice()
    order.splice(from,1)
    order.splice(to,0,key)
    return Object.assign({},config,{order})
}
