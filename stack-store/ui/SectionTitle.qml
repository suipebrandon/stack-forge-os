import QtQuick
import QtQuick.Layouts

RowLayout {
    id: root
    property string title
    property string link
    signal clicked
    Layout.fillWidth: true
    Heading { Layout.fillWidth: true; text: root.title }
    Pill {
        visible: root.link !== ""
        plain: true
        text: root.link
        Accessible.name: root.link + ": " + root.title
        onClicked: root.clicked()
    }
}
