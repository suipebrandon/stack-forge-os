import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: root
    property string title
    property string value
    default property alias extra: column.data
    Layout.fillWidth: true
    Layout.preferredWidth: 1
    Layout.alignment: Qt.AlignTop
    spacing: 8
    Words {
        Layout.fillWidth: true
        horizontalAlignment: Text.AlignHCenter
        text: root.title
        font.pixelSize: 15
        color: Theme.soft
    }
    Column { id: column; visible: children.length > 0; Layout.alignment: Qt.AlignHCenter }
    Words {
        visible: root.value !== ""
        Layout.fillWidth: true
        horizontalAlignment: Text.AlignHCenter
        text: root.value
        font.weight: Font.DemiBold
    }
}
