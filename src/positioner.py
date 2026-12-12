from PySide6 import Path, QtCore
from PySide6.QtGui import QAction
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtCore import QtMsgType

import PySide6.QtWidgets as QtWidgets
import PySide6.QtGui as QtGui
import sys
import zlib

import version

from src.qml_connections import snapshots_list_model, desktop_flags_model, app_settings_model, utils_model
from src.logger import LogLevel, logger
from src.auto_restore import AutoRestore

def qt_message_handler(mode, context, message):
    qt_log_level_map = {
        QtMsgType.QtDebugMsg: LogLevel.DEBUG,
        QtMsgType.QtInfoMsg: LogLevel.INFO,
        QtMsgType.QtWarningMsg: LogLevel.WARNING,
        QtMsgType.QtCriticalMsg: LogLevel.ERROR,
        QtMsgType.QtFatalMsg: LogLevel.CRITICAL,
    }
    correct_level = qt_log_level_map.get(mode, LogLevel.DEBUG)

    def get_right_name_part(path: str) -> str:
        return (path or "Qt").rsplit("/", 1)[-1]
    
    logger.opt(depth=1).log(
        correct_level,
        f"{message} ({get_right_name_part(context.file)}:{context.line})"
    )


def run_gui(start_minimized=False):
    ui_dir_path = Path(__file__).parent / "positioner_ui"

    QtCore.qInstallMessageHandler(qt_message_handler)
    app = QtWidgets.QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # A second launch from Start should open the existing tray app.
    name = f"PositionerAutoRestore-{zlib.crc32(str(ui_dir_path).lower().encode()):x}"
    socket = QLocalSocket()
    socket.connectToServer(name)
    if socket.waitForConnected(250):
        if not start_minimized:
            socket.write(b"show")
            socket.flush()
            socket.waitForReadyRead(1500)
        socket.disconnectFromServer()
        return
    server = QLocalServer(app)
    server.setSocketOptions(QLocalServer.UserAccessOption)
    if not server.listen(name):
        logger.warning("Could not start the local window activation service")

    app_icon = QtGui.QIcon(str(ui_dir_path / "assets" / "favicon_positioner.ico"))
    app.setWindowIcon(app_icon)

    s_l_m = snapshots_list_model.SnapshotsListModel()
    a_s_m = app_settings_model.AppSettingsModel()
    utils_m = utils_model.UtilsModel()
    watcher = AutoRestore(app, a_s_m, s_l_m)

    # Keep Qt Quick and its rendering resources out of the sign-in path.
    engine = None
    d_f_m = None

    def open_window():
        nonlocal engine, d_f_m
        if engine is None:
            from PySide6.QtQml import QQmlApplicationEngine
            QtGui.QFontDatabase.addApplicationFont(str(ui_dir_path / "fonts" / "Orbitron.ttf"))
            d_f_m = desktop_flags_model.DesktopFlagsModel()
            s_l_m.updateSlotsState()
            a_s_m.appVersionStr = f"v{version.version}"
            a_s_m.appHomePage = version.home_page
            engine = QQmlApplicationEngine()
            ctx = engine.rootContext()
            ctx.setContextProperty("snapshotsListModel", s_l_m)
            ctx.setContextProperty("desktopFlagsModel", d_f_m)
            ctx.setContextProperty("appSettingsModel", a_s_m)
            ctx.setContextProperty("utilsModel", utils_m)
            engine.load(ui_dir_path / "App.qml")
            if not engine.rootObjects():
                engine = None
                logger.error("Could not load the Positioner window")
                return
        a_s_m.showMainWindow = True
        window = engine.rootObjects()[0]
        window.showNormal()
        window.raise_()
        window.requestActivate()

    def receive_launch():
        conn = server.nextPendingConnection()
        def receive():
            if bytes(conn.readAll()) == b"show":
                conn.write(b"ok")
                conn.flush()
                open_window()
            conn.disconnectFromServer()
        conn.readyRead.connect(receive)
        conn.disconnected.connect(conn.deleteLater)
        if conn.bytesAvailable():
            receive()

    server.newConnection.connect(receive_launch)

    # Tray icon

    tray = QtWidgets.QSystemTrayIcon()
    tray.setIcon(app_icon)
    tray.setVisible(True)

    menu = QtWidgets.QMenu()
    menu.addAction("Open Positioner", open_window)
    auto = QAction("Auto-restore Slot 1", menu)
    auto.setCheckable(True)
    auto.setChecked(a_s_m.autoRestore)
    auto.triggered.connect(lambda checked: setattr(a_s_m, "autoRestore", checked))
    a_s_m._autoRestoreSignal.connect(lambda: auto.setChecked(a_s_m.autoRestore))
    watcher.status.connect(lambda status: tray.setToolTip("Positioner · " + status))
    menu.addAction(auto)
    menu.addSeparator()

    temp_list = [] # addAction steal ref

    toggle_eye = QAction("Hide or show icons")
    toggle_eye.triggered.connect(lambda: s_l_m.hideShowButtonClicked())
    menu.addAction(toggle_eye)

    for i in range(3):
        action = QAction(f"Restore #{i+1}")
        action.triggered.connect(lambda _=None, ind=i: s_l_m.restoreSnapshotFromSlot(ind))
        temp_list.append(action)
        menu.addAction(action)

    menu.addSeparator()
    quit = QAction("Quit")
    quit.triggered.connect(app.quit)
    menu.addAction(quit)
    
    tray.setContextMenu(menu)
    tray.activated.connect(lambda reason: open_window()
                           if reason == tray.ActivationReason.Trigger else None)
    watcher.configure()
    if not (start_minimized or a_s_m.startMinimized):
        open_window()

    
    logger.trace("GUI prepared, entering main loop")
    code = app.exec()
    logger.trace("Exiting GUI main loop. Code: {}", code)
    utils_m._data_man.prepare_exit()
    sys.exit(code)


if __name__ == "__main__":
    run_gui()
