import json
import threading
import subprocess
from pathlib import Path
from gi.repository import GLib
from dbus_next.service import ServiceInterface, method
from dbus_next.glib import MessageBus


class DbusInterface(ServiceInterface):
  def __init__(self, mouse_position_callback):
    super().__init__('net.mousePosition')
    self.mouse_position_callback = mouse_position_callback

  @method()
  def ReceiveMousePosition(self, val: 's'): # type: ignore
    position = json.loads(val)
    self.mouse_position_callback(position)


class KWinBackend:
  def __init__(self):
    self.mouse_position = None
    self._start()

  def _set_mouse_position(self, position):
    self.mouse_position = position

  def _start(self):
    # Initialize GLib main loop and thread
    self.glib_loop = GLib.MainLoop()
    self.glib_thread = threading.Thread(target=self.glib_loop.run, daemon=True)

    # Register D-Bus interface to receive mouse position
    subprocess.call(['qdbus', 'org.kde.KWin', '/Scripting', 'org.kde.kwin.Scripting.unloadScript', 'kwin_cursor_pos'])
    bus = MessageBus().connect_sync()
    interface = DbusInterface(self._set_mouse_position)
    bus.export('/commands', interface)
    bus.request_name('net.mousePosition', callback=lambda _, __: None )
  
    # Start KWin cursor position script
    script_path = f"{Path(__file__).resolve().parent}/kwin_cursor_pos.js"
    result = subprocess.run(['qdbus', 'org.kde.KWin', '/Scripting', 'org.kde.kwin.Scripting.loadScript', script_path, 'kwin_cursor_pos'],
                            capture_output=True, text=True)
    script_id = result.stdout.strip()
    subprocess.call(['qdbus', 'org.kde.KWin', f'/Scripting/Script{script_id}', 'org.kde.kwin.Script.run'])
  
    self.glib_thread.start()

  def stop(self):
    subprocess.call(['qdbus', 'org.kde.KWin', '/Scripting', 'org.kde.kwin.Scripting.unloadScript', 'kwin_cursor_pos'])
    self.glib_loop.quit()

  def read_mouse_position(self):
    return self.mouse_position


if __name__ == "__main__":
  backend = KWinBackend()
  import time
  try:
    while True:
      time.sleep(1)
      print(backend.read_mouse_position())
  except KeyboardInterrupt:
    backend.stop()