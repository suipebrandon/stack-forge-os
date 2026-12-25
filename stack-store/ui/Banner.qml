import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes

// A large coloured panel, with a picture behind its text if it has one.
Item {
    id: root
    property color color: Theme.raised
    property url picture
    property color ink: "white"
    property string title
    property string note
    property real titleSize: 40
    default property alias extra: column.data
    implicitHeight: Math.max(320, column.implicitHeight + 68)
    Layout.fillWidth: true
    Layout.fillHeight: true

    Rectangle { anchors.fill: parent; radius: 18; color: root.color }
    Image {
        id: art
        anchors.fill: parent
        source: root.picture
        visible: source != ""
        fillMode: Image.PreserveAspectCrop
        horizontalAlignment: Image.AlignRight
        verticalAlignment: Image.AlignBottom
        sourceSize: Qt.size(1352, 640)
    }
    // Rounds the picture by covering its corners with the page colour.
    Shape {
        id: corners
        anchors.fill: parent
        visible: art.visible
        ShapePath {
            fillColor: Theme.page
            strokeColor: "transparent"
            fillRule: ShapePath.OddEvenFill
            PathRectangle { x: -1; y: -1; width: corners.width + 2; height: corners.height + 2 }
            PathRectangle { width: corners.width; height: corners.height; radius: 18 }
        }
    }
    ColumnLayout {
        id: column
        anchors.fill: parent
        anchors.margins: 34
        spacing: 22
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 8
            Heading {
                Layout.fillWidth: true
                text: root.title
                font.pixelSize: root.titleSize
                color: root.ink
            }
            Words {
                Layout.fillWidth: true
                Layout.maximumWidth: 360
                text: root.note
                font.pixelSize: 17
                color: root.ink
            }
        }
    }
}
