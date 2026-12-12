import QtQuick 2.15
import "./controls"
import QtQuick.Controls.Basic as Basic


Window {
    id: childWindow
    color: "#00000000"
    flags: Qt.Window | Qt.FramelessWindowHint
    width: 400
    height: 200
    visible: true

    signal hidden

    component Option: Basic.CheckBox {
        id: option
        height: 23
        padding: 0
        spacing: 8
        font.family: "Segoe UI"
        font.pixelSize: 13
        indicator: Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: 15
            height: 15
            radius: 3
            color: option.checked ? "#7dd6e8" : "transparent"
            border.color: option.hovered || option.visualFocus ? "white" : "#7dd6e8"
            Text {
                anchors.centerIn: parent
                font.family: "Segoe UI"
                font.bold: true
                font.pixelSize: 12
                text: option.checked ? "\u2713" : ""
                color: "#06283D"
            }
        }
        contentItem: Text {
            leftPadding: option.indicator.width + option.spacing
            text: option.text
            color: "#eeeeee"
            font: option.font
            verticalAlignment: Text.AlignVCenter
        }
    }

    Rectangle {
        id: windowOverlay
        x: 200
        y: 200
        width: 100
        height: 33
        color: "#00000000"
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.rightMargin: 0
        anchors.topMargin: 0
        property int overlayOffset: 20


        DragHandler {
            onActiveChanged: if(active) childWindow.startSystemMove()
        }



        Canvas {
            id: bevelCanvas
            anchors.fill: parent
            onPaint: {
                var ctx = getContext("2d");

                context.beginPath();
                context.moveTo(0, windowOverlay.height);
                context.lineTo(windowOverlay.overlayOffset, 0);
                context.lineTo(windowOverlay.overlayOffset, windowOverlay.height);
                context.closePath();

                context.fillStyle = "#47B5FF";
                context.fill();
            }
        }



        Rectangle {
            id: windowOverlayBase
            width: windowOverlay.width - windowOverlay.overlayOffset
            height: windowOverlay.height
            color: "#47b5ff"
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.topMargin: 0
            anchors.rightMargin: 0
        }

        WindowOverlayMinusButton {
            id: controlMinusButton
            z: 1
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
            anchors.rightMargin: 17
            onClicked: childWindow.hidden()
        }

    }

    Rectangle {
        id: windowBase
        color: "#06283D"
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: windowOverlay.bottom
        anchors.bottom: parent.bottom
        anchors.topMargin: 0
        anchors.bottomMargin: 0
        anchors.rightMargin: 0
        anchors.leftMargin: 0

        Text {
            id: windowTitle
            x: 8
            y: 8
            color: "#dddddd"
            text: qsTr("Settings")
            font.pixelSize: 23
            font.weight: Font.Bold
            font.italic: false
            font.capitalization: Font.MixedCase
            font.underline: false
            font.family: "Arial"
            font.bold: false
        }

        Item {
            id: content
            x: 16
            y: 55
            width: 376
            height: 104

            Rectangle {
                x: 183
                y: -5
                width: 1
                height: 98
                color: "#30516a"
            }

            Option {
                id: autoRestore
                objectName: "autoRestore"
                x: 200
                y: -8
                text: qsTr("Auto-restore Slot 1")
                font.bold: true
                checked: mainWindow.appSettings.autoRestore
                onClicked: mainWindow.appSettings.autoRestore = checked
            }

            Text {
                x: 200
                y: 24
                width: 165
                color: "#b1ccde"
                font.family: "Segoe UI"
                font.pixelSize: 12
                wrapMode: Text.WordWrap
                text: qsTr("To change your layout, turn this off, move your icons, save to Slot 1 and turn it back on.")
            }

            Option {
                y: -8
                text: qsTr("Launch on startup")
                checked: mainWindow.appSettings.launchOnSystemStartup
                onClicked: mainWindow.appSettings.launchOnSystemStartup = checked
            }

            Option {
                y: 17
                text: qsTr("Start minimized")
                checked: mainWindow.appSettings.startMinimized
                onClicked: mainWindow.appSettings.startMinimized = checked
            }

            Item {
                id: restoreFromSlot
                y: 42
                width: 170
                height: 50

                Option {
                    text: qsTr("Restore at startup")
                    checked: mainWindow.appSettings.restoreFromSnapshotOnSystemStartup > -1
                    onClicked: mainWindow.appSettings.restoreFromSnapshotOnSystemStartup = checked ? 0 : -1
                }

                Item {
                    id: slotsControlItems
                    enabled: mainWindow.appSettings.restoreFromSnapshotOnSystemStartup > -1
                    width: 80
                    height: 50
                    anchors.top: parent.top
                    anchors.horizontalCenter: parent.horizontalCenter

                    SettingsSnapshotAttachToButton {
                        id: settingsSnapshotAttachToButton0
                        property int index: 0
                        x: 0
                        y: 22
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 0
                        isActive: mainWindow.appSettings.restoreFromSnapshotOnSystemStartup === index
                        buttonColor: mainWindow.firstSlotMainColor
                        onClicked: mainWindow.appSettings.restoreFromSnapshotOnSystemStartup = index
                    }

                    SettingsSnapshotAttachToButton {
                        id: settingsSnapshotAttachToButton1
                        property int index: 1
                        x: 27
                        y: 22
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 0
                        isActive: mainWindow.appSettings.restoreFromSnapshotOnSystemStartup === index
                        buttonColor: mainWindow.secondSlotMainColor
                        onClicked: mainWindow.appSettings.restoreFromSnapshotOnSystemStartup = index
                    }

                    SettingsSnapshotAttachToButton {
                        id: settingsSnapshotAttachToButton2
                        property int index: 2
                        x: 54
                        y: 22
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 0
                        isActive: mainWindow.appSettings.restoreFromSnapshotOnSystemStartup === index
                        buttonColor: mainWindow.thirdSlotMainColor
                        onClicked: mainWindow.appSettings.restoreFromSnapshotOnSystemStartup = index
                    }

                    anchors.topMargin: 0
                }


            }



        }
    }

    MouseArea {
        id: resizeBottom
        height: 10
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.rightMargin: 0
        anchors.leftMargin: 0
        anchors.bottomMargin: 0
        cursorShape: Qt.SizeVerCursor

        DragHandler{
            target: null
            onActiveChanged: if (active) { childWindow.startSystemResize(Qt.BottomEdge) }
        }
    }

}

/*##^##
Designer {
    D{i:0;formeditorZoom:1.5}D{i:2}D{i:3}D{i:4}D{i:5}D{i:1}D{i:7}D{i:10}D{i:9}D{i:12}
D{i:11}D{i:14}D{i:15}D{i:17}D{i:18}D{i:19}D{i:16}D{i:13}D{i:8}D{i:6}D{i:21}D{i:20}
}
##^##*/
