import sys
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)

from gui import DropMinerGUI


def main() -> None:
    uygulama = DropMinerGUI()
    uygulama.calistir()


if __name__ == "__main__":
    main()
