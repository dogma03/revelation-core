import QtQuick
import QtQuick.Layouts
import "PanelCatalog.js" as Catalog

GridLayout {
    required property string panelKey
    required property int gap
    readonly property var arrangement: Catalog.layout(panelKey,WidgetPrefs.values.panelContents?.[panelKey])
    columns: 1
    columnSpacing: 0
    rowSpacing: arrangement.compact ? Math.max(1,Math.floor(gap/2)) : gap
    function shown(key) { return Catalog.shown(arrangement,key) }
    // The largest block is the eight process rows. Reserve a small range
    // for related controls so they always move together.
    function slot(key, offset = 0) { return arrangement.order.indexOf(key)*12 + offset }
}
