
from enum import Enum


class KiroStatus(Enum):
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    ERROR = "error"


class KiroState:
    def __init__(self):
        self.status = KiroStatus.STOPPED
        self.is_active = False

    def start(self):
        self.status = KiroStatus.RUNNING
        self.is_active = True

    def stop(self):
        self.status = KiroStatus.STOPPED
        self.is_active = False
