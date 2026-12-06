import re

from .etabli import *
from .prepare import *
from .config import *



# !SECTION! The Renderer class
# !========================

class Renderer:
    def __init__(self, config: Configuration):
        self.conf = config
        self.shortening_rules = []
        for r in self.conf["variable_shortening_rules"]:
            self.shortening_rules.append(
                lambda x : re.sub(r[0], r[1], x)
            )

        
    
    # !SUBSECTION! For Rofi
    # !---------------------
    
    def list_workspaces_for_rofi(self, eta: Etabli, with_prepare: bool) -> str:
        result = ""
        # Etabli
        outputs = eta.get_outputs()
        outputs = [eta.focused_output] + [_ for _ in outputs if _ != eta.focused_output]
        for o in outputs:
            for lv in eta.sorted_levels(o):
                level_style = "color='{}' weight='bold'".format(
                        self.conf["theme"]["level"][lv.state],
                )
                for ws in lv:
                    result += "<span {}>{}{}</span>".format(
                        level_style,
                        ws.level_name,
                        self.conf["separator"]
                    )
                    n = f"<i>{ws.name}</i>" if ws.previously_focused else ws.name
                    result += "<span color='{}'>{}</span>".format(
                        self.conf["theme"]["workspace"][ws.state],
                        n,
                    )
                    result += "\n"
            result += self.conf["theme"]["hrule"] + "\n"
        if not "prepare" in self.conf or not with_prepare:
            return result[:-len(self.conf["theme"]["hrule"])-2]
        else:
            # prepare
            prefix = "<span weight='bold'>Prepare</span> "
            prefix += "<span color='{}' weight='bold'>{}{}</span>".format(
                self.conf["theme"]["level"][WorkspaceState.focused],
                eta.focused_level,
                self.conf["separator"]
            )
            for suggestion in sorted(self.conf["prepare"].keys()):
                candidate = eta.focused_level + self.conf["separator"] + suggestion
                if candidate not in eta.workspaces:
                    result += prefix + suggestion + "\n"
            return result[:-1]

        

    # !SUBSECTION! For Waybar
    # !--------------------
    
        
    def render_workspace(self,ws: Workspace) -> str:
        color = self.conf["theme"]["workspace"][ws.state]
        n = f"<i>{ws.name}</i>" if ws.previously_focused else ws.name
        return f" <span color='{color}'>{n}</span>"

    
    def render_level(self, lv: Level) -> str:
        # open
        result = "<span color='{}' weight='bold'>{}</span>".format(
            self.conf["theme"]["delimiter"][lv.state],
            self.conf["theme"]["delimiter"]["open"]
        )
        # level name
        result += "<span color='{}' weight='bold'>{}</span>".format(
            self.conf["theme"]["level"][lv.state],
            lv.name + self.conf["separator"]
        )
        # iterating through workspaces
        for ws in lv:
            result += self.render_workspace(ws)
        # close
        result += "<span color='{}' weight='bold'>{}</span>".format(
            self.conf["theme"]["delimiter"][lv.state],
            self.conf["theme"]["delimiter"]["close"]
        )
        return result
        

    def render_etabli_for_output(self, eta : Etabli, output: str) -> str:
        if eta.focused_output == output:
            sigil_style = self.conf["theme"]["workspace"][WorkspaceState.focused]
        else:
            sigil_style = self.conf["theme"]["workspace"][WorkspaceState.unseen_here]
        result = "<span color='{}' weight='bold'>{}</span>".format(
            sigil_style,
            "η" + self.conf["theme"]["delimiter"]["close"] + " "
        )
        var = "" #"<span size=''>".format(self.conf["theme"]["board"]["size"])
        for lv in eta.sorted_levels(output):
            result += self.render_level(lv) + " "
            if lv.state == WorkspaceState.focused and len(lv.variables) > 0:
                var = "   "
                var += "<span color='{}'>{}</span>".format(
                    self.conf["theme"]["board"]["struct"],
                    self.conf["theme"]["board"]["open"],
                )
                for k in sorted(lv.variables.keys()):
                    var += "<span color='{}'> {}</span>".format(
                        self.conf["theme"]["board"]["key"],
                        k
                    )
                    var += "<span color='{}'>{}</span>".format(
                        self.conf["theme"]["board"]["struct"],
                        self.conf["theme"]["board"]["equal"]
                    )
                    var += "<span color='{}'>{}</span> ".format(
                        self.conf["theme"]["board"]["value"],
                        self.shorten_variable(lv.variables[k])
                    )
                var += "<span color='{}'>{}</span>".format(
                    self.conf["theme"]["board"]["struct"],
                    self.conf["theme"]["board"]["close"],
                )
        return result + var #+ "</span>"
        

    def shorten_variable(self, value: str):
        for r in self.shortening_rules:
            result = r(value)
            if result != value:
                return result
        return value
