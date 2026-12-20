import argparse
import logging

from app.pipeline import run

log = logging.getLogger("app.main")


def main():
    parser = argparse.ArgumentParser(description="Process TechBD support tickets.")
    parser.add_argument("csv_path", nargs="?", default="data/tickets.csv")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s %(levelname)-5s %(message)s",
        datefmt="%H:%M:%S",
    )
    logging.getLogger("app").setLevel(logging.INFO)

    counts = run(args.csv_path)
    log.info("Done: %s", counts)


if __name__ == "__main__":
    main()