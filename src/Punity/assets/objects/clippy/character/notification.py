from PySide6.QtCore import Qt

from Punity.engine.environment import Environment, MouseCaptureEvents

from Punity.engine import Object
from Punity.engine.graphics import Text, Rectangle

class NotificationManager(Object):
  # TODO: Add logic to allow for cycling of notification stacks
  def __init__(self, parent, menu, **kwargs):
    self.menu = menu

    self.background_color = "#d0d070"
    self.text_color = "black"
    self.font_size = 12
    self.padding = 10

    self.notification_stacks = {}

    super().__init__(parent, "NotificationManager", 250, 250, -110, -80, False, **kwargs)
    self.is_visible = False

  @property
  def active_stack(self):
    return next((s for s in self.notification_stacks.values() if s.is_visible), None)

  @active_stack.setter
  def active_stack(self, category):
    if category in self.notification_stacks:
      if self.active_stack:
        self.active_stack.is_visible = False
      self.notification_stacks[category].is_visible = True

  def show(self):
    self.is_visible = True

  def hide(self):
    self.is_visible = False

  def get_active_notification(self):
    if self.active_stack is None:
      return None
    return self.active_stack.active_notification

  def add_notification(self, notification):
    category = notification.get("category", "default")
    if category not in self.notification_stacks:
      self.notification_stacks[category] = NotificationStack(self, self.menu)
    self.notification_stacks[category].add_notification(notification)
    if self.active_stack is None:
      self.active_stack = category

    if notification.get("priority") > 2:
      self.active_stack = category

  def remove_notification(self, notification_id):
    for category, stack in self.notification_stacks.items():
      if notification_id in stack.notifications:
        stack.remove_notification(notification_id)
        if len(stack.notifications) == 0:
          stack.destroy()
          del self.notification_stacks[category]
          if self.active_stack == None:
            self.active_stack = next(iter(self.notification_stacks), None)
            # TODO: Get next highest priority notification and set it as active
        break
    if len(self.notification_stacks) == 0:
      self.is_visible = False

class NotificationStack(Object):
  def __init__(self, parent, menu, **kwargs):
    self.menu = menu
    self.background_color = parent.background_color
    self.text_color = parent.text_color
    self.font_size = parent.font_size
    self.padding = parent.padding

    self.active_notification = None
    self.notifications = {}

    super().__init__(parent, "NotificationStack", parent.transform.width, parent.transform.height, 0, 0, False, **kwargs)
    self.mouse_capture_events = [MouseCaptureEvents.LEFT_CLICK]
    self.is_visible = False

  # TODO: Add visual that shows the notification category
  # TODO: Increment the notification y positions so they look stacked

  def add_notification(self, notification):
    id = notification.get("id")
    self.notifications[id] = Notification(self, notification)
    self.active_notification = self.notifications[id]
    if self.active_notification is None:
      self.active_notification = self.notifications[id]

    if notification.get("priority") > 2:
      self.active_notification = self.notifications[id]

  def remove_notification(self, notification_id):
    if notification_id in self.notifications:
      self.notifications[notification_id].destroy()
      del self.notifications[notification_id]
      if self.active_notification and self.active_notification.notification_id == notification_id:
        self.active_notification = next(iter(self.notifications.values()), None)
        # TODO: Get next highest priority notification and set it as active

  def mouse_event(self, event_type, event):
    # TODO: Add mouse scroll event for cycling through notifications in stack
    print(f"Mouse event: {event_type}, button: {event.button()}")
    if event_type != "release" or event.button() != Qt.LeftButton: # Abstract this check away into object class
      return

    if self.menu != None:
      self.menu.build_notification_actions(self.active_notification)


class Notification(Object):
  def __init__(self, parent, notification, **kwargs):
    self.notification_id = notification.get("id")
    self.id = notification.get("id")
    self.times = notification.get("times")
    self.message = notification.get("message")
    self.message_summary = notification.get("message_summary")
    self.category = notification.get("category")
    self.priority = notification.get("priority")
    self.actions = notification.get("actions", [])

    self.background_color = parent.background_color
    self.text_color = parent.text_color
    self.font_size = parent.font_size
    self.padding = parent.padding

    self.background = None
    self.text_obj = None

    super().__init__(parent, "Notification", parent.transform.width, parent.transform.height, 0, 0, False, **kwargs)

    print(f"Notification created: {self.notification_id} with message: {self.message} and actions: {self.actions}")

  def start(self):
    super().start()
    self.lifetime_timer = 0

    # TODO: Change color based on priority

    self.background = Rectangle(self, [0, 0, self.transform.width, self.transform.height], fill=self.background_color, rounded_corners=5)
    self.text_obj = Text(
      self,
      self.message,
      x=self.padding,
      y=self.padding,
      font_size=self.font_size,
      fill=self.text_color,
      text_align=Text.text_alignments["left"],
      text_baseline=Text.text_baselines["hanging"],
    )
    self.update_visuals()