"""Command-line interface for PackIt."""

import argparse
import sys
import os

from config import Config
from archiver import Archiver


def main():
    parser = argparse.ArgumentParser(
        prog="packit",
        description="PackIt - Organized archive tool. Run without arguments to launch GUI.",
    )
    parser.add_argument("--source", "-s", help="Source folder to archive")
    parser.add_argument("--destination", "-d", help="Destination folder for ZIPs")
    parser.add_argument("--prefix", "-p", default="packit", help="ZIP name prefix")
    parser.add_argument(
        "--granularity", "-g", default="week",
        choices=["none", "day", "week", "month", "year"],
        help="Grouping granularity",
    )
    parser.add_argument(
        "--threshold-files", type=int, default=10,
        help="Min files for a standalone ZIP (below this merges to misc)",
    )
    parser.add_argument(
        "--threshold-size", type=int, default=50,
        help="Min size in MB for a standalone ZIP",
    )
    parser.add_argument(
        "--hash", default="crc32",
        choices=["none", "crc32", "md5", "sha256"],
        help="Integrity hash algorithm",
    )
    parser.add_argument(
        "--inventory", nargs="+", default=["csv", "json"],
        choices=["csv", "json", "txt", "html", "none"],
        help="Inventory output formats",
    )
    parser.add_argument(
        "--meta-package", action="store_true",
        help="Create a final ZIP containing all ZIPs and inventories",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Simulate without creating files",
    )
    parser.add_argument(
        "--exclude", nargs="+", default=[],
        help="Exclusion glob patterns (e.g. *.tmp node_modules/**)",
    )
    parser.add_argument(
        "--config", help="Load configuration from JSON file",
    )
    parser.add_argument(
        "--save-config", help="Save configuration to JSON file",
    )
    parser.add_argument(
        "--gui", action="store_true", help="Force GUI mode",
    )

    args = parser.parse_args()

    if args.gui or (not args.source and not args.destination):
        from gui import gui_main
        gui_main()
        return

    cfg = Config()
    if args.config:
        cfg = Config.load(args.config)

    if args.source:
        cfg.source = args.source
    if args.destination:
        cfg.destination = args.destination
    if args.prefix:
        cfg.prefix = args.prefix
    if args.granularity:
        cfg.granularity = args.granularity
    cfg.threshold_files = args.threshold_files
    cfg.threshold_size_mb = args.threshold_size
    if args.hash:
        cfg.hash_algo = args.hash
    fmts = [f for f in args.inventory if f != "none"]
    cfg.inventory_formats = fmts
    cfg.meta_package = args.meta_package
    cfg.dry_run = args.dry_run
    if args.exclude:
        cfg.excludes = args.exclude

    if not cfg.source or not os.path.isdir(cfg.source):
        print("ERROR: Source folder not specified or invalid.", file=sys.stderr)
        sys.exit(1)
    if not cfg.destination:
        print("ERROR: Destination folder not specified.", file=sys.stderr)
        sys.exit(1)

    archiver = Archiver(
        source=cfg.source,
        destination=cfg.destination,
        prefix=cfg.prefix,
        granularity=cfg.granularity,
        threshold_files=cfg.threshold_files,
        threshold_size_mb=cfg.threshold_size_mb,
        hash_algo=cfg.hash_algo,
        inventory_formats=cfg.inventory_formats,
        meta_package=cfg.meta_package,
        dry_run=cfg.dry_run,
        excludes=cfg.excludes,
    )

    ok = archiver.run()
    if args.save_config:
        cfg.save(args.save_config)

    sys.exit(0 if ok else 1)
