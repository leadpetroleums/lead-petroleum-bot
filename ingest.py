"""ingest.py — One-command ingestion: PDF → structured JSON → ChromaDB vectors.

Run this once at setup, and again whenever the catalogue PDF is updated.

    python scripts/ingest.py [--pdf PATH] [--rebuild]

Output:
    data/catalogue.json   — structured product records
    data/chroma_db/       — persistent vector store
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import pdfplumber
import chromadb
from chromadb.utils import embedding_functions


PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_PDF = DATA_DIR / "catalogue.pdf"
CATALOGUE_JSON = DATA_DIR / "catalogue.json"
CHROMA_DIR = DATA_DIR / "chroma_db"
MANUAL_SPECS_CSV = DATA_DIR / "manual_specs.csv"


# Category mapping per product.
#
# Derived from the catalogue's Table of Contents (page 3). This explicit
# product-name mapping is the single source of truth for categories.
# Previous versions used page ranges, which misfired for several products
# (e.g. ZETTA 4T ENDURANCE on page 21 is a motorcycle oil, not diesel).
#
# To add a new product from an updated catalogue, add one entry here and
# re-run ingest. To move a product between categories, just edit its entry.
PRODUCT_CATEGORIES: dict[str, str] = {
    # Petrol Engine Oil (TOC items 1-6)
    "LEAD ZETTA 15000": "Petrol Engine Oil",
    "LEAD EXA 10000": "Petrol Engine Oil",
    "LEAD EXA 10000 5W40": "Petrol Engine Oil",
    "LEAD PETA 10000": "Petrol Engine Oil",
    "LEAD TERA 7000": "Petrol Engine Oil",
    "LEAD HECTO 5000": "Petrol Engine Oil",
    # Diesel Engine Oil (TOC items 7-10)
    "LEAD YOTTA 15000": "Diesel Engine Oil",
    "LEAD GIGA 10000": "Diesel Engine Oil",
    "LEAD MEGA 7000": "Diesel Engine Oil",
    "LEAD ZEPTO 5000": "Diesel Engine Oil",
    # Motorcycle Oil (TOC items 11-16) - CRITICAL: 4T-suffix products go here,
    # not in Diesel Engine Oil
    "LEAD ZETTA 4T RACING": "Motorcycle Oil",
    "LEAD ZETTA 4T ENDURANCE": "Motorcycle Oil",
    "LEAD EXA 4T SUPER": "Motorcycle Oil",
    "LEAD TERA 4T ECO": "Motorcycle Oil",
    "LEAD TERA 4T SUPER SCOOTER": "Motorcycle Oil",
    "LEAD DECI 2T": "Motorcycle Oil",
    # Outboard Oil (TOC item 17) - 2-stroke marine, its own category
    "LEAD DECA 2T OUTBOARD TC-W3": "Outboard Oil",
    # ATF Fluids (TOC items 18-22)
    "LEAD ATTO AFT VI": "ATF Fluids",
    "LEAD ATTO ATF DX-III": "ATF Fluids",
    "LEAD ATTO ATF TYPE A": "ATF Fluids",
    "LEAD ATTO ATF WS": "ATF Fluids",
    "LEAD ATTO ATF CVT": "ATF Fluids",
    # Automotive Gear Oil (TOC items 23-26)
    "LEAD FAMTO SAE 90/140": "Gear Oil",
    "LEAD FAMTO SAE 90/140 API": "Gear Oil",
    "LEAD FAMTO SAE 85W90/85W140": "Gear Oil",
    "LEAD FAMTO SAE": "Gear Oil",
    # Coolant (TOC items 27-28)
    "LEAD COOLANT 100%": "Coolant",
    "LEAD COOLANT": "Coolant",
    # Brake Fluid (TOC items 29-31)
    "LEAD BRAKE FLUID DOT 5.1": "Brake Fluid",
    "LEAD BRAKE FLUID DOT 4": "Brake Fluid",
    "LEAD B RAKE FLUID DOT 3": "Brake Fluid",
    # Grease (TOC items 32-33)
    "LEAD YOCTO": "Grease",
    "LEAD YOCTO COMPLEX EP": "Grease",
    # Marine Oil (TOC items 34-38) - CRITICAL: these are marine diesel engine
    # oils for ships, not grease
    "LEAD MOTP 3012": "Marine Oil",
    "LEAD MOCL 5080": "Marine Oil",
    "LEAD MOTP 3015": "Marine Oil",
    "LEAD MOTP 4030": "Marine Oil",
    "LEAD MOTP 4040": "Marine Oil",
    # Hydraulic Oil (TOC items 39-41)
    "LEAD HYPICO AW": "Hydraulic Oil",
    "LEAD HYPICO HLP": "Hydraulic Oil",
    "LEAD HYPICO HVI": "Hydraulic Oil",
    # Industrial Gear Oil (TOC items 42-44) - CRITICAL: not transformer oil
    "LEAD NANO GSH": "Industrial Gear Oil",
    "LEAD NANO CLP": "Industrial Gear Oil",
    "LEAD CYN CLP": "Industrial Gear Oil",
    # Turbine Oil (TOC item 45)
    "LEAD TURBINE OIL": "Turbine Oil",
    # Compressor Oil (TOC items 46-47)
    "LEAD SYN COMPRESSOR OIL": "Compressor Oil",
    "LEAD COMPRESSOR OIL": "Compressor Oil",
    # Cutting Oil (TOC item 48)
    "LEAD CENTI SOLUBLE CUTTING OIL": "Cutting Oil",
}


def get_category(page_num: int, product_name: str | None = None) -> str:
    """Return the product's category. Uses the PRODUCT_CATEGORIES map as the
    authoritative source. page_num kept as a parameter for backwards
    compatibility with older callers but is no longer used.
    """
    if product_name and product_name in PRODUCT_CATEGORIES:
        return PRODUCT_CATEGORIES[product_name]
    return "Unknown"


# ─── PDF text extraction ─────────────────────────────────────────────────────
def extract_pages(pdf_path: Path) -> list[dict]:
    """Extract all pages' text as a list of {page, text} dicts."""
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            text = page.extract_text() or ""
            pages.append({"page": i, "text": text})
    return pages


