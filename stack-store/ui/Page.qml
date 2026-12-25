import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// A scrolling page with the design's margins.
Flickable {
    id: root
    default property alias content: column.data
    property alias spacing: column.spacing
    contentHeight: column.height + 76
    boundsBehavior: Flickable.StopAtBounds
    clip: true
    ScrollBar.vertical: ScrollBar { }

    ColumnLayout {
        id: column
        width: Math.min(1040, root.width - 64)
        x: (root.width - width) / 2
        y: 20
        spacing: 40
    }
}
