import QtQuick
import QtQuick.Layouts

Page {
    id: root
    property var ui
    property string title
    property var ids: []
    spacing: 24

    Heading { Layout.fillWidth: true; text: root.title; font.pixelSize: 40 }
    AppGrid { ids: root.ids; ui: root.ui }
    Words {
        visible: root.ids.length === 0
        Layout.fillWidth: true
        text: "No apps match. Check the spelling, or pick a category on the left."
        font.pixelSize: 17
        color: Theme.soft
    }
}
