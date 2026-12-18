import time
import numpy as np
from PySide6.QtGui import QMouseEvent, QScreen, Qt
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QCoreApplication, QEvent, QPointF, QRect, QTimer

from Punity.engine.math import Vector2
from Punity.engine.event import Event

from .external_application import update_applications
from .system import HardwareHandler


class Environment:
  def __init__(self):

    self.dev_mode = False
    self.x = 0
    self.y = 0
    self.x_offset = 0
    self.y_offset = 0
    self.width = 0
    self.height = 0
    self.paused = False
    self.objects = np.array([])
    self.root = None

    self.applications = {}
    self.active_application_pid = -1
    self.new_application_event = Event()
    self.new_application_event.add_listener(self._track_new_application)

    self.inactivity_timeout = 10000
    self.inactivity_timer = 0
    self.inactivity_event = Event()

    self.mouse_position = Vector2([0, 0])
    self.new_input_event = Event()
    # self.new_input_event.add_listener(self._parse_keyboard_text)
    self.new_input_event.add_listener(self._handle_mouse_input)

    self.hardware_handler = None

    self.keyboard_current_log = ''
    self.keyboard_current_log_window = -1
    self.keyboard_log_history = []

  def update_screen(self):
    rect = QScreen.availableGeometry(QApplication.primaryScreen())
    self.width = rect.width()
    self.height = rect.height()
    self.x_offset = rect.x()
    self.y_offset = rect.y()

  def update(self):
    update_applications(self.applications, self.new_application_event)

    if self.inactivity_timer > self.inactivity_timeout:
      if self.keyboard_current_log != '':
        self._new_keyboard_log(time.time())

      self.inactivity_event.invoke({
        'timestamp': time.time(),
        'type': 'inactivity',
        'pid': self.active_application_pid,
      })
      self.inactivity_timer = -1
    elif self.inactivity_timer != -1:
      self.inactivity_timer += 100

  def set_root(self, root):
    self.root = root

  def add_global_hotkey_listener(self, shortcut, listener):
    self.hardware_handler.add_keyboard_shortcut(shortcut, listener)

  def remove_global_hotkey_listener(self, shortcut, listener):
    self.hardware_handler.remove_keyboard_shortcut(shortcut, listener)

  def start(self):
    if self.hardware_handler == None:
      self.hardware_handler = HardwareHandler(self, self.new_input_event)
    self._timer = QTimer()
    self._timer.timeout.connect(self.update)
    self._timer.start(100)

  def stop(self):
    if self.hardware_handler:
      self.hardware_handler.stop()
      self.hardware_handler = None
  
  def get_object(self, name):
    for obj in self.objects:
      if obj.name == name:
        return obj
  
  def pause(self):
    self.paused = True
    for obj in self.objects:
      obj.paused = True

  def resume(self):
    self.paused = False
    for obj in self.objects:
      obj.paused = False

  def _track_new_application(self, app_pid):
    self.inactivity_timer = 0
    self.active_application_pid = app_pid

  def _parse_keyboard_text(self, event_data):
    self.inactivity_timer = 0
    if event_data['type'] in ['key_down', 'key_hold']:
      # If enough time has passed since the last key event, treat it as a new log
      # If the active application has changed since the last keyboard input, treat it as a new log
      # Enter key triggers an event
      if len(self.keyboard_current_log) != 0 and (self.keyboard_current_log_window != self.active_application_pid or event_data['key'] == '\r') :
        self._new_keyboard_log(event_data['timestamp'])
      if event_data['key'] == '\r': return
      # Handle other keys
      if event_data['key'] == '\x7f': # Backspace
        if len(self.keyboard_current_log) > 0:
          self.keyboard_current_log = self.keyboard_current_log[:-1]
      elif event_data['key'] == '\x1b' or event_data['key'] == '\x03' or event_data['key'] == '\x18': # Escape or Ctrl+C or Ctrl+X
        self.keyboard_current_log = ''
      else:
        self.keyboard_current_log += event_data['key']
      
      self.keyboard_current_log_window = self.active_application_pid

  def _new_keyboard_log(self, timestamp):
    self.keyboard_log_history.append(self.keyboard_current_log)
    self.keyboard_current_log = ''
    self.new_input_event.invoke({
      'timestamp': timestamp,
      'type': 'keyboard_log',
      'text': self.keyboard_log_history[-1],
      'pid': self.keyboard_current_log_window,
    })

  def _handle_mouse_input(self, event_data):
    if event_data['type'] == 'mouse_move':
      position = QPointF(event_data['position'][0], event_data['position'][1])
      found_clickable = False
      for obj in self.objects:
        if obj.is_visible and obj.mouse_capture_events != None and QRect(*obj.transform.rect).contains(position.toPoint()):
          self.hardware_handler.grab_mouse(obj.mouse_capture_events)
          found_clickable = True
          break
      if not found_clickable:
        self.hardware_handler.ungrab_mouse()

      # TODO: keep mouse up/down state to reflect actual mouse buttons pressed
      event = QMouseEvent(QEvent.MouseMove, position, Qt.NoButton, Qt.NoButton, Qt.NoModifier)
      QCoreApplication.sendEvent(self.root.qt_obj, event)
    elif 'mouse' in event_data['type']:
      button = Qt.LeftButton if 'left' in event_data['type'] else Qt.RightButton
      direction = QEvent.MouseButtonRelease if 'up' in event_data['type'] else QEvent.MouseButtonPress
      position = QPointF(event_data['position'][0], event_data['position'][1])
      event = QMouseEvent(direction, position, position + QPointF(self.x_offset, self.y_offset), button,button, Qt.NoModifier)
      QCoreApplication.sendEvent(self.root.qt_obj, event)

Instance = Environment()