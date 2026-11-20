import math
from PySide6.QtCanvasPainter import QCanvasPainter
from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QTransform

from Punity.engine.graphics.main import Graphic


class Visual(Graphic):
  def __init__(self, parent, name):
    # Internal properties
    pos = parent.transform.position
    self.t = QTransform()
    self.t.translate(pos.x, pos.y)
    self.bb_rect = None

    self.left_eye_center = None
    self.right_eye_center = None

    # Configurable properties
    self.scale = 1.0
    self.main_color = QColor("white")
    self.body_thickness = 5
    self.velocity_skew_limit = math.pi / 2
    self.velocity_eye_drift_limit = 200

    self.eye_open_factor = 0.2
    self.eye_distance = 60
    self.eye_size = 20
    self.pupil_size = 6
    self.eye_center_anchor = QPointF(parent.transform.width // 2, 50)
    self.eye_center_offset = QPointF(0, 0)

    self.active_pose_path = None

    super().__init__(parent, name)

  def paint(self, p):
    p.setTransform(self.t)
    p.setStrokeStyle(self.main_color)
    p.setLineCap(QCanvasPainter.LineCap.Round)
    p.setLineJoin(QCanvasPainter.LineJoin.Round)

    # Paint current pose
    if self.active_pose_path:
      path, bb_rect, debug_data = self.active_pose_path
      self.bb_rect = bb_rect
      p.beginPath()
      p.addPath(path)
  
      p.setLineWidth(self.body_thickness * self.scale)
      p.stroke()
      p.closePath()
      if debug_data:
        for i, debug_path in enumerate(debug_data):
          p.beginPath()
          p.addPath(debug_path)
          p.setLineWidth(1)
          p.setFillStyle(QColor.colorNames()[(i * 7) % len(QColor.colorNames())])
          p.fill()
          p.closePath()

    # Paint eyes
    eye_distance = self.eye_distance * self.scale
    eye_center_anchor = self.eye_center_anchor * self.scale
    eye_center_offset = self.eye_center_offset * self.scale
    center = QPointF(self.parent.transform.width // 2, self.parent.transform.height // 2)
    left_eye_center = QPointF(center.x() + eye_center_anchor.x() - eye_distance / 2 + eye_center_offset.x(), center.y() + eye_center_anchor.y() + eye_center_offset.y())
    right_eye_center = QPointF(center.x() + eye_center_anchor.x() + eye_distance / 2 + eye_center_offset.x(), center.y() + eye_center_anchor.y() + eye_center_offset.y())
    
    self.paint_eye(p, left_eye_center)
    self.paint_eye(p, right_eye_center)

  def paint_eye(self, p, eye_center):
    alpha = self.main_color.alpha()
    eye_size = self.eye_size * self.scale
    if self.eye_open_factor < 0.01:
      return
    p.beginPath()
    # White of the eye
    p.ellipse(eye_center, eye_size, eye_size * self.eye_open_factor)
    p.setFillStyle(QColor(255, 255, 255, alpha))
    p.fill()
    p.closePath()
    p.beginPath()
    # Clip pupil to the eye shape
    p.setClipRect(
      eye_center.x() - eye_size,
      eye_center.y() - eye_size * self.eye_open_factor,
      eye_size * 2,
      eye_size * 2 * self.eye_open_factor
    )
    # Pupil
    p.circle(eye_center, self.pupil_size * self.scale)
    p.setFillStyle(QColor(0, 0, 0, alpha))
    p.fill()
    p.resetClipping()
    p.closePath()

  def adjust_velocity_visuals(self, velocity, max_speed):
    if velocity is None:
      return

    # x_skew = round(max(min(velocity.x / max_speed, 1), -1) * self.velocity_skew_limit, 2)
    # y_skew = round(max(min(velocity.y / max_speed, 1), -1) * self.velocity_skew_limit, 2)

    # if abs(x_skew) > 0.01 or abs(y_skew) > 0.01:
    #   self.t.setMatrix(1, y_skew, self.t.m13(), x_skew, 1, self.t.m23(), self.t.m31(), self.t.m32(), self.t.m33())

    # Adjust eye drift based on velocity
    x_drift = round(-max(min(velocity.x / max_speed, 1), -1) * self.velocity_eye_drift_limit * self.scale, 2)
    y_drift = round(-max(min(velocity.y / max_speed, 1), -1) * self.velocity_eye_drift_limit * self.scale, 2)
    if abs(x_drift) > 0.01 or abs(y_drift) > 0.01:
      self.eye_center_offset = QPointF(x_drift, y_drift)