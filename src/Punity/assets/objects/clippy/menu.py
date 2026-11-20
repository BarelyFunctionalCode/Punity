from Punity.engine import Object
from Punity.engine.event import Event
from Punity.engine.environment import Environment

from Punity.assets.objects.basics.button import Button


class Menu(Object):
  def __init__(self, parent):
    self.on_submit_event = Event()

    self.button = None

    super().__init__(parent, "menu", 0, 0, 0, 0, True)
    Environment.add_global_hotkey_listener(["lalt"], self.toggle)

  def start(self):
    super().start()
    # TODO: add button to clear message from clippy
    # TODO: change cursor on hover over button
    self.button = Button(self, x=0, y=0, width=0, height=0, text='CUM', action=self.on_button_click, background="#845ec2", color="#f9f871")
    self.clear_button = Button(self, x=0, y=0, width=0, height=0, text='Clear', action=self.on_clear_button_click, background="#845ec2", color="#f9f871")

  def add_submit_listener(self, listener):
    self.on_submit_event.add_listener(listener)

  def remove_submit_listener(self, listener):
    self.on_submit_event.remove_listener(listener)

  def toggle(self, is_active):
    if not self.button:
      return

    if is_active:
      self.button.transform.position = Environment.mouse_position + [10, 0]
      self.button.transform.width = 60
      self.button.transform.height = 30
      self.clear_button.transform.position = Environment.mouse_position + [10, 40]
      self.clear_button.transform.width = 80
      self.clear_button.transform.height = 30
    else:
      self.button.transform.position = [0, 0]
      self.button.transform.width = 0
      self.button.transform.height = 0
      self.clear_button.transform.position = [0, 0]
      self.clear_button.transform.width = 0
      self.clear_button.transform.height = 0

  def on_button_click(self, _):
    selected_text = Environment.hardware_handler.get_selected_text()
    self.on_submit_event.invoke(selected_text)

  def on_clear_button_click(self, _):
    if hasattr(self.parent, "on_clear"):
      self.parent.on_clear()