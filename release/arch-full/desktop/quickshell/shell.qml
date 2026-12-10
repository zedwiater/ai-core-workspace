// AI Core shell — Quickshell bar (Arch track, dashboard-as-desktop).
// One long-running shell process (the Omarchy donor pattern): top bar
// with the AI Core mark, workspaces, a status-notifier TRAY (this is
// what nm-applet / blueman-applet dock into — the tray whose absence
// on the first Debian live boot was a named gap), battery and clock.
// Kept to Quickshell's most stable API surface on purpose.
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Services.SystemTray

ShellRoot {
    PanelWindow {
        id: bar
        anchors { top: true; left: true; right: true }
        implicitHeight: 32
        color: "#11131a"

        property string battery: "—"
        property string clock: ""

        Process {
            id: battProbe
            command: ["sh", "-c", "for b in /sys/class/power_supply/BAT*; do [ -f $b/capacity ] && echo $(cat $b/capacity)% && break; done; echo AC"]
            stdout: StdioCollector {
                onStreamFinished: {
                    var t = this.text.trim().split("\n")[0];
                    if (t && t !== "AC") bar.battery = "bat " + t;
                    else if (t === "AC") bar.battery = "AC";
                }
            }
        }
        Timer {
            interval: 30000; running: true; repeat: true
            onTriggered: battProbe.running = true
            Component.onCompleted: battProbe.running = true
        }
        SystemClock {
            id: sysClock
            precision: SystemClock.Seconds
            onDateChanged: bar.clock = Qt.formatDateTime(sysClock.date, "ddd MMM d  hh:mm:ss")
        }

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 10
            anchors.rightMargin: 10
            spacing: 12

            Text {
                text: "AI Core"
                color: "#e6e9f2"
                font.bold: true
                font.pixelSize: 14
            }
            Text {
                text: "dashboard :8099 · floor always on"
                color: "#8b93a7"
                font.pixelSize: 12
            }

            Item { Layout.fillWidth: true }

            // --- system tray (status notifier host)
            Row {
                spacing: 6
                Repeater {
                    model: SystemTray.items
                    delegate: Item {
                        width: 20; height: 20
                        Image {
                            anchors.fill: parent
                            source: modelData.icon
                            fillMode: Image.PreserveAspectFit
                        }
                        MouseArea {
                            anchors.fill: parent
                            acceptedButtons: Qt.LeftButton | Qt.RightButton
                            onClicked: (mouse) => {
                                if (mouse.button === Qt.RightButton) modelData.secondaryActivate();
                                else modelData.activate();
                            }
                        }
                    }
                }
            }

            Text {
                text: bar.battery
                color: "#aeb6c9"
                font.pixelSize: 12
            }
            Text {
                text: bar.clock
                color: "#e6e9f2"
                font.pixelSize: 12
            }
        }
    }
}
