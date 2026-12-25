import QtQuick
import QtQuick.Layouts

Page {
    id: root
    property var ui
    property string show: "All games"
    readonly property string star: "net.supertuxkart.SuperTuxKart"
    readonly property var launchers: ui.store.collections.launchers
    readonly property var free: ui.store.order.filter(id =>
        ui.store.catalogue[id].category === "Games" && launchers.indexOf(id) < 0)

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 18
        Heading { Layout.fillWidth: true; text: "Games"; font.pixelSize: 40 }
        Flow {
            Layout.fillWidth: true
            spacing: 8
            Repeater {
                model: ["All games", "Free on Linux", "Launchers"]
                Pill {
                    id: chip
                    required property string modelData
                    text: modelData
                    checkable: true
                    checked: root.show === modelData
                    implicitHeight: 44
                    fill: checked ? Theme.text : Theme.surface
                    ink: checked ? Theme.ink : Theme.text
                    onClicked: root.show = modelData
                }
            }
        }
    }

    GridLayout {
        visible: root.show === "All games"
        Layout.fillWidth: true
        columns: width > 700 ? 2 : 1
        columnSpacing: 24
        rowSpacing: 24
        Banner {
            Layout.preferredWidth: 600
            visible: root.star in root.ui.store.catalogue
            picture: "art/road.svg"
            title: "Race tonight, for free"
            note: "SuperTuxKart is a kart racer you can play alone or with friends."
            AppTile {
                app: root.ui.store.catalogue[root.star]
                source: root.ui.store.icons[root.star] || ""
            }
            AppButton { app: root.ui.store.catalogue[root.star]; ui: root.ui }
            Item { Layout.fillHeight: true }
        }
        Banner {
            Layout.preferredWidth: 400
            color: Theme.lime
            ink: Theme.ink
            title: "Already own games?"
            titleSize: 36
            note: "Bring them with you. Sign in to Steam, Epic or GOG."
            Item { Layout.fillHeight: true }
            Pill { text: "See launchers"; fill: Theme.ink; onClicked: root.show = "Launchers" }
        }
    }

    ColumnLayout {
        visible: root.show !== "Launchers"
        Layout.fillWidth: true
        spacing: 16
        SectionTitle { title: "Free games for Linux" }
        AppGrid { ids: root.free; ui: root.ui }
    }
    ColumnLayout {
        visible: root.show !== "Free on Linux"
        Layout.fillWidth: true
        spacing: 16
        SectionTitle { title: "Bring your own games" }
        AppGrid { ids: root.launchers; ui: root.ui }
    }
}
