import QtQuick
import QtQuick.Layouts

Page {
    id: root
    property var ui
    property string appId
    readonly property var store: ui.store
    readonly property var app: store.app(appId)
    readonly property var details: store.details[appId] || ({ state: "loading" })
    readonly property var about: store.about[appId] || ({ text: "", pictures: [], available: 0, loaded: false, asked: false })
    readonly property bool working: store.job.id === appId || store.waiting.indexOf(appId) >= 0
    readonly property bool here: store.installed.indexOf(appId) >= 0
    spacing: 32

    Component.onCompleted: {
        store.loadDetails(appId)
        store.loadAbout(appId, !store.limited)
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 28
        AppTile { app: root.app; size: 128; ui: root.ui }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 6
            Heading { Layout.fillWidth: true; text: root.app.name; font.pixelSize: 44 }
            Words { Layout.fillWidth: true; text: root.app.summary; font.pixelSize: 18; color: Theme.soft }
            RowLayout {
                visible: root.app.trust !== ""
                Layout.fillWidth: true
                spacing: 8
                Icon {
                    readonly property bool confirmed: root.app.trust.startsWith("Publisher confirmed")
                    name: confirmed ? "ok" : "warn"
                    size: 18
                    color: confirmed ? Theme.text : Theme.link
                }
                Words { Layout.fillWidth: true; text: root.app.trust; font.pixelSize: 15; color: Theme.soft }
            }
        }
        Pill {
            visible: root.here && !root.working
            plain: true
            text: "Remove"
            onClicked: root.ui.askRemove(root.appId)
        }
        Pill {
            visible: root.working && root.store.job.action !== "remove"
            plain: true
            text: "Stop"
            onClicked: root.store.stop(root.appId)
        }
        AppButton { app: root.app; ui: root.ui; big: true }
    }

    Rectangle {
        visible: root.store.job.id === root.appId
        Layout.fillWidth: true
        implicitHeight: 6
        radius: 3
        color: Theme.raised
        Rectangle {
            width: parent.width * (root.store.job.percent || 0) / 100
            height: parent.height
            radius: 3
            color: Theme.orange
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 20
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.raised }
        GridLayout {
            Layout.fillWidth: true
            columns: width > 640 ? 4 : 2
            uniformCellWidths: true
            rowSpacing: 20
            Fact { title: "Will it work here?"; Meter { app: root.app } }
            Fact { title: "Kind of app"; Kind { app: root.app } }
            Fact { title: "Made by"; value: root.app.developer }
            Fact { title: "Download"; value: root.ui.downloadText(root.details) }
        }
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.raised }
    }

    RowLayout {
        visible: root.about.pictures.length > 0
        Layout.fillWidth: true
        spacing: 16
        Repeater {
            model: root.about.pictures
            Rectangle {
                required property string modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                Layout.maximumWidth: 336
                implicitHeight: width * 0.5625
                radius: 12
                color: Theme.raised
                Image {
                    anchors.fill: parent
                    anchors.margins: 6
                    source: parent.modelData
                    fillMode: Image.PreserveAspectFit
                    asynchronous: true
                    mipmap: true
                    Accessible.role: Accessible.Graphic
                    Accessible.name: "Picture of " + root.app.name
                }
            }
        }
    }
    Pill {
        visible: root.about.available > 0 && root.about.pictures.length === 0
        enabled: !root.about.asked
        text: "Show pictures (uses internet)"
        onClicked: root.store.loadAbout(root.appId, true)
    }

    GridLayout {
        Layout.fillWidth: true
        columns: width > 760 ? 2 : 1
        columnSpacing: 32
        rowSpacing: 32
        ColumnLayout {
            Layout.fillWidth: true
            Layout.preferredWidth: 13
            Layout.alignment: Qt.AlignTop
            spacing: 12
            Heading { Layout.fillWidth: true; text: "About " + root.app.name }
            Words {
                Layout.fillWidth: true
                text: root.about.text || root.app.summary + "."
                font.pixelSize: 17
                color: Theme.soft
            }
            Words {
                Layout.fillWidth: true
                Layout.topMargin: 12
                text: "Runs with"
                font.pixelSize: 18
                font.weight: Font.DemiBold
            }
            Words {
                Layout.fillWidth: true
                text: root.app.kind === "Windows"
                    ? "Windows support, set up for you. The app lives in a space of its own. To share files with it, put them in the folder \u201cWindows apps\u201d in your Documents."
                    : "Flatpak, chosen for you. The app is kept separate from the rest of your computer, except for what is listed under \u201cWhat it can use\u201d."
                font.pixelSize: 17
                color: Theme.soft
            }
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredWidth: 10
            Layout.alignment: Qt.AlignTop
            implicitHeight: uses.implicitHeight + 52
            radius: 14
            color: Theme.surface
            ColumnLayout {
                id: uses
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 26 }
                spacing: 16
                Heading { Layout.fillWidth: true; text: "What it can use" }
                Permissions { Layout.fillWidth: true; ui: root.ui; appId: root.appId }
            }
        }
    }
}
