import QtQuick
import QtQuick.Layouts

// Apps from Flathub's whole library, a page at a time.
ColumnLayout {
    id: root
    property var ui
    property string name // "category:Games" or "search:chess"
    property string title
    property string thing: "apps"
    readonly property var list: ui.store.lists[name] || ({ state: "loading", pages: 0, more: false, total: 0, error: "" })
    Layout.fillWidth: true
    spacing: 16

    onNameChanged: later.restart()
    // Waits for a pause in typing, so that one search is one question.
    Timer { id: later; interval: root.name.startsWith("search:") ? 500 : 0; running: true; onTriggered: root.ui.store.openList(root.name) }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 4
        Heading { Layout.fillWidth: true; text: root.title }
        Words {
            Layout.fillWidth: true
            visible: root.list.pages > 0
            color: Theme.soft
            text: root.list.total === 0 ? "Nothing found on Flathub."
                : root.list.total + " " + (root.list.total === 1 ? root.thing.slice(0, -1) : root.thing)
                  + ". \u201cNot tested yet\u201d means nobody has tried it on Stack Forge OS."
        }
    }
    Repeater {
        model: root.list.pages
        AppGrid {
            required property int index
            ids: root.ui.store.page(root.name, index)
            ui: root.ui
        }
    }
    Words {
        visible: root.list.state === "loading"
        text: "Asking Flathub\u2026"
        color: Theme.soft
    }
    Words {
        visible: root.list.state === "failed"
        Layout.fillWidth: true
        text: root.list.error
        color: Theme.soft
    }
    Pill {
        visible: root.list.state === "failed" || (root.list.state === "ready" && root.list.more)
        text: root.list.state === "failed" ? "Try again" : "Show more"
        implicitHeight: 44
        onClicked: root.ui.store.moreOf(root.name)
    }
}
