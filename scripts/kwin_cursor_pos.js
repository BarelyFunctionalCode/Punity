var lastCallTime = 0;

workspace.cursorPosChanged.connect(function() {
  var currentTime = Date.now();
  if (currentTime - lastCallTime > 16) { // Throttle to ~60 FPS
    callDBus(
      'net.mousePosition',
      '/commands',
      'net.mousePosition',
      'ReceiveMousePosition',
      '[' + workspace.cursorPos.x + ', ' + workspace.cursorPos.y + ']'
    );
    lastCallTime = currentTime;
  }
});