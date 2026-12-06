from sys import argv
from i3ipc import Connection, Event
from time import sleep
import socket

from etabli import *


def identify_output(wm, name):
    outputs = [o.name for o in wm.get_outputs()]
    if len(outputs) == 1:
        return outputs[0]
    elif len(name) == 0:
        raise Exception("if more than 1 output available then you must specify which to monitor")
    elif name[0] in outputs:
        return name[0]
    else:
        for candidate in outputs:
            if ((name[0][0] == "-" and name[0][1:] not in candidate)
                or
                (name[0][0] != "-" and name[0] in candidate)):
                return candidate
        raise Exception("failed to find satisfactory output")


class WaybarEtabliDaemon:
    def __init__(self, socket_path: str, output: str):
        self.client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.client.connect(socket_path)
        self.output = output.encode("UTF-8")

    def get_waybar_content(self):
        self.client.sendall(b"waybar_render " + self.output)
        output = '"text" : "{}", "percentage": 0.0, "class" : "custom-etabli"'.format(
            self.client.recv(4096).decode("UTF-8")[:-1] # remove trailing newline
        )

        return "{" + output + "}"

    def wrapped_waybar(self, wm, event):
        print(self.get_waybar_content(), flush=True)
        sleep(0.1)
        print(self.get_waybar_content(), flush=True)
        

# !SECTION! Main program
# !=====================

def main_cli():
    wm = Connection()
    wed = WaybarEtabliDaemon("/tmp/etabli.sock",
                             identify_output(wm, argv[1:]))
    wed.wrapped_waybar(None, None)
    wm.on(Event.WORKSPACE, wed.wrapped_waybar)
    wm.on(Event.OUTPUT, wed.wrapped_waybar)
    wm.main()

    
if __name__ == "__main__":
    main_cli()

