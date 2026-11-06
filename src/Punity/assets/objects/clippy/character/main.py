from Punity.engine import Object
from Punity.engine.environment import Environment

from Punity.assets.components.rigidbody import Rigidbody

from .movement import Movement
from .pose_manager import PoseManager
from .visual import Visual


class Character(Object, Rigidbody, Movement, PoseManager):
  def __init__(self, parent):
    self.visual = None

    kwargs = {
      'use_gravity': False,
      'max_speed': 30
    }

    super().__init__(parent, "character", 130, 220, 900, 600, False, **kwargs)


  def start(self):
    super().start()

    self.visual = Visual(self, "visual")

  def update(self):
    super().update()

    if self.visual:
      self.visual.eye_center_anchor = self.eye_center_anchor
      self.visual.eye_distance = self.eye_distance
      self.visual.eye_size = self.eye_size
      self.visual.pupil_size = self.pupil_size
      self.visual.eye_open_factor = self.eye_open_factor * self.max_eye_open_factor
      self.visual.main_color = self.main_color

      self.visual.active_pose_path = self.get_active_pose_path()

      self.visual.adjust_velocity_visuals(self.velocity, self.max_speed)

  def post_update(self, did_geomentry_update):
    super().post_update(did_geomentry_update)

    if self.visual and did_geomentry_update:
      pos = self.transform.position
      self.visual.t.translate(pos.x - self.visual.t.dx(), pos.y - self.visual.t.dy())

