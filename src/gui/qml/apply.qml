// Apply card content: one scroll surface for the restore progress, the Find My
// warning, the operation result and the pause control. The view is embedded
// in the shared bottom card, so it stays transparent and has no page insets.
// Child cards are QML items mounted into cardsColumn from Python
// (src/gui/ios/apply.py).

import QtQuick
import QtQuick.Controls

Item {
    id: root

    Flickable {
        id: flick
        anchors.fill: parent
        contentWidth: width
        contentHeight: column.height
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: AppScrollBar {}

        Column {
            id: column
            objectName: "cardsColumn"
            x: 0
            y: 0
            width: flick.width
            spacing: 8
        }
    }
}
