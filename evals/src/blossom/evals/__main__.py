import argparse
import sys

from blossom.evals.dataset import count_by_category, load_dataset
from blossom.evals.errors import DatasetError

EXIT_FAILED = 1


def validate(_: argparse.Namespace) -> int:
    try:
        cases = load_dataset()
    except DatasetError as exc:
        print(f"invalid dataset: {exc}", file=sys.stderr)
        return EXIT_FAILED
    for category, count in count_by_category(cases).items():
        print(f"{category:<18} {count:>3}")
    print(f"{'total':<18} {len(cases):>3}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="blossom-evals", description="Blossom refund evals")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate", help="check the golden files; no paid call").set_defaults(
        handler=validate
    )
    return parser


def main() -> None:
    arguments = build_parser().parse_args()
    sys.exit(arguments.handler(arguments))


if __name__ == "__main__":
    main()
