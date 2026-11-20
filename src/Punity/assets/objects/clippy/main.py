import time
import math

from Punity.engine import Object
from Punity.engine.environment import Environment
from Punity.engine.math.vector2 import Vector2

from .character.message import Message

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
    self.menu = None
    self.message = None

    self.last_activation_time = 0.0

    self.states = ["inactive", "sleep", "alert", "default"]
    self.current_state = "default"
    self.previous_state = "default"

    self.active_lock = False
    self.inactive_time_threshold = 5000.0
    self.inactive_time_sleep_threshold = 5000.0
    self.inactive_timer = 0.0

    super().__init__(parent, "clippy", 0, 0, 0, 0, True)
    Environment.add_global_hotkey_listener(["lmeta", "`"], self.activate_toggle)

  def start(self):
    super().start()
    self.character = Character(self)
    self.menu = Menu(self)

  def update(self):
    super().update()

    if self.current_state != "sleep" and not self.active_lock:
      self.inactive_timer += self.delta_time
      if self.inactive_timer > self.inactive_time_threshold:
        self.change_state("inactive")
      if self.inactive_timer > self.inactive_time_sleep_threshold:
        self.change_state("sleep")

  def change_state(self, new_state):
    if new_state not in self.states or new_state == self.current_state:
      return

    if self.current_state == "sleep":
      self.inactive_timer = 0.0

    self.previous_state = self.current_state
    self.current_state = new_state
    self.character.set_state(self.current_state)

  def activate_toggle(self, do_toggle):
    if not do_toggle:
      return
    if time.time() - self.last_activation_time < 0.5:
      return
    self.last_activation_time = time.time()
    self.change_state("inactive" if self.current_state == "default" else "default")

  def add_submit_listener(self, listener):
    self.menu.add_submit_listener(listener)

  def remove_submit_listener(self, listener):
    self.menu.remove_submit_listener(listener)

  def on_response(self, response):
    self.active_lock = True
    self.change_state("alert")
    desired_position = Vector2([self.character.transform.width // 2, -self.character.transform.height // 4])
    self.message = Message(self.character, response, desired_position.x, desired_position.y)

  def on_clear(self):
    if self.message:
      self.message.destroy()
      self.message = None
    self.active_lock = False
    self.change_state("default")