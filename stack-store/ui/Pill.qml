import QtQuick
import QtQuick.Templates as T

T.AbstractButton {
    id: root
    property color fill: Theme.raised
    property color ink: "white"
    property bool plain: false // text only, no background
    implicitWidth: label.implicitWidth + (plain ? 8 : 40)
    implicitHeight: 38
    hoverEnabled: true
    opacity: enabled ? 1 : 0.55
    Accessible.name: text

    background: Rectangle {
        radius: height / 2
        color: root.plain ? "transparent" : root.fill
        border.width: root.visualFocus ? 2 : 0
        border.color: "white"
        Rectangle {
            anchors.fill: parent
            radius: parent.radius
            visible: !root.plain
            color: root.pressed ? "#30000000" : root.hovered ? "#1FFFFFFF" : "transparent"
        }
    }
    contentItem: Words {
        id: label
        text: root.text
        color: root.plain ? Theme.link : root.ink
        font.weight: Font.DemiBold
        font.underline: root.plain && root.hovered
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        wrapMode: Text.NoWrap
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
}
