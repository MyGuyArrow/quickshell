import QtQuick
import Quickshell

// The island lives in Island.qml. This file only decides which screen it sits on.
//
// It used to call Quickshell.reload(true) whenever a screen came or went, so that
// a window whose output vanished would be rebuilt. When every output went away
// (lid shut with the Acer off, or a DPMS blank), Qt swapped in a placeholder
// screen, each fresh config saw the screens change again and reloaded, and the
// loop ran about 500 times in two minutes on 18 December 2026. Every pass left a
// window that never got an EGL surface: 153 stray layers and about 21 GB.
//
// Variants builds one Island per entry in its model and destroys the Island
// whose entry goes, so a change of screen replaces only the window, once, and
// the config is never reloaded.
ShellRoot {
    // Qt's placeholder for "no outputs" has no name: never put a window on it.
    readonly property var realScreens: Quickshell.screens.filter(function(s) { return s.name !== "" })
    // The main display: the Acer on HDMI when plugged in, else the first screen.
    readonly property var mainScreen: realScreens.find(function(s) { return s.name === "HDMI-A-1" }) || realScreens[0] || null

    Variants {
        model: mainScreen ? [mainScreen] : []
        Island { required property var modelData; screen: modelData }
    }
}
