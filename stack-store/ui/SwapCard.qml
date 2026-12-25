import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T

// "GIMP instead of Photoshop"
T.AbstractButton {
    id: root
    property var swap
    property var ui
    readonly property var app: ui.store.catalogue[swap.app]
    Layout.fillWidth: true
    Layout.preferredWidth: 1
    Layout.fillHeight: true
    implicitHeight: content.implicitHeight + 40
    hoverEnabled: true
    padding: 20
    Accessible.name: app.name + " instead of " + swap.windows + ". " + swap.why
    onClicked: ui.showApp(swap.app)

    background: Rectangle {
        radius: 14
        color: root.hovered ? "#1A2745" : Theme.surface
        border.width: root.visualFocus ? 2 : 0
        border.color: Theme.link
    }
    contentItem: RowLayout {
        id: content
        spacing: 18
        AppTile { app: root.app; source: root.ui.store.icons[root.swap.app] || "" }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Words {
                Layout.fillWidth: true
                text: root.app.name
                font.pixelSize: 18
                font.weight: Font.DemiBold
                color: "white"
            }
            Words { Layout.fillWidth: true; text: "instead of " + root.swap.windows }
            Words { Layout.fillWidth: true; text: root.swap.why; font.pixelSize: 15; color: Theme.soft }
        }
        AppButton { app: root.app; ui: root.ui }
    }
}
