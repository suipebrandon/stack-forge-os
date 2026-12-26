import QtQuick

// "Will it work here?" as four bars and words.
Row {
    id: root
    property var app
    spacing: 9
    Accessible.role: Accessible.StaticText
    Accessible.name: app.label

    Row {
        spacing: 2
        anchors.verticalCenter: parent.verticalCenter
        Repeater {
            model: 4
            Rectangle {
                required property int index
                width: 7
                height: 14
                radius: 1.5
                color: index < root.app.level ? "white" : root.app.untested ? "transparent" : "#3B4D6D"
                border.width: root.app.untested ? 1 : 0
                border.color: Theme.line
            }
        }
    }
    Words {
        text: root.app.label
        font.pixelSize: 15
        wrapMode: Text.NoWrap
    }
}
