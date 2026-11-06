import AppKit
import time
from enum import Enum

from engine.math import Vector2

class MouseEventType(Enum):
  MOVE_X = 1
  MOVE_Y = 2
  LEFT_CLICK = 3
  RIGHT_CLICK = 4
  SCROLL = 5

def add_input_event_monitor(env, p_event):
  def handle_event(event: AppKit.NSEvent):
    window_number = event.windowNumber()
    pid = -1
    for app in env.applications.values():
      if app.number == window_number:
        pid = app.pid
        break
    
    if pid != -1:
      env.active_application_pid = pid

    event_data = {
      'timestamp': time.time(),
      'pid': env.active_application_pid
    }
    if event.type() == AppKit.NSEventTypeMouseMoved:
      pos = AppKit.NSEvent.mouseLocation()
      pos_list = [pos.x, env.height - pos.y]
      env.mouse_position = Vector2(pos_list)
      event_data['type'] = 'mouse_move'
      event_data['position'] = pos_list
    elif event.type() == AppKit.NSEventTypeLeftMouseDown:
      pos = AppKit.NSEvent.mouseLocation()
      pos_list = [pos.x, env.height - pos.y]
      event_data['type'] = 'mouse_down'
      event_data['position'] = pos_list
    elif event.type() == AppKit.NSEventTypeKeyDown:
      event_data['type'] = 'key_down'
      event_data['key'] = event.characters()
    else:
      return

    # add event to queue
    p_event.invoke(event_data)

  # add global input event monitor
  AppKit.NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(
    AppKit.NSEventMaskAny,
    handle_event
  )

def remove_input_event_monitor():
  # macOS does not provide a direct way to remove global event monitors added with addGlobalMonitorForEventsMatchingMask_handler_
  # Typically, you would store the monitor and remove it using NSEvent.removeMonitor(monitor)
  # For simplicity, this function is left as a placeholder
  pass

def grab_mouse():
  pass

def ungrab_mouse():
  pass