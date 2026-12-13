import socket
import os
import signal
import sys
import threading

from i3ipc import Connection, Event

from .config import Configuration
from .etabli import Etabli
from .prepare import PrepareAssistant
from .renderer import Renderer
from .logs import *



# !SECTION! Helper functions
# !============================


    
    

# !SECTION! The EtabliServer class (and its dispatch) 
# !=====================================


class EtabliServer:

    def prepare_or_etabli_workspace(self, query: list[str]):
        if "Prepare" not in query:
            return self.etabli.switch_to_workspace(query[0])
        else:
            self.prepare.prepare(query[-1])
            return "Preparing " + query[-1]
            
    # !SUBSECTION! Initialization/dispatch
    # !-------------------
    
    def __init__(self, socket_path : str, config_path : str, log_file : str):
        setup_logging("etabli", 
                  level=30,
                  log_file=log_file)
        self.logger = logging.getLogger(__name__)
        self.socket_path = socket_path
        self.wm = Connection()
        self.config = Configuration(config_path)
        self.logger.info(str(self.config))
        self.renderer = Renderer(self.config)
        self.etabli =  Etabli(self.wm,
                              self.renderer.conf["separator"])
        self.prepare = PrepareAssistant(self.etabli, self.renderer.conf)
        self.dispatch = {            
            # workspace switching
            "switch_to_workspace":
            lambda x : self.prepare_or_etabli_workspace(x),
            "switch_to_old_workspace":
            lambda x : self.etabli.switch_to_old_workspace(),
            "switch_to_new_workspace_in_level":
            lambda x : self.etabli.switch_to_new_workspace_in_level(),
            "switch_to_next_workspace_in_level":
            lambda x : self.etabli.switch_to_shifted_workspace_in_level(1),
            "switch_to_previous_workspace_in_level":
            lambda x : self.etabli.switch_to_shifted_workspace_in_level(-1),
            "switch_to_next_workspace_in_output":
            lambda x : self.etabli.switch_to_shifted_workspace_in_output(1),
            "switch_to_previous_workspace_in_output":
            lambda x : self.etabli.switch_to_shifted_workspace_in_output(-1),
            "switch_to_next_level_in_output":
            lambda x : self.etabli.switch_to_shifted_level_in_output(1),
            "switch_to_previous_level_in_output":
            lambda x : self.etabli.switch_to_shifted_level_in_output(-1),

            # container bringing            
            "bring_to_workspace":
            lambda x : self.etabli.bring_to_workspace(x[0]),
            "bring_to_old_workspace":
            lambda x : self.etabli.bring_to_old_workspace(),
            "bring_to_new_workspace_in_level":
            lambda x : self.etabli.bring_to_new_workspace_in_level(),
            "bring_to_next_workspace_in_level":
            lambda x : self.etabli.bring_to_shifted_workspace_in_level(1),
            "bring_to_previous_workspace_in_level":
            lambda x : self.etabli.bring_to_shifted_workspace_in_level(-1),
            "bring_to_next_workspace_in_output":
            lambda x : self.etabli.bring_to_shifted_workspace_in_output(1),
            "bring_to_previous_workspace_in_output":
            lambda x : self.etabli.bring_to_shifted_workspace_in_output(-1),
            "bring_to_next_level_in_output":
            lambda x : self.etabli.bring_to_shifted_level_in_output(1),
            "bring_to_previous_level_in_output":
            lambda x : self.etabli.bring_to_shifted_level_in_output(-1),

            # renaming
            "rename_current_workspace":
            lambda x : self.etabli.rename_current_workspace(x[0]),
            "rename_current_level":
            lambda x : self.etabli.rename_current_level(x[0]),

            # querying descriptions
            "list_workspaces_with_prepare":
            lambda x : self.renderer.list_workspaces_for_rofi(self.etabli, True),
            "list_workspaces_without_prepare":
            lambda x : self.renderer.list_workspaces_for_rofi(self.etabli, False),
            "list_windows":
            lambda x : self.etabli.list_windows_by_workspaces(),
            "waybar_render":
            lambda x : self.renderer.render_etabli_for_output(self.etabli, x[0]),
            "current_state":
            lambda w : str(self.etabli),
            "current_level":
            lambda w : str(self.etabli.focused_level),
            "current_workspace":
            lambda w : str(self.etabli.focused_workspace),

            # variables interactions
            "set_variable":
            lambda x : self.etabli.set_variable(x[0], x[1]),
            "get_variable":
            lambda x : self.etabli.get_variable(x[0])
        }


    # !SUBSECTION! server boilerplate
    # !----------------------
    
    def cleanup(self, *_):
        if os.path.exists(self.socket_path):
            os.remove(self.socket_path)
        sys.exit(0)

        
    def handle_client(self, conn):
        with conn:
            while True:
                data = conn.recv(4096)
                if not data:
                    break
                query = data.decode("utf-8").strip().split(" ")
                query = [x.replace("'", "") for x in query] 
                header, arguments = query[0], query[1:]
                if header != "waybar_render":
                    self.logger.info(f"[query] {query}")
                else:
                    self.logger.debug(f"[query] {query}")
                self.etabli.update()
                if header in self.dispatch:
                    response = self.dispatch[header](arguments)
                else:
                    response = "??"
                if not isinstance(response, str):
                    self.logger.info("response is not a string: " + str(response))
                    response = str(response)
                conn.sendall(response.encode("utf-8") + b"\n")

                
    def run(self):
        # remove stale socket file from a previous run
        if os.path.exists(self.socket_path):
            os.remove(self.socket_path)
    
        signal.signal(signal.SIGTERM, self.cleanup)
        signal.signal(signal.SIGINT, self.cleanup)
    
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        server.bind(self.socket_path)
        server.listen()
        self.logger.info(f"Etabli server listening on {self.socket_path}")

        try:
            while True:
                conn, _ = server.accept()
                threading.Thread(target=self.handle_client,
                                 args=(conn,),
                                 daemon=True).start()
        finally:
            self.cleanup()

        
