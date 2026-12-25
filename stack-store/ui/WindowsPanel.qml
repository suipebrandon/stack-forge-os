import QtQuick
import QtQuick.Layouts

// "Prefer Windows apps?" on Explore, drawn like a small desktop.
Banner {
    id: root
    property var ui
    picture: "art/desktop.svg"
    middle: true
    ink: Theme.ink
    title: "Prefer Windows apps?"
    titleSize: 34
    note: "See which apps do the same job here. Running Windows apps is coming later."
    textWidth: root.width - 68 - windows.width - 24
    implicitHeight: Math.max(250, content + 110)

    Pill {
        text: "Browse here"
        implicitHeight: 46
        fill: Theme.ink
        onClicked: root.ui.go("windows")
    }
    Item { Layout.fillHeight: true }

    overlay: [
        Image {
            id: windows
            source: "art/windows.svg"
            sourceSize: Qt.size(688, 380)
            width: Math.min(300, root.width * 0.38)
            height: width * 190 / 344
            anchors { right: parent.right; rightMargin: 34; verticalCenter: parent.verticalCenter; verticalCenterOffset: -20 }
        },
        Rectangle {
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: 40
            color: "#D9ECFF"
            Row {
                anchors.centerIn: parent
                spacing: 10
                Repeater {
                    model: root.ui.store.collections.familiar
                    AppTile {
                        required property string modelData
                        size: 28
                        app: root.ui.store.catalogue[modelData]
                        source: root.ui.store.icons[modelData] || ""
                    }
                }
            }
        }
    ]
}
