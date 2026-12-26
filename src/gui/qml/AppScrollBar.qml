// One themed scroll bar for every QML scroll surface (pages, lists, dialogs).
// Usage:
//   Flickable { ScrollBar.vertical: AppScrollBar { } }
//   ScrollView { ScrollBar.vertical: AppScrollBar { ... } }
// The hit area is 10 px wide but only the 6 px handle is painted, so the
// control is easy to grab without drawing a heavy track over the content.

import QtQuick
import QtQuick.Controls

ScrollBar {
    id: bar

    policy: ScrollBar.AsNeeded
    padding: 0
    background: Item {}
    visible: policy === ScrollBar.AlwaysOn
             || (policy === ScrollBar.AsNeeded && size < 1.0)

    contentItem: Item {
        implicitWidth: 10
        implicitHeight: 10

        Rectangle {
            anchors.centerIn: parent
            width: bar.orientation === Qt.Vertical ? 6 : parent.width
            height: bar.orientation === Qt.Vertical ? parent.height : 6
            radius: 3
            color: bar.pressed
                   ? (themePalette.scrollbarPressed || themePalette.border)
                   : (themePalette.scrollbar || themePalette.track)
            opacity: bar.pressed || bar.active ? 1.0 : 0.75
        }
    }
}