def find_product_pages(pages: list[dict]) -> list[dict]:
    """Return pages that look like product pages (have a LEAD XXX heading +
    PRODUCT DESCRIPTION / TYPICAL PROPERTIES sections)."""
    product_pages = []
    for p in pages:
        text = p["text"]
        if "LEAD" not in text:
            continue
        if not ("PRODUCT DESCRIPTION" in text or "TYPICAL PROPERTIES" in text):
            continue

        product_name = None
        for line in text.split("\n"):
            line_s = line.strip()
            if (
                line_s.startswith("LEAD ")
                and 5 < len(line_s) < 60
                and "PETROLEUM" not in line_s
            ):
                product_name = line_s
                break

        if product_name:
            product_pages.append({"page": p["page"], "product_name": product_name})
    return product_pages


# ─── Section parsing ─────────────────────────────────────────────────────────
SECTION_MAP = {
    "PRODUCT DESCRIPTION": "description",
    "APPLICATION": "application",
    "PROPERTIES": "properties",
    "PERFORMANCE LEVELS": "performance_levels",
}


def parse_sections(page_text: str) -> dict[str, str | None]:
    sections: dict[str, str | None] = {v: None for v in SECTION_MAP.values()}
    current: str | None = None
    buffer: list[str] = []

    for line in page_text.split("\n"):
        line_s = line.strip()
        if not line_s:
            continue

        matched = False
        for heading, key in SECTION_MAP.items():
            if line_s.upper().startswith(heading):
                if current and buffer:
                    sections[current] = " ".join(buffer).strip()
                current = key
                buffer = []
                matched = True
                break
        if matched:
            continue

        # End markers for text sections
        if line_s.upper().startswith("TYPICAL PROPERTIES"):
            break
        if "leadpetroleum.com" in line_s.lower():
            continue
        if line_s == "LEAD":
            continue

        if current:
            buffer.append(line_s)

    if current and buffer:
        sections[current] = " ".join(buffer).strip()
    return sections


