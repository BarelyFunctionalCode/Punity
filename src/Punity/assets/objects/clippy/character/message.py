from Punity.engine.environment import Environment

from Punity.engine import Object
from Punity.engine.graphics import Text, Polygon
from Punity.engine.math.vector2 import Vector2

class Message(Object):
  def __init__(self, parent, content, x, y, max_width=300, **kwargs):
    self.content = content
    self.max_width = max_width
    self.font_size = 16
    self.tail_size = 40
    self.padding = 20
    self.background_color = "#d0d070"
    self.text_color = "black"

    self.box = None
    self.text = None

    self.going_right = x > 0

    super().__init__(parent, "message", self.max_width + (self.padding * 2) + self.tail_size, 200, x, y, False, **kwargs)

  def start(self):
    super().start()

    if self.transform.position.x - self.parent.transform.position.x < 0:
      self.going_right = False

    self.box = Polygon(
      self,
      self.create_box_shape(),
      fill=self.background_color,
    )
    self.text = Text(
      self,
      self.content,
      x=self.tail_size + self.padding,
      y=self.padding - self.tail_size - 20,
      font_size=self.font_size,
      fill=self.text_color,
      text_align=Text.text_alignments["left"],
      text_baseline=Text.text_baselines["hanging"],
      max_width=self.max_width,
    )

  def post_update(self, did_geomentry_update):
    super().post_update(did_geomentry_update)
    position = self.transform.position
    width = self.transform.width

    self.text.x = self.tail_size + self.padding if self.going_right else -width + self.padding
    self.box.shape_data = self.create_box_shape()

    prev_going_right = self.going_right
    if self.going_right and position.x + width > Environment.width:
      self.going_right = False
    elif not self.going_right and position.x - width < 0:
      self.going_right = True

    if prev_going_right != self.going_right:
      local_position = self.transform.local_position
      self.transform.position = self.parent.transform.position + Vector2([abs(local_position.x) * (1 if self.going_right else -1), local_position.y])


  def paint(self, p):
    super().paint(p)

    if self.text and self.text.height is not None:
      new_height = round(self.text.height + (self.padding * 2))
      if self.transform.height != new_height:
        self.transform.height = new_height

  def create_box_shape(self):
    width = self.transform.width

    if self.going_right:
      return [
        0, 0,
        self.tail_size, -self.tail_size,
        self.tail_size, -self.tail_size - 20,
        width, -self.tail_size - 20,
        width, self.transform.height - self.tail_size - 20,
        self.tail_size, self.transform.height - self.tail_size - 20,
        self.tail_size, 0,
      ]
    else:
      return [
        0, 0,
        -self.tail_size, 0,
        -self.tail_size, self.transform.height - self.tail_size - 20,
        -width, self.transform.height - self.tail_size - 20,
        -width, -self.tail_size - 20,
        -self.tail_size, -self.tail_size - 20,
        -self.tail_size, -self.tail_size,
      ]