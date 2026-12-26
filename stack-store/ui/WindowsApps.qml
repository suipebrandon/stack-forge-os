import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts

// Windows apps, the user's own files, and Linux apps that do the same job.
Page {
    id: root
    property var ui

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 8
        Heading { Layout.fillWidth: true; text: "Windows apps"; font.pixelSize: 40 }
        Words {
            Layout.fillWidth: true
            text: "They install and open like any other app. Each one lives in a space of its own, away from your files."
            font.pixelSize: 17
            color: Theme.soft
        }
    }

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: own.implicitHeight + 56
        radius: 18
        color: "#6DB3F8"
        RowLayout {
            id: own
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 32 }
            spacing: 24
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                Heading { Layout.fillWidth: true; text: "Have your own file?"; color: Theme.ink }
                Words {
                    Layout.fillWidth: true
                    text: "Choose a file that ends in .exe or .msi. Not every app will work, and games come later."
                    font.pixelSize: 17
                    color: Theme.ink
                }
            }
            Pill { text: "Choose a file"; implicitHeight: 46; fill: Theme.ink; onClicked: picker.open() }
        }
    }
    FileDialog {
        id: picker
        title: "Choose a Windows app"
        nameFilters: ["Windows apps (*.exe *.EXE *.msi *.MSI)"]
        onAccepted: root.ui.store.openFile(selectedFile)
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 16
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 4
            Heading { Layout.fillWidth: true; text: "Windows apps to try" }
            Words {
                Layout.fillWidth: true
                text: "The first one also downloads Windows support, once. You see the size before you agree."
                color: Theme.soft
            }
        }
        AppGrid { ids: root.ui.store.windowsApps; ui: root.ui }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 16
        SectionTitle { title: "Used to one of these? Try the Linux version" }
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
}
