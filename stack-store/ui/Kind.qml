import QtQuick

Row {
    property var app
    spacing: 7
    Icon {
        name: "linux"
        size: 18
        color: "#6FD08A"
        anchors.verticalCenter: parent.verticalCenter
    }
    Words {
        text: parent.app.kind
        font.pixelSize: 15
        color: Theme.soft
        wrapMode: Text.NoWrap
    }
}
