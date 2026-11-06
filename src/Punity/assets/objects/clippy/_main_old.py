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

class Frame(Object):
  def __init__(self, parent):
    self.container = None
    self.content = None
    self.output_text = None
    self.character = None

    self.current_state = "closed"
    self.previous_state = "closed"
    self.states = {
      "open": {
        "x": Environment.width // 2,
        "y": Environment.height // 2,
        "container_color": "#845ec2",
        "container_opacity": 0.8,
        "container_rect": [-250, -75, 500, 150],
        "container_hole_rect": [20, 20, 460, 110],
        "content_rect": [-230, -55, 460, 110],
        "content_opacity": 0.5,
        "text_size": 18,
        "text_opacity": 1.0,
        "text_color": "white",
      },
      "closed": {
        "x": 10,
        "y": 10,
        "container_color": "#f9f871",
        "container_opacity": 0.3,
        "container_rect": [-25, -25, 0, 0],
        "container_hole_rect": [-10, 0, 0, 0],
        "content_rect": [0, -10, 0, 0],
        "content_opacity": 0.0,
        "text_opacity": -1.0,
        "text_size": 0,
        "text_color": "white",
      },
      "has_response": {
        "x": 100,
        "y": 100,
        "container_color": "#d65db1",
        "container_opacity": 0.8,
        "container_rect": [0, 0, 600, 300],
        "container_hole_rect": [-10, 0, 0, 0],
        "content_rect": [10, 10, 580, 280],
        "content_opacity": 0.0,
        "text_opacity": 1.0,
        "text_color": "white",
        "text_size": 14,
      }
    }

    self.state_transition_time = 500.0
    self.state_transition_timer = 0.0
    self.last_activation_time = time.time()

    self.lerp_text_handler = LerpText("What the fuck do you want.")


    super().__init__(parent, "frame", 0, 0, self.states[self.current_state]["x"], self.states[self.current_state]["y"], True)
    Environment.add_global_hotkey_listener(["lmeta", "`"], self.activate_toggle)

  def start(self):
    super().start()
    self.menu = Menu(self)
    self.character = Character(self)

    self.container = Rectangle(
      self,
      self.states[self.current_state]["container_rect"],
      fill=self.states[self.current_state]["container_color"],
      opacity=self.states[self.current_state]["container_opacity"],
      hole_rect=self.states[self.current_state]["container_hole_rect"],
      rounded_corners=20
    )
    self.content = Rectangle(
      self,
      self.states[self.current_state]["content_rect"],
      fill=self.states[self.current_state]["container_color"],
      opacity=self.states[self.current_state]["content_opacity"],
      rounded_corners=20
    )

    self.output_text = Text(
      self,
      "",
      x=self.states[self.current_state]["content_rect"][0],
      y=self.states[self.current_state]["content_rect"][1],
      max_width=self.states[self.current_state]["content_rect"][2],
      font_size=self.states[self.current_state]["text_size"],
      fill=self.states[self.current_state]["text_color"],
      opacity=self.states[self.current_state]["text_opacity"],
      text_align=Text.text_alignments["left"],
      text_baseline=Text.text_baselines["hanging"],
    )

  def update(self):
    super().update()
    
    if self.state_transition_timer < self.state_transition_time:
      self.state_transition_timer += self.delta_time

    t = min(self.state_transition_timer / self.state_transition_time, 1.0)

    self.lerp_text_handler.tick(self.delta_time)

    self.transform.position = Vector2([
      self.lerp_state_parameter("x", t),
      self.lerp_state_parameter("y", t)
    ])

    if self.container is not None:
      self.container.fill = self.lerp_state_parameter("container_color", t)
      self.container.opacity = self.lerp_state_parameter("container_opacity", t)

      self.container.shape_data = self.lerp_state_parameter("container_rect", t)
      self.container.hole_rect = self.lerp_state_parameter("container_hole_rect", t)
      if self.content is not None:
        content_rect = self.lerp_state_parameter("content_rect", t)
        self.content.shape_data = content_rect
        self.content.fill = self.container.fill
        self.content.opacity = self.lerp_state_parameter("content_opacity", t)

        if self.output_text is not None:
          self.output_text.x = content_rect[0]
          self.output_text.y = content_rect[1]
          self.output_text.max_width = int(content_rect[2])
          self.output_text.text = self.lerp_text_handler.text
          self.output_text.font_size = self.lerp_state_parameter("text_size", t)
          self.output_text.opacity = self.lerp_state_parameter("text_opacity", t)

  def change_state(self, new_state):
    if new_state not in self.states or new_state == self.current_state:
      return

    self.state_transition_timer = 0.0
    self.previous_state = self.current_state
    self.current_state = new_state
    self.lerp_text_handler.text = ""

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
    self.lerp_text_handler.text = response

  def lerp_state_parameter(self, parameter, t):
    if t >= 1.0:
      return self.states[self.current_state][parameter]
    else:
      if isinstance(self.states[self.current_state][parameter], (int, float)):
        return (1 - t) * self.states[self.previous_state][parameter] + t * self.states[self.current_state][parameter]
      elif isinstance(self.states[self.current_state][parameter], str):
        # Attempt to interpolate between two color strings
        try:
          previous_color = QColor(self.states[self.previous_state][parameter])
          current_color = QColor(self.states[self.current_state][parameter])
          return QColor(
            int((1 - t) * previous_color.red() + t * current_color.red()),
            int((1 - t) * previous_color.green() + t * current_color.green()),
            int((1 - t) * previous_color.blue() + t * current_color.blue())
          )
        except:
          return self.states[self.current_state][parameter]
      elif isinstance(self.states[self.current_state][parameter], list):
        return [
          (1 - t) * self.states[self.previous_state][parameter][i] + t * self.states[self.current_state][parameter][i]
          for i in range(len(self.states[self.current_state][parameter]))
        ]
      else:
        return self.states[self.current_state][parameter]