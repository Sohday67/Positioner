"""Watch Explorer desktop layout writes. All Shell COM calls stay on the GUI thread."""

import ctypes as c
from ctypes import wintypes as w
import time
import winreg

from PySide6.QtCore import QObject, QThread, QTimer, Signal, Slot, Qt

from .data_manager import DataManager, FWF_NOICONS, pcp
from .layout import plan_restore, RestoreBudget
from .logger import logger


DESKTOP_KEY = r"Software\Microsoft\Windows\Shell\Bags\1\Desktop"
FWF_AUTOARRANGE = 1
REG_NOTIFY_CHANGE_LAST_SET = 4
kernel = c.WinDLL("kernel32", use_last_error=True)
kernel.CreateEventW.restype = w.HANDLE
kernel.CloseHandle.argtypes = [w.HANDLE]
kernel.SetEvent.argtypes = [w.HANDLE]
kernel.WaitForMultipleObjects.restype = w.DWORD
kernel.WaitForMultipleObjects.argtypes = [w.DWORD, c.POINTER(w.HANDLE), w.BOOL, w.DWORD]
notify = c.windll.advapi32.RegNotifyChangeKeyValue
notify.argtypes = [w.HKEY, w.BOOL, w.DWORD, w.HANDLE, w.BOOL]
user = c.windll.user32
user.GetShellWindow.restype = w.HWND
user.FindWindowExW.restype = w.HWND
user.FindWindowExW.argtypes = [w.HWND, w.HWND, w.LPCWSTR, w.LPCWSTR]


def desktop_handle():
    # Check for an actual desktop before asking the cached shell extension
    # for a COM view, especially at logon and during Explorer restarts.
    shell = user.GetShellWindow()
    if not shell:
        return None
    view = user.FindWindowExW(shell, None, "SHELLDLL_DefView", None)
    worker = None
    while not view:
        worker = user.FindWindowExW(None, worker, "WorkerW", None)
        if not worker:
            return None
        view = user.FindWindowExW(worker, None, "SHELLDLL_DefView", None)
    return user.FindWindowExW(view, None, "SysListView32", None)


def screen_layout():
    rects = []

    @c.WINFUNCTYPE(w.BOOL, w.HMONITOR, w.HDC, c.POINTER(w.RECT), w.LPARAM)
    def collect(monitor, dc, bounds, data):
        r = bounds.contents
        rects.append([r.left, r.top, r.right, r.bottom])
        return True

    if not user.EnumDisplayMonitors(None, None, collect, 0) or not rects:
        raise OSError("Display configuration unavailable")
    return sorted(rects)


class DesktopEvents(QThread):
    changed = Signal()
    unavailable = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.stop_event = kernel.CreateEventW(None, True, False, None)

    def run(self):
        event = kernel.CreateEventW(None, False, False, None)
        try:
            if not event or not self.stop_event:
                raise c.WinError(c.get_last_error())
            handles = (w.HANDLE * 2)(self.stop_event, event)
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, DESKTOP_KEY,
                                0, winreg.KEY_NOTIFY) as key:
                while True:
                    result = notify(int(key), False, REG_NOTIFY_CHANGE_LAST_SET, event, True)
                    if result:
                        raise c.WinError(result)
                    # Sleep in the kernel until a layout write or shutdown.
                    result = kernel.WaitForMultipleObjects(2, handles, False, 0xffffffff)
                    if result == 0:
                        return
                    if result != 1:
                        raise c.WinError(c.get_last_error())
                    self.changed.emit()
        except OSError as exc:
            logger.warning("Explorer notifications unavailable: {}", exc)
            self.unavailable.emit()
        finally:
            if event:
                kernel.CloseHandle(event)

    def close(self):
        if self.stop_event:
            kernel.SetEvent(self.stop_event)
            self.wait()
            kernel.CloseHandle(self.stop_event)
            self.stop_event = None


