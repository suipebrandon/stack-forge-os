import QtQuick

Flow {
    id: root
    property var ids: []
    property var ui
    property real size: 64
    spacing: 12
    Repeater {
        model: root.ids
        AppTile {
            required property string modelData
            size: root.size
            app: root.ui.store.catalogue[modelData]
            source: root.ui.store.icons[modelData] || ""
        }
    }
}
