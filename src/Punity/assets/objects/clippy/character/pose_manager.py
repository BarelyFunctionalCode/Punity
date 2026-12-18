import math
import random
import time
from PySide6.QtCanvasPainter import QCanvasPath
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QVector2D

from Punity.engine.component import Component


class PoseManager(Component):
  def __init__(self, **kwargs):
    self.poses = {name.split("_pose_")[0]: getattr(self, name) for name in dir(self) if name.endswith("pose_")}

    self.debug_path = False

    self.scale = 1.0
    self.eye_center_anchor = QPointF(0, 0)
    self.eye_distance = 0.0
    self.eye_size = 0.0
    self.pupil_size = 0.0
    self.max_eye_open_factor = 1.0
    self.eye_open_factor = 1.0
    self.main_color = QColor("white")
    self.rotation = 0.0

    self.is_hand_idle = True
    self.hand_position_angle = 0.0

    self.blinking_enabled = True
    self.blink_range = (2000.0, 4000.0)
    self.blink_duration = 200.0
    self.selected_blink_time = 0.0
    self.blink_timer = 0.0

    self.previous_pose_name = "default"
    self.current_pose_name = "default"
    self.active_pose = self.poses.get("default")()
    self.pose_transition_time = 500.0
    self.pose_transition_timer = 0.0

    self.DEBUG_cycle_pose_time = 5000.0
    self.DEBUG_cycle_pose_timer = 0.0
    super().__init__(**kwargs)

  def update(self):
    super().update()

    # Idle Hand Movement
    if self.is_hand_idle:
      bob = (math.exp(math.sin(time.time()*2)) - 1) * 0.1
      self.hand_position_angle = bob

    # Handle Blinking
    if self.blinking_enabled:
      self.blink_timer += self.delta_time
      if self.selected_blink_time is None:
        self.selected_blink_time = random.uniform(*self.blink_range)
      if self.blink_timer >= self.selected_blink_time:
        t = max(min(((self.blink_timer - self.selected_blink_time) / self.blink_duration) * 2.0 - 1.0, 1.0), -1.0)
        self.eye_open_factor = abs(t)
        if t >= 1.0:
          self.blink_timer = 0.0
          self.selected_blink_time = None

    # Handle Pose Transition
    if self.pose_transition_timer < self.pose_transition_time:
      self.pose_transition_timer += self.delta_time
      t = min(self.pose_transition_timer / self.pose_transition_time, 1.0)
      if self.previous_pose_name in self.poses and self.current_pose_name in self.poses:
        self.active_pose = self.lerp_poses(self.poses[self.previous_pose_name](), self.poses[self.current_pose_name](), t)
        for key, value in self.active_pose.items():
          if hasattr(self, key):
            setattr(self, key, value)
    else:
      if self.current_pose_name in self.poses:
        self.active_pose = self.poses[self.current_pose_name]()
      else:
        self.active_pose = None

      # TODO: Remove later
      # self.DEBUG_cycle_pose_timer += self.delta_time
      # if self.DEBUG_cycle_pose_timer >= self.DEBUG_cycle_pose_time:
      #   self.DEBUG_cycle_pose_timer = 0.0
      #   self.previous_pose_name = self.current_pose_name
      #   next_index = (list(self.poses.keys()).index(self.current_pose_name) + 1) % len(self.poses)
      #   self.current_pose_name = list(self.poses.keys())[next_index]
      #   self.pose_transition_timer = 0.0

  def set_pose(self, pose_name):
    if pose_name in self.poses and pose_name != self.current_pose_name:
      self.previous_pose_name = self.current_pose_name
      self.current_pose_name = pose_name
      self.pose_transition_timer = 0.0

  def get_active_pose_path(self):
    if self.active_pose:
      return self.build_pose_path(self.active_pose)
    return None, None

  def build_pose_path(self, pose):
    points = pose["points"]
    path = QCanvasPath()
    debug_data = None
    last_point = None
    last_direction_angle = 0
    min_x = float('inf')
    max_x = float('-inf')
    min_y = float('inf')
    max_y = float('-inf')

    rigidity_factor = 0.2
    for i, point_data in enumerate(points):
      bend_angle = point_data["bend_angle"]
      if i < 2:
        bend_angle += pose["rotation"]

      # Apply velocity to the point's bend angle
      velocity_angle = math.atan2(self.velocity.y, self.velocity.x)
      velocity_angle -= last_direction_angle
      velocity_direction = QPointF(math.cos(velocity_angle), math.sin(velocity_angle))
      dir = QVector2D(QPointF(math.cos(bend_angle), math.sin(bend_angle))).normalized().toPointF()
      velocity_effect = 1 - abs(QPointF.dotProduct(dir, velocity_direction))
      t = (1 - rigidity_factor) * velocity_effect * min(self.velocity.magnitude / self.max_speed, 1)
      new_direction = QVector2D(dir * (1 - t) - velocity_direction * t).normalized()
      bend_angle = math.atan2(new_direction.y(), new_direction.x())
      if abs(bend_angle) > 2 and math.copysign(1, bend_angle) != math.copysign(1, bend_angle):
        bend_angle += math.pi*2 * math.copysign(1, bend_angle)

      length = point_data["length"] * self.scale
      if i == 0:
        point_direction_angle = bend_angle
        center = QPointF(self.transform.width // 2, self.transform.height // 2)
        direction = QPointF(math.cos(point_direction_angle), -math.sin(point_direction_angle))
        point = center + direction * length
        path.moveTo(point)
        direction_angle = 0
      elif i == 1:
        direction_angle = bend_angle
        direction = QPointF(math.cos(direction_angle), -math.sin(direction_angle))
        point = last_point + direction * length
        path.lineTo(point)
      else:
        direction_angle = bend_angle 
        point_direction_angle = last_direction_angle + direction_angle
        point_direction = QPointF(math.cos(point_direction_angle), -math.sin(point_direction_angle))
        point = last_point + point_direction * length

        last_direction = QPointF(math.cos(last_direction_angle), -math.sin(last_direction_angle))
        direction_angle = (last_direction_angle + bend_angle * 2)
        direction = QPointF(math.cos(direction_angle), -math.sin(direction_angle))

        bend_factor = abs(bend_angle * 2) / (math.pi * 2)
        max_control_point_factor = 2.2091388
        control_point_length_scalar = length / 2
        control_point_length = max_control_point_factor * bend_factor * control_point_length_scalar

        control_point1 = control_point_length * last_direction + last_point
        control_point2 = control_point_length * -direction + point

        path.bezierCurveTo(control_point1, control_point2, point)

        if self.debug_path:
          if debug_data is None:
            debug_data = []
          debug_path = QCanvasPath()
          debug_path.circle(control_point1, 5)
          debug_path.circle(control_point2, 5)
          debug_data.append(debug_path)
      last_direction_angle = direction_angle
      last_point = point
      if point.x() < min_x:
        min_x = point.x()
      if point.x() > max_x:
        max_x = point.x()
      if point.y() < min_y:
        min_y = point.y()
      if point.y() > max_y:
        max_y = point.y()
    return path,\
            QRectF(min_x - 20, min_y - 20, max_x - min_x + 40, max_y - min_y + 40),\
            debug_data

  def lerp_poses(self, pose1, pose2, t):
    lerped_pose = {"points": []}
    for key in [k for k in pose1.keys() if not k in ["points", "main_color"]]:
      if key in pose1 and key in pose2:
        lerped_pose[key] = pose1[key] * (1 - t) + pose2[key] * t

    lerped_pose["main_color"] = QColor(
      int((1 - t) * pose1["main_color"].red() + t * pose2["main_color"].red()),
      int((1 - t) * pose1["main_color"].green() + t * pose2["main_color"].green()),
      int((1 - t) * pose1["main_color"].blue() + t * pose2["main_color"].blue()),
      int((1 - t) * pose1["main_color"].alpha() + t * pose2["main_color"].alpha())
    )
    for p1, p2 in zip(pose1["points"], pose2["points"]):
      lerped_point = {
        "length": p1["length"] * (1 - t) + p2["length"] * t,
        "bend_angle": p1["bend_angle"] * (1 - t) + p2["bend_angle"] * t
      }
      lerped_pose["points"].append(lerped_point)
    return lerped_pose

  def default_pose_(self):
    return {
      "scale": 0.8,
      "eye_center_anchor": QPointF(0, -50),
      "eye_distance": 60,
      "eye_size": 20,
      "pupil_size": 10,
      "max_eye_open_factor": 0.7,
      "main_color": QColor("#845ec2"),
      "rotation": 0.0,
      "points": [
        {
          "length": 15,
          "bend_angle": math.pi
        },
        {
          "length": 40,
          "bend_angle": 3 * math.pi / 2
        },
        {
          "length": 40,
          "bend_angle": math.pi / 2
        },
        {
          "length": 135,
          "bend_angle": 0
        },
        {
          "length": 50,
          "bend_angle": math.pi / 2
        },
        {
          "length": 155,
          "bend_angle": 0
        },
        {
          "length": 60,
          "bend_angle": math.pi / 2
        },
        {
          "length": 55,
          "bend_angle": 0
        },
        {
          "length": 55,
          "bend_angle": -math.pi / 8 + self.hand_position_angle
        }
      ]
    }

  def sleep_pose_(self):
    color = QColor("#845ec2")
    color.setAlpha(20)
    return {
      "scale": 0.5,
      "eye_center_anchor": QPointF(0, -50),
      "eye_distance": 60,
      "eye_size": 20,
      "pupil_size": 10,
      "max_eye_open_factor": 0.05,
      "main_color": color,
      "rotation": 0.0,
      "points": [
        {
          "length": 15,
          "bend_angle": math.pi
        },
        {
          "length": 40,
          "bend_angle": 3 * math.pi / 2
        },
        {
          "length": 40,
          "bend_angle": math.pi / 2
        },
        {
          "length": 135,
          "bend_angle": 0
        },
        {
          "length": 50,
          "bend_angle": math.pi / 2
        },
        {
          "length": 155,
          "bend_angle": 0
        },
        {
          "length": 60,
          "bend_angle": math.pi / 2
        },
        {
          "length": 55,
          "bend_angle": 0
        },
        {
          "length": 10,
          "bend_angle": -math.pi / 2
        }
      ]
    }

  def loading_pose_(self):
    return {
      "scale": 0.6,
      "eye_center_anchor": QPointF(-10, 0),
      "eye_distance": 0,
      "eye_size": 50,
      "pupil_size": 30,
      "max_eye_open_factor": 0.0,
      "main_color": QColor("#f9f871"),
      "rotation": math.cos(time.time() * 2) * 10,
      "points": [
        {
          "length": 60,
          "bend_angle": math.pi * 1.625
        },
        {
          "length": 40,
          "bend_angle": 0
        },
        {
          "length": 40,
          "bend_angle": 2 * math.pi / 6
        },
        {
          "length": 135,
          "bend_angle": 0
        },
        {
          "length": 50,
          "bend_angle": 2 * math.pi / 6
        },
        {
          "length": 155,
          "bend_angle": 0
        },
        {
          "length": 60,
          "bend_angle": 2 * math.pi / 6
        },
        {
          "length": 55,
          "bend_angle": 0
        },
        {
          "length": 55,
          "bend_angle": 0
        }
      ]
    }

  def search_pose_(self):
    return {
      "scale": 0.6,
      "eye_center_anchor": QPointF(-10, 0),
      "eye_distance": 0,
      "eye_size": 50,
      "pupil_size": 30,
      "max_eye_open_factor": 0.3,
      "main_color": QColor("#ffc75f"),
      "rotation": math.cos(time.time()),
      "points": [
        {
          "length": 60,
          "bend_angle": math.pi * 1.625
        },
        {
          "length": 40,
          "bend_angle": 0
        },
        {
          "length": 40,
          "bend_angle": 2 * math.pi / 6
        },
        {
          "length": 135,
          "bend_angle": 0
        },
        {
          "length": 50,
          "bend_angle": 2 * math.pi / 6
        },
        {
          "length": 155,
          "bend_angle": 0
        },
        {
          "length": 60,
          "bend_angle": 2 * math.pi / 6
        },
        {
          "length": 55,
          "bend_angle": 0
        },
        {
          "length": 55,
          "bend_angle": 0
        }
      ]
    }

  def alert_pose_(self):
    return {
      "scale": 1.0,
      "eye_center_anchor": QPointF(-15, -20),
      "eye_distance": 40,
      "eye_size": 15,
      "pupil_size": 12,
      "max_eye_open_factor": 1.0,
      "main_color": QColor("#ff6f91"),
      "rotation": math.cos(time.time() * 30) / 12,
      "points": [
        {
          "length": 60,
          "bend_angle": 3 * math.pi / 2
        },
        {
          "length": 95,
          "bend_angle": 33 * math.pi / 24
        },
        {
          "length": 40,
          "bend_angle": 15 * math.pi / 24
        },
        {
          "length": 135,
          "bend_angle": 0
        },
        {
          "length": 50,
          "bend_angle": 0
        },
        {
          "length": 100,
          "bend_angle": -15 * math.pi / 24
        },
        {
          "length": 60,
          "bend_angle": 0
        },
        {
          "length": 55,
          "bend_angle": 0
        },
        {
          "length": 55,
          "bend_angle": 0
        }
      ]
    }

  def notification_pose_(self):
    return {
      "scale": 0.8,
      "eye_center_anchor": QPointF(0, -35),
      "eye_distance": 60,
      "eye_size": 25,
      "pupil_size": 15,
      "max_eye_open_factor": 0.8,
      "main_color": QColor("#5ec2b3"),
      "rotation": 0.0,
      "points": [ # 590 total
        {
          "length": 250,
          "bend_angle": -math.pi / 16
        },
        {
          "length": 50,
          "bend_angle": 3 * math.pi / 4
        },
        {
          "length": 50,
          "bend_angle": math.pi / 8
        },
        {
          "length": 200,
          "bend_angle": 0
        },
        {
          "length": 50,
          "bend_angle": math.pi / 4
        },
        {
          "length": 200,
          "bend_angle": 0
        },
        {
          "length": 40,
          "bend_angle": 3 * math.pi / 4
        },
        {
          "length": 50,
          "bend_angle": 0
        },
        {
          "length": 0,
          "bend_angle": 0
        }
      ]
    }
