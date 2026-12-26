import QtQuick
import QtQuick.Layouts

Page {
    id: root
    property var ui
    property string title
    property var ids: []
    property string library: "" // the Flathub list shown below our picks
    spacing: 32

    Heading { Layout.fillWidth: true; text: root.title; font.pixelSize: 40 }
    ColumnLayout {
        visible: root.ids.length > 0
        Layout.fillWidth: true
        spacing: 16
        Heading { visible: root.library !== ""; Layout.fillWidth: true; text: "Our picks" }
        AppGrid { ids: root.ids; ui: root.ui }
    }
    Loader {
        active: root.library !== ""
        visible: active
        Layout.fillWidth: true
        sourceComponent: LibrarySection {
            ui: root.ui
            name: root.library
            title: root.ids.length > 0 ? "More on Flathub" : "On Flathub"
        }
    }
}
