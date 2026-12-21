// Used by gate-demo-review.command and gate-demo-agents.command: moves the Terminal window whose
// tab is on the given tty to the left or right half of the main screen, between the menu bar and
// the Dock, so that the two windows cover the desktop between them.
//
//   osascript -l JavaScript examples/gate-demo-place.js left|right /dev/ttysNNN
//
// macOS measures the screen in points, and Terminal's window bounds are in points too.

function run(argv) {
  ObjC.import("AppKit");
  var screen = $.NSScreen.screens.objectAtIndex(0);
  var full = screen.frame;
  var area = screen.visibleFrame;  // the screen less the menu bar and the Dock, origin bottom left
  var half = Math.floor(area.size.width / 2);
  var box = {
    x: area.origin.x + (argv[0] === "right" ? half : 0),
    y: full.size.height - area.origin.y - area.size.height,  // bounds count from the top
    width: half,
    height: area.size.height
  };
  var windows = Application("Terminal").windows();
  for (var i = 0; i < windows.length; i++) {
    try {
      var tabs = windows[i].tabs();
      for (var j = 0; j < tabs.length; j++) {
        if (tabs[j].tty() === argv[1]) {
          windows[i].bounds = box;
          return "placed";
        }
      }
    } catch (e) {
      // a window without tabs, such as Settings
    }
  }
  return "no Terminal window on " + argv[1];
}
