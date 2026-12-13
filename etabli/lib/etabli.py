# The persistent data structure capturing the state of the etabli

from .logs import logging
from .config import *

HISTORY_LENGTH = 10


# !SECTION! Sub states
# !========================
    
# !SUBSECTION! Workspace
# !--------------------

class Workspace:
    """Represents an i3/SWAY workspace and the corresponding WorkspaceState.
    """

    def __init__(self, name, separator : str, output: str):
        self.separator = separator
        self.output = output
        parsed = name.split(self.separator)
        if len(parsed) != 2:
            raise Exception("workspace name has to contain exactly one separator")
        else:
            self.level_name, self.name = parsed
        self.state = WorkspaceState.unseen_anywhere
        self.previously_focused = False
        self.full_name = self.level_name + separator + self.name


    def __str__(self):
        suffix =  " _prev_" if self.previously_focused else ""
        return f"{self.level_name}{self.separator}{self.name} ({self.state} on {self.output})" + suffix

    def __repr__(self):
        return f"Workspace('{self.full_name}', '{self.separator}', '{self.output}')"
            

    
class Level:
    def __init__(self, name: str, output: str):
        self.name = name
        self.output = output
        self.workspaces = []
        self.state = WorkspaceState.unseen_anywhere
        self.variables = {}

        
    def add_workspace(self, ws: Workspace):
        if ws.state in [WorkspaceState.focused,
                        WorkspaceState.visible_elsewhere]:
            self.state = ws.state
        self.workspaces.append(ws)


    def __iter__(self):
        self.workspaces.sort(key=lambda x : x.full_name.casefold())
        for ws in self.workspaces:
            yield ws
        return


    def __str__(self):
        result = self.name
        for k in sorted(self.variables.keys()):
            result += "  [[ {}: {}, ".format(k, self.variables[k])
        result += "\n("
        for ws in self:
            result += ws.name + ","
        return result[:-1] + ")"
    

# !SECTION! Etabli
# !====================


