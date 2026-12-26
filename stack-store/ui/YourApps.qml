import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T

Page {
    id: root
    property var ui
    readonly property var store: ui.store
    readonly property var updates: store.updates
    readonly property var mine: store.installed.filter(id => id in updates)
    readonly property int others: Object.keys(updates).length - mine.length
    readonly property bool updatingAll: store.job.action === "update" && store.job.id === ""

    Heading { Layout.fillWidth: true; text: "Your apps"; font.pixelSize: 40 }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 8
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Heading { Layout.fillWidth: true; text: "Updates" }
            Pill {
                visible: !root.updatingAll
                text: root.store.checkingUpdates ? "Checking" : "Check for updates"
                enabled: !root.store.checkingUpdates
                onClicked: root.store.checkUpdates()
            }
            Pill {
                visible: Object.keys(root.updates).length > 0
                text: root.updatingAll ? root.store.job.percent + "%" : "Update all"
                enabled: !root.updatingAll
                fill: Theme.orange
                ink: Theme.ink
                onClicked: root.ui.askUpdateAll()
            }
            Pill {
                visible: root.updatingAll
                plain: true
                text: "Stop"
                onClicked: root.store.stop("")
            }
        }
        Repeater {
            model: root.mine
            AppRow {
                id: row
                required property string modelData
                app: root.store.app(modelData)
                ui: root.ui
                main: false
                note: root.updates[modelData] > 0 ? "Download: " + Theme.size(root.updates[modelData]) : "A newer version is available"
                Pill {
                    readonly property bool working: root.store.job.id === row.modelData
                    text: working ? root.store.job.percent + "%" : "Update"
                    enabled: !working && !root.updatingAll && root.store.waiting.indexOf(row.modelData) < 0
                    fill: Theme.orange
                    ink: Theme.ink
                    Accessible.name: text + " " + row.app.name
                    onClicked: root.store.update(row.modelData)
                }
            }
        }
        Words {
            Layout.fillWidth: true
            color: Theme.soft
            visible: root.others > 0 || root.mine.length === 0
            text: root.others > 0 ? (root.mine.length ? "Also: " : "") + root.others
                      + (root.others === 1 ? " shared part has an update." : " shared parts have updates.")
                : root.store.checkedUpdates ? "Everything is up to date." : "Not checked yet."
        }
    }

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: limited.implicitHeight + 44
        radius: 14
        color: Theme.surface
        RowLayout {
            id: limited
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 24 }
            spacing: 24
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Words { Layout.fillWidth: true; text: "Limited internet"; font.pixelSize: 18; font.weight: Font.DemiBold }
                Words {
                    Layout.fillWidth: true
                    color: Theme.soft
                    text: root.store.limited
                        ? "On. The Store looks for updates and loads app pictures only when you ask."
                        : "Off. The Store looks for updates when it opens and shows app pictures. It never updates by itself."
                }
            }
            T.Switch {
                id: knob
                checked: root.store.limited
                implicitWidth: 52
                implicitHeight: 30
                Accessible.name: "Limited internet"
                onToggled: root.store.limited = checked
                indicator: Rectangle {
                    anchors.fill: parent
                    radius: 15
                    color: knob.checked ? Theme.orange : Theme.line
                    border.width: knob.visualFocus ? 2 : 0
                    border.color: "white"
                    Rectangle {
                        x: knob.checked ? parent.width - width - 4 : 4
                        anchors.verticalCenter: parent.verticalCenter
                        width: 22
                        height: 22
                        radius: 11
                        color: knob.checked ? Theme.ink : "white"
                        Behavior on x { NumberAnimation { duration: 120 } }
                    }
                }
            }
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 8
        Heading { Layout.fillWidth: true; text: "Installed" }
        Repeater {
            model: root.store.installed
            AppRow {
                id: entry
                required property string modelData
                app: root.store.app(modelData)
                ui: root.ui
                Pill {
                    plain: true
                    text: "Remove"
                    enabled: root.store.job.id !== entry.modelData
                    Accessible.name: "Remove " + entry.app.name
                    onClicked: root.ui.askRemove(entry.modelData)
                }
            }
        }
        Words {
            visible: root.store.installed.length === 0
            Layout.fillWidth: true
            text: root.store.ready ? "No apps from the Store yet." : "Looking\u2026"
            color: Theme.soft
        }
    }
}
