from etabli import *

if __name__ == "__main__":
    e = EtabliServer("/tmp/etabli.sock", "~/.etabliv2.toml")
    e.run()
