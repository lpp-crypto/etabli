from etabli import *


if __name__ == "__main__":
    for x in ["bla", "/home/leo/truc"]:
        print(x, shorten_variable(x))
