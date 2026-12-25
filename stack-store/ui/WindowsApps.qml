import QtQuick
import QtQuick.Layouts

// For people coming from Windows. Shows only what really works today.
Page {
    id: root
    property var ui

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 8
        Heading { Layout.fillWidth: true; text: "Coming from Windows?"; font.pixelSize: 40 }
        Words {
            Layout.fillWidth: true
            text: "These apps are made for Linux, and most of them are free."
            font.pixelSize: 17
            color: Theme.soft
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 16
        SectionTitle { title: "Used to one of these?" }
        GridLayout {
            Layout.fillWidth: true
            columns: width >= 756 ? 2 : 1
            uniformCellWidths: true
            columnSpacing: 16
            rowSpacing: 16
            Repeater {
                model: root.ui.store.alternatives
                SwapCard {
                    required property var modelData
                    swap: modelData
                    ui: root.ui
                }
            }
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 6
        SectionTitle { title: "The same apps as on Windows" }
        AppGrid { small: true; ids: root.ui.store.collections.familiar; ui: root.ui }
    }

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: later.implicitHeight + 52
        radius: 18
        color: "#6DB3F8"
        ColumnLayout {
            id: later
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 32 }
            spacing: 6
            Heading { Layout.fillWidth: true; text: "Have an .exe or .msi file?"; color: Theme.ink }
            Words {
                Layout.fillWidth: true
                text: "Stack Forge OS cannot open these yet. We are working on it, and each app will show how well it runs before you install it."
                font.pixelSize: 17
                color: Theme.ink
            }
        }
    }
}
