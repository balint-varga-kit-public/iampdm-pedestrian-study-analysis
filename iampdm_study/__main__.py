"""Command line: python -m iampdm_study <step> [--data-root DIR] [options]

    split        raw recordings -> split_data/
    analyse      objective results (tables, figures, statistics) -> results/
    road-check   how far the pedestrians went into the road -> results/
    all          split, analyse and road-check
    release      reduced data set for sharing -> release/
    trajectory   speed and pedestrian profiles of one participant (paper figure) -> results/
"""
import argparse
import sys

from . import analysis, config, paths, release, road_check, split, trajectory


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m iampdm_study", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=["split", "analyse", "road-check", "all", "release", "trajectory"])
    parser.add_argument("--data-root", help=f"folder with study_data/ (default: ${paths.ENV_VAR} or ./data)")
    parser.add_argument("--participants", type=int, nargs="+", default=list(config.PARTICIPANTS),
                        help="participant numbers (default: all)")
    parser.add_argument("--verbose", action="store_true", help="split: print the block table of every participant")
    parser.add_argument("--source", choices=["split", "raw"], default="split",
                        help="release: share the split files (default) or the raw recordings")
    parser.add_argument("--participant", type=int, default=22, help="trajectory: participant (default: 22)")
    parser.add_argument("--instruction", choices=["crossing", "not_crossing"], default="crossing",
                        help="trajectory: Delayed Crossing (default) or Delayed Remaining")
    parser.add_argument("--drive", default="mean",
                        help="trajectory: 'mean' over the valid repetitions (default) or a drive number 1-3")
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
    if args.step == "trajectory":
        return trajectory.run(p, args.participant, args.instruction, args.drive)
    if args.step == "release":
        return release.run(p, args.source, args.participants)
    return 0


if __name__ == "__main__":
    sys.exit(main())
