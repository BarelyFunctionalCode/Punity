from Punity.engine import Object
from Punity.engine.environment import Environment

from Punity.assets.objects.basics.button import Button
from Punity.engine.math import Vector2


class Menu(Object):
  def __init__(self, parent):
    self.action_groups = {}

    self.button = None

    super().__init__(parent, "menu", 0, 0, 0, 0, True)
    Environment.add_global_hotkey_listener(["lalt"], self.toggle)

  def start(self):
    super().start()
    self.button = Button(self, x=0, y=0, width=0, height=0, text='CUM', action=self.on_button_click, background="#845ec2", color="#f9f871")
    self.clear_button = Button(self, x=0, y=0, width=0, height=0, text='Clear', action=self.on_clear_button_click, background="#845ec2", color="#f9f871")

  def toggle(self, is_active):
    menu_items = [item for group in self.action_groups.values() for item in (group if isinstance(group, list) else [group])]
    for item in menu_items:
      item.destroy()
    self.action_groups.clear()

    if not is_active:
      return

    start_pos = Environment.mouse_position
    if len(self.parent.character.notification_manager.notification_stacks) > 0:
      if not self.parent.character.notification_manager.is_visible:
        self.action_groups["toggle_notifications"] = Button(
          self, x=start_pos.x-75, y=start_pos.y-15, width=150, height=30,
          text="Show",
          action=lambda _: self.parent.show_notifications(),
          background="#845ec2", color="#f9f871"
        )
      else:
        self.action_groups["toggle_notifications"] = Button(
          self, x=start_pos.x-75, y=start_pos.y-15, width=150, height=30,
          text="Hide",
          action=lambda _: self.parent.hide_notifications(),
          background="#845ec2", color="#f9f871"
        )
      self.action_groups["toggle_notifications"].qt_obj.raise_()
    # TODO: add button to clear message from clippy
    # TODO: change cursor on hover over button

    # if not self.button:
    #   return

    # if is_active:
    #   self.button.transform.position = Environment.mouse_position + [10, 0]
    #   self.button.transform.width = 60
    #   self.button.transform.height = 30
    #   self.clear_button.transform.position = Environment.mouse_position + [10, 40]
    #   self.clear_button.transform.width = 80
    #   self.clear_button.transform.height = 30
    # else:
    #   self.button.transform.position = [0, 0]
    #   self.button.transform.width = 0
    #   self.button.transform.height = 0
    #   self.clear_button.transform.position = [0, 0]
    #   self.clear_button.transform.width = 0
    #   self.clear_button.transform.height = 0

  def build_notification_actions(self, active_notification):
    print(f"Building notification actions for: {active_notification.id}")
    if not active_notification:
      return

    for button in self.action_groups.get("active_notification", []):
      button.destroy()
    self.action_groups["active_notification"] = []
    start_pos = Environment.mouse_position - Vector2([75, 15]) - active_notification.transform.position
    for i, action in enumerate(active_notification.actions):
      func = lambda _, a=action: self.on_notification_action(active_notification.id, a)
      button = Button(active_notification, x=start_pos.x, y=start_pos.y+i*40, width=100, height=30, text=action, action=func, background="#845ec2", color="#f9f871")
      self.action_groups["active_notification"].append(button)

  def on_button_click(self, _):
    selected_text = Environment.hardware_handler.get_selected_text()
    if self.parent.on_submit_request_callback:
      self.parent.on_submit_request_callback(selected_text)

  def on_clear_button_click(self, _):
    self.parent.character.clear_message()

  def on_notification_action(self, id, action):
    if self.parent.on_notification_action_callback:
      self.parent.on_notification_action_callback(id, action)
    for button in self.action_groups.get("active_notification", []):
      button.destroy()
    self.action_groups["active_notification"] = []