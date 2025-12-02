#!/usr/bin/env python


import argparse



# !SECTION! Printing themes

def print_etabli_theme_sp(c):
    print("\n[theme.sp]")
    content =  [
        ("FOCUSED = \"<span color='%'>{}</span>\"", "focus"),
        ("FOCUSED_LEVEL = \"<span color='%'>{}</span>\"", "active"),
        ("VISIBLE_LEVEL_OTHER_OUTPUT = \"<span color='%'>{}</span>\"", "active"),
        ("NOT_VISIBLE_CURRENT_OUTPUT = \"<span color='%'>{}</span>\"", "inactive"),
        ("NOT_VISIBLE_OTHER_OUTPUT =   \"<span color='%'>{}</span>\"", "inactive")
    ]
    for line, key in content:
        print(line.replace("%", c[key]))

        
def print_etabli_theme_ontop(c):
    print("\n[theme.ontop]")
    content = [
        ("VISIBLE_LEVEL_OTHER_OUTPUT =  \"<span color='%'>{}</span>\"", "active"),
        ("NOT_VISIBLE_CURRENT_OUTPUT =  \"<span color='%'>{}</span>\"", "ontop"),
        ("NOT_VISIBLE_OTHER_OUTPUT =  \"<span color='%'>{}</span>\"", "ontop"),
    ]
    for line, key in content:
        print(line.replace("%", c[key]))

        
def print_etabli_theme_lvl(c):
    print("\n[theme.lvl]")
    content = [
        ("FOCUSED_LEVEL = \"<span weight='bold' color='%'>{}</span>\"", "focus"),
        ("VISIBLE_LEVEL_OTHER_OUTPUT = \"<span weight='bold' color='%'>{}</span>\"", "ontop"),
        ("NOT_VISIBLE_CURRENT_OUTPUT = \"<span weight='bold' color='%'>{}</span>\"", "active"),
        ("NOT_VISIBLE_OTHER_OUTPUT = \"<span weight='bold' color='%'>{}</span>\"", "inactive"),
    ]
    for line, key in content:
        print(line.replace("%", c[key]))

        
def print_etabli_theme_board(c):
    print("\n[theme.brd]")
    content = [
        ("dlm_color = '{}'", "ontop"),
        ("key_color = '{}'", "ontop"),
        ("txt_color = '{}'", "active"),
    ]
    for line, key in content:
        print(line.format(c[key]))
    print("dlm = \"   \"")


                
def print_etabli_theme_symbols(c):
    print("\n[theme.sbl]")
    content = [
        ("FOCUSED_LEVEL = \"<span color='{}'>{}</span>\"", "focus"),
        ("VISIBLE_LEVEL_OTHER_OUTPUT = \"<span color='{}'>{}</span>\"", "ontop"),
        ("NOT_VISIBLE_CURRENT_OUTPUT = \"<span color='{}'>{}</span>\"", "ontop"),
        ("NOT_VISIBLE_OTHER_OUTPUT = \"<span color='{}'>{}</span>\"", "inactive"),
    ]
    for sbl in ["open", "close"]:
        print("[theme.sbl.{}]".format(sbl))
        for line, key in content:
            print(line.format(c[key], c[sbl]))
            

def print_etabli_theme(c):
    print("[theme]")
    print_etabli_theme_sp(c)
    print_etabli_theme_ontop(c)
    print_etabli_theme_lvl(c)
    print_etabli_theme_symbols(c)
    print_etabli_theme_board(c)


    
# !SECTION! Printing waybar widget themes


def print_waybar_key_value(c, key, value):
    result  = "<span color='{}'>{}</span>".format(c["ontop"], c["open"])
    result += "<span color='{}'>{}</span> ".format(c["ontop"], key)
    result += "<span color='{}'>{}</span>".format(c["active"], value)
    result += "<span color='{}'>{}</span>".format(c["ontop"], c["close"])
    print("\"" + result + "\"")
    

def print_waybar_clock(c):
    result  = "<span color='{}'>{}</span>".format(c["ontop"], c["open"])
    result += "<span color='{}'>%A %Y/%m/%d</span>".format(c["active"])
    result += " "
    result += "<span color='{}'>%H:%M</span>".format(c["active"])
    result += "<span color='{}'>{}</span>".format(c["ontop"], c["close"])
    print("\"{:" + result + "}\"")


    
def print_waybar_battery(c):
    print_waybar_key_value(c, "bat", "{capacity}")

    
def print_waybar_light(c):
    print_waybar_key_value(c, "lgt", "{percent}")

    

# !SECTION! Main function 

def main_cli():
    parser = argparse.ArgumentParser()
    # colors
    parser.add_argument("-b", "--background",
                        type=str,
                        required=True,
                        help="The background color")
    parser.add_argument("-a", "--active",
                        type=str,
                        required=True,
                        help="The active color (active but not focused)")
    parser.add_argument("-f", "--focus",
                        type=str,
                        required=True,
                        help="The focused color")
    parser.add_argument("-i", "--inactive",
                        type=str,
                        required=True,
                        help="The inactive color")
    parser.add_argument("-o", "--ontop",
                        type=str,
                        required=True,
                        help="The color for levels on top")
    # symbols
    parser.add_argument("-so", "--symbol_open",
                        type=str,
                        required=True,
                        help="The opening symbol (a string)")
    parser.add_argument("-sc", "--symbol_close",
                        type=str,
                        required=True,
                        help="The closing symbol (a string)")
    # what to print
    parser.add_argument("-e", "--etabli",
                        action="store_true",
                        help="Print a toml formatted etabli theme")
    parser.add_argument("-wc", "--waybar_clock",
                        action="store_true",
                        help="Prints a json formatted waybar clock theme")
    parser.add_argument("-wb", "--waybar_battery",
                        action="store_true",
                        help="Prints a json formatted waybar battery theme")
    parser.add_argument("-wl", "--waybar_light",
                        action="store_true",
                        help="Prints a json formatted waybar light theme")
    args = parser.parse_args()
    colors = {
        "background": args.background,
        "focus":      args.focus,
        "active":     args.active,
        "inactive":   args.inactive,
        "ontop":      args.ontop,
        "open":       args.symbol_open,
        "close":      args.symbol_close,
    }
    for flag, func in [
            (args.etabli,         print_etabli_theme),
            (args.waybar_clock,   print_waybar_clock),
            (args.waybar_battery, print_waybar_battery),
            (args.waybar_light,   print_waybar_light),
    ]:
        if flag:
            func(colors)


if __name__ == "__main__":
    main_cli()
