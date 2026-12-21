"""Convert PNG images to SVG files with VTracer."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


def _config(args):
    try:
        import vtracer
    except ImportError as error:
        raise RuntimeError(
            "VTracer is not installed. Install it with: python -m pip install vtracer"
        ) from error

    return vtracer.Config(
        mode=args.mode,
        hierarchical=args.hierarchical,
        clustering=args.clustering,
        filter_speckle=args.filter_speckle,
        color_precision=args.color_precision,
        layer_difference=args.layer_difference,
        corner_threshold=args.corner_threshold,
        length_threshold=args.length_threshold,
        max_iterations=args.max_iterations,
        splice_threshold=args.splice_threshold,
        simplify=args.simplify,
        path_precision=args.path_precision,
        max_colors=args.max_colors,
        optimize=args.optimize,
    )


def convert(input_path: Path, output_path: Path, args) -> int:
    """Convert one PNG or all PNGs under a directory. Return failures count."""
    if input_path.is_file():
        if input_path.suffix.casefold() != ".png":
            raise ValueError(f"Input file must be a PNG: {input_path}")
        files = [input_path]
        output_is_file = True
    elif input_path.is_dir():
        files = sorted(p for p in input_path.rglob("*") if p.is_file() and p.suffix.casefold() == ".png")
        output_is_file = False
        if not files:
            print(f"No PNG files found under {input_path}")
            return 0
    else:
        raise FileNotFoundError(f"Input path does not exist: {input_path}")

    config = _config(args)
    failures = 0
    for source in files:
        if output_is_file:
            destination = output_path
        else:
            destination = output_path / source.relative_to(input_path).with_suffix(".svg")
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            config.convert_file(str(source), str(destination))
            print(f"Converted {source} -> {destination}")
        except Exception as error:
            failures += 1
            print(f"Failed {source}: {error}", file=sys.stderr)
    return failures


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="png-to-svg",
        description="Trace PNG images to SVG with VTracer. Directory inputs are searched recursively.",
    )
    parser.add_argument("input", type=Path, help="PNG file or directory to scan")
    parser.add_argument("output", type=Path, help="SVG file (single input) or output directory")
    parser.add_argument("--mode", choices=("spline", "polygon", "pixel"), default="spline",
                        help="curve style: smooth spline (default), straight polygon, or pixel-like")
    parser.add_argument("--hierarchical", choices=("stacked", "cutout"), default="stacked",
                        help="layer strategy (default: stacked)")
    parser.add_argument("--clustering", choices=("color-cluster", "bw", "watershed"), default="color-cluster",
                        help="color grouping method")
    parser.add_argument("--filter-speckle", type=int, default=4, metavar="PIXELS",
                        help="discard patches smaller than this size (default: 4)")
    parser.add_argument("--color-precision", type=int, default=6, metavar="BITS",
                        help="color precision (default: 6)")
    parser.add_argument("--layer-difference", type=int, default=16, metavar="VALUE",
                        help="color difference between gradient layers (default: 16)")
    parser.add_argument("--corner-threshold", type=float, default=60, metavar="DEGREES")
    parser.add_argument("--length-threshold", type=float, default=4.0, metavar="PIXELS")
    parser.add_argument("--max-iterations", type=int, default=10)
    parser.add_argument("--splice-threshold", type=float, default=45, metavar="DEGREES")
    parser.add_argument("--simplify", type=float, default=None, metavar="PIXELS",
                        help="simplify curves (try 1 to 2.5 for smaller SVGs)")
    parser.add_argument("--path-precision", type=int, default=2, metavar="DECIMALS")
    parser.add_argument("--max-colors", type=int, default=None, metavar="COUNT",
                        help="quantize to at most this many colors")
    parser.add_argument("--optimize", type=int, choices=(0, 1, 2), default=1,
                        help="SVG cleanup: 0 off, 1 cleanup (default), 2 cleanup plus shorthand paths")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        failures = convert(args.input, args.output, args)
    except (FileNotFoundError, ValueError, RuntimeError) as error:
        parser.error(str(error))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
