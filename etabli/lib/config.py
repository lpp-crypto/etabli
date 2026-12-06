import toml
from pathlib import Path
from enum import Enum




class WorkspaceState(Enum):
    # the workspace being focused on right now
    focused = "focused"
    # a workspace in the same level as the default one
    in_focused_level = "in_focused_level"
    # a workspace that was the last to be focused in its level
    level_last = "level_last"
    # a workspace that is visible on another output
    visible_elsewhere = "visible_elsewhere"
    # a workspace that is not visible but is associated to the same output
    unseen_here = "unsen_here"
    # a workspace that is not visible, and is associated to another output anyway
    unseen_anywhere = "unseen_anywhere"


CORRESPONDANCE = {
    "focused": WorkspaceState.focused,
    "in_focused_level": WorkspaceState.in_focused_level,
    "level_last": WorkspaceState.level_last,
    "visible_elsewhere": WorkspaceState.visible_elsewhere,
    "unseen_here": WorkspaceState.unseen_here,
    "unseen_anywhere": WorkspaceState.unseen_anywhere,
}

def to_WorkspaceState(x):
    if isinstance(x, str):
        if x in CORRESPONDANCE:
            return CORRESPONDANCE[x]
        else:
            return x
    elif isinstance(x, list):
        return [to_WorkspaceState(x_i) for x_i in x]
    elif isinstance(x, dict):
        return {to_WorkspaceState(k) : to_WorkspaceState(x[k]) for k in x}
    else:
        return x
    

def default_workspace_name_gen():
    for index in range(0, 100):
        yield str(index)
    raise Exception("default workspace name generation overflow")



DEFAULTS = {
    "theme": {
        "hrule" : "…………",
        "old_highlight": "underline",
        "workspace" : {
            WorkspaceState.focused           : "#d9a032",
            WorkspaceState.in_focused_level  : "#BBBBBB",
            WorkspaceState.level_last        : "#4682b4",
            WorkspaceState.visible_elsewhere : "#d9a032",
            WorkspaceState.unseen_here       : "#707070",
            WorkspaceState.unseen_anywhere   : "#707070",
            "previously_focused" : "style='underline'",
        },
        "level" : {
            WorkspaceState.focused           : "#d9a032",
            WorkspaceState.visible_elsewhere : "#4682b4",
            WorkspaceState.unseen_here       : "#BBBBBB",
            WorkspaceState.unseen_anywhere   : "#BBBBBB",
        },
        "delimiter": {
            "open": " (",
            "close": ") ",
            WorkspaceState.focused           : "#d9a032",
            WorkspaceState.visible_elsewhere : "#4682b4",
            WorkspaceState.unseen_here       : "#4682b4",
            WorkspaceState.unseen_anywhere   : "#707070",
        },
        "board" : {
            "size": "small",
            "struct"  : "#707070",
            "key"     : "#4682b4",
            "value"   : "#BBBBBB",
            "equal": "=",
            "open": "{",
            "close": "}",
        },
    },
}


    
class Configuration:
    def __init__(self, path: str):
        path = Path(path).expanduser()
        with open(Path(path), "r") as f:
            # reading configuration file
            self.conf = toml.loads(f.read())
            # setting all defaults that were not set
            for k in DEFAULTS:
                if k not in self.conf:
                    self.conf[k] = DEFAULTS[k]
        self.conf = to_WorkspaceState(self.conf)

        
    def __getitem__(self, k):
        return self.conf[k]

    
    def __contains__(self, k):
        return k in self.conf

    
    def __str__(self):
        result = "Configuration: {\n"
        for k in sorted(self.conf.keys()):
            result += "    {}: {},\n".format(k, self.conf[k])
        return result + "\n}"
        
