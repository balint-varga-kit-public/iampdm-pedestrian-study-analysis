"""Command line: python -m iampdm_study <step> [--data-root DIR] [options]

    split        raw recordings -> split_data/
    analyse      objective results (tables, figures, statistics) -> results/
    road-check   how far the pedestrians went into the road -> results/
    all          split, analyse and road-check
    release      reduced data set for sharing -> release/
"""
import argparse
import sys

from . import analysis, config, paths, release, road_check, split


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m iampdm_study", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=["split", "analyse", "road-check", "all", "release"])
    parser.add_argument("--data-root", help=f"folder with study_data/ (default: ${paths.ENV_VAR} or ./data)")
    parser.add_argument("--participants", type=int, nargs="+", default=list(config.PARTICIPANTS),
                        help="participant numbers (default: all)")
    parser.add_argument("--verbose", action="store_true", help="split: print the block table of every participant")
    parser.add_argument("--source", choices=["split", "raw"], default="split",
                        help="release: share the split files (default) or the raw recordings")
    args = parser.parse_args(argv)
    p = paths.resolve(args.data_root)

    if args.step in ("split", "all"):
        code = split.run(p, args.participants, args.verbose)
        if code or args.step == "split":
            return code
        print()
    if args.step in ("analyse", "all"):
        analysis.run(p, args.participants)
        print()
    if args.step in ("road-check", "all"):
        road_check.run(p, args.participants)
    if args.step == "release":
        return release.run(p, args.source, args.participants)
    return 0


if __name__ == "__main__":
    sys.exit(main())
