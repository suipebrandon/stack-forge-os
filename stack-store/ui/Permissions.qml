import QtQuick
import QtQuick.Layouts

// What an app can use, in every state: loading, failed or ready.
ColumnLayout {
    id: root
    property var ui
    property string appId
    readonly property var details: ui.store.details[appId] || ({ state: "loading" })
    readonly property bool ready: details.state === "ready"
    spacing: 14

    Words {
        visible: root.details.state === "loading"
        Layout.fillWidth: true
        text: "Asking Flathub\u2026"
        color: Theme.soft
    }
    ColumnLayout {
        visible: root.details.state === "failed"
        Layout.fillWidth: true
        spacing: 12
        Words {
            Layout.fillWidth: true
            text: (root.details.error || "") + "\nThe Store must show what an app can use before installing it."
            color: Theme.soft
        }
        Pill { text: "Try again"; onClicked: root.ui.store.loadDetails(root.appId) }
    }
    Repeater {
        model: root.ready ? root.details.permissions : []
        RowLayout {
            id: line
            required property var modelData
            Layout.fillWidth: true
            spacing: 14
            Icon {
                name: line.modelData.sensitive ? "warn" : "ok"
                color: line.modelData.sensitive ? Theme.link : Theme.text
                Layout.alignment: Qt.AlignTop
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Words { Layout.fillWidth: true; text: line.modelData.text; font.weight: Font.DemiBold }
                Words {
                    visible: line.modelData.sensitive
                    Layout.fillWidth: true
                    text: "Sensitive. Allow it only if you trust this app."
                    font.pixelSize: 15
                    color: Theme.soft
                }
            }
        }
    }
    Words {
        visible: root.ready && root.details.permissions.length === 0
        Layout.fillWidth: true
        text: "Nothing beyond its own window."
    }
    Words {
        visible: root.ready && root.details.missing.length > 0
        Layout.fillWidth: true
        text: root.ready ? "Does not ask for: " + root.details.missing.join(", ") : ""
        font.pixelSize: 15
        color: Theme.soft
    }
}
