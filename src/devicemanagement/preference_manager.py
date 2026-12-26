import json
from os import makedirs, path
from os import remove as rmfile
from shutil import copyfile
from typing import Optional

from src.tweaks.posterboard.pb_config_item import PBConfigItem
from src.utils.paths import app_data_dir
from src.utils.settings import Settings


class PreferenceManager:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.auto_reboot = True
        self.disable_tendies_limit = False
        self.auto_refresh_posterboard = True
        self.use_backup_cache = True
        self.use_afc_media = True
        self.skip_setup = True
        # supervised / organization_name read through to the Settings store
        # when available; the in-memory fallbacks keep pref_manager usable
        # before the settings store is attached.
        self._supervised = False
        self._organization_name = ""
        # Write the "AutoSave" preset on every tweak change and load it back on
        # startup. Turning it off stops both halves; the preset file itself is
        # left alone so an existing one can still be loaded by hand.
        self.tweak_autosave = True

    # supervised / organization_name now live in the Settings store (keys
    # "supervised" / "organization_name") — the same store the tweak
    # instances write — so pref reads see every change. When no settings
    # store is attached (headless pref_manager), fall back to the
    # in-memory values so assignments keep working.
    @property
    def supervised(self) -> bool:
        if self.settings is not None:
            return bool(self.settings.value("supervised", False, type=bool))
        return self._supervised

    @supervised.setter
    def supervised(self, value: bool) -> None:
        if self.settings is not None:
            self.settings.setValue("supervised", bool(value))
        else:
            self._supervised = bool(value)

    @property
    def organization_name(self) -> str:
        if self.settings is not None:
            value = self.settings.value("organization_name", "", type=str)
            return value if isinstance(value, str) else ""
        return self._organization_name

    @organization_name.setter
    def organization_name(self, value: str) -> None:
        if not isinstance(value, str):
            value = "" if value is None else str(value)
        if self.settings is not None:
            self.settings.setValue("organization_name", value)
        else:
            self._organization_name = value

    # PosterBoard Configuration Database Saving
    def get_pbconfigs_prefs() -> Settings:
        return Settings("PB Configs")
    def get_pbconfigs_db_save_path(udid: Optional[str]=None) -> str:
        app_data_path = path.join(str(app_data_dir()), "PB_Saved_Databases")
        if not path.exists(app_data_path):
            makedirs(app_data_path)
        if udid is not None:
            app_data_path = path.join(app_data_path, f'{udid}.sqlite3')
        return app_data_path
    
    def save_pbconfig_file(filepath: str, udid: str):
        pbdb_path = PreferenceManager.get_pbconfigs_db_save_path(udid)
        copyfile(filepath, pbdb_path)
    def save_pbconfig_ids(ids: list[PBConfigItem], udid: str):
        pbc_settings = PreferenceManager.get_pbconfigs_prefs()
        # convert it to serializable data
        serialized_ids: list[dict] = []
        for id in ids:
            serialized_ids.append(id.to_dict())
        pbc_settings.setValue(udid, serialized_ids)

    def remove_pbconfig_data(udid: str):
        pbdb_path = PreferenceManager.get_pbconfigs_db_save_path(udid)
        if path.exists(pbdb_path):
            rmfile(pbdb_path)
            PreferenceManager.remove_pbconfig_ids(udid)
    def remove_pbconfig_ids(udid: str):
        pbc_settings = PreferenceManager.get_pbconfigs_prefs()
        if pbc_settings.contains(udid):
            pbc_settings.remove(udid)

    def has_pbconfig_data(udid: str) -> bool:
        return path.exists(PreferenceManager.get_pbconfigs_db_save_path(udid))

    def get_pbconfig_path(udid: str) -> Optional[str]:
        pbdb_path = PreferenceManager.get_pbconfigs_db_save_path(udid)
        if path.exists(pbdb_path):
            return pbdb_path
        return None
    def get_pbconfig_ids(udid: str) -> list[PBConfigItem]:
        pbc_settings = PreferenceManager.get_pbconfigs_prefs()
        if not pbc_settings.contains(udid):
            return []
        serialized_ids = pbc_settings.value(udid)
        return PreferenceManager._pbconfig_items(serialized_ids)

    def _pbconfig_items(serialized_ids) -> list[PBConfigItem]:
        """Turn a stored value into items, skipping whatever cannot be read.

        A saved value may be a list of maps, a single map, the legacy
        ``@Variant`` blob or a JSON string. Iterating a blob (bytes) used to
        yield integers and crash the caller with
        ``'int' object has no attribute 'get'``, which then blocked apply.
        """
        if serialized_ids is None:
            return []
        if isinstance(serialized_ids, bytes):
            try:
                serialized_ids = serialized_ids.decode("utf-8", "replace")
            except Exception:
                return []
        if isinstance(serialized_ids, str):
            text = serialized_ids.strip()
            if not text:
                return []
            try:
                serialized_ids = json.loads(text)
            except Exception:
                return []
        if isinstance(serialized_ids, dict):
            # A single stored item, or a map keyed by uuid.
            if "uuid" in serialized_ids or "UUID" in serialized_ids:
                serialized_ids = [serialized_ids]
            else:
                serialized_ids = list(serialized_ids.values())
        if not isinstance(serialized_ids, (list, tuple)):
            return []
        ids: list[PBConfigItem] = []
        for entry in serialized_ids:
            item = PBConfigItem.from_dict(entry)
            if item is not None:
                ids.append(item)
        return ids