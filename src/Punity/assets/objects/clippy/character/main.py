from Punity.engine import Object
from Punity.engine.environment import Environment

from Punity.assets.components.rigidbody import Rigidbody
from Punity.engine.graphics import Rectangle
from Punity.engine.math.vector2 import Vector2


from .movement import Movement
from .pose_manager import PoseManager
from .visual import Visual
from .message import Message
from .notification import NotificationManager


class Character(Object, Rigidbody, Movement, PoseManager):
  def __init__(self, parent):
    self.debug_visuals = False
    self.DEBUG_box = None
    self.DEBUG_center_point = None

    self.state = None

    self.visual = None
    self.message = None
    self.notification_manager = None

    kwargs = {
      'use_gravity': False,
      'max_speed': 30
    }

    super().__init__(parent, "character", 130, 220, 900, 600, False, **kwargs)


  def start(self):
    super().start()
    if self.debug_visuals:
      self.DEBUG_box = Rectangle(
        self,
        [ 0, 0, self.transform.width, self.transform.height],
        fill="red"
      )
      self.DEBUG_center_point = Rectangle(
        self,
        [ self.transform.width // 2 - 2, self.transform.height // 2 - 2, 4, 4],
        fill="blue"
      )

    self.visual = Visual(self, "visual")
    self.notification_manager = NotificationManager(self, self.parent.menu)

  def update(self):
    super().update()

    if self.visual:
      self.visual.scale = self.scale
      self.visual.eye_center_anchor = self.eye_center_anchor
      self.visual.eye_distance = self.eye_distance
      self.visual.eye_size = self.eye_size
      self.visual.pupil_size = self.pupil_size
      self.visual.eye_open_factor = self.eye_open_factor * self.max_eye_open_factor
      self.visual.main_color = self.main_color

      self.visual.active_pose_path = self.get_active_pose_path()

      self.visual.adjust_velocity_visuals(self.velocity, self.max_speed)

      self.update_visuals()

  def post_update(self, did_geomentry_update):
    super().post_update(did_geomentry_update)

    if self.debug_visuals and did_geomentry_update:
      self.DEBUG_box.shape_data = [ -self.transform.width // 2, -self.transform.height // 2, self.transform.width, self.transform.height]
      self.DEBUG_center_point.shape_data = [-2, -2, 4, 4]

  def paint(self, p):
    super().paint(p)

    if self.visual and self.visual.bb_rect:
      pos = self.transform.position
      visual_center = self.visual.t.map(self.visual.bb_rect.center())
      self.visual.t.translate(pos.x - visual_center.x(), pos.y - visual_center.y())

      if self.transform.width != round(self.visual.bb_rect.width()):
        self.transform.width = round(self.visual.bb_rect.width())
      if self.transform.height != round(self.visual.bb_rect.height()):
        self.transform.height = round(self.visual.bb_rect.height())

  def set_state(self, state_name):
    if state_name == self.state:
      return
    
    if state_name == "sleep":
      self.set_move_mode("sleep")
    elif state_name == "alert":
      self.move_to(Vector2([200, 200]))
    elif state_name == "notification":
      self.move_to(Vector2([200, 200]))
    else:
      self.set_move_mode("idle")
    self.state = state_name
    self.set_pose(state_name)

  def show_message(self, message):
    desired_position = Vector2([self.transform.width // 2, -100])
    self.message = Message(self, message, desired_position.x, desired_position.y)

  def clear_message(self):
    if self.message:
      self.message.destroy()
      self.message = None

  def add_notification(self, notification):
    self.notification_manager.add_notification(notification)

  def remove_notification(self, id):
    self.notification_manager.remove_notification(id)