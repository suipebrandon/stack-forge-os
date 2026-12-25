import QtQuick
import QtQuick.Layouts

Page {
    id: root
    property var ui
    readonly property var sets: ui.store.collections

    GridLayout {
        Layout.fillWidth: true
        columns: width > 700 ? 2 : 1
        columnSpacing: 24
        rowSpacing: 24
        Banner {
            Layout.preferredWidth: 600
            picture: "art/mountains.svg"
            title: "Make something tonight"
            note: "Paint, model and edit video with three free studio apps."
            Tiles { Layout.fillWidth: true; ids: root.sets.studio; ui: root.ui }
            Pill {
                text: "See all three"
                fill: Theme.text
                ink: Theme.ink
                onClicked: root.ui.go("list", "Make something tonight", root.sets.studio)
            }
            Item { Layout.fillHeight: true }
        }
        Banner {
            Layout.preferredWidth: 400
            color: Theme.orange
            ink: Theme.ink
            title: "New here? Start with five apps"
            titleSize: 36
            note: "Web, email, documents, chat and video."
            Item { Layout.fillHeight: true }
            Tiles { Layout.fillWidth: true; ids: root.sets.start; ui: root.ui; size: 44; spacing: 7 }
            Pill {
                text: "See the five"
                fill: Theme.ink
                onClicked: root.ui.go("list", "Start with five apps", root.sets.start)
            }
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 16
        SectionTitle {
            title: "Good first installs"
            link: "See all"
            onClicked: root.ui.go("list", "All apps", root.ui.store.order)
        }
        AppGrid { ids: root.sets.first; ui: root.ui }
    }

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: play.implicitHeight + 52
        radius: 18
        color: Theme.surface
        RowLayout {
            id: play
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 30 }
            spacing: 28
            Row {
                spacing: 12
                Repeater {
                    model: root.sets.play
                    AppTile {
                        required property string modelData
                        size: 54
                        app: root.ui.store.catalogue[modelData]
                        source: root.ui.store.icons[modelData] || ""
                    }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Heading { Layout.fillWidth: true; text: "Time to play" }
                Words {
                    Layout.fillWidth: true
                    text: "Free games, and the libraries you already own."
                    color: Theme.soft
                }
            }
            Pill {
                text: "See games"
                fill: Theme.text
                ink: Theme.ink
                onClicked: root.ui.go("games")
            }
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 6
        SectionTitle {
            title: "Watch, listen and record"
            link: "See all"
            onClicked: root.ui.go("category", "Video and sound")
        }
        AppGrid { small: true; ids: root.sets.media; ui: root.ui }
    }

    WindowsPanel { ui: root.ui }
}
