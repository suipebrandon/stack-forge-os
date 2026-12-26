import QtQuick

Row {
    property var app
    spacing: 7
    Icon {
        name: parent.app.kind === "Windows" ? "windows" : "linux"
        size: 18
        color: parent.app.kind === "Windows" ? "#6DB3F8" : "#6FD08A"
        anchors.verticalCenter: parent.verticalCenter
    }
    Words {
        text: parent.app.kind
        font.pixelSize: 15
        color: Theme.soft
        wrapMode: Text.NoWrap
    }
}
