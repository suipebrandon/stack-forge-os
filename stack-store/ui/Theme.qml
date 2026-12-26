pragma Singleton
import QtQuick

// Colours, type and line icons of the Stack Store design.
QtObject {
    readonly property color page: "#0B1322"
    readonly property color side: "#0F1A2D"
    readonly property color surface: "#14213A"
    readonly property color raised: "#20304B"
    readonly property color line: "#4C5F80"
    readonly property color text: "#EEF3FB"
    readonly property color soft: "#C5D0E2"
    readonly property color hint: "#93A3BD"
    readonly property color ink: "#061324"
    readonly property color orange: "#FB5A0B"
    readonly property color link: "#FF9A4D"
    readonly property color lime: "#B6E35A"

    readonly property string body: "Barlow"
    readonly property string display: "Barlow Semi Condensed"

    readonly property var categoryColors: ({
        "Internet": "#6DB3F8", "Office": "#5ACBD8", "Graphics": "#F58FA8", "Video and sound": "#BC9AF7",
        "Games": "#B6E35A", "Education": "#F0A35E", "Development": "#6FD08A", "Tools": "#EBC15A"
    })
    readonly property var categoryIcons: ({
        "Internet": "internet", "Office": "office", "Graphics": "graphics", "Video and sound": "video",
        "Games": "games", "Education": "education", "Development": "development", "Tools": "tools"
    })
    readonly property var icons: ({
        "education": "M2 9l10-5 10 5-10 5zM6 11.5v4.5c2 2 10 2 12 0v-4.5M22 9v6",
        "windows": "M3 5h18v14H3zM3 9h18",
        "back": "M14 6l-6 6 6 6",
        "development": "M8 8l-4 4 4 4M16 8l4 4-4 4M13.5 6l-3 12",
        "explore": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM15.5 8.5l-2 5-5 2 2-5z",
        "games": "M7 8h10a4 4 0 0 1 4 4v3a3 3 0 0 1-5 2l-1-1H9l-1 1a3 3 0 0 1-5-2v-3a4 4 0 0 1 4-4zM8 11v3M6.5 12.5h3M16 12.5h.01",
        "graphics": "M4 20l1-4L16 5l3 3L8 19zM14 7l3 3",
        "installed": "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 17l2.5 2.5L21 15",
        "internet": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c4 5 4 13 0 18M12 3c-4 5-4 13 0 18",
        "linux": "M4 5h16v14H4zM8 10l3 2-3 2M13 15h3",
        "office": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
        "ok": "M5 12.5l4.5 4.5L19 7",
        "search": "M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.5 15.5L20 20",
        "tools": "M14.5 6.5a4 4 0 0 1 5-1l-2.5 2.5 1 1 2.5-2.5a4 4 0 0 1-5.5 5L8 18.5 5.5 16l7-7a4 4 0 0 1 2-2.5z",
        "updates": "M20 12a8 8 0 1 1-2.5-5.8M20 4v4h-4",
        "video": "M4 6h11v12H4zM15 10l5-3v10l-5-3",
        "warn": "M12 4l9 16H3zM12 10v4M12 17h.01",
        "x": "M7 7l10 10M17 7L7 17"
    })

    function size(bytes) {
        if (bytes >= 1e9) return (bytes / 1e9).toFixed(1) + " GB"
        if (bytes >= 1e6) return Math.round(bytes / 1e6) + " MB"
        return Math.max(1, Math.round(bytes / 1e3)) + " kB"
    }
}
