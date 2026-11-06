import subprocess

from .mouse_handler import MouseHandler
from .keyboard_handler import KeyboardHandler


class HardwareHandler:
  def __init__(self, env, p_event):
    self.env = env
    self.p_event = p_event
    self.mouse_handler = MouseHandler(env, p_event)
    self.keyboard_handler = KeyboardHandler(env, p_event)

  def stop(self):
    if self.mouse_handler:
      self.mouse_handler.stop()

  def grab_mouse(self, capture_events):
    if self.mouse_handler:
      self.mouse_handler.grab_mouse(capture_events)

  def ungrab_mouse(self):
    if self.mouse_handler:
      self.mouse_handler.ungrab_mouse()

  def add_keyboard_shortcut(self, shortcut, listener):
    if self.keyboard_handler:
      self.keyboard_handler.add_shortcut_listener(shortcut, listener)

  def remove_keyboard_shortcut(self, shortcut, listener):
    if self.keyboard_handler:
      self.keyboard_handler.remove_shortcut_listener(shortcut, listener)

  def get_selected_text(self):
    result = subprocess.run(['wl-paste', '--primary'],
                                capture_output=True, text=True)
    text = result.stdout.strip()
    return text