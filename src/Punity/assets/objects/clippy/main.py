import time
import math

from Punity.engine import Object
from Punity.engine.environment import Environment
from Punity.engine.math.vector2 import Vector2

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
    self.on_request_submit_callback = None
    self.on_notification_action_callback = None

    self.character = None
    self.menu = None

    self.last_activation_time = 0.0

    self.states = ["inactive", "sleep", "alert", "default", "notification"]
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
    self.menu = Menu(self)
    self.character = Character(self)

  def update(self):
    super().update()

    if self.current_state != "sleep" and not self.active_lock:
      self.inactive_timer += self.delta_time
      if self.inactive_timer > self.inactive_time_threshold:
        self.change_state("inactive")
      if self.inactive_timer > self.inactive_time_sleep_threshold:
        self.change_state("sleep")

    if self.active_lock and not self.character.notification_manager.is_visible and self.character.message == None:
      self.change_state("default")

  def change_state(self, new_state):
    if new_state not in self.states or new_state == self.current_state:
      return

    if self.current_state == "sleep":
      self.inactive_timer = 0.0

    self.previous_state = self.current_state
    self.current_state = new_state
    self.character.set_state(self.current_state)

    self.active_lock = self.current_state in ["alert", "notification"]

  def activate_toggle(self, do_toggle):
    if not do_toggle:
      return
    if time.time() - self.last_activation_time < 0.5:
      return
    self.last_activation_time = time.time()
    self.change_state("inactive" if self.current_state == "default" else "default")

  def on_request_response(self, response):
    self.character.show_message(response)
    self.change_state("alert")
  
  def on_notification(self, id, notification):
    # Notification has been removed, remove from tracking and visuals
    if notification is None:
      self.character.remove_notification(id)
      return

    # Notification is new or updated, add to tracking and visuals
    self.character.add_notification(notification)
    if notification.get("priority") > 2:
      self.show_notifications()

  def show_notifications(self):
    self.change_state("notification")
    self.character.notification_manager.show()

  def hide_notifications(self):
    self.character.notification_manager.hide()