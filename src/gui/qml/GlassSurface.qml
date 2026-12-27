// Frosted-glass surface for QML panels that float over page content.
//
// The blur itself is BlurProvider's (the window title strip's downscale
// trick); this component only adds the tint and rim on top. ``blurAmount``
// keeps its old meaning as a 0..1 strength, mapped onto the provider's
// downscale factor (the default 0.7 is the title strip's factor of 8).

import QtQuick

Item {
    id: glass

    property Item source: null
    property real radius: 24
    property color tint: themePalette.card
    property bool frosted: true
    property real blurAmount: 0.7

    BlurProvider {
        anchors.fill: parent
        source: glass.source
        radius: glass.radius
        blurred: glass.frosted
        blurFactor: Math.max(1, Math.round(8 * glass.blurAmount / 0.7))
    }

    Rectangle {
        anchors.fill: parent
        radius: glass.radius
        color: Qt.rgba(glass.tint.r, glass.tint.g, glass.tint.b,
                       glass.frosted ? 0.55 : 0.92)
        border.width: 1
        border.color: themePalette.border
    }
}
