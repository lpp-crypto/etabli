from subprocess import Popen
from time import sleep

from .etabli import *
from .logs import *


logger = logging.getLogger(__name__)


# !SECTION! Launchers


class CommandRunner:
    def __init__(self, command: list[str], eta : Etabli):
        self.command = command
        self.eta = eta
            
    def start(self):
        try:
            cmd = []
            for x in self.command:
                if x == "<level_name>":
                    x = self.eta.focused_level
                cmd.append(x)
            p = Popen(cmd)
            self.pid = p.pid
            self.success = True
        except:
            self.pid = None
            self.success = False
        return self.success


    def __str__(self):
        return "command '{}'".format(" ".join(self.command))



# !SECTION! Preparing workspaces
# !======================================


class PrepareAssistant:
    def __init__(self, eta: Etabli, config: dict):
        self.logger = eta.logger
        self.eta = eta
        self.separator = config["separator"]
        self.recipes = {}
        for entry in config["prepare"]:
            self.recipes[entry] = [
                CommandRunner(cmd, self.eta) for cmd in config["prepare"][entry]
            ]
            logger.info("Ready to prepare: " +
                        "\n".join([str(x) for x in self.recipes[entry]]))
        

    # !SUBSECTION! Running commands
    # !-----------------------


    def switch_to_workspace_and_run(self, ws_name : str, commands : list[CommandRunner]):
        self.eta.switch_to_workspace(ws_name)
        switched = False
        while not switched:
            for sp in self.eta.wm.get_workspaces():
                if sp.name == ws_name and sp.focused:
                    switched = True            
            sleep(0.1)
        self.run(commands)

        
    def run(self, commands):
        for c in commands:
            if not isinstance(c, CommandRunner):
                self.logger.error("need a CommandRunner instance in switch_to_workspace_and_run")
            else:
                success = c.start()
                if success:
                    logger.info("successfull ran '{}' (pid={})".format(
                        " ".join(c.command),
                        c.pid
                    ))
                else:
                    logger.error("failed to run '{}'".format(
                        " ".join(c.command)
                    ))


    def prepare(self, query: str):
        split = query.split(self.separator)
        logger.info("processing {}".format(split))
        if split[-1] in self.recipes:
            self.switch_to_workspace_and_run(
                query,
                self.recipes[split[-1]]
            )
        else:
            logger.error("don't know how to prepare {}".format(query))
            
