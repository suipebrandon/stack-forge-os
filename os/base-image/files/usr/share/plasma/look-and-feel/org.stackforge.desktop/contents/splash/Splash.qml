// Shown between the login screen and the desktop. It uses the same picture as
// both, so the desktop seems to appear on top of it.
import QtQuick

Rectangle {
    id: root
    color: "#0B1322"

    property int stage // set by KSplash, 1 to 6

    Image {
        anchors.fill: parent
        source: "file:///usr/share/wallpapers/StackForge/contents/images/3840x2160.jpg"
        sourceSize.width: root.width
        fillMode: Image.PreserveAspectCrop
    }

    Rectangle {
        id: track
        width: Math.round(root.width / 6)
        height: Math.max(3, Math.round(root.height / 220))
        radius: height / 2
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round(root.height * 0.92)
        color: "#2A3C5C"

        Rectangle {
            height: parent.height
            radius: parent.radius
            color: "#FB5A0B"
            width: parent.width * Math.min(1, Math.max(0.06, root.stage / 6))
            Behavior on width { NumberAnimation { duration: 400; easing.type: Easing.OutCubic } }
        }
    }
}
