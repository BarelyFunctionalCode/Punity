import time
import evdev
from select import select
import threading

from Punity.engine.event import Event

from .keys import Keys

class KeyboardHandler:

  def __init__(self, env, p_event):
    self.env = env
    self.p_event = p_event
    self.keyboard_device = None
    self.keys = Keys()
    self.allowed_modifiers = evdev.util.find_ecodes_by_regex(r"KEY_(LEFT|RIGHT)(SHIFT|CTRL|ALT|META)")[1]
    self.is_shifted = False
    self.active_modifiers = []

    self.shortcut_events = []

    threading.Thread(target=self.get_keyboard_device, daemon=True).start()
    threading.Thread(target=self._keyboard_tracking, daemon=True).start()

  def add_shortcut_listener(self, shortcut, listener):
    key = [k for k in shortcut if not self.keys.get_modifier_evcode(k)]
    key = key[0] if key else None

    shortcut = {
      "key": self.keys.get_evcode(key) if key else None,
      "modifiers": [self.keys.get_modifier_evcode(m) for m in shortcut if self.keys.get_modifier_evcode(m)]
    }
    for shortcut_event in self.shortcut_events:
      if shortcut_event["shortcut"] == shortcut:
        shortcut_event["event"].add_listener(listener)
        return
    new_event = {
      "shortcut": shortcut,
      "event": Event(),
      "is_active": False
    }
    new_event["event"].add_listener(listener)
    self.shortcut_events.append(new_event)
    
  def remove_shortcut_listener(self, shortcut, listener):
    for shortcut_event in self.shortcut_events:
      if shortcut_event["shortcut"] == shortcut:
        shortcut_event["event"].remove_listener(listener)
        if len(shortcut_event["event"].listeners) == 0:
          self.shortcut_events.remove(shortcut_event)
        return

  def get_keyboard_device(self):
    # Iterate all input devices to find possible keyboard devices
    devices = [evdev.InputDevice(path) for path in evdev.list_devices()]
    keyboard_devices = [] 
    for device in [d for d in devices if "usb" in d.phys]:
      keys = device.capabilities().get(evdev.ecodes.EV_KEY)
      if keys:
        keys_list = list(keys.keys()) if isinstance(keys, dict) else list(keys)
        if evdev.ecodes.KEY_SPACE in keys_list:
          keyboard_devices.append(device)

    # listen to events of all potential keyboard devices until you get a valid event
    listen_keys = evdev.util.find_ecodes_by_regex(r"KEY_(A-Z0-9|SPACE)")
    found_keyboard = None
    keyboard_devices = {dev.fd: dev for dev in keyboard_devices}
    while not found_keyboard:
      r, _, __ = select(keyboard_devices, [], [])
      for fd in r:
        try:
          for event in keyboard_devices[fd].read():
            if event.type == evdev.ecodes.EV_KEY:
              key_event = evdev.categorize(event)
              if self.keys.get_generic(key_event.keycode):
                found_keyboard = keyboard_devices[fd]
                break
        except Exception as e:
          pass
        if found_keyboard:
          break
    self.keyboard_device = found_keyboard

  def _keyboard_tracking(self):
    while not self.keyboard_device:
      # print("Waiting for keyboard device...")
      time.sleep(1)
    # print(f"Keyboard device found. {self.keyboard_device}")
    for event in self.keyboard_device.read_loop():
      if event.type == evdev.ecodes.EV_KEY:
        key_event = evdev.categorize(event)
        # Handle keyboard event
        if key_event.keycode:

          states = {
            evdev.KeyEvent.key_down: 'down',
            evdev.KeyEvent.key_up: 'up',
            evdev.KeyEvent.key_hold: 'hold',
          }
          if self.keys.get_modifier_generic(key_event.keycode):
            if states[key_event.keystate] == 'down':
              self.active_modifiers.append(key_event.keycode)
              if 'shift' in key_event.keycode.lower():
                self.is_shifted = True
            elif states[key_event.keystate] == 'up' and key_event.keycode in self.active_modifiers:
              self.active_modifiers.remove(key_event.keycode)
              if 'shift' in key_event.keycode.lower():
                self.is_shifted = False

          self._check_shortcuts(key_event)

          if self.keys.get_modifier_generic(key_event.keycode):
            continue

          event_data = {
            'timestamp': time.time(),
            'pid': self.env.active_application_pid,
            'type': f'key_{states[key_event.keystate]}',
            'key': self.keys.get_generic(key_event.keycode, self.is_shifted) if key_event.keycode else None,
          }
          self.p_event.invoke(event_data)

  def _check_shortcuts(self, key_event):
    for shortcut_event in self.shortcut_events:
      shortcut = shortcut_event["shortcut"]
      if shortcut["key"]:
        if key_event.keycode != shortcut["key"]:
          continue

      is_active = all(mod in self.active_modifiers for mod in shortcut["modifiers"]) and key_event.keystate != evdev.KeyEvent.key_up
      do_invoke = is_active != shortcut_event["is_active"]
      shortcut_event["is_active"] = is_active
      if do_invoke:
        shortcut_event["event"].invoke(is_active)