class AutoRestore(QObject):
    status = Signal(str)

    def __init__(self, app, settings, snapshots):
        super().__init__(app)
        self.manager = DataManager()
        self.settings = settings
        self.snapshots = snapshots
        self.events = None
        self.view = None
        self.busy = False
        self.budget = RestoreBudget()
        self.debounce = QTimer(self)
        self.debounce.setSingleShot(True)
        self.debounce.timeout.connect(self.check)
        self.fallback = QTimer(self)
        self.fallback.setTimerType(Qt.VeryCoarseTimer)
        self.fallback.timeout.connect(self.safety_check)
        settings._autoRestoreSignal.connect(self.configure)
        snapshots.layoutChanged.connect(self.schedule)
        snapshots.otherLayoutRestored.connect(self.pause)
        for screen in app.screens():
            screen.geometryChanged.connect(self.schedule)
        app.screenAdded.connect(self.new_screen)
        app.screenRemoved.connect(self.schedule)
        app.aboutToQuit.connect(self.stop)

    def new_screen(self, screen):
        screen.geometryChanged.connect(self.schedule)
        self.schedule()

    @Slot()
    def pause(self):
        if self.settings.autoRestore:
            self.settings.autoRestore = False

    @Slot()
    def stop(self):
        self.debounce.stop()
        self.fallback.stop()
        if self.events:
            self.events.close()
            self.events.deleteLater()
            self.events = None

    @Slot()
    def configure(self):
        self.stop()
        if not self.settings.autoRestore:
            self.status.emit("Auto-restore off")
            return
        self.budget = RestoreBudget()
        self.events = DesktopEvents(self)
        self.events.changed.connect(self.schedule)
        self.events.unavailable.connect(self.use_fallback)
        self.events.start()
        self.fallback.start(60000)
        self.status.emit("Checking Slot 1")
        self.schedule()
        logger.info("Auto-restore enabled for Slot 1")

    @Slot()
    def use_fallback(self):
        if self.events:
            self.fallback.setInterval(10000)

    @Slot()
    def schedule(self):
        if self.events:
            self.debounce.start(1400)

    @Slot()
    def safety_check(self):
        if not self.debounce.isActive():
            self.check()

    @Slot()
    def check(self):
        if self.busy or not self.events:
            return
        self.busy = True
        try:
            self._restore()
        except (OSError, LookupError, ValueError, RuntimeError) as exc:
            # The original extension caches a view that cannot survive
            # Explorer restarting. Reconnect on the next check.
            if self.view:
                pcp._folder_view = type(pcp._folder_view)()
                self.view = None
            self.status.emit("Waiting for desktop")
            logger.warning("Layout check deferred: {}", exc)
        finally:
            self.busy = False

    def _restore(self):
        data = self.manager.app_data
        index = data.get_slot_binding(0)
        if not 0 <= index < len(data.snapshots_data) or data.snapshots_data[index].snapshot_locked:
            self.status.emit("Save a layout in Slot 1")
            return
        if data.hide_show_button_active or not self.snapshots.enableSlotControls:
            self.status.emit("Waiting for icons")
            return
        if any(user.GetAsyncKeyState(button) & 0x8000 for button in (1, 2)):
            self.debounce.start(1500)
            return
        snapshot = data.snapshots_data[index]
        layout = data.auto_restore_layout
        screens = screen_layout()
        if layout.get("slot") != snapshot.snapshot_hash:
            layout = {"slot": snapshot.snapshot_hash, "screens": screens, "extra": {}}
        if layout["screens"] != screens:
            self.status.emit("Waiting for saved monitor layout")
            return
        view = desktop_handle()
        if not view:
            self.status.emit("Waiting for Explorer")
            return
        if self.view and view != self.view:
            pcp._folder_view = type(pcp._folder_view)()
        self.view = view
        flags = pcp.get_desktop_flags()
        if flags & (FWF_AUTOARRANGE | FWF_NOICONS):
            self.status.emit("Waiting for visible icons with Auto Arrange off")
            return
        current = pcp.get_icons_data()
        if not current:
            return
        changes, extra = plan_restore(snapshot.icons_snapshot, current, layout["extra"])
        if changes:
            if not self.budget.allow(time.monotonic()):
                self.status.emit("Waiting for desktop to settle")
                return
            if desktop_handle() != view or screen_layout() != screens:
                self.schedule()
                return
            # One native batch, no animation and no changes to desktop flags.
            data.set_icons_data(changes, flags=pcp.ISF_SKIP_DEFAULT_FLAGS,
                                transition_handler=pcp.TransitionHandler("Auto", 10000))
            logger.info("Auto-restore moved {} of {} icons", len(changes), len(current))
            self.schedule()  # verify once, even if Explorer omits the event
        else:
            self.budget = RestoreBudget()
            old_state = data.slots_state
            data.recalc_slots_state(current)
            if old_state != data.slots_state:
                self.snapshots._emitSlotsStateChange()
        new_layout = dict(layout, extra=extra)
        if new_layout != data.auto_restore_layout:
            data.auto_restore_layout = new_layout
            self.manager.trigger_save(save_snapshots_data=False)
        self.status.emit(f"Auto-restore on · Slot 1 · {len(current)} icons")
