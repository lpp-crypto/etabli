- [Initial Disclaimer](#org5abdc97)
- [What is Etabli?](#org0cec28b)
  - [Overview](#orgf1a6be4)
  - [Architecture](#org70edde0)
- [Setup](#org45e448d)
  - [Dependencies](#orge01480b)
  - [Installation](#orged3f172)
  - [Configuration file](#orgf0ed456)
  - [Running the server](#org7f2dc41)
- [Usage](#org40f5ea0)
  - [Talking to the server](#org7f2af67)
  - [Available commands](#org2cc751b)
    - [Switching workspace](#org21cf5b5)
    - [Moving the focused window](#orga7ef206)
    - [Renaming](#orgfbf90dc)
    - [Queries](#org068ff5a)
    - [Level variables](#orgb984df2)
  - [Sway configuration](#org77c3ad3)
  - [Rofi](#org1fc39f6)
  - [Waybar](#orgaca1a2c)



<a id="org5abdc97"></a>

# Initial Disclaimer

Version 2 is a complete rewrite around a client/server structure. I use it as my daily driver, but it is still young: expect some rough edges, and please report them.


<a id="org0cec28b"></a>

# What is Etabli?


<a id="orgf1a6be4"></a>

## Overview

**Etabli** is a toolset to simplify naming, grouping, and navigating through workspaces in [sway](https://swaywm.org/) (it should work fine with [i3](https://i3wm.org/) as well).

The core idea is to assign a purpose to each workspace, and to group these workspaces into "levels" that, themselves, correspond to different tasks, projects, etc. You can see each level as a large virtual workspace that spans several real workspaces: one for your browser, one for some terminals, etc. A workspace belongs to a level through its name, which has the form `level/workspace`: for example, `etabli/firefox` is the `firefox` workspace of the `etabli` level.

Let's look at a concrete example. In the screencap below, look at the top left, on the status bar (here, `waybar`). The levels are "1" and "etabli". Level "1" contains 3 workspaces ("comms", "firefox", and "steam"), and "etabli" contains another 3. Here, "1" corresponds essentially to personal stuff, while "etabli" contains the workspaces I use to work on this project.

![img](./figures/example.png "What it can look like")

With the sway configuration given below, I can cycle through the workspaces of the current level (`mod+o` / `mod+u`), cycle through the levels (`mod+1` / `mod+2`), and create a new workspace in the current level (`mod+p`). Doing any of these while holding shift does the same, except that the focused window comes along: `mod+Shift+p` creates a new workspace containing the current window.

A small [rofi](https://github.com/davatorium/rofi) script provides additional features: jumping to any workspace, moving the focused window to any workspace, and renaming a workspace or a whole level.

![img](./figures/workspace-switcher.png "Switching workspace.")

Finally, "prepare" recipes let you create a workspace and launch some programs in it in one go. For example, preparing `firefox` from level `etabli` creates the workspace `etabli/firefox` and starts the browser in it.


<a id="org70edde0"></a>

## Architecture

Etabli is split into a server and several thin clients.

-   **`etabli_daemon`:** the server. It talks to sway through IPC, keeps track of the workspaces, of the levels, and of the focus history, and listens for commands on a UNIX socket (`/tmp/etabli.sock` by default).
-   **clients:** anything able to write a line to that socket. Your sway key bindings (through `nc`), the provided `rofi.sh` script, and the waybar module are all clients.
-   **`etabli_waybar`:** a waybar module. It listens to sway events and asks the server for a fresh rendering of the workspaces each time something changes.

Because the server keeps state between commands, it can do things a stateless script cannot, such as remember the last workspace visited in each level, or jump back to the previously focused workspace.


<a id="org45e448d"></a>

# Setup


<a id="orge01480b"></a>

## Dependencies

-   Python 3.9 or later, with [i3ipc](https://github.com/altdesktop/i3ipc-python) and [toml](https://pypi.org/project/toml/) (both installed automatically by `pip`);
-   a version of `netcat` supporting UNIX sockets and the `-N` flag (the OpenBSD one, packaged as `netcat-openbsd` on Debian/Ubuntu), or [socat](http://www.dest-unreach.org/socat/);
-   [rofi](https://github.com/davatorium/rofi), optionally, for the switcher and renaming menus;
-   [waybar](https://github.com/Alexays/Waybar), optionally, for the bar module.


<a id="orged3f172"></a>

## Installation

Just run

```sh
pip install git+https://github.com/lpp-crypto/etabli.git
```

or, alternatively, from a clone of this repository:

```sh
pip install .
```

This installs two commands: `etabli_daemon` and `etabli_waybar`. Be mindful of python environments when starting up `sway`: you might be better off calling the scripts with their full path by hand in your `sway_config`, or installing them in a dedicated environment.


<a id="orgf0ed456"></a>

## Configuration file

The server reads `~/.etabli.toml` at startup. Three keys are required: `separator`, `variable_shortening_rules`, and `prepare`. An example file is in this directory ([here](./etabli.toml)). A minimal configuration looks as follows.

```toml
# the character between the level name and the workspace name
separator = "/"

# [regex, replacement] pairs used to shorten level variables in the
# waybar module (see "Level variables" below); can be empty
variable_shortening_rules = [
    ["^/home/[^/]+", "~"],
]

# prepare recipes: workspace name -> list of commands to run in it.
# Each command is a list of arguments; it is NOT run through a shell.
[prepare]
firefox = [["firefox"]]
comms = [
    ["thunderbird"],
    ["signal-desktop"]
]
double_term = [["kitty"], ["kitty"]]
```

The appearance (colors used in waybar and rofi) is controlled by an optional `[theme]` table; see `DEFAULTS` in `etabli/lib/config.py` for the default values and the structure. Note that a `[theme]` table in your file replaces the default one as a whole, so copy the full default and modify it rather than setting only a few keys.


<a id="org7f2dc41"></a>

## Running the server

The server has to run for anything else to work. Start it from your sway configuration:

```
exec etabli_daemon
```

It accepts the following options:

-   **`-c`, `--config`:** path to the configuration file (default: `~/.etabli.toml`);
-   **`-s`, `--socket`:** path to the socket (default: `/tmp/etabli.sock`);
-   **`-l`, `--log`:** path to the log file (default: `~/.etabli.log`).

If you change the socket path, change it in your bindings and in `rofi.sh` too (`etabli_waybar` currently always uses `/tmp/etabli.sock`).

You can check that it works by sending it a command by hand:

```sh
echo current_state | nc -U /tmp/etabli.sock -N
```


<a id="org40f5ea0"></a>

# Usage


<a id="org7f2af67"></a>

## Talking to the server

Each command is a single line: a command name, possibly followed by space-separated arguments. The server answers with a single line. With `netcat`:

```sh
echo "switch_to_workspace etabli/firefox" | nc -U /tmp/etabli.sock -N
```

or, with `socat`:

```sh
echo "switch_to_workspace etabli/firefox" | socat - UNIX-CONNECT:/tmp/etabli.sock
```

Since arguments are separated by spaces and single quotes are stripped, workspace and level names cannot contain spaces.


<a id="org2cc751b"></a>

## Available commands


<a id="org21cf5b5"></a>

### Switching workspace

| Command                                  | Effect                                                                     |
|---------------------------------------- |-------------------------------------------------------------------------- |
| `switch_to_workspace NAME`               | go to workspace `NAME` (created if needed)                                 |
| `switch_to_old_workspace`                | go back to the previously focused workspace                                |
| `switch_to_new_workspace_in_level`       | go to a new workspace in the current level, named by an increasing counter |
| `switch_to_next_workspace_in_level`      | next workspace in the current level (alphabetical order, wraps around)     |
| `switch_to_previous_workspace_in_level`  | previous workspace in the current level                                    |
| `switch_to_next_workspace_in_output`     | next workspace on the current output, ignoring levels                      |
| `switch_to_previous_workspace_in_output` | previous workspace on the current output, ignoring levels                  |
| `switch_to_next_level_in_output`         | next level on the current output                                           |
| `switch_to_previous_level_in_output`     | previous level on the current output                                       |

When switching to another level, Etabli brings you back to the workspace you last used in that level.


<a id="orga7ef206"></a>

### Moving the focused window

Each `switch_to_…` command has a `bring_to_…` counterpart (`bring_to_workspace NAME`, `bring_to_old_workspace`, `bring_to_next_level_in_output`, etc.) that moves the focused container to the target workspace before switching to it.


<a id="orgfbf90dc"></a>

### Renaming

| Command                         | Effect                                                                            |
|------------------------------- |--------------------------------------------------------------------------------- |
| `rename_current_workspace NAME` | rename the focused workspace to `NAME` (a full `level/workspace` name)            |
| `rename_current_level NAME`     | rename the current level, i.e. every workspace in it, keeping the workspace names |

If the target name is already taken, a number is appended to it.


<a id="org068ff5a"></a>

### Queries

| Command                           | Answer                                                                                       |
|--------------------------------- |-------------------------------------------------------------------------------------------- |
| `current_level`                   | name of the focused level                                                                    |
| `current_workspace`               | full name of the focused workspace                                                           |
| `current_state`                   | a human-readable dump of all workspaces and levels (handy for debugging)                     |
| `list_windows`                    | all windows, as `workspace: (pid) title`                                                     |
| `list_workspaces_with_prepare`    | pango-formatted list of workspaces, followed by the available prepare recipes (used by rofi) |
| `list_workspaces_without_prepare` | same, without the recipes                                                                    |
| `waybar_render OUTPUT`            | pango-formatted rendering of the workspaces of `OUTPUT` (used by `etabli_waybar`)            |


<a id="orgb984df2"></a>

### Level variables

| Command                  | Effect                                         |
|------------------------ |---------------------------------------------- |
| `set_variable KEY VALUE` | attach the variable `KEY` to the current level |
| `get_variable KEY`       | return the value of `KEY` in the current level |

Each level can hold a few key/value pairs, which the waybar module displays next to the focused level, shortened according to `variable_shortening_rules`. You can use them as a small per-project notepad: for instance, store the directory you are working in with `set_variable dir $PWD`, and read it back from a script with `get_variable dir`. Variables live in the server's memory, so they are lost when it restarts.


<a id="org77c3ad3"></a>

## Sway configuration

Here is a set of bindings matching the description at the top of this file.

```
set $etabli nc -U /tmp/etabli.sock -N

# moving within a level
bindsym $mod+o exec echo switch_to_next_workspace_in_level | $etabli
bindsym $mod+u exec echo switch_to_previous_workspace_in_level | $etabli
bindsym $mod+p exec echo switch_to_new_workspace_in_level | $etabli

# same, bringing the focused window along
bindsym $mod+Shift+o exec echo bring_to_next_workspace_in_level | $etabli
bindsym $mod+Shift+u exec echo bring_to_previous_workspace_in_level | $etabli
bindsym $mod+Shift+p exec echo bring_to_new_workspace_in_level | $etabli

# moving between levels
bindsym $mod+2 exec echo switch_to_next_level_in_output | $etabli
bindsym $mod+1 exec echo switch_to_previous_level_in_output | $etabli
bindsym $mod+Shift+2 exec echo bring_to_next_level_in_output | $etabli
bindsym $mod+Shift+1 exec echo bring_to_previous_level_in_output | $etabli

# moving through all the workspaces of the output, as displayed
bindsym $mod+Next exec echo switch_to_next_workspace_in_output | $etabli
bindsym $mod+Prior exec echo switch_to_previous_workspace_in_output | $etabli

# back and forth
bindsym $mod+Tab exec echo switch_to_old_workspace | $etabli
```

The keys `Next` and `Prior` are "page down" and "page up". The workspaces are always ordered alphabetically, not by creation order (on purpose), so `mod+page down` moves through them as they appear in the bar, like tabs in a browser.

My full `sway` configuration is available online ([here](https://github.com/lpp-crypto/dotfiles/)) if you want to borrow some ideas!


<a id="org1fc39f6"></a>

## Rofi

The `rofi.sh` script provides four menus:

-   **`rofi.sh switch`:** choose a workspace to go to; the list also contains the prepare recipes not yet used in the current level, and selecting one of them prepares that workspace;
-   **`rofi.sh bring`:** choose a workspace to move the focused window to;
-   **`rofi.sh rename_current_workspace`:** rename the focused workspace (the prompt is pre-filled with the level name);
-   **`rofi.sh rename_current_level`:** rename the current level.

For example:

```
bindsym $mod+space exec sh ~/etabli/rofi.sh switch
bindsym $mod+Shift+space exec sh ~/etabli/rofi.sh bring
bindsym $mod+r exec sh ~/etabli/rofi.sh rename_current_workspace
bindsym $mod+Shift+r exec sh ~/etabli/rofi.sh rename_current_level
```

The script uses the rofi theme `~/.config/rofi/dmenu.rasi`; edit it to point to yours.


<a id="orgaca1a2c"></a>

## Waybar

`etabli_waybar` replaces the `sway/workspaces` module. Compared to it, workspaces are shown in alphabetical order rather than in order of creation, the levels appear explicitly, and the variables of the current level are displayed. Run one instance per output: its argument is the name of the output to display (e.g. `eDP-1`), or a part of it, or `-something` to select the first output whose name does not contain `something`. With a single output, the argument can be omitted.

```json
"custom/etabli": {
    "exec": "etabli_waybar eDP-1",
    "return-type": "json",
    "restart-interval": 1,
    "on-click": "echo switch_to_previous_workspace_in_output | nc -U /tmp/etabli.sock -N",
    "on-click-right": "echo switch_to_next_workspace_in_output | nc -U /tmp/etabli.sock -N",
    "on-click-middle": "sh $HOME/etabli/rofi.sh switch"
},
```

Clicking on a specific workspace in the module doesn't select that workspace (I couldn't make this work since `waybar` does not seem to offer enough granularity; tell me if I'm wrong!). Instead, with this configuration, a left or right click selects the previous or next workspace, and a middle click opens the rofi switcher.

In the module, the focused workspace, the last workspace used in each level, and the workspaces of levels visible on other outputs each have their own color, and the previously focused workspace is shown in italics. All of these colors are set in the `[theme]` table of the configuration file. They are intended to be used with something like the following waybar CSS.

```css
#custom-etabli {
    background-color: rgba(170, 170, 170, 0.9);
    padding-left: 2px;
    padding-right: 2px;
}
```
