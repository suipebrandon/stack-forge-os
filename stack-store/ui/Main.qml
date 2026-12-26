import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

ApplicationWindow {
    id: root
    required property var store
    property var trail: [] // pages to go back to
    property var here: ({ page: "explore" })
    readonly property var categories: store.categories

    width: 1280
    height: 860
    minimumWidth: 820
    minimumHeight: 690
    visible: true
    title: "Stack Store"
    color: Theme.page
    font.family: Theme.body
    font.pixelSize: 16

    function go(page, title, ids) {
        trail = trail.concat([here])
        show({ page: page, title: title || "", ids: ids || [] })
    }
    function goBack() {
        if (trail.length === 0) return
        const last = trail[trail.length - 1]
        trail = trail.slice(0, -1)
        show(last)
    }
    function show(place) {
        here = place
        if (place.page !== "search") field.clear()
        const values = { ui: root }
        let file = "Listing.qml"
        if (place.page === "explore") file = "Explore.qml"
        else if (place.page === "games") file = "Games.qml"
        else if (place.page === "windows") file = "WindowsApps.qml"
        else if (place.page === "yours") file = "YourApps.qml"
        else if (place.page === "app") { file = "AppPage.qml"; values.appId = place.title }
        else {
            values.title = place.page === "search" ? "Results for \u201c" + place.title + "\u201d" : place.title
            values.ids = place.page === "category" ? store.picks(place.title)
                       : place.page === "search" ? store.search(place.title) : place.ids
            values.library = place.page === "category" || place.page === "search" ? place.page + ":" + place.title : ""
        }
        view.setSource(file, values)
    }
    function find(words) {
        const text = words.trim()
        if (here.page !== "search") {
            if (text === "") return
            trail = trail.concat([here])
        }
        if (text === "") goBack()
        else show({ page: "search", title: text, ids: [] })
    }
    function showApp(id) { if (store.app(id).id && (here.page !== "app" || here.title !== id)) go("app", id) }
    function askInstall(id) { ask.ask("install", id) }
    function askRemove(id) { ask.ask("remove", id) }
    function askUpdateAll() { ask.ask("updateAll", "") }

    // Download size in words, for an app's details.
    function downloadText(details) {
        if (details.state === "failed") return "Unknown"
        if (details.state !== "ready") return "Checking\u2026"
        if (details.download < 0) return "Size unknown"
        if (details.shared < 0) return Theme.size(details.download) + ", plus shared parts"
        if (details.download + details.shared === 0) return "Nothing, it is already here"
        return (details.shared > 0 ? "About " : "") + Theme.size(details.download + details.shared)
    }

    Component.onCompleted: show(here)
    onActiveChanged: if (active && store.ready) store.refresh()
    onClosing: close => {
        if (store.job.id !== undefined) {
            close.accepted = false
            ask.ask("close", "")
        }
    }
    Shortcut { sequences: [StandardKey.Find]; onActivated: field.forceActiveFocus() }
    Shortcut { sequences: [StandardKey.Back, "Alt+Left"]; onActivated: root.goBack() }

    Connections {
        target: root.store
        function onFileReady(id) { root.askInstall(id) }
        function onMessage(text, problem) { notice.tell(text, problem) }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        Rectangle {
            Layout.fillHeight: true
            implicitWidth: 240
            color: Theme.side
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 12
                anchors.topMargin: 18
                spacing: 4
                RowLayout {
                    Layout.leftMargin: 12
                    Layout.bottomMargin: 20
                    spacing: 12
                    Image { source: "art/logo.svg"; sourceSize: Qt.size(60, 62); Layout.preferredWidth: 30; Layout.preferredHeight: 31 }
                    Heading { text: "Stack Store"; font.pixelSize: 22 }
                }
                SideItem {
                    text: "Explore"
                    glyph: "explore"
                    checked: root.here.page === "explore"
                    onClicked: root.go("explore")
                }
                Repeater {
                    model: root.categories
                    SideItem {
                        required property string modelData
                        text: modelData
                        glyph: Theme.categoryIcons[modelData]
                        checked: modelData === "Games" ? root.here.page === "games"
                                                       : root.here.page === "category" && root.here.title === modelData
                        onClicked: modelData === "Games" ? root.go("games") : root.go("category", modelData)
                    }
                }
                SideItem {
                    text: "Windows apps"
                    glyph: "windows"
                    checked: root.here.page === "windows"
                    onClicked: root.go("windows")
                }
                Item { Layout.fillHeight: true }
                SideItem {
                    text: "Your apps"
                    glyph: "installed"
                    badge: Object.keys(root.store.updates).length
                    checked: root.here.page === "yours"
                    onClicked: root.go("yours")
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0
            RowLayout {
                Layout.fillWidth: true
                Layout.margins: 14
                Layout.leftMargin: 20
                Layout.rightMargin: 20
                spacing: 16
                Item {
                    Layout.preferredWidth: 100
                    implicitHeight: 44
                    Pill {
                        anchors.verticalCenter: parent.verticalCenter
                        visible: root.trail.length > 0
                        text: "Back"
                        onClicked: root.goBack()
                    }
                }
                Item { Layout.fillWidth: true }
                TextField {
                    id: field
                    Layout.fillWidth: true
                    Layout.preferredWidth: 460
                    Layout.maximumWidth: 460
                    implicitHeight: 44
                    leftPadding: 46
                    placeholderText: "Search for apps"
                    placeholderTextColor: Theme.hint
                    color: "white"
                    selectionColor: Theme.orange
                    selectedTextColor: Theme.ink
                    font.family: Theme.body
                    font.pixelSize: 16
                    maximumLength: 60
                    Accessible.name: "Search for apps"
                    onTextEdited: root.find(text)
                    Keys.onEscapePressed: { clear(); root.find("") }
                    background: Rectangle {
                        radius: 10
                        color: Theme.side
                        border.color: field.activeFocus ? Theme.link : Theme.line
                        Icon { name: "search"; x: 14; anchors.verticalCenter: parent.verticalCenter; color: Theme.soft }
                    }
                }
                Item { Layout.fillWidth: true }
                Item { Layout.preferredWidth: 100 }
            }
            Loader {
                id: view
                Layout.fillWidth: true
                Layout.fillHeight: true
            }
        }
    }

    // Results and problems, at the bottom of the window.
    Rectangle {
        id: notice
        property bool problem: false
        function tell(text, isProblem) {
            words.text = text
            problem = isProblem
            visible = true
            if (isProblem) hide.stop()
            else hide.restart()
        }
        visible: false
        anchors { bottom: parent.bottom; bottomMargin: 24; horizontalCenter: parent.horizontalCenter; horizontalCenterOffset: 120 }
        width: Math.min(620, root.width - 300)
        height: line.implicitHeight + 28
        radius: 14
        color: Theme.raised
        border.color: problem ? Theme.link : Theme.line
        Accessible.role: Accessible.AlertMessage
        Accessible.name: words.text
        Timer { id: hide; interval: 6000; onTriggered: notice.visible = false }
        RowLayout {
            id: line
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 18 }
            spacing: 14
            Icon { name: notice.problem ? "warn" : "ok"; color: notice.problem ? Theme.link : Theme.text }
            Words { id: words; Layout.fillWidth: true }
            Pill { plain: true; text: "Close"; onClicked: notice.visible = false }
        }
    }

    Ask { id: ask; ui: root }
}
