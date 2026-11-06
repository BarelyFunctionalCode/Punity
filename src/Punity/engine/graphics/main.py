import subprocess
import numpy as np
from PySide6.QtCore import QEvent, QRect, Qt, Signal, Slot
from PySide6.QtGui import QColorConstants
from PySide6.QtCanvasPainter import (QCanvasPainter, QCanvasPainterWidget)

from Punity.engine import Environment


class QTWindow(QCanvasPainterWidget):
  def __init__(self, _object):
    self.object = _object
    super().__init__(None)

    # self.setWindowFlag(Qt.Tool)
    self.setWindowFlag(Qt.X11BypassWindowManagerHint)
    self.setWindowFlag(Qt.WindowStaysOnTopHint)
    self.setWindowFlag(Qt.WindowTransparentForInput)
    self.setWindowFlag(Qt.FramelessWindowHint)
    self.setAttribute(Qt.WA_TranslucentBackground)

    self.setGeometry(
      Environment.x + Environment.x_offset,
      Environment.y + Environment.y_offset,
      Environment.width,
      Environment.height
    )
    
    self.m_image = None
    self.setFillColor(QColorConstants.Transparent)
    self.show()
    self.activateWindow()
    self.setVisible(True)

  def paint(self, p: QCanvasPainter):
    for child in self.object.children:
      child.paint(p)

  def mousePressEvent(self, event):
    self._mouse_event("press", event)
  def mouseReleaseEvent(self, event):
    self._mouse_event("release", event)
  def mouseDoubleClickEvent(self, event):
    self._mouse_event("double_click", event)
  def mouseMoveEvent(self, event):
    self._mouse_event("move", event)

  def _mouse_event(self, event_type, event):
    # Propagate the mouse release event to child objects
    for target in reversed(self.object.children):
      done = target._mouse_event(event_type, event)
      if done:
        break

class Graphic:
  def __init__(self, parent, name="graphic"):
    self.parent = parent
    self.name = f"{name.lower()}_{id(self)}"

    if self.parent is not None:
      self.parent.graphics = np.append(self.parent.graphics, self)

  def destroy(self):
    if self.parent is not None:
      self.parent.graphics = np.delete(self.parent.graphics, np.where(self.parent.graphics == self))
      self.parent.update_visuals()
      self.parent = None

  def paint(self, p: QCanvasPainter):
    pass