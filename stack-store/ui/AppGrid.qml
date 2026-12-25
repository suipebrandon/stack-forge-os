import QtQuick
import QtQuick.Layouts

GridLayout {
    id: root
    property var ids: []
    property var ui
    property bool small: false
    readonly property int wanted: Math.max(1, Math.floor((width + columnSpacing) / ((small ? 290 : 370) + columnSpacing)))
    Layout.fillWidth: true
    columns: small ? Math.min(3, wanted) : Math.min(2, wanted)
    uniformCellWidths: true
    columnSpacing: small ? 26 : 16
    rowSpacing: small ? 0 : 16

    Repeater {
        model: root.small ? [] : root.ids
        AppCard {
            required property string modelData
            app: root.ui.store.catalogue[modelData]
            ui: root.ui
        }
    }
    Repeater {
        model: root.small ? root.ids : []
        AppRow {
            required property string modelData
            app: root.ui.store.catalogue[modelData]
            ui: root.ui
        }
    }
    // Keeps one lonely card at half width.
    Item {
        visible: !root.small && root.ids.length === 1 && root.columns > 1
        Layout.fillWidth: true
        Layout.preferredWidth: 1
    }
}