class Etabli:
    """A data structure containing all the workspaces that correspond to one output, sorted by their level. It can be queried by level, workspace full name, and index.

    - The full name is of the form "level_name<self.separator>workspace_name", where <self.separator> is by default '/'.
    - the level is "level_name". Multiple workspaces can (and should, that's the point!) have the same level_name.
    - the index is a unique integer that corresponds to the index of the workspace when all are sorted in alphabetic order.
    
    """


    # !SUBSECTION! Initialization
    # !--------------------------------
    
    def __init__(self, wm, separator: str):
        self.logger = logging.getLogger(__name__)
        self.separator = separator
        self.wm = wm
        self.ws_history = None
        self.focused_workspace = None
        self.focused_level = None
        self.visible_levels = []
        self.workspaces = {}
        self.levels = {}
        self.update()


    def update(self):
        next_workspaces = {}
        next_levels = {}
        next_focused_level = None
        next_focused_output = None
        next_visible_levels = []
        # pass 0: ensuring all workspaces have a separator
        for sp in self.wm.get_workspaces():
            if self.separator not in sp.name:
                for ws_name in default_workspace_name_gen():
                    cmd = "rename workspace '{}' to '{}'".format(
                        sp.name,
                        sp.name + self.separator + ws_name
                    )
                    answer = self.wm.command(cmd)
                    if answer[0].success:
                        self.logger.info(f"ran command {cmd}")
                        break
                    else:
                        self.logger.info(f"ran command {cmd}, and it failed")
        
        # first pass: grabbing all workspaces, and identifying the focused one
        for sp in self.wm.get_workspaces():
            next_ws = Workspace(sp.name, self.separator, sp.output)
            if sp.focused:
                next_ws.state = WorkspaceState.focused
                next_focused_level = next_ws.level_name
                next_focused_output = sp.output
                self.focused_workspace = next_ws.full_name
                if self.ws_history == None:
                    self.ws_history = [sp.name for _ in range(0, HISTORY_LENGTH)]
                elif self.ws_history[0] != sp.name:
                    self.ws_history = [sp.name] + self.ws_history[0:HISTORY_LENGTH-1]
            elif sp.visible:
                next_ws.state = WorkspaceState.visible_elsewhere
                if next_ws.level_name not in next_visible_levels:
                    next_visible_levels.append(next_ws.level_name)
            else:
                next_ws.state = WorkspaceState.unseen_anywhere
            next_workspaces[next_ws.full_name] = next_ws
        # second pass: updating the state using information from the previous one, including the levels
        for ws in next_workspaces.values():
            if ws.level_name != next_focused_level:
                if (ws.full_name in self.workspaces # was already there
                    # not focused, but used to be either focused or on top
                    and self.workspaces[ws.full_name].state in [
                        WorkspaceState.focused,
                        WorkspaceState.level_last]
                    and ws.state != WorkspaceState.visible_elsewhere):
                    ws.state = WorkspaceState.level_last
                elif ws.level_name in next_visible_levels:
                    if ws.output == next_focused_output:
                        ws.state = WorkspaceState.in_focused_level
                elif ws.output == next_focused_output:
                    ws.state = WorkspaceState.unseen_here
                else:
                    ws.state = WorkspaceState.unseen_anywhere
            elif ws.state != WorkspaceState.focused:
                ws.state = WorkspaceState.in_focused_level
            if ws.level_name not in next_levels:
                next_levels[ws.level_name] = Level(ws.level_name, ws.output)
            next_levels[ws.level_name].add_workspace(ws)
        for lv in next_levels.values():
            if lv.name in self.levels:
                next_levels[lv.name].variables = self.levels[lv.name].variables
            if lv.output == next_focused_output and lv.state == WorkspaceState.unseen_anywhere:
                lv.state = WorkspaceState.unseen_here
        self.workspaces = next_workspaces
        self.levels = next_levels
        self.focused_level = next_focused_level
        self.visible_levels = next_visible_levels
        self.focused_output = next_focused_output
        # finding the previous workspace (if it exists, otherwise we get the previous previous)
        for candidate in self.ws_history[1:] + [self.ws_history[0]]:
            if candidate in self.workspaces:
                self.workspaces[candidate].previously_focused = True
                break
        

        
        
    # !SUBSECTION! Queries NOT for workspaces
    # !-------------------------

    def get_outputs(self):
        """Returns a list containing all outputs, sorted alphabetically
        
        """
        outputs = []
        for ws in self.workspaces.values():
            if ws.output not in outputs:
                outputs.append(ws.output)
        outputs.sort(key=lambda x: x.casefold())
        return outputs


    def list_windows_by_workspaces(self):
        windows = []
        for ws in self.wm.get_tree().workspaces():
            for c in ws.descendants():
                if not c.nodes and (c.app_id is not None
                                    or c.window is not None):
                    windows.append(f"{ws.name}: ({c.pid})  {c.name}")
        windows.sort(key=lambda x : x.casefold())
        return "\n".join(windows)
        

    # !SUBSECTION! Querying content

    def sorted_workspaces(self, output=None):
        result = []
        for ws in self.workspaces.values():
            if output == None or ws.output == output:
                result.append(ws)
        result.sort(key=lambda ws: ws.full_name.casefold())
        return result

    
    def sorted_levels(self, output=None):
        result = []
        for lv in self.levels.values():
            if output == None or lv.output == output:
                result.append(lv)
        result.sort(key=lambda lv: lv.name.casefold())
        return result

    
    def set_variable(self, key, value):
        self.levels[self.focused_level].variables[key] = value
        self.logger.info("set {}[{}] = {}".format(
            self.focused_level,
            key,
            value
        ))
        current = self.focused_workspace
        # what follows is hack to ensure that there is an i3ipc event that triggers a waybar update
        self.wm.command("workspace 'blank/blank'")
        self.wm.command("workspace '{}'".format(current))

        
    def get_variable(self, key):
        if key in self.levels[self.focused_level].variables:
            output = self.levels[self.focused_level].variables[key]
            self.logger.info("query {}[{}] (= {})".format(
                self.focused_level,
                key,
                output
            ))
            return output
        else:
            self.logger.info("query {}[{}] not found".format(
                self.focused_level,
                key,
            ))
            return ""
    

    # !SUBSECTION! Accessing specific workspaces
    # !-------------------------

    
    def shifted_workspace_in_level(self, amount):
        first_in_focused_level = None
        workspaces = list(self.workspaces.values())
        workspaces.sort(key=lambda ws: ws.full_name.casefold())
        start_of_level = None
        end_of_level = None
        current_index = None
        for index in range(0, len(workspaces)):
            ws = workspaces[index]
            if ws.level_name == self.focused_level:
                if start_of_level == None:
                    start_of_level = index
                if ws.state == WorkspaceState.focused:
                    current_index = index - start_of_level
            elif start_of_level != None and end_of_level == None:
                end_of_level = index
        if end_of_level == None:
            end_of_level = len(workspaces)
        level_width = end_of_level - start_of_level
        return workspaces[
            start_of_level + (current_index + amount) % level_width
        ].full_name
    
    
    def shifted_workspace_in_output(self, amount):
        workspaces = list(x for x in self.workspaces.values() if x.output == self.focused_output)
        workspaces.sort(key=lambda ws: ws.full_name.casefold())
        current_index = None
        for index in range(0, len(workspaces)):
            ws = workspaces[index]
            if ws.state == WorkspaceState.focused:
                return workspaces[(index + amount) % len(workspaces)].full_name
        return workspaces[0].full_name

    
    def shifted_level_in_output(self, amount):
        workspaces = []
        for lv in self.sorted_levels(self.focused_output):
            found = False
            for ws in lv:
                if ws.state in [WorkspaceState.focused, WorkspaceState.level_last]:
                    workspaces.append(ws)
                    found = True
                    break
            if not found:
                workspaces.append(lv.workspaces[0])
        workspaces.sort(key=lambda ws: ws.full_name.casefold())
        current_index = None
        for index in range(0, len(workspaces)):
            ws = workspaces[index]
            if ws.state == WorkspaceState.focused:
                return workspaces[(index + amount) % len(workspaces)].full_name
        return workspaces[0].full_name

    
    def new_workspace_name_in_level(self, seed: str=""):
        for ws_name in default_workspace_name_gen():
            full_name = self.focused_level + self.separator + seed + ws_name
            if full_name not in self.workspaces:
                return full_name

            

    # !SUBSECTION! Workspace switches
    # !-------------------

    # !SUBSUBSECTION! Plain switching

    def switch_to_workspace(self, ws_name):
        if ws_name in ["", "''", '""']:
            self.logger.error("cannot switch to workspace with empty name")
            return "cannot switch to workspace with empty name"
        else:
            answer = self.wm.command("workspace '{}'".format(ws_name))
            result = "switched to " + ws_name
            if answer[0].success:
                self.logger.info(result)
            else:
                result = "[FAIL] " + result
                self.logger.error(result)
            return result

    def switch_to_shifted_workspace_in_level(self, amount):
        return self.switch_to_workspace(self.shifted_workspace_in_level(amount))
        
    def switch_to_shifted_workspace_in_output(self, amount):
        return self.switch_to_workspace(self.shifted_workspace_in_output(amount))

    def switch_to_shifted_level_in_output(self, amount):
        return self.switch_to_workspace(self.shifted_level_in_output(amount))

    def switch_to_old_workspace(self):
        return self.switch_to_workspace(self.ws_history[1])
    
    def switch_to_new_workspace_in_level(self):
        return self.switch_to_workspace(self.new_workspace_name_in_level())
        
    
    # !SUBSUBSECTION! Switch and bring container along
    
    def bring_to_workspace(self, ws_name):
        if ws_name in ["", "''", '""']:
            return "cannot bring to workspace with empty name"
        else:
            self.wm.command("move container to workspace '{}'".format(ws_name))
            self.wm.command("workspace '{}'".format(ws_name))
            return "container brought to " + ws_name
    
    def bring_to_shifted_workspace_in_level(self, amount):
        return self.bring_to_workspace(self.shifted_workspace_in_level(amount))
        
    def bring_to_shifted_workspace_in_output(self, amount):
        return self.bring_to_workspace(self.shifted_workspace_in_output(amount))
        
    def bring_to_shifted_level_in_output(self, amount):
        return self.bring_to_workspace(self.shifted_level_in_output(amount))

    def bring_to_old_workspace(self):
        return self.bring_to_workspace(self.ws_history[1])

    def bring_to_new_workspace_in_level(self):
        return self.bring_to_workspace(self.new_workspace_name_in_level())

    
    # !SUBSUBSECTION! Renaming

    def rename_current_workspace(self, new_name, old_name=None):
        index = 1
        seed_name = new_name
        while new_name in self.workspaces:
            new_name = seed_name + str(index)
            index += 1
        if old_name == None:
            old_name = self.focused_workspace
        cmd = f"rename workspace '{old_name}' to '{new_name}'"
        self.wm.command(cmd)
        return cmd
        

    def rename_current_level(self, new_name):
        for ws in self.workspaces.values():
            if ws.level_name == self.focused_level:
                self.rename_current_workspace(
                    new_name + self.separator + ws.name,
                    old_name=ws.full_name
                )
        return f"renamed level to {new_name}"
        
                
    # !SUBSECTION! Basic display
    # !--------------------------------
    
    def __str__(self):
        result = "Etabli:"
        for ws in self.sorted_workspaces():
            result += "\n - " + str(ws)
        result += "\n----"
        for lv in self.sorted_levels():
            result += "\n + " + str(lv)
        return result
        
