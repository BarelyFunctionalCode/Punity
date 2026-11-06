import platform

if platform.system() == 'Windows':
  from .windows import HardwareHandler, MouseEventType
elif platform.system() == 'Darwin':
  from .macos import HardwareHandler, MouseEventType
elif platform.system() == 'Linux':
  from .linux import HardwareHandler, MouseCaptureEvents