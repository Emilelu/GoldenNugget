"""Shared presentation for recently added controls."""

# QML-MIGRATION (host to be rewritten): content is QML; the QtWidgets host/chrome -> QtQuick/QML. See docs/QML_MIGRATION.md.

import re


def control_title(title):
    return re.sub(r'\s*\((?:Unverified )?Experiment(?:al)?\)\s*', ' ', title, flags=re.IGNORECASE).strip()