def derive_api_level(perf_levels: str | None) -> str | None:
    if not perf_levels:
        return None
    matches = re.findall(r"\bAPI\s+([A-Z]{2}(?:[-/][A-Z0-9]+)*)", perf_levels)
    return "/".join(matches) if matches else None


def extract_certifications(perf_levels: str | None) -> list[str]:
    if not perf_levels:
        return []
    patterns = [
        r"\bAPI\s+[A-Z]{2}(?:[-/][A-Z0-9]+)*",
        r"\bACEA\s+[A-E]\d(?:/[A-E]\d)?(?:-\d+)?",
        r"\bMB\s+\d{3}\.[\d/]+",
        r"\bdexos[™]?\d?",
        r"\bPSA\s+B\d+\s*\d+",
        r"\bJASO\s+[A-Z]+",
        r"\bDOT\s*\d+(?:\.\d)?",
        r"\bISO\s+VG\s*\d+",
        r"\bSAE\s+\d+W?\d*(?:/\d+)?",
        r"\bASTM\s+D\s*\d+",
    ]
    out: list[str] = []
    for pat in patterns:
        out.extend(re.findall(pat, perf_levels, re.IGNORECASE))
    return list(dict.fromkeys(out))  # preserve order, de-dup


def derive_viscosity_grades(text: str | None) -> list[str]:
    """Find viscosity grades like 5W30, 10W40, 15W40 in any text."""
    if not text:
        return []
    grades = re.findall(r"\b\d{1,2}W\d{2,3}\b", text.upper())
    return sorted(set(grades))


def make_product_id(name: str) -> str:
    slug = name.lower().replace("lead ", "").strip()
    slug = re.sub(r"[^a-z0-9]+", "_", slug).strip("_")
    return f"lead_{slug}"


# ─── Manual specs CSV (optional) ─────────────────────────────────────────────
def load_manual_specs(csv_path: Path) -> dict[str, dict[str, Any]]:
    """Load hand-curated specs from CSV if it exists.

    Expected columns: product_id, viscosity_grade, density_at_15c,
    viscosity_at_100c, viscosity_at_40c, viscosity_index, pour_point,
    flash_point, tbn.
    """
    if not csv_path.exists():
        return {}

    import csv

    specs: dict[str, dict[str, Any]] = {}
    with open(csv_path, newline="", encoding="utf-8") as f:
        # Skip commented lines (starting with #) before passing to DictReader.
        # This lets manual_specs.csv include # inline documentation.
        non_comment_lines = [
            line for line in f if not line.lstrip().startswith("#")
        ]
    reader = csv.DictReader(non_comment_lines)
    for row in reader:
        pid = (row.get("product_id") or "").strip()
        if not pid or pid.startswith("#"):
            continue
        # Group by product_id (one product may have multiple grade rows)
        entry = specs.setdefault(pid, {"grades": []})
        grade_row = {
            k: v.strip()
            for k, v in row.items()
            if k and k != "product_id" and v and v.strip()
        }
        if grade_row:
            entry["grades"].append(grade_row)
    return specs


