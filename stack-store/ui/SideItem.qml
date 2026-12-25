import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T

T.AbstractButton {
    id: root
    property string glyph
    property int badge: 0
    Layout.fillWidth: true
    implicitHeight: 46
    hoverEnabled: true
    leftPadding: 14
    rightPadding: 14
    Accessible.name: text + (badge ? ", " + badge : "") + (checked ? ", current page" : "")
    background: Rectangle {
        radius: 10
        color: root.checked ? Theme.raised : root.hovered ? "#17243C" : "transparent"
        border.width: root.visualFocus ? 2 : 0
        border.color: Theme.link
    }
    contentItem: RowLayout {
        spacing: 14
        Icon { name: root.glyph; color: root.checked ? "white" : Theme.soft }
        Words {
            Layout.fillWidth: true
            text: root.text
            color: root.checked ? "white" : Theme.soft
            font.weight: root.checked ? Font.DemiBold : Font.Normal
            wrapMode: Text.NoWrap
            elide: Text.ElideRight
        }
        Rectangle {
            visible: root.badge > 0
            implicitWidth: Math.max(22, count.implicitWidth + 16)
            implicitHeight: 22
            radius: 11
            color: Theme.orange
            Words {
                id: count
                anchors.centerIn: parent
                text: root.badge
                color: Theme.ink
                font.pixelSize: 14
                font.weight: Font.DemiBold
            }
        }
    }
}
