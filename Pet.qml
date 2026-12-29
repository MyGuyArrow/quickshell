import QtQuick
import QtQuick.Shapes

// The AI pet: a ten by eight pixel critter. Asleep when no agent is working,
// trotting on the spot while one is, waving when one needs an answer.
//
// It changes frame a few times a second on a timer and is still while asleep,
// so it costs nothing when there is nothing to say.
Item {
    id: pet
    property string mood: "sleep"      // sleep | work | ask
    property color color: "white"
    property real dpr: 1               // the window's scale, so a cell is a whole number of screen pixels
    property real size: 2.5            // a cell, in logical pixels, before rounding to the screen
    property int step: 0

    readonly property real cell: Math.max(1, Math.round(size * dpr)) / dpr
    width: 10 * cell; height: 8 * cell

    readonly property var frames: ({
        sleep:  ["..........", ".########.", ".########.", ".#..##..#.", "##########", ".########.", ".########.", ".#.#..#.#."],
        left:   [".########.", ".#.####.#.", ".#.####.#.", "##########", ".########.", ".########.", ".#.#..#.#.", ".#....#..."],
        right:  [".########.", ".#.####.#.", ".#.####.#.", "##########", ".########.", ".########.", ".#.#..#.#.", "...#....#."],
        blink:  [".########.", ".########.", ".#..##..#.", "##########", ".########.", ".########.", ".#.#..#.#.", ".#....#..."],
        armsUp: ["#........#", "##########", ".#.####.#.", ".#.####.#.", ".########.", ".########.", ".#.#..#.#.", ".#.#..#.#."],
        armsDn: [".########.", ".########.", ".#.####.#.", "##.####.##", ".########.", ".########.", ".#.#..#.#.", ".#.#..#.#."]
    })
    readonly property string frame: mood === "ask" ? (step % 2 ? "armsUp" : "armsDn")
                                  : mood === "work" ? (step % 14 === 13 ? "blink" : step % 2 ? "right" : "left")
                                  : "sleep"

    // Each row's runs of pixels as one rectangle apiece.
    function outline(rows, c) {
        var d = ""
        for (var y = 0; y < rows.length; y++) {
            for (var x = 0; x < 10; x++) {
                if (rows[y][x] !== "#") continue
                var n = 1
                while (rows[y][x + n] === "#") n++
                d += "M" + x * c + " " + y * c + "h" + n * c + "v" + c + "h" + -n * c + "z"
                x += n
            }
        }
        return d
    }

    // Two hops: something finished.
    function hop() { hopAnim.restart() }

    Shape {
        width: parent.width; height: parent.height
        transform: Translate { id: lift }
        ShapePath {
            strokeWidth: -1
            fillColor: pet.color
            PathSvg { path: pet.outline(pet.frames[pet.frame], pet.cell) }
        }
    }

    Timer {
        interval: pet.mood === "ask" ? 520 : 300
        repeat: true
        running: pet.visible && pet.mood !== "sleep"
        onTriggered: pet.step++
    }
    SequentialAnimation {
        id: hopAnim
        loops: 2
        NumberAnimation { target: lift; property: "y"; to: -5; duration: 130; easing.type: Easing.OutQuad }
        NumberAnimation { target: lift; property: "y"; to: 0; duration: 150; easing.type: Easing.InQuad }
    }
}
