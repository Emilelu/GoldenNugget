import os
import tempfile
from copy import deepcopy
from pathlib import Path

from src.utils.file_lock import FileLock

from . import preset_format as preset_files
from .retired_feature_flags import is_retired_feature_flag

#: Legacy AutoSave extension, read (and merged against) until the first
#: version-3 YAML write replaces it.
LEGACY_EXTENSION = ".json"


def _merge_local_changes(local, baseline, latest):
    if local == baseline:
        return deepcopy(latest)
    if isinstance(local, dict) and isinstance(baseline, dict) and isinstance(latest, dict):
        result = deepcopy(latest)
        for key, value in local.items():
            result[key] = (_merge_local_changes(value, baseline[key], latest[key])
                           if key in baseline and key in latest else deepcopy(value))
        return result
    return deepcopy(local)


def _existing_source(path):
    """The file to merge against: the target, else its legacy JSON sibling."""
    if path.exists():
        return path
    legacy = path.with_suffix(LEGACY_EXTENSION)
    return legacy if legacy.exists() else None


def write_autosave(path, data, baseline=None):
    path = Path(path)
    lock = FileLock(str(path) + '.lock')
    if not lock.tryLock(200):
        raise OSError('Another GoldenNugget instance is saving this configuration.')
    temporary = None
    try:
        local = deepcopy(data['tweaks'])
        existing = {}
        source = _existing_source(path)
        if source is not None:
            try:
                previous = preset_files.parse(source.read_text(encoding='utf-8'))
            except (OSError, UnicodeError, preset_files.PresetFormatError) as error:
                raise ValueError(
                    'Existing AutoSave is invalid; it was not overwritten.') from error
            if not isinstance(previous, dict) or not isinstance(previous.get('tweaks'), dict):
                raise ValueError('Existing AutoSave is invalid; it was not overwritten.')
            existing = previous['tweaks']
        merged = dict(existing)
        for name, entry in local.items():
            merged[name] = (_merge_local_changes(entry, baseline[name], existing[name])
                            if baseline is not None and name in baseline and name in existing
                            else deepcopy(entry))
        for name, entry in merged.items():
            if is_retired_feature_flag(entry):
                merged[name] = {**entry, 'enabled': False}
        result = {**data, 'tweaks': merged}
        result.pop(preset_files.HEADER_KEY, None)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix='.autosave-', delete=False) as stream:
            temporary = stream.name
            stream.write(preset_files.dumps(preset_files.FORMAT_V3, result))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        temporary = None
        if source is not None and source != path:
            # Migration finished: the v3 file now wins, drop the legacy JSON.
            source.unlink(missing_ok=True)
        return local
    finally:
        if temporary is not None:
            Path(temporary).unlink(missing_ok=True)
        lock.unlock()
