import time
from PySide6.QtGui import QColor

from Punity.engine import Object
from Punity.engine.environment import Environment
from Punity.engine.graphics import Text, Rectangle
from Punity.engine.math.vector2 import Vector2

from Punity.assets.objects.basics.lerpText import LerpText

from .menu import Menu
from .character import Character

"""
#845ec2
#d65db1
#ff6f91
#ff9671
#ffc75f
#f9f871
"""

class Clippy(Object):
  def __init__(self, parent):
    self.character = None

    self.last_activation_time = 0.0
    self.current_state = "closed"
    self.previous_state = "closed"

    super().__init__(parent, "clippy", 0, 0, 0, 0, True)
    Environment.add_global_hotkey_listener(["lmeta", "`"], self.activate_toggle)

  def start(self):
    super().start()
    self.menu = Menu(self)
    self.character = Character(self)

  def update(self):
    super().update()
    
  def change_state(self, new_state):
    if new_state not in self.states or new_state == self.current_state:
      return

    self.previous_state = self.current_state
    self.current_state = new_state

    print(f"Changed state from {self.previous_state} to {self.current_state}")

  def activate_toggle(self, do_toggle):
    if not do_toggle:
      return
    if time.time() - self.last_activation_time < 0.5:
      return
    self.last_activation_time = time.time()
    self.change_state("open" if self.current_state == "closed" else "closed")

  def add_submit_listener(self, listener):
    self.menu.add_submit_listener(listener)

  def remove_submit_listener(self, listener):
    self.menu.remove_submit_listener(listener)

  def on_response(self, response):
    self.change_state("has_response")
    print(response)