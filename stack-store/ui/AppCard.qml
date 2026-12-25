import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T

T.AbstractButton {
    id: root
    property var app
    property var ui
    Layout.fillWidth: true
    Layout.preferredWidth: 1
    Layout.fillHeight: true
    implicitHeight: content.implicitHeight + 44
    hoverEnabled: true
    padding: 22
    Accessible.name: app.name + ". " + app.summary + ". " + app.label
    onClicked: ui.showApp(app.id)

    background: Rectangle {
        radius: 14
        color: root.hovered ? "#1A2745" : Theme.surface
        border.width: root.visualFocus ? 2 : 0
        border.color: Theme.link
    }
    contentItem: RowLayout {
        id: content
        spacing: 20
        AppTile {
            app: root.app
            source: root.ui.store.icons[root.app.id] || ""
            Layout.alignment: Qt.AlignTop
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            spacing: 12
            RowLayout {
                Layout.fillWidth: true
                spacing: 12
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 1
                    Words {
                        Layout.fillWidth: true
                        text: root.app.name
                        font.pixelSize: 18
                        font.weight: Font.DemiBold
                        color: "white"
                    }
                    Words {
                        Layout.fillWidth: true
                        text: root.app.developer
                        font.pixelSize: 15
                        color: Theme.soft
                    }
                }
                AppButton {
                    app: root.app
                    ui: root.ui
                    Layout.alignment: Qt.AlignTop
                }
            }
            Words { Layout.fillWidth: true; text: root.app.summary }
            Flow {
                Layout.fillWidth: true
                spacing: 20
                Meter { app: root.app }
                Kind { app: root.app }
            }
        }
    }
}
