from enum import Enum

class MouseEventType(Enum):
    MOVE_X = 1
    MOVE_Y = 2
    LEFT_CLICK = 3
    RIGHT_CLICK = 4
    SCROLL = 5

def add_input_event_monitor(env, p_event):
    # TODO: implement the Windows version of the input event monitor
    pass

def remove_input_event_monitor():
    # TODO: implement the Windows version of removing the input event monitor
    pass

def grab_mouse():
    # TODO: implement the Windows version of grabbing the mouse
    pass

def ungrab_mouse():
    # TODO: implement the Windows version of ungrabbing the mouse
    pass
