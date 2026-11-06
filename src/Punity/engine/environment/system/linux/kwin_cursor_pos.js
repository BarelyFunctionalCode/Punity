var lastCallTime = 0;

workspace.cursorPosChanged.connect(function() {
  var currentTime = Date.now();
  if (currentTime - lastCallTime > 16) { // Throttle to ~60 FPS
    callDBus(
      'net.punity',
      '/commands',
      'net.punity',
      'ReceiveMousePosition',
      '[' + workspace.cursorPos.x + ', ' + workspace.cursorPos.y + ']'
    );
    lastCallTime = currentTime;
  }
});