#!/usr/bin/env python

from etabli import *
import argparse


# global variables that will hold the class instances corresponding to
# the daemons:
PREPARE_DAEMON = None
WAYBAR_DAEMON = None


# !SECTION! The "Prepare" Daemon

# !SUBSECTION! Launching programs


def give_time():
    sleep(0.2)

    
def exec_cmd(command):
    return Popen(command)


class Launcher:
    def __init__(self, command):
        if isinstance(command, (str)):
            self.command = command.split(" ")
            self.sequence = False
        elif isinstance(command, (list)):
            self.command = [Launcher(cmd) for cmd in command]
            self.sequence = True
        else:
            raise Exception("wrong type input for Launcher: {}".format(type(command)))

            
    def start(self):
        if self.sequence:
            self.success = True
            for l in self.command:
                give_time()
                l.start()
                if not l.success:
                    self.success = False
        else:
            try:
                p = exec_cmd(self.command)
                self.pid = p.pid
                self.success = True
            except:
                self.pid = None
                self.success = False


    def __str__(self):
        return "sh {}".format(self.command)


    
# !SUBSECTION! The daemon itself

class PrepareDaemon:
    def __init__(self, config):
        self.config = config
        self.commands = {}
        for ws_name in self.config["prepare"]:
            self.commands[ws_name] = Launcher(self.config["prepare"][ws_name])
            print(ws_name, self.commands[ws_name])

            
    def start(self):
        give_time()
        workspace_name = current_workspace_name()
        if current_workspace_is_empty():
            for ws_name in sorted(self.commands):
                if ws_name in workspace_name:
                    exec_cmd([
                        "notify-send",
                        "Preparing '{}'".format(ws_name),
                        "-t",
                        "3000"
                    ])
                    self.commands[ws_name].start()
    


def wrapped_daemon_start(wm, e):
    global PREPARE_DAEMON
    PREPARE_DAEMON.start()


def start_prepare_daemon(conf):
    global PREPARE_DAEMON
    PREPARE_DAEMON = PrepareDaemon(conf)
    WM.on(Event.WORKSPACE_FOCUS, wrapped_daemon_start)
    WM.on(Event.WORKSPACE_RENAME, wrapped_daemon_start)
    WM.main()



# !SECTION! Waybar daemon


class WaybarDaemon:
    def __init__(self, config, output):
        self.config = config
        self.output = output
        self.eta = Etabli(self.config, output)


    def __str__(self):
        self.eta.set_state()
        output = '"text" : "{}", "percentage": 0.0, "class" : "custom-etabli"'.format(
            self.eta.pango_formatted(),
        )
        return '{' + output + '}'
    

def wrapped_waybar_printing(WM, e):
    """This function's only purpose is to have the correct interface
    for it to to be called when an event is triggered.

    """
    print(WAYBAR_DAEMON, flush=True)


def start_waybar_daemon(conf, output):
    global WAYBAR_DAEMON
    WAYBAR_DAEMON = WaybarDaemon(conf, output)
    # re-printing is triggered by a change of workspace, and a change of workspace name.
    WM.on(Event.WORKSPACE_FOCUS,  wrapped_waybar_printing)
    WM.on(Event.WORKSPACE_RENAME, wrapped_waybar_printing)
    # we print a first version of the current Etabli to get going
    print(WAYBAR_DAEMON, flush=True)
    WM.main()



# !SECTION! Main function


def main_cli():
    parser = argparse.ArgumentParser()
    parser.add_argument("-c", "--config",
                        nargs="?",
                        type=str,
                        default=default_config_path,
                        help="Path to the configuration file")
    parser.add_argument("-wo", "--waybar_output",
                        type=str,
                        help="Starts the waybar daemon, and specifies the name of the output on which waybar is to be displayed")
    parser.add_argument("-p", "--prepare",
                        action="store_true",
                        help="Starts the prepare daemon.")
    parser.add_argument("-a", "--all",
                        action="store_true",
                        help="Lists all the potential preparations, then does nothing")
    args = parser.parse_args()
    conf = EtabliHandler(args.config)
    if args.all:
        print_potential_preparations(conf)
    else:
        if args.prepare and ("prepare" in conf):
            start_prepare_daemon(conf)
        if args.waybar_output:
            start_waybar_daemon(conf, args.waybar_output)


if __name__ == "__main__":
    main_cli()



