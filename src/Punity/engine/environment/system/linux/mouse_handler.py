from enum import Enum
import json
import time
import evdev
import threading
import subprocess
from select import select
from pathlib import Path
from gi.repository import GLib
from dbus_next.service import ServiceInterface, method
from dbus_next.glib import MessageBus

from Punity.engine.math import Vector2

class MouseCaptureEvents(Enum):
  LEFT_CLICK = evdev.ecodes.BTN_LEFT
  RIGHT_CLICK = evdev.ecodes.BTN_RIGHT
  SCROLL = evdev.ecodes.REL_WHEEL


class DbusInterface(ServiceInterface):
  def __init__(self, env, p_event):
    super().__init__('net.punity')
    self.env = env
    self.p_event = p_event

  @method()
  def ReceiveMousePosition(self, val: 's'): # type: ignore
    position = json.loads(val)
    position[0] -= self.env.x_offset
    position[1] -= self.env.y_offset
    self.env.mouse_position = Vector2(position)
    event_data = {
      'timestamp': time.time(),
      'pid': self.env.active_application_pid,
      'type': 'mouse_move',
      'position': position
    }
    self.p_event.invoke(event_data)


class MouseHandler:
  def __init__(self, env, p_event):
    self.env = env
    self.p_event = p_event
    self.mouse_device = None
    self.virtual_mouse_device = None
    self.is_mouse_grabbed = False
    self.mouse_capture_events = []
    threading.Thread(target=self.get_mouse_device, daemon=True).start()
    threading.Thread(target=self._mouse_click_tracking, daemon=True).start()
    self.mouse_position_tracking_start()

  def stop(self):
    self.mouse_position_tracking_stop()

  def mouse_position_tracking_start(self):
    self.glib_loop = GLib.MainLoop()
    self.glib_thread = threading.Thread(target=self.glib_loop.run, daemon=True)
    # Register D-Bus interface to receive mouse position
    subprocess.call(['qdbus', 'org.kde.KWin', '/Scripting', 'org.kde.kwin.Scripting.unloadScript', 'kwin_cursor_pos'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    bus = MessageBus().connect_sync()
    interface = DbusInterface(self.env, self.p_event)
    bus.export('/commands', interface)
    bus.request_name('net.punity', callback=lambda _, __: None )
  
    # Start KWin cursor position script
    script_path = f"{Path(__file__).resolve().parent}/kwin_cursor_pos.js"
    result = subprocess.run(['qdbus', 'org.kde.KWin', '/Scripting', 'org.kde.kwin.Scripting.loadScript', script_path, 'kwin_cursor_pos'],
                            capture_output=True, text=True)
    script_id = result.stdout.strip()
    subprocess.call(['qdbus', 'org.kde.KWin', f'/Scripting/Script{script_id}', 'org.kde.kwin.Script.run'])
  
    self.glib_thread.start()

  def mouse_position_tracking_stop(self):
    subprocess.call(['qdbus', 'org.kde.KWin', '/Scripting', 'org.kde.kwin.Scripting.unloadScript', 'kwin_cursor_pos'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if self.glib_loop:
      self.glib_loop.quit()

  def get_mouse_device(self):
    # Iterate all input devices to find possible mouse devices
    devices = [evdev.InputDevice(path) for path in evdev.list_devices()]
    mouse_devices = [] 
    for device in [d for d in devices if "usb" in d.phys]:
      rels = device.capabilities().get(evdev.ecodes.EV_REL)
      if rels:
        rels_list = list(rels.keys()) if isinstance(rels, dict) else list(rels)
        if evdev.ecodes.REL_X in rels_list and evdev.ecodes.REL_Y in rels_list:
          mouse_devices.append(device)

    # listen to events of all potential mouse devices until you get a valid event
    found_mouse = None
    mouse_devices = {dev.fd: dev for dev in mouse_devices}
    while not found_mouse:
      r, _, __ = select(mouse_devices, [], [])
      for fd in r:
        try:
          for event in mouse_devices[fd].read():
            if event.type == evdev.ecodes.EV_REL and (event.code == evdev.ecodes.REL_X or event.code == evdev.ecodes.REL_Y):
              found_mouse = mouse_devices[fd]
              break
        except Exception as e:
          pass
        if found_mouse:
          break

    # return final mouse device
    self.mouse_device = found_mouse
    if self.virtual_mouse_device:
      self.virtual_mouse_device.close()
    if self.mouse_device:
      self.virtual_mouse_device = evdev.UInput.from_device(found_mouse, name="punity-passthrough")

  def _mouse_click_tracking(self):
    while not self.mouse_device:
      # print("Waiting for mouse device...")
      time.sleep(1)
    # print(f"Mouse device found. {self.mouse_device}")
    for event in self.mouse_device.read_loop():
      if event.type == evdev.ecodes.EV_KEY:
        key_event = evdev.categorize(event)
        # Handle mouse click event
        # TODO: Handle other mouse buttons and scrolling
        if 'BTN_LEFT' in key_event.keycode or 'BTN_RIGHT' in key_event.keycode:
          button = 'left' if 'BTN_LEFT' in key_event.keycode else 'right'
          states = {
            evdev.KeyEvent.key_down: 'down',
            evdev.KeyEvent.key_up: 'up',
            evdev.KeyEvent.key_hold: 'hold',
          }
          event_data = {
            'timestamp': time.time(),
            'pid': self.env.active_application_pid,
            'type': f'{button}_mouse_{states[key_event.keystate]}',
            'position': self.env.mouse_position._vec.tolist()
          }
          # print(event_data)
          self.p_event.invoke(event_data)
      if self.is_mouse_grabbed and self.virtual_mouse_device and event.code not in self.mouse_capture_events:
        self.virtual_mouse_device.write_event(event)
        self.virtual_mouse_device.syn()

  def grab_mouse(self, capture_events: list[MouseCaptureEvents] = []):
    if self.mouse_device and not self.is_mouse_grabbed:
      self.mouse_capture_events = [t.value for t in capture_events]
      self.is_mouse_grabbed = True
      try:
        self.mouse_device.grab()
      except Exception as e:
        print(f"Failed to grab mouse device: {e}")
        self.is_mouse_grabbed = False

  def ungrab_mouse(self):
    if self.mouse_device and self.is_mouse_grabbed:
      try:
        self.mouse_device.ungrab()
        self.is_mouse_grabbed = False
      except Exception as e:
        print(f"Failed to ungrab mouse device: {e}")