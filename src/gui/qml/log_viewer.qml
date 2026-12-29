// Live session-log viewer.
// Context properties set by src/gui/dialogs/log_viewer.py:
//   themePalette, logViewerController (logText/statusText/follow), titleText,
//   pathText, searchPlaceholder, levelLabels, levelRanks, liveText,
//   followTooltip, emptyText, noMatchesText, hasLogLines, monoFamily, reloadText, reloadTooltip,
//   openFileText, openFileTooltip, openFolderText, openFolderTooltip,
//   copyText, copyTooltip, diagnosticsText, closeText.

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    color: themePalette.bg

    component LogAction: Button {
        property string hint: ""
        implicitWidth: label.implicitWidth + (highlighted ? 32 : 24)
        implicitHeight: 38
        hoverEnabled: true
        ToolTip.visible: hovered && hint.length > 0
        ToolTip.text: hint
        background: Rectangle {
            radius: 12
            color: parent.highlighted
                   ? (parent.hovered ? themePalette.accentHover : themePalette.accent)
                   : (parent.hovered ? themePalette.surfaceHover : themePalette.card)
            border.width: parent.highlighted ? 0 : 1
            border.color: themePalette.border
        }
        contentItem: Text {
            id: label
            text: parent.text
            color: parent.highlighted ? themePalette.onAccent : themePalette.text
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            font.pixelSize: 13
            font.weight: Font.DemiBold
        }
        HoverHandler { cursorShape: Qt.PointingHandCursor }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 12

        Text {
            Layout.fillWidth: true
            text: titleText
            color: themePalette.text
            font.pixelSize: 18
            font.weight: Font.DemiBold
        }

        TextEdit {
            Layout.fillWidth: true
            readOnly: true
            selectByMouse: true
            text: pathText
            textFormat: TextEdit.PlainText
            wrapMode: TextEdit.Wrap
            color: themePalette.muted
            font.pixelSize: 12
            Layout.preferredHeight: contentHeight
        }

        // ----- filters -----
        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            TextField {
                id: searchField
                Layout.fillWidth: true
                placeholderText: searchPlaceholder
                placeholderTextColor: themePalette.muted
                color: themePalette.text
                font.pixelSize: 13
                onTextChanged: logViewerController.setSearch(text)
                background: Rectangle {
                    color: themePalette.input
                    radius: 10
                    border.width: 1
                    border.color: themePalette.border
                }
            }

            ComboBox {
                id: levelCombo
                Layout.preferredWidth: 130
                model: levelLabels
                currentIndex: 0
                onCurrentIndexChanged: logViewerController.setLevel(currentIndex)
            }

            RowLayout {
                spacing: 6

                Text {
                    text: liveText
                    color: themePalette.text
                    font.pixelSize: 13
                }

                Switch {
                    id: followSwitch
                    checked: logViewerController.follow
                    onToggled: {
                        logViewerController.setFollow(checked)
                        if (checked) {
                            flick.stickToBottom = true
                            Qt.callLater(function() {
                                flick.contentY = Math.max(
                                    0, flick.contentHeight - flick.height)
                            })
                        }
                    }
                }

                ToolTip.visible: followHover.hovered
                ToolTip.text: followTooltip
                HoverHandler { id: followHover }
            }
        }

        // ----- log text -----
        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: themePalette.input
            radius: 10
            border.width: 1
            border.color: themePalette.border
            clip: true

            Flickable {
                id: flick
                anchors.fill: parent
                anchors.margins: 8
                clip: true
                contentWidth: Math.max(width, logContent.implicitWidth)
                contentHeight: logContent.height
                boundsBehavior: Flickable.StopAtBounds
                property bool stickToBottom: true

                onContentYChanged: stickToBottom = atYEnd
                onMovementEnded: stickToBottom = atYEnd

                Text {
                    id: logContent
                    width: Math.max(flick.width, implicitWidth)
                    text: logViewerController.logText
                    color: themePalette.text
                    font.family: monoFamily
                    font.pixelSize: 12
                    textFormat: Text.PlainText
                    wrapMode: Text.NoWrap
                    onTextChanged: {
                        if (flick.stickToBottom) {
                            Qt.callLater(function() {
                                flick.contentY = Math.max(
                                    0, flick.contentHeight - flick.height)
                            })
                        }
                    }
                }

                ScrollBar.vertical: AppScrollBar {}
            }

            Text {
                anchors.centerIn: parent
                visible: logViewerController.logText.length === 0
                text: hasLogLines ? noMatchesText : emptyText
                width: parent.width - 24
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
                color: themePalette.muted
                font.pixelSize: 13
            }
        }

        Text {
            Layout.fillWidth: true
            text: logViewerController.statusText
            color: themePalette.muted
            font.pixelSize: 12
        }

        // Keep Close reachable while translated action labels wrap.
        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            Flow {
                Layout.fillWidth: true
                Layout.preferredWidth: 0
                Layout.preferredHeight: childrenRect.height
                spacing: 8
                LogAction {
                    text: reloadText
                    hint: reloadTooltip
                    onClicked: logViewerController.reload()
                }
                LogAction {
                    text: openFileText
                    hint: openFileTooltip
                    onClicked: logViewerController.openFile()
                }
                LogAction {
                    text: openFolderText
                    hint: openFolderTooltip
                    onClicked: logViewerController.openFolder()
                }
                LogAction {
                    text: copyText
                    hint: copyTooltip
                    onClicked: logViewerController.copyVisible()
                }
                LogAction {
                    text: diagnosticsText
                    onClicked: logViewerController.exportDiagnostics()
                }
            }

            LogAction {
                Layout.alignment: Qt.AlignBottom
                highlighted: true
                text: closeText
                onClicked: logViewerController.closeDialog()
            }
        }
    }
}
