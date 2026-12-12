# Positioner Auto Restore

Local Windows build based on [Positioner 0.8.7a1](https://github.com/s0d3s/Positioner/tree/v0.8.7a1), modified December 12, 2026. The original AGPLv3 license is in LICENSE.

## Using the tray app

Open **Positioner Auto Restore** from Start. When it starts minimized, click its tray icon to open the window. Right-click the icon for **Auto-restore Slot 1**, the three restore commands and **Quit**. The settings window has the same checkbox. Hover over the tray icon to check the current status.

While enabled, any moved icon can return to its saved position, including one you drag intentionally. To change the layout, turn off **Auto-restore Slot 1**, arrange your icons, save with the button beneath Slot 1 and turn the option back on. Applying a different snapshot manually switches off auto-restore so that layout stays in place.

Keep Windows Auto Arrange off. The watcher waits while icons are hidden or the monitor arrangement differs from the one recorded for this slot. For a permanent monitor change, save a new Slot 1 with the new arrangement. The **Restore at startup** option is a separate, one-time restore and can stay off.

## What runs in the background

The app waits for Explorer to update its desktop settings. It gives changes about 1.4 seconds to settle, checks icon positions, then sends a single batch containing only moved icons. It waits for mouse buttons to be released. If Explorer does not signal a change, a once-a-minute check catches it. If Windows does not provide notifications, the check runs every ten seconds. Repeated unsuccessful writes are rate limited.

The saved snapshot takes priority. The app remembers new icons in its settings, using unoccupied positions and resolving conflicts with vacated positions. Missing icons are skipped. Renaming an icon can cause Windows to identify it as a new item.

## Installation and rollback

The per-user installer copies existing Positioner settings and snapshots from the standard Program Files (x86) location on first installation. It keeps its own copy in `%LOCALAPPDATA%\Programs\Positioner Auto Restore\configs`. The two installations do not share later edits. Avoid running both at the same time.

To go back, quit the tray app and uninstall **Positioner Auto Restore** in Windows Settings. Its sign-in entry is removed. The original Positioner and the separate saved data remain available.

## Building and testing

Use Windows x64, Python 3.12, Inno Setup 6 and the original Positioner 0.8.7a1 installation. Run these commands in the project directory from a shell with ISCC on PATH.

```powershell
py -3.12 -m unittest discover -s tests -v
py -3.12 build_auto.py
ISCC.exe auto_restore.iss
```

The build compiles the modified Python modules and packages the QML interface, reusing the original frozen launcher, its unchanged entry point, native shell extension and Qt runtime. The installer is created in `build\installer`. No personal configuration, snapshots or logs are embedded.
