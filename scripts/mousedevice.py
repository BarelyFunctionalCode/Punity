from time import sleep

import evdev
import threading
from select import select

def get_mouse_device(callback):
  # Iterate all input devices to find possible mouse devices
  devices = [evdev.InputDevice(path) for path in evdev.list_devices()]
  mouse_devices = [] 
  for device in devices:
    # if "usb" in device.phys:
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
  if callback:
    callback(found_mouse)
  return found_mouse


mouse = None
mouse_device_thread = threading.Thread(target=get_mouse_device, args=(lambda m: globals().update(mouse=m),))
mouse_device_thread.start()
mouse_device_thread.join()

print(mouse)