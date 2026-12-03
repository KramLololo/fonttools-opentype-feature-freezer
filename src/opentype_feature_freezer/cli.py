from __future__ import annotations

import logging
import sys
from argparse import ArgumentParser, Namespace
from pathlib import Path
from typing import TYPE_CHECKING

import opentype_feature_freezer

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence


def parseFeatureSelections(value: str) -> tuple[list[str], dict[str, int]]:
    """Parse a comma-separated feature string.

    Entries may be feature tags (``smcp``) or character-variant selections
    (``cv01=2``).  Character-variant numbers are one-based.
    """
    feature_tags: list[str] = []
    variants: dict[str, int] = {}

    for raw_entry in value.split(","):
        entry = raw_entry.strip()
        if not entry:
            continue

        if "=" in entry:
            tag, raw_variant = entry.split("=", 1)
            tag = tag.strip().lower()
            raw_variant = raw_variant.strip()
            if not tag.startswith("cv") or len(tag) != 4:
                raise ValueError(
                    f"Variant selection '{entry}' is invalid; use cv01=2 syntax."
                )
            if not raw_variant.isdigit() or int(raw_variant) < 1:
                raise ValueError(
                    f"Variant selection '{entry}' is invalid; variant must be >= 1."
                )
            variants[tag] = int(raw_variant)
            feature_tags.append(tag)
        else:
            feature_tags.append(entry.lower())

    return feature_tags, variants


def parseOptions(args: Sequence[str] | None = None) -> Namespace:
    parser = ArgumentParser(
        description=(
            'With %(prog)s you can "freeze" some OpenType features into a font. '
            'These features are then "on by default", even in apps that don\'t '
            'support OpenType features. Internally, the tool remaps the "cmap" '
            "table of the font by applying the specified GSUB features. Only "
            "single and alternate substitutions are supported."
        ),
        epilog=(
            "Examples: "
            "%(prog)s -f 'c2sc,smcp' -S -U SC OpenSans.ttf OpenSansSC.ttf "
            "%(prog)s -f 'cv01=2' Font.ttf Font-CV2.ttf"
        ),
    )

    parser.add_argument("inpath", help="input .otf or .ttf font file")
    parser.add_argument(
        "outpath",
        nargs="?",
        default=None,
        help="output .otf or .ttf font file (optional)",
    )

    group_freezing = parser.add_argument_group("options to control feature freezing")
    group_freezing.add_argument(
        "-f",
        "--features",
        action="store",
        dest="features",
        type=str,
        default="",
        help=(
            "comma-separated OpenType feature tags or character-variant selections, "
            "e.g. 'smcp,c2sc,cv01=2'"
        ),
    )
    group_freezing.add_argument(
        "-s",
        "--script",
        action="store",
        dest="script",
        type=str,
        default=None,
        help="OpenType script tag, e.g. 'cyrl' (optional)",
    )
    group_freezing.add_argument(
        "-l",
        "--lang",
        action="store",
        dest="lang",
        type=str,
        default=None,
        help="OpenType language tag, e.g. 'SRB ' (optional)",
    )
    group_freezing.add_argument(
        "-z",
        "--zapnames",
        action="store_true",
        dest="zapnames",
        help="zap glyphnames from the font ('post' table version 3, .ttf only)",
    )

    group_renaming = parser.add_argument_group("options to control font renaming")
    group_renaming.add_argument(
        "-S", "--suffix", action="store_true", dest="suffix",
        help=("add a suffix to the font family name (by default, the suffix will be "
              "constructed from the OpenType feature tags)"),
    )
    group_renaming.add_argument(
        "-U", "--usesuffix", action="store", dest="usesuffix", default="",
        help="use a custom suffix when --suffix is enabled",
    )
    group_renaming.add_argument(
        "-R", "--replacenames", action="store", dest="replacenames", default="",
        help=("search for strings in the font naming tables and replace them, format is "
              "'search1/replace1,search2/replace2,...'"),
    )
    group_renaming.add_argument(
        "-i", "--info", action="store_true", dest="info",
        help="update font version string",
    )

    group_reporting = parser.add_argument_group("reporting options")
    group_reporting.add_argument("-r", "--report", action="store_true", dest="report")
    group_reporting.add_argument("-n", "--names", action="store_true", dest="names")
    group_reporting.add_argument("-v", "--verbose", action="store_true", dest="verbose")
    group_reporting.add_argument(
        "-V", "--version", action="version", version=opentype_feature_freezer.__version__,
    )

    parsed = parser.parse_args(args)
    try:
        _, parsed.feature_variants = parseFeatureSelections(parsed.features)
    except ValueError as exc:
        parser.error(str(exc))
    return parsed


def main(
    args: list[str] | None = None,
    parser_func: Callable[[list | None], Namespace] | None = None,
) -> int:
    logging.basicConfig(format="%(levelname)s: %(message)s")

    current_parser_func = parseOptions if parser_func is None else parser_func
    args_parsed: Namespace = current_parser_func(args)

    if not Path(args_parsed.inpath).exists():
        logging.error("Input file does not exist.")
        return 1

    if args_parsed.verbose:
        logging.getLogger().setLevel(logging.INFO)

    p = opentype_feature_freezer.RemapByOTL(args_parsed)
    try:
        p.run()
    except (RuntimeError, ValueError) as exc:
        logging.error(exc)
        return 1
    if p.success:
        logging.info("Finished processing.")
        return 0

    logging.warning("Errors during processing.")
    return 1


if __name__ == "__main__":
    sys.exit
