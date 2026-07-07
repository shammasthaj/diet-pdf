#!/usr/bin/env python3
"""CLI tool to generate luxury diet plan PDFs from Excel files."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from excel_io import parse_excel
from pdf_generator import BASE_DIR, generate_pdf_from_data


def _generate_from_excel(input_path: Path, output_path: Path | None) -> Path:
    data = parse_excel(input_path)
    if output_path is None:
        client_slug = data["client"]["name"].lower().replace(" ", "_") or "client"
        output_path = BASE_DIR / "output" / f"{client_slug}_diet_plan.pdf"
    return generate_pdf_from_data(data, output_path)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate luxurious diet plan PDFs from Excel files.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python generate.py data/sample_client.xlsx
  python generate.py data/sample_client.xlsx -o output/john_doe.pdf
  python generate.py data/ --batch
  python generate.py --create-template data/template.xlsx
        """,
    )
    parser.add_argument(
        "input",
        type=Path,
        nargs="?",
        help="Path to an Excel (.xlsx) file or folder (with --batch)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Output PDF path (single file mode only)",
    )
    parser.add_argument(
        "--batch",
        action="store_true",
        help="Process all .xlsx files in the input directory",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=BASE_DIR / "output",
        help="Output directory for batch mode (default: output/)",
    )
    parser.add_argument(
        "--create-template",
        type=Path,
        metavar="PATH",
        help="Create an Excel template at PATH and exit",
    )
    parser.add_argument(
        "--create-sample",
        type=Path,
        metavar="PATH",
        help="Create a sample Excel file at PATH and exit",
    )

    args = parser.parse_args()

    if args.create_template:
        from excel_io import create_template_bytes
        args.create_template.parent.mkdir(parents=True, exist_ok=True)
        args.create_template.write_bytes(create_template_bytes())
        print(f"Template created: {args.create_template}")
        return 0

    if args.create_sample:
        from excel_io import create_sample_excel
        path = create_sample_excel(args.create_sample)
        print(f"Sample Excel created: {path}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    if args.batch:
        if not args.input.is_dir():
            print(f"Error: {args.input} is not a directory.", file=sys.stderr)
            return 1
        xlsx_files = sorted(args.input.glob("*.xlsx"))
        if not xlsx_files:
            print(f"No Excel files found in {args.input}", file=sys.stderr)
            return 1
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for xlsx in xlsx_files:
            out = args.output_dir / f"{xlsx.stem}.pdf"
            path = _generate_from_excel(xlsx, out)
            print(f"Generated: {path}")
        return 0

    if not args.input.is_file():
        print(f"Error: {args.input} not found.", file=sys.stderr)
        return 1

    if args.input.suffix.lower() not in (".xlsx", ".xlsm"):
        print("Error: Only .xlsx files are supported.", file=sys.stderr)
        return 1

    path = _generate_from_excel(args.input, args.output)
    print(f"Generated: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())