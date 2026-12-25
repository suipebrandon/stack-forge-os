import QtQuick

// Install, progress, Update or Open, depending on the app's state.
Pill {
    id: root
    property var app
    property var ui
    property bool big: false
    readonly property var store: ui.store
    readonly property bool working: store.job.id === app.id
    readonly property bool waiting: store.waiting.indexOf(app.id) >= 0
    readonly property bool here: store.installed.indexOf(app.id) >= 0

    implicitHeight: big ? 46 : 38
    implicitWidth: Math.max(contentItem.implicitWidth + (big ? 56 : 40), 86)
    text: working ? (store.job.action === "remove" ? "Removing" : store.job.percent + "%")
                  : waiting ? "Waiting" : here ? "Open" : "Install"
    fill: here || working || waiting ? Theme.raised : Theme.orange
    ink: here || working || waiting ? "white" : Theme.ink
    enabled: store.ready
    Accessible.name: working || waiting ? app.name + ", " + text : text + " " + app.name
    onClicked: {
        if (working || waiting) ui.showApp(app.id)
        else if (here) store.open(app.id)
        else ui.askInstall(app.id)
    }
}
