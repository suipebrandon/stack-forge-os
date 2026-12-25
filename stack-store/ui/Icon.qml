import QtQuick
import QtQuick.Shapes

// A line icon from Theme.icons.
Item {
    id: root
    property string name
    property color color: Theme.text
    property real size: 22
    implicitWidth: size
    implicitHeight: size

    Shape {
        width: 24
        height: 24
        scale: root.size / 24
        transformOrigin: Item.TopLeft
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: root.color
            strokeWidth: 1.8
            fillColor: "transparent"
            capStyle: ShapePath.RoundCap
            joinStyle: ShapePath.RoundJoin
            PathSvg { path: Theme.icons[root.name] || "" }
        }
    }
}
