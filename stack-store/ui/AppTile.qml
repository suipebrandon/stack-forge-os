import QtQuick

// The app's own icon, or its first letters until the icon is here.
Rectangle {
    id: root
    property var app
    property string source
    property real size: 64
    readonly property bool loaded: picture.status === Image.Ready
    implicitWidth: size
    implicitHeight: size
    radius: size * 0.235
    color: loaded ? Theme.text : Theme.categoryColors[app.category] || Theme.soft
    Accessible.ignored: true

    Image {
        id: picture
        anchors.centerIn: parent
        width: root.size * 0.76
        height: width
        source: root.source
        sourceSize: Qt.size(256, 256)
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        mipmap: true
    }
    Words {
        anchors.centerIn: parent
        visible: !root.loaded
        text: root.app.name.slice(0, 2)
        color: Theme.page
        font.family: Theme.display
        font.bold: true
        font.pixelSize: root.size * 0.42
    }
}
