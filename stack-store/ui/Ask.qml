import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// The question shown before anything is installed, removed or updated.
Popup {
    id: root
    property var ui
    property string action
    property string appId
    readonly property var app: appId ? ui.store.app(appId) : undefined
    readonly property string name: app ? app.name : ""
    readonly property var details: ui.store.details[appId] || ({ state: "loading" })
    readonly property var updates: ui.store.updates

    function ask(what, id) {
        action = what
        appId = id
        if (what === "install") ui.store.loadDetails(id)
        open()
        cancel.forceActiveFocus()
    }

    parent: Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(480, parent.width - 40)
    height: Math.min(implicitHeight, parent.height - 40)
    padding: 30
    modal: true
    focus: true
    closePolicy: Popup.CloseOnEscape
    Overlay.modal: Rectangle { color: "#B8050A14" }
    background: Rectangle { radius: 18; color: Theme.surface; border.color: Theme.line }

    contentItem: ColumnLayout {
        spacing: 20
        RowLayout {
            Layout.fillWidth: true
            spacing: 18
            Loader {
                active: root.app !== undefined
                visible: active
                sourceComponent: AppTile { app: root.app; ui: root.ui }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Heading {
                    Layout.fillWidth: true
                    text: root.action === "install" ? "Install " + root.name + "?"
                        : root.action === "remove" ? "Remove " + root.name + "?"
                        : root.action === "close" ? "Stop and close?" : "Update everything?"
                }
                Words {
                    visible: root.action === "install" || root.action === "updateAll"
                    Layout.fillWidth: true
                    color: Theme.soft
                    text: "Download: " + (root.action === "install" ? root.ui.downloadText(root.details)
                        : Theme.size(Object.values(root.updates).reduce((sum, size) => sum + size, 0)))
                }
            }
        }
        Flickable {
            visible: root.action === "install"
            Layout.fillWidth: true
            Layout.fillHeight: true
            implicitHeight: uses.implicitHeight
            contentHeight: uses.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { }
            ColumnLayout {
                id: uses
                width: parent.width
                spacing: 16
                Words {
                    visible: root.details.state === "ready"
                    Layout.fillWidth: true
                    text: root.name + " will be able to use"
                    font.weight: Font.DemiBold
                }
                Permissions { Layout.fillWidth: true; ui: root.ui; appId: root.action === "install" ? root.appId : "" }
                Words {
                    visible: root.app !== undefined && root.app.experimental
                    Layout.fillWidth: true
                    text: "This app is experimental. Expect problems, and keep copies of your work."
                    color: Theme.link
                }
                Words {
                    visible: root.appId.startsWith("windows.file.")
                    Layout.fillWidth: true
                    text: "This is your own file. Install it only if you trust where it came from. If its installer opens, follow its steps and close it at the end."
                    color: Theme.link
                }
                Words {
                    visible: root.app !== undefined && root.app.untested
                    Layout.fillWidth: true
                    text: "Nobody has tested this app on Stack Forge OS yet." + (root.app && root.app.trust ? " " + root.app.trust : "")
                    color: Theme.soft
                }
            }
        }
        Words {
            visible: root.action === "remove" || root.action === "close"
            Layout.fillWidth: true
            color: Theme.soft
            text: root.action === "remove" ? (root.app && root.app.kind === "Windows"
                    ? "Its settings and anything saved inside the app are deleted too. Files in the folder \u201cWindows apps\u201d stay."
                    : "Its settings and the files you made stay on this computer.")
                                           : "The Store is still installing or updating. If you close it now, that work stops."
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Item { Layout.fillWidth: true }
            Pill {
                id: cancel
                implicitHeight: 44
                text: root.action === "close" ? "Keep going" : "Not now"
                onClicked: root.close()
            }
            Pill {
                implicitHeight: 44
                fill: Theme.orange
                ink: Theme.ink
                enabled: root.action !== "install" || root.details.state === "ready"
                text: ({ install: "Install", remove: "Remove", updateAll: "Update all", close: "Stop and close" })[root.action] || ""
                onClicked: {
                    root.close()
                    if (root.action === "install") root.ui.store.install(root.appId)
                    else if (root.action === "remove") root.ui.store.remove(root.appId)
                    else if (root.action === "updateAll") root.ui.store.update("")
                    else Qt.quit()
                }
            }
        }
    }
}
