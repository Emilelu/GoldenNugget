# GoldenNugget roadmap

The current development line is **10.2**, as defined in [src/version.py](src/version.py).
The items below are proposed priorities. Release dates and the next version number are open.

## In progress for 10.2

- **Russian interface.** Translate the home screen, navigation, settings, backup warnings and data migration prompts. Refresh labels when the language changes, including the current search and device state.
- **Log viewer.** Keep searches responsive at the 20,000-line display limit. Distinguish an empty log from a filter with no matches and keep the action buttons visible in a narrow window.
- **Error recovery.** Explain what to do when a device is missing or a selected database cannot be read. Keep technical details available for support. Cancelling the file picker should preserve the current selection.
- **Code quality.** Clear Ruff findings and resolve the Qt property and optional image decoder diagnostics in the GUI.

## Before the next release

| Check | What to verify |
| --- | --- |
| Language switching | Switch between English, Russian and the system language without restarting. Check the home cards, dock, section links and open settings search. |
| Log viewer | Try a large log with multiline errors, a partial last line and a rotated file. Changing the search or level must keep the same line limit. |
| Device and file errors | On a test device, check disconnect and reconnect messages. Try cancelling the picker, an unreadable file and a valid database. |
| Desktop builds | On macOS, Windows and Linux, check both source and packaged builds. Verify Russian text with the packaged Qt resources and at the smallest supported window size. |
| Static checks | Run Ruff and Pyright across the project. Track remaining diagnostics and keep the checks enabled. |

## Next priorities

1. **Finish localization coverage.** Audit the remaining dialogs and device status messages. Check translation placeholders and long labels, including right-to-left layouts. Keep additions separate from the [upstream translation sync](.github/workflows/sync-translations.yml).
2. **Measure startup and navigation.** Record cold launch time, time until the first usable screen, first page open and memory after repeated navigation. Compare the same build configuration and hardware before and after each change.
3. **Improve diagnostics.** Give connection, storage and permission errors distinct recovery steps. Check that copied diagnostics omit personal data and that the original error remains available for troubleshooting.

See [release history](https://github.com/GoldensHQ/GoldenNugget/releases) for published builds and [open issues](https://github.com/GoldensHQ/GoldenNugget/issues) for individual reports.
