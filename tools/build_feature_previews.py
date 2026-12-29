"""Generate trimmed, display-sized PNGs for the Qt feature icon cache."""

import sys
from hashlib import sha256
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src.gui.ios.feature_icons import FEATURE_ICONS
    from src.gui.theme import FEATURE_PREVIEW_SIZE, _artwork_image

    app = QGuiApplication(["build_feature_previews", "-platform", "offscreen"])
    root = Path(__file__).resolve().parents[1] / "src" / "qt"
    for resource in sorted(set(FEATURE_ICONS.values())):
        if not resource.startswith(":/icon/features/") or not resource.endswith(".png"):
            continue
        source = root / resource[2:]
        target = source.parent / "previews" / source.name
        target.parent.mkdir(exist_ok=True)
        image = _artwork_image(resource)
        if max(image.width(), image.height()) > FEATURE_PREVIEW_SIZE:
            image = image.scaled(
                FEATURE_PREVIEW_SIZE, FEATURE_PREVIEW_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        image.setText("SourceSHA256", sha256(source.read_bytes()).hexdigest())
        if not image.save(str(target)):
            raise OSError(f"Cannot save {target}")
    app.quit()


if __name__ == "__main__":
    main()
