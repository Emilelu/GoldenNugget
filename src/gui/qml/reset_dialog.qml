// Restore Defaults section picker, shown inside the bottom card.
// Context: resetController (titleText/messageText/sharedWarningText/pages/
// canRestore/restoreText/cancelText), themePalette.
// Emits: done(int) — 1 = restore, 0 = cancel, -1 = closed.

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    color: "transparent"

    signal done(int result)

    Keys.onEscapePressed: (event) => {
        root.done(0)
        event.accepted = true
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 16

        Text {
            Layout.fillWidth: true
            text: resetController.titleText
            color: themePalette.text
            font.pixelSize: 17
            font.weight: Font.Bold
            wrapMode: Text.WordWrap
        }

        Text {
            Layout.fillWidth: true
            text: resetController.messageText
            color: themePalette.text
            font.pixelSize: 15
            wrapMode: Text.WordWrap
        }

        Text {
            Layout.fillWidth: true
            text: resetController.sharedWarningText
            color: themePalette.text
            font.pixelSize: 15
            wrapMode: Text.WordWrap
        }

        ScrollView {
            id: scroll
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentWidth: availableWidth
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            ScrollBar.vertical: AppScrollBar {
                parent: scroll
                x: scroll.width - width
                y: scroll.topPadding
                height: scroll.availableHeight
            }

            ColumnLayout {
                width: scroll.availableWidth
                spacing: 10

                Repeater {
                    model: resetController.pages
                    delegate: Rectangle {
                        id: pageRow
                        required property var modelData
                        Layout.fillWidth: true
                        Layout.preferredHeight: 60
                        radius: 12
                        color: modelData.selected
                               ? themePalette.chip
                               : (rowHover.containsMouse
                                  ? themePalette.chip : themePalette.card)
                        border.width: 1
                        border.color: modelData.selected
                                      ? themePalette.accent : themePalette.border

                        Text {
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.leftMargin: 16
                            anchors.rightMargin: 16
                            text: pageRow.modelData.label
                            color: pageRow.modelData.selected
                                   ? themePalette.accent : themePalette.text
                            font.pixelSize: 15
                            elide: Text.ElideRight
                        }
                        MouseArea {
                            id: rowHover
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: resetController.togglePage(
                                pageRow.modelData.index,
                                !pageRow.modelData.selected)
                        }
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Rectangle {
                width: cancelLabel.implicitWidth + 36
                height: 48
                radius: 14
                color: cancelHover.containsMouse
                       ? themePalette.surfaceHover : themePalette.card
                border.width: 1
                border.color: themePalette.border

                Text {
                    id: cancelLabel
                    anchors.centerIn: parent
                    text: resetController.cancelText
                    color: themePalette.text
                    font.pixelSize: 15
                    font.weight: Font.DemiBold
                }
                MouseArea {
                    id: cancelHover
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.done(0)
                }
            }

            Item { Layout.fillWidth: true }

            Rectangle {
                id: restoreButton
                width: restoreLabel.implicitWidth + 36
                height: 48
                radius: 14
                enabled: resetController.canRestore
                opacity: enabled ? 1.0 : 0.5
                color: !enabled
                       ? themePalette.chip
                       : (restoreHover.containsMouse
                          ? themePalette.accentHover : themePalette.accent)

                Text {
                    id: restoreLabel
                    anchors.centerIn: parent
                    text: resetController.restoreText
                    color: restoreButton.enabled
                           ? themePalette.onAccent : themePalette.muted
                    font.pixelSize: 15
                    font.weight: Font.DemiBold
                }
                MouseArea {
                    id: restoreHover
                    anchors.fill: parent
                    enabled: restoreButton.enabled
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.done(1)
                }
            }
        }
    }
}
