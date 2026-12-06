import argparse
from pathlib import Path


from etabli import *


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="etabli")
    parser.add_argument(
        "-c", "--config",
        type=Path,
        default=Path("~/.etabli.toml"),
        help="path to the configuration file (default: %(default)s)",
    )
    parser.add_argument(
        "-l", "--log",
        type=Path,
        default=Path("~/.etabli.log"),
        help="path to the log file (default: %(default)s)",
    )
    parser.add_argument(
        "-s", "--socket",
        type=Path,
        default=Path("/tmp/etabli.sock"),
        help="path to the socket (default: %(default)s)",
    )
    return parser.parse_args()


def main_cli() -> None:
    args = parse_args()
    e = EtabliServer(str(args.socket), str(args.config), str(args.log))
    e.run()


if __name__ == "__main__":
    main_cli()
