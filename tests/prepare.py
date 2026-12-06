from etabli import *
from i3ipc import Connection

comms = [
    CommandRunner(x) for x in [
        ["thunderbird"],
        ["signal-desktop", "--password-store=gnome-libsecret"],
        ["chromium-browser", "https://naro.brute-force.eu/element/#/home"]
    ]
]

if __name__ == "__main__":
    pre = PrepareAssistant(Etabli(Connection(), "/"))
    pre.switch_to_workspace_and_run("1/bwo", [
        CommandRunner([x]) for x in
        ["kitty"] * 2 + ["firefox"] + ["kitty"]
    ])
    # pre.switch_to_workspace_and_run("1/bwo", comms)
    
    # print(comms[1])
    # comms[1].start()
