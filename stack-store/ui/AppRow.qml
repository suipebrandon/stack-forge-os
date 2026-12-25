import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T

// A small app entry. Extra buttons go before the main one.
T.AbstractButton {
    id: root
    property var app
    property var ui
    property string note: app.summary
    property bool main: true
    default property alias extra: buttons.data
    Layout.fillWidth: true
    Layout.preferredWidth: 1
    Layout.fillHeight: true
    implicitHeight: Math.max(78, content.implicitHeight + 28)
    hoverEnabled: true
    Accessible.name: app.name + ". " + note
    onClicked: ui.showApp(app.id)

    background: Item {
        Rectangle { width: parent.width; height: 1; anchors.bottom: parent.bottom; color: Theme.raised }
        Rectangle {
            anchors.fill: parent
            anchors.margins: 3
            radius: 10
            color: root.hovered ? "#101B31" : "transparent"
            border.width: root.visualFocus ? 2 : 0
            border.color: Theme.link
        }
    }
    contentItem: RowLayout {
        id: content
        spacing: 14
        AppTile {
            app: root.app
            size: 50
            source: root.ui.store.icons[root.app.id] || ""
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            Words {
                Layout.fillWidth: true
                text: root.app.name
                font.weight: Font.DemiBold
                color: "white"
            }
            Words {
                Layout.fillWidth: true
                text: root.note
                font.pixelSize: 15
                color: Theme.soft
            }
        }
        Row { id: buttons; spacing: 10 }
        AppButton { visible: root.main; app: root.app; ui: root.ui }
    }
}