# ─── Main build ──────────────────────────────────────────────────────────────
def build_catalogue(pdf_path: Path) -> list[dict]:
    if not pdf_path.exists():
        raise FileNotFoundError(
            f"Catalogue PDF not found at {pdf_path}. "
            f"Place your catalogue at {DEFAULT_PDF} or pass --pdf."
        )

    print(f"→ Extracting text from {pdf_path.name}...")
    pages = extract_pages(pdf_path)
    print(f"  {len(pages)} pages extracted")

    print("→ Identifying product pages...")
    product_pages = find_product_pages(pages)
    print(f"  {len(product_pages)} products found")

    text_by_page = {p["page"]: p["text"] for p in pages}
    manual_specs = load_manual_specs(MANUAL_SPECS_CSV)
    if manual_specs:
        print(f"→ Loaded manual specs for {len(manual_specs)} products")

    catalogue = []
    for pp in product_pages:
        page_num = pp["page"]
        name = pp["product_name"]
        sections = parse_sections(text_by_page[page_num])

        # Build viscosity grade list from description/application/performance
        all_text = " ".join(
            v for v in sections.values() if v
        ) + " " + name
        grades = derive_viscosity_grades(all_text)

        product_id = make_product_id(name)

        product = {
            "id": product_id,
            "name": name,
            "category": get_category(page_num, name),
            "page_ref": page_num,
            "description": sections["description"],
            "application": sections["application"],
            "properties": sections["properties"],
            "performance_levels": sections["performance_levels"],
            "api_level": derive_api_level(sections["performance_levels"]),
            "certifications": extract_certifications(sections["performance_levels"]),
            "viscosity_grades": grades,
            "specs": manual_specs.get(product_id, {"grades": []}),
        }
        catalogue.append(product)

    return catalogue


def build_search_text(product: dict) -> str:
    """The text chunk we embed for RAG retrieval.

    One chunk per product — product boundaries are clean, no cross-product
    context needed.
    """
    parts = [
        f"Product: {product['name']}",
        f"Category: {product['category']}",
    ]
    if product.get("viscosity_grades"):
        parts.append(f"Viscosity grades: {', '.join(product['viscosity_grades'])}")
    if product.get("api_level"):
        parts.append(f"API level: {product['api_level']}")
    if product.get("certifications"):
        parts.append(f"Certifications: {', '.join(product['certifications'])}")
    if product.get("description"):
        parts.append(f"Description: {product['description']}")
    if product.get("application"):
        parts.append(f"Application: {product['application']}")
    if product.get("properties"):
        parts.append(f"Properties: {product['properties']}")
    if product.get("performance_levels"):
        parts.append(f"Performance levels: {product['performance_levels']}")
    parts.append(f"Catalogue page: {product['page_ref']}")
    return "\n".join(parts)


def index_vectors(catalogue: list[dict], rebuild: bool = False) -> None:
    """Write all products into ChromaDB for semantic search."""
    print(f"→ Indexing {len(catalogue)} products into ChromaDB...")
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    # Using the default embedding function (all-MiniLM-L6-v2) — runs locally,
    # no paid API, small enough to be fast on CPU.
    embed_fn = embedding_functions.DefaultEmbeddingFunction()

    if rebuild:
        try:
            client.delete_collection("products")
            print("  (existing collection deleted)")
        except Exception:
            pass

    collection = client.get_or_create_collection(
        name="products",
        embedding_function=embed_fn,
        metadata={"hnsw:space": "cosine"},
    )

    ids = [p["id"] for p in catalogue]
    documents = [build_search_text(p) for p in catalogue]
    metadatas = [
        {
            "name": p["name"],
            "category": p["category"],
            "page_ref": p["page_ref"],
            "api_level": p.get("api_level") or "",
            "viscosity_grades": ",".join(p.get("viscosity_grades") or []),
        }
        for p in catalogue
    ]

    # Upsert handles both first-build and re-index cases
    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
    print(f"  indexed {collection.count()} products into ChromaDB at {CHROMA_DIR}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest the catalogue PDF.")
    parser.add_argument(
        "--pdf", type=Path, default=DEFAULT_PDF, help="Path to catalogue PDF"
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Delete and rebuild the vector store",
    )
    args = parser.parse_args()

    DATA_DIR.mkdir(exist_ok=True)

    catalogue = build_catalogue(args.pdf)
    CATALOGUE_JSON.write_text(
        json.dumps(catalogue, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"→ Wrote {CATALOGUE_JSON} ({len(catalogue)} products)")

    index_vectors(catalogue, rebuild=args.rebuild)

    # Summary
    by_category: dict[str, int] = {}
    for p in catalogue:
        by_category[p["category"]] = by_category.get(p["category"], 0) + 1
    print("\nCategories:")
    for cat, n in sorted(by_category.items()):
        print(f"  {cat:20s} {n:2d} products")

    print("\nDone.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
