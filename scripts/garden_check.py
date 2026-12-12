#!/usr/bin/env python3
"""Garden checks for layover-brain.

Each rule is a weed that already grew here, or a constraint that used to live
only in a comment. The live scan reads the repo. ``--self-test`` replays the
old mistakes (including the MapKit ``.lodging`` and ``.tint(.accentColor)``
fixes) and expects every rule to catch its bad fixture and accept its good one.

Prove a rule against the pre-fix tree with ``--root`` pointed at a worktree of
``initial-scaffold``. That tree fails. This branch passes.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path


HOTEL_SERVICE = "LayoverBrain/Domain/Services/HotelSearchService.swift"
PLACES_SERVICE = "LayoverBrain/Domain/Services/PlacesService.swift"
AIRPORT_SWIFT = "LayoverBrain/Domain/Models/Airport.swift"
PBXPROJ = "LayoverBrain.xcodeproj/project.pbxproj"

BANNED_METRIC_NAMES = {
    "price",
    "prices",
    "rating",
    "ratings",
    "starrating",
    "stars",
    "review",
    "reviews",
    "reviewcount",
    "reviewscore",
}

LEGACY_DISTANCE_NAMES = ("distanceMiles", "searchRadiusMiles", "formattedDistance")

# .gitignore from initial-scaffold. Shared schemes match *.xcscheme, and
# build/, *.dSYM, *.ipa, *.hmap, and .swiftpm/ are not ignored.
INITIAL_SCAFFOLD_GITIGNORE = """\
# Xcode
*.xcuserdata/
*.xcworkspace/xcuserdata/
DerivedData/
*.xccheckout
*.moved-aside
*.pbxuser
!default.pbxuser
*.mode1v3
!default.mode1v3
*.mode2v3
!default.mode2v3
*.perspectivev3
!default.perspectivev3
xcuserdata/
*.xcscheme
!default.xcscheme

# Swift
.build/

# macOS
.DS_Store
"""

MUST_IGNORE = (
    "build/ModuleCache.noindex",
    "DerivedData/Logs",
    ".DS_Store",
    ".build/checkouts",
    ".swiftpm/configuration",
    "Foo.hmap",
    "App.ipa",
    "App.app.dSYM",
    "App.dSYM.zip",
    "Foo.xcscheme",
    "LayoverBrain.xcodeproj/xcuserdata/alice.xcuserdatad/xcschemes/LayoverBrain.xcscheme",
)

MUST_TRACK = (
    "LayoverBrain.xcodeproj/xcshareddata/xcschemes/LayoverBrain.xcscheme",
    "default.xcscheme",
    "README.md",
    "LayoverBrain/ContentView.swift",
)


@dataclass(frozen=True)
class Violation:
    rule: str
    path: str
    message: str


@dataclass(frozen=True)
class Fixture:
    files: dict[str, str]
    git: bool = False


def swift_files(root: Path) -> list[Path]:
    base = root / "LayoverBrain"
    if not base.is_dir():
        return []
    return sorted(p for p in base.rglob("*.swift") if p.is_file())


def read_text(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")


def rel(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def skip_string(source: str, i: int) -> int:
    """Return the index just after the string that starts at ``i``."""
    if source.startswith('"""', i):
        end = source.find('"""', i + 3)
        return len(source) if end < 0 else end + 3
    i += 1
    n = len(source)
    while i < n:
        if source[i] == "\\":
            i += 2
            continue
        if source[i] == '"':
            return i + 1
        i += 1
    return n


def match_brace(source: str, open_idx: int) -> int | None:
    """Index of the ``}`` that closes the ``{`` at ``open_idx``."""
    if open_idx >= len(source) or source[open_idx] != "{":
        return None
    i = open_idx + 1
    depth = 1
    n = len(source)
    while i < n:
        c = source[i]
        if c == "/" and i + 1 < n and source[i + 1] == "/":
            nl = source.find("\n", i)
            i = n if nl < 0 else nl + 1
            continue
        if c == "/" and i + 1 < n and source[i + 1] == "*":
            end = source.find("*/", i + 2)
            i = n if end < 0 else end + 2
            continue
        if c == '"':
            i = skip_string(source, i)
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return None


def catch_bodies(source: str) -> list[str]:
    bodies: list[str] = []
    i = 0
    while True:
        match = re.search(r"\bcatch\b", source[i:])
        if not match:
            break
        start = i + match.end()
        brace = source.find("{", start)
        if brace < 0:
            break
        close = match_brace(source, brace)
        if close is None:
            break
        bodies.append(source[brace : close + 1])
        i = close + 1
    return bodies


def struct_body(source: str, name: str) -> str:
    match = re.search(rf"\bstruct\s+{name}\b[^{{]*\{{", source)
    if not match:
        return ""
    open_idx = match.end() - 1
    close = match_brace(source, open_idx)
    if close is None:
        return ""
    return source[open_idx : close + 1]


def property_names(body: str) -> list[str]:
    return re.findall(r"\b(?:let|var)\s+([A-Za-z_]\w*)\b", body)


def swift_text(root: Path) -> list[tuple[str, str]]:
    return [(rel(root, path), read_text(path)) for path in swift_files(root)]


def service_text(root: Path, relative: str) -> str | None:
    path = root / relative
    if not path.is_file():
        return None
    return read_text(path)


def is_ignored(root: Path, pathname: str) -> bool:
    result = subprocess.run(
        ["git", "check-ignore", "-q", "--no-index", "--", pathname],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode in (0, 1):
        return result.returncode == 0
    detail = (result.stderr or result.stdout or "git check-ignore failed").strip()
    raise RuntimeError(detail)


def heading_slugs(readme: str) -> set[str]:
    slugs: set[str] = set()
    for match in re.finditer(r"^#{1,6}\s+(.+?)\s*$", readme, re.M):
        text = match.group(1).lower()
        text = re.sub(r"[^\w\s-]", "", text)
        text = re.sub(r"\s+", "-", text.strip())
        slugs.add(text)
    return slugs


def airport_codes(source: str) -> list[str]:
    return re.findall(r'\bcode:\s*"([^"]*)"', source)


def readme_airport_codes(readme: str) -> list[str]:
    section = re.search(r"^## airports\s*$(.*?)(?=^## |\Z)", readme, re.M | re.S)
    if not section:
        return []
    codes: list[str] = []
    for match in re.finditer(r"^\|\s*([^|\s]+)\s*\|", section.group(1), re.M):
        cell = match.group(1)
        if re.fullmatch(r"[A-Za-z]{3}", cell):
            codes.append(cell)
    return codes


def search_radii(source: str) -> list[str]:
    found = re.findall(r"static\s+let\s+searchRadius\s*=\s*Miles\(\s*([0-9.]+)\s*\)", source)
    normalized: list[str] = []
    for raw in found:
        value = float(raw)
        if value == int(value):
            normalized.append(str(int(value)))
        else:
            normalized.append(raw)
    return normalized


def mile_mentioned(readme: str, number: str) -> bool:
    return re.search(rf"\b{re.escape(number)}(?:\.0+)?[\s-]*miles?\b", readme, re.I) is not None


# --- rules -----------------------------------------------------------------


def magic_mile_constant(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    for path, text in swift_text(root):
        if "1609" in text:
            violations.append(
                Violation(
                    "magic_mile_constant",
                    path,
                    "hand-rolled meters-per-mile factor; convert with Miles",
                )
            )
    return violations


def legacy_distance_api(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    for path, text in swift_text(root):
        for name in LEGACY_DISTANCE_NAMES:
            if re.search(rf"\b{name}\b", text):
                violations.append(
                    Violation(
                        "legacy_distance_api",
                        path,
                        f"legacy distance API `{name}`; use Miles and searchRadius",
                    )
                )
    return violations


def duplicate_format(root: Path, rule: str, token: str, what: str) -> list[Violation]:
    hits: list[str] = []
    for path, text in swift_text(root):
        hits.extend(path for _ in re.finditer(re.escape(token), text))
    if len(hits) == 1:
        return []
    where = ", ".join(hits) if hits else "nowhere"
    return [
        Violation(
            rule,
            hits[0] if hits else "LayoverBrain",
            f"{what} must be defined once (found {len(hits)}: {where})",
        )
    ]


def duplicate_coordinate_format(root: Path) -> list[Violation]:
    return duplicate_format(
        root,
        "duplicate_coordinate_format",
        '"%.4f"',
        "coordinate rounding format",
    )


def duplicate_distance_format(root: Path) -> list[Violation]:
    return duplicate_format(
        root,
        "duplicate_distance_format",
        '"%.1f mi"',
        "mile display format",
    )


def parallel_highlight_storage(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    pattern = re.compile(r"\bvar\s+(attractions|foodDrink|parks)\b")
    for path, text in swift_text(root):
        if pattern.search(text):
            violations.append(
                Violation(
                    "parallel_highlight_storage",
                    path,
                    "category results are stored as parallel properties; key them by PlaceCategory",
                )
            )
    return violations


def category_search_not_exhaustive(root: Path) -> list[Violation]:
    text = service_text(root, PLACES_SERVICE)
    if text is None:
        return [
            Violation(
                "category_search_not_exhaustive",
                PLACES_SERVICE,
                "PlacesService is missing, so category search cannot follow PlaceCategory.allCases",
            )
        ]
    problems: list[str] = []
    if "for category in PlaceCategory.allCases" not in text:
        problems.append("search does not iterate PlaceCategory.allCases")
    if "searchCategory(category" not in text:
        problems.append("search does not call searchCategory(category)")
    if "searchCategory(." in text:
        problems.append("searchCategory is called with a hardcoded category")
    return [
        Violation("category_search_not_exhaustive", PLACES_SERVICE, problem)
        for problem in problems
    ]


def swallowed_search_error(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    for path, text in swift_text(root):
        for body in catch_bodies(text):
            if ".failed" not in body:
                violations.append(
                    Violation(
                        "swallowed_search_error",
                        path,
                        "catch block does not record .failed, so an error looks like an empty result",
                    )
                )
    return violations


def dropped_failure_message(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    bare = re.compile(r"case\s+\.failed\s*:")
    discarded = re.compile(r"case\s+\.failed\s*\(\s*_")
    for path, text in swift_text(root):
        if bare.search(text) or discarded.search(text):
            violations.append(
                Violation(
                    "dropped_failure_message",
                    path,
                    "failure case drops the associated error message",
                )
            )
    return violations


def hardcoded_radius_copy(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    pattern = re.compile(r"\b5(?:\.0+)?\s+miles\b")
    for path, text in swift_text(root):
        if pattern.search(text):
            violations.append(
                Violation(
                    "hardcoded_radius_copy",
                    path,
                    'UI copy hardcodes "5 miles" instead of HotelSearchService.searchRadius',
                )
            )
    return violations


def copied_search_state(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    pattern = re.compile(r"\benum\s+State\b")
    for path, text in swift_text(root):
        if pattern.search(text):
            violations.append(
                Violation(
                    "copied_search_state",
                    path,
                    "search lifecycle was copied into a local enum State; use SearchState",
                )
            )
    return violations


def case_sensitive_airport_lookup(root: Path) -> list[Violation]:
    source = service_text(root, AIRPORT_SWIFT)
    if source is None:
        return [
            Violation(
                "case_sensitive_airport_lookup",
                AIRPORT_SWIFT,
                "Airport.find is missing",
            )
        ]
    match = re.search(r"\bfunc\s+find\b[^{]*\{", source)
    if not match:
        return [
            Violation(
                "case_sensitive_airport_lookup",
                AIRPORT_SWIFT,
                "Airport.find is missing",
            )
        ]
    open_idx = match.end() - 1
    close = match_brace(source, open_idx)
    body = source[open_idx : close + 1] if close is not None else source[open_idx:]
    if ".uppercased()" not in body:
        return [
            Violation(
                "case_sensitive_airport_lookup",
                AIRPORT_SWIFT,
                "Airport.find compares IATA codes without uppercasing them",
            )
        ]
    return []


def unused_private_stored_property(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    header = re.compile(
        r"\b(?:private|fileprivate)\s+(?:struct|class|actor)\s+(\w+)[^{]*\{"
    )
    declaration = re.compile(r"^\s+let\s+([A-Za-z_]\w*)\s*:", re.M)
    for path, text in swift_text(root):
        for match in header.finditer(text):
            open_idx = match.end() - 1
            close = match_brace(text, open_idx)
            if close is None:
                continue
            header_text = match.group(0)
            body = text[open_idx : close + 1]
            if "View" not in header_text:
                continue
            type_name = match.group(1)
            for name in declaration.findall(body):
                if len(re.findall(rf"\b{name}\b", body)) == 1:
                    violations.append(
                        Violation(
                            "unused_private_stored_property",
                            path,
                            f"{type_name}.{name} is stored and never read",
                        )
                    )
    return violations


def gitignore_gaps(root: Path) -> list[Violation]:
    gitignore = root / ".gitignore"
    if not gitignore.is_file():
        return [Violation("gitignore_gaps", ".gitignore", ".gitignore is missing")]
    violations: list[Violation] = []
    try:
        for pathname in MUST_IGNORE:
            if not is_ignored(root, pathname):
                violations.append(
                    Violation(
                        "gitignore_gaps",
                        ".gitignore",
                        f"generated path is not ignored: {pathname}",
                    )
                )
        for pathname in MUST_TRACK:
            if is_ignored(root, pathname):
                violations.append(
                    Violation(
                        "gitignore_gaps",
                        ".gitignore",
                        f"path that should stay tracked is ignored: {pathname}",
                    )
                )
    except RuntimeError as error:
        violations.append(Violation("gitignore_gaps", ".gitignore", str(error)))
    return violations


def random_identity(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    pattern = re.compile(r"\bUUID\s*\(\s*\)")
    for path, text in swift_text(root):
        if pattern.search(text):
            violations.append(
                Violation(
                    "random_identity",
                    path,
                    "UUID() identity changes every init; identity is MapResultKey",
                )
            )
    return violations


def restating_mark_comment(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    pattern = re.compile(r"^\s*//\s*MARK\b", re.M)
    for path, text in swift_text(root):
        if pattern.search(text):
            violations.append(
                Violation(
                    "restating_mark_comment",
                    path,
                    "MARK comment restates the following code; this repo does not use them",
                )
            )
    return violations


def trailing_code_comment(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    for path, text in swift_text(root):
        for line in text.splitlines():
            code, saw_comment = code_and_comment(line)
            if saw_comment and code.strip():
                violations.append(
                    Violation(
                        "trailing_code_comment",
                        path,
                        "trailing comment restates the line; use a doc comment only for a real constraint",
                    )
                )
                break
    return violations


def code_and_comment(line: str) -> tuple[str, bool]:
    pieces: list[str] = []
    i = 0
    n = len(line)
    while i < n:
        if line[i] == '"':
            i = skip_string(line, i)
            continue
        if line[i] == "/" and i + 1 < n and line[i + 1] == "/":
            return "".join(pieces), True
        pieces.append(line[i])
        i += 1
    return "".join(pieces), False


def inlined_search_region(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    for relative in (HOTEL_SERVICE, PLACES_SERVICE):
        text = service_text(root, relative)
        if text is None:
            violations.append(
                Violation(
                    "inlined_search_region",
                    relative,
                    "service is missing, so it cannot use searchRegion",
                )
            )
            continue
        if "MKCoordinateRegion(" in text:
            violations.append(
                Violation(
                    "inlined_search_region",
                    relative,
                    "service builds MKCoordinateRegion itself; use searchRegion",
                )
            )
        if "searchRegion(" not in text:
            violations.append(
                Violation(
                    "inlined_search_region",
                    relative,
                    "service does not call searchRegion",
                )
            )
    return violations


def radius_recheck(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    pattern = re.compile(r"<=\s*Self\.searchRadius\b")
    for relative in (HOTEL_SERVICE, PLACES_SERVICE):
        text = service_text(root, relative)
        if text is None or not pattern.search(text):
            violations.append(
                Violation(
                    "radius_recheck",
                    relative,
                    "MapKit's box is not re-checked with `<= Self.searchRadius`",
                )
            )
    return violations


def radius_not_miles(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    numbers: list[str] = []
    for relative in (HOTEL_SERVICE, PLACES_SERVICE):
        text = service_text(root, relative)
        found = search_radii(text or "")
        if not found:
            violations.append(
                Violation(
                    "radius_not_miles",
                    relative,
                    "searchRadius is not a Miles value",
                )
            )
        numbers.extend(found)
    readme = read_text(root / "README.md")
    for number in numbers:
        if not mile_mentioned(readme, number):
            violations.append(
                Violation(
                    "radius_not_miles",
                    "README.md",
                    f"README does not mention the {number} mile search radius",
                )
            )
    return violations


def marker_tint_shape_style(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    pattern = re.compile(r"\.tint\(\s*\.accentColor\s*\)")
    for path, text in swift_text(root):
        if pattern.search(text):
            violations.append(
                Violation(
                    "marker_tint_shape_style",
                    path,
                    ".tint(.accentColor) does not resolve; use .tint(Color.accentColor)",
                )
            )
    return violations


def invalid_poi_category(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    pattern = re.compile(r"\.lodging\b")
    for path, text in swift_text(root):
        if pattern.search(text):
            violations.append(
                Violation(
                    "invalid_poi_category",
                    path,
                    ".lodging is not an MKPointOfInterestCategory; use .hotel",
                )
            )
    return violations


def faked_mapkit_metric(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    for path, text in swift_text(root):
        for name in ("Hotel", "Place"):
            body = struct_body(text, name)
            for prop in property_names(body):
                if prop.lower() in BANNED_METRIC_NAMES:
                    violations.append(
                        Violation(
                            "faked_mapkit_metric",
                            path,
                            f"{name}.{prop} invents a price, rating, or review MapKit does not provide",
                        )
                    )
    return violations


def hotel_poi_filter(root: Path) -> list[Violation]:
    text = service_text(root, HOTEL_SERVICE)
    required = "MKPointOfInterestFilter(including: [.hotel])"
    if text is None or required not in text:
        return [
            Violation(
                "hotel_poi_filter",
                HOTEL_SERVICE,
                f"hotel search must filter with {required}",
            )
        ]
    return []


def duplicate_airport_code(root: Path) -> list[Violation]:
    source = service_text(root, AIRPORT_SWIFT)
    if source is None:
        return [
            Violation("duplicate_airport_code", AIRPORT_SWIFT, "Airport catalog is missing")
        ]
    codes = airport_codes(source)
    violations: list[Violation] = []
    seen: set[str] = set()
    for code in codes:
        if not re.fullmatch(r"[A-Z]{3}", code):
            violations.append(
                Violation(
                    "duplicate_airport_code",
                    AIRPORT_SWIFT,
                    f"airport code {code!r} is not three uppercase letters",
                )
            )
        if code in seen:
            violations.append(
                Violation(
                    "duplicate_airport_code",
                    AIRPORT_SWIFT,
                    f"airport code {code} is listed more than once",
                )
            )
        seen.add(code)
    return violations


def airport_readme_drift(root: Path) -> list[Violation]:
    source = service_text(root, AIRPORT_SWIFT)
    readme = read_text(root / "README.md")
    swift_codes = airport_codes(source or "")
    doc_codes = readme_airport_codes(readme)
    if swift_codes == doc_codes and swift_codes:
        return []
    return [
        Violation(
            "airport_readme_drift",
            "README.md",
            f"airport table {doc_codes} does not match Airport.all {swift_codes}",
        )
    ]


def broken_readme_link(root: Path) -> list[Violation]:
    readme_path = root / "README.md"
    readme = read_text(readme_path)
    if not readme:
        return [Violation("broken_readme_link", "README.md", "README.md is missing")]
    slugs = heading_slugs(readme)
    violations: list[Violation] = []
    for match in re.finditer(r"\[[^\]]*\]\(([^)]+)\)", readme):
        target = match.group(1).strip()
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        if target.startswith("#"):
            slug = target[1:]
            if slug not in slugs:
                violations.append(
                    Violation(
                        "broken_readme_link",
                        "README.md",
                        f"heading link {target} does not match a heading",
                    )
                )
            continue
        file_part = target.split("#", 1)[0]
        if file_part and not (root / file_part).is_file():
            violations.append(
                Violation(
                    "broken_readme_link",
                    "README.md",
                    f"relative link target does not exist: {file_part}",
                )
            )
    return violations


def project_file_drift(root: Path) -> list[Violation]:
    project = read_text(root / PBXPROJ)
    if not project:
        return [Violation("project_file_drift", PBXPROJ, "Xcode project is missing")]
    on_disk = {path.name for path in swift_files(root)}
    referenced = set(re.findall(r"path = ([^;\s]+\.swift);", project))
    violations: list[Violation] = []
    for name in sorted(on_disk - referenced):
        violations.append(
            Violation(
                "project_file_drift",
                PBXPROJ,
                f"{name} is on disk but not in the Xcode project",
            )
        )
    for name in sorted(referenced - on_disk):
        violations.append(
            Violation(
                "project_file_drift",
                PBXPROJ,
                f"{name} is in the Xcode project but not on disk",
            )
        )
    return violations


RULES = [
    magic_mile_constant,
    legacy_distance_api,
    duplicate_coordinate_format,
    duplicate_distance_format,
    parallel_highlight_storage,
    category_search_not_exhaustive,
    swallowed_search_error,
    dropped_failure_message,
    hardcoded_radius_copy,
    copied_search_state,
    case_sensitive_airport_lookup,
    unused_private_stored_property,
    gitignore_gaps,
    random_identity,
    restating_mark_comment,
    trailing_code_comment,
    inlined_search_region,
    radius_recheck,
    radius_not_miles,
    marker_tint_shape_style,
    invalid_poi_category,
    faked_mapkit_metric,
    hotel_poi_filter,
    duplicate_airport_code,
    airport_readme_drift,
    broken_readme_link,
    project_file_drift,
]


def scan(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    for rule in RULES:
        violations.extend(rule(root))
    return violations


# --- fixtures --------------------------------------------------------------

GOOD_GITIGNORE = """\
DerivedData/
build/
*.hmap
*.ipa
*.dSYM
*.dSYM.zip
.swiftpm/
.build/
.DS_Store
xcuserdata/
*.xcscheme
!default.xcscheme
!**/xcshareddata/xcschemes/*.xcscheme
"""

MILES_SWIFT = '''\
enum Miles {
    var formatted: String { String(format: "%.1f mi", value) }
}
enum MapResultKey {
    static func coordinate(_ value: Double) -> String {
        String(format: "%.4f", value)
    }
}
'''

HOTEL_RADIUS = """\
final class HotelSearchService {
    static let searchRadius = Miles(5)
    func search() {
        request.region = searchRegion(center: airport.coordinate, radius: Self.searchRadius)
        request.pointOfInterestFilter = MKPointOfInterestFilter(including: [.hotel])
        guard hotel.distance <= Self.searchRadius else { continue }
    }
}
"""

PLACES_RADIUS = """\
final class PlacesService {
    static let searchRadius = Miles(3)
    func search() async {
        request.region = searchRegion(center: hotel.coordinate, radius: Self.searchRadius)
        for category in PlaceCategory.allCases {
            group.addTask {
                await self.searchCategory(category, around: hotel)
            }
        }
        guard place.distance <= Self.searchRadius else { continue }
    }
}
"""

README_RADII = """\
# layover brain

## airports

| Code | City |
|------|------|
| ATL | Atlanta |

## features

hotels within 5 miles. the 3-mile places radius.

## getting started
"""

AIRPORT_CATALOG = '''\
struct Airport {
    static func find(_ code: String) -> Airport? {
        let normalized = code.trimmingCharacters(in: .whitespacesAndNewlines).uppercased()
        return all.first { $0.code == normalized }
    }
}
extension Airport {
    static let all: [Airport] = [
        Airport(code: "ATL", name: "Hartsfield-Jackson"),
    ]
}
'''


def fixtures() -> dict[str, tuple[Fixture, Fixture]]:
    """Bad fixture first, good fixture second, keyed by rule function name."""
    return {
        "magic_mile_constant": (
            Fixture({"LayoverBrain/Hotel.swift": "let meters = miles * 1609.34\n"}),
            Fixture({"LayoverBrain/Hotel.swift": "let distance = Miles(meters: meters)\n"}),
        ),
        "legacy_distance_api": (
            Fixture(
                {
                    "LayoverBrain/Hotel.swift": "let distanceMiles: Double\nlet formattedDistance: String { \"\" }\n",
                    "LayoverBrain/Service.swift": "static let searchRadiusMiles = 5.0\n",
                }
            ),
            Fixture({"LayoverBrain/Hotel.swift": "let distance: Miles\n"}),
        ),
        "duplicate_coordinate_format": (
            Fixture(
                {
                    "LayoverBrain/A.swift": 'String(format: "%.4f", latitude)\n',
                    "LayoverBrain/B.swift": 'String(format: "%.4f", longitude)\n',
                }
            ),
            Fixture({"LayoverBrain/SearchSupport.swift": 'String(format: "%.4f", value)\n'}),
        ),
        "duplicate_distance_format": (
            Fixture(
                {
                    "LayoverBrain/Hotel.swift": 'String(format: "%.1f mi", distanceMiles)\n',
                    "LayoverBrain/Place.swift": 'String(format: "%.1f mi", distanceMiles)\n',
                }
            ),
            Fixture({"LayoverBrain/SearchSupport.swift": 'String(format: "%.1f mi", value)\n'}),
        ),
        "parallel_highlight_storage": (
            Fixture(
                {
                    "LayoverBrain/Place.swift": "struct NearbyHighlights {\n    var attractions: [Place] = []\n    var foodDrink: [Place] = []\n    var parks: [Place] = []\n}\n"
                }
            ),
            Fixture(
                {
                    "LayoverBrain/Place.swift": "struct NearbyHighlights {\n    private var placesByCategory: [PlaceCategory: [Place]]\n}\n"
                }
            ),
        ),
        "category_search_not_exhaustive": (
            Fixture(
                {
                    PLACES_SERVICE: "async let attractions = searchCategory(.attractions, around: hotel)\nasync let foodDrink = searchCategory(.foodDrink, around: hotel)\nasync let parks = searchCategory(.parks, around: hotel)\n"
                }
            ),
            Fixture({PLACES_SERVICE: PLACES_RADIUS}),
        ),
        "swallowed_search_error": (
            Fixture(
                {
                    PLACES_SERVICE: "do {\n    let response = try await search.start()\n} catch {\n    return []\n}\n"
                }
            ),
            Fixture(
                {
                    PLACES_SERVICE: "do {\n    let response = try await search.start()\n} catch {\n    return CategorySearch(category: category, outcome: .failed(error.localizedDescription))\n}\n"
                }
            ),
        ),
        "dropped_failure_message": (
            Fixture(
                {
                    "LayoverBrain/HotelDetailView.swift": "switch state {\ncase .failed:\n    Text(\"couldn't load nearby places right now.\")\n}\n"
                }
            ),
            Fixture(
                {
                    "LayoverBrain/HotelDetailView.swift": "switch state {\ncase .failed(let message):\n    Text(message)\n}\n"
                }
            ),
        ),
        "hardcoded_radius_copy": (
            Fixture(
                {
                    "LayoverBrain/HotelListView.swift": 'ContentUnavailableView(\n    "no hotels within 5 miles",\n    systemImage: "bed.double"\n)\n'
                }
            ),
            Fixture(
                {
                    "LayoverBrain/HotelListView.swift": '"no hotels within \\(HotelSearchService.searchRadius.labeled)"\n'
                }
            ),
        ),
        "copied_search_state": (
            Fixture(
                {
                    HOTEL_SERVICE: "enum State: Equatable {\n    case idle\n    case loading\n    case loaded\n    case empty\n    case failed(String)\n}\n",
                    PLACES_SERVICE: "enum State: Equatable {\n    case idle\n    case failed(String)\n}\n",
                }
            ),
            Fixture({"LayoverBrain/SearchSupport.swift": "enum SearchState: Equatable {\n    case idle\n    case failed(String)\n}\n"}),
        ),
        "case_sensitive_airport_lookup": (
            Fixture(
                {
                    AIRPORT_SWIFT: "static func find(_ code: String) -> Airport? {\n    all.first { $0.code == code }\n}\n"
                }
            ),
            Fixture({AIRPORT_SWIFT: AIRPORT_CATALOG}),
        ),
        "unused_private_stored_property": (
            Fixture(
                {
                    "LayoverBrain/HotelListView.swift": "private struct HotelRow: View {\n    let hotel: Hotel\n    let airport: Airport\n\n    var body: some View {\n        Text(hotel.name)\n    }\n}\n"
                }
            ),
            Fixture(
                {
                    "LayoverBrain/HotelListView.swift": "private struct HotelRow: View {\n    let hotel: Hotel\n\n    var body: some View {\n        Text(hotel.name)\n    }\n}\n"
                }
            ),
        ),
        "gitignore_gaps": (
            Fixture({".gitignore": INITIAL_SCAFFOLD_GITIGNORE}, git=True),
            Fixture({".gitignore": GOOD_GITIGNORE}, git=True),
        ),
        "random_identity": (
            Fixture({"LayoverBrain/Hotel.swift": "struct Hotel {\n    let id = UUID()\n}\n"}),
            Fixture(
                {
                    "LayoverBrain/Hotel.swift": "struct Hotel {\n    var id: String { MapResultKey.make(name: name, latitude: latitude, longitude: longitude) }\n}\n"
                }
            ),
        ),
        "restating_mark_comment": (
            Fixture(
                {
                    "LayoverBrain/HotelDetailView.swift": "// MARK: - Hotel info\n// MARK: - Map\n// MARK: - Nearby highlights\n"
                }
            ),
            Fixture({"LayoverBrain/HotelDetailView.swift": "var body: some View { Text(hotel.name) }\n"}),
        ),
        "trailing_code_comment": (
            Fixture(
                {
                    "LayoverBrain/Airport.swift": 'let code: String          // IATA e.g. "ORD"\nlet hasConnectedTerminals: Bool  // can walk airside between terminals\n'
                }
            ),
            Fixture(
                {
                    "LayoverBrain/Airport.swift": "/// True when a passenger can walk between terminals without leaving security.\nlet hasConnectedTerminals: Bool\n"
                }
            ),
        ),
        "inlined_search_region": (
            Fixture(
                {
                    HOTEL_SERVICE: "let region = MKCoordinateRegion(\n    center: airport.coordinate,\n    latitudinalMeters: meters * 2,\n    longitudinalMeters: meters * 2\n)\n",
                    PLACES_SERVICE: "let region = MKCoordinateRegion(\n    center: hotel.coordinate,\n    latitudinalMeters: meters * 2,\n    longitudinalMeters: meters * 2\n)\n",
                }
            ),
            Fixture({HOTEL_SERVICE: HOTEL_RADIUS, PLACES_SERVICE: PLACES_RADIUS}),
        ),
        "radius_recheck": (
            Fixture(
                {
                    HOTEL_SERVICE: "guard hotel.distanceMiles <= Self.searchRadiusMiles else { continue }\n",
                    PLACES_SERVICE: "guard place.distanceMiles <= Self.searchRadiusMiles else { continue }\n",
                }
            ),
            Fixture({HOTEL_SERVICE: HOTEL_RADIUS, PLACES_SERVICE: PLACES_RADIUS}),
        ),
        "radius_not_miles": (
            Fixture(
                {
                    HOTEL_SERVICE: "static let searchRadiusMiles = 5.0\n",
                    PLACES_SERVICE: "static let searchRadiusMiles = 3.0\n",
                    "README.md": README_RADII,
                }
            ),
            Fixture(
                {
                    HOTEL_SERVICE: HOTEL_RADIUS,
                    PLACES_SERVICE: PLACES_RADIUS,
                    "README.md": README_RADII,
                }
            ),
        ),
        "marker_tint_shape_style": (
            # c6bb5cd: Marker.tint takes a ShapeStyle, and accentColor is not one.
            Fixture(
                {
                    "LayoverBrain/HotelMapView.swift": "Marker(hotel.name, systemImage: \"bed.double.fill\", coordinate: hotel.coordinate)\n    .tint(.accentColor)\n"
                }
            ),
            Fixture(
                {
                    "LayoverBrain/HotelMapView.swift": "Marker(hotel.name, systemImage: \"bed.double.fill\", coordinate: hotel.coordinate)\n    .tint(Color.accentColor)\n"
                }
            ),
        ),
        "invalid_poi_category": (
            # f2a6355: MKPointOfInterestCategory has .hotel, not .lodging.
            Fixture(
                {
                    HOTEL_SERVICE: "request.pointOfInterestFilter = MKPointOfInterestFilter(including: [.lodging])\n"
                }
            ),
            Fixture({HOTEL_SERVICE: HOTEL_RADIUS}),
        ),
        "faked_mapkit_metric": (
            Fixture(
                {
                    "LayoverBrain/Hotel.swift": "struct Hotel: Identifiable {\n    let price: Double\n    let starRating: Int\n    let reviewCount: Int\n}\n"
                }
            ),
            Fixture(
                {
                    "LayoverBrain/Hotel.swift": "struct Hotel: Identifiable {\n    let name: String\n    let distance: Miles\n}\n"
                }
            ),
        ),
        "hotel_poi_filter": (
            Fixture(
                {
                    HOTEL_SERVICE: "request.pointOfInterestFilter = MKPointOfInterestFilter(including: [.lodging])\n"
                }
            ),
            Fixture({HOTEL_SERVICE: HOTEL_RADIUS}),
        ),
        "duplicate_airport_code": (
            Fixture(
                {
                    AIRPORT_SWIFT: 'Airport(code: "ATL", name: "A"),\nAirport(code: "ATL", name: "B"),\nAirport(code: "lax", name: "C"),\n'
                }
            ),
            Fixture({AIRPORT_SWIFT: AIRPORT_CATALOG}),
        ),
        "airport_readme_drift": (
            Fixture(
                {
                    AIRPORT_SWIFT: 'Airport(code: "ATL", name: "A"),\n',
                    "README.md": "| Code | City |\n|------|------|\n| ORD | Chicago |\n",
                }
            ),
            Fixture({AIRPORT_SWIFT: AIRPORT_CATALOG, "README.md": README_RADII}),
        ),
        "broken_readme_link": (
            Fixture(
                {
                    "README.md": "# Title\n\n## airports\n\n[missing](docs/no-such.svg)\n[nope](#not-a-heading)\n"
                }
            ),
            Fixture({"README.md": "# Title\n\n## airports\n\n[airports](#airports)\n", "docs/assets/badges/pill-swift.svg": "<svg/>\n"}),
        ),
        "project_file_drift": (
            Fixture(
                {
                    "LayoverBrain/Orphan.swift": "struct Orphan {}\n",
                    PBXPROJ: "path = Missing.swift;\npath = Kept.swift;\n",
                    "LayoverBrain/Kept.swift": "struct Kept {}\n",
                }
            ),
            Fixture(
                {
                    "LayoverBrain/Kept.swift": "struct Kept {}\n",
                    PBXPROJ: "path = Kept.swift;\n",
                }
            ),
        ),
    }


def materialize(fixture: Fixture) -> tuple[tempfile.TemporaryDirectory[str], Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for relative, content in fixture.files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    if fixture.git:
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    return tmp, root


def self_test() -> int:
    by_name = fixtures()
    rule_names = [rule.__name__ for rule in RULES]
    missing = [name for name in rule_names if name not in by_name]
    extra = [name for name in by_name if name not in rule_names]
    if missing or extra:
        print("self-test fixture table does not match RULES")
        for name in missing:
            print(f"  missing fixture: {name}")
        for name in extra:
            print(f"  extra fixture: {name}")
        return 1

    failed = False
    for rule in RULES:
        bad, good = by_name[rule.__name__]
        for label, fixture, expect_hit in (
            ("bad", bad, True),
            ("good", good, False),
        ):
            tmp, root = materialize(fixture)
            try:
                hits = [item for item in rule(root) if item.rule == rule.__name__]
            finally:
                tmp.cleanup()
            caught = bool(hits)
            if caught != expect_hit:
                failed = True
                wanted = "catch" if expect_hit else "accept"
                print(f"FAIL {rule.__name__}: {label} fixture was not {wanted}ed")
                for item in hits:
                    print(f"    {item.path}: {item.message}")
            else:
                print(f"ok   {rule.__name__}: {label} fixture")
    if failed:
        print("self-test failed")
        return 1
    print(f"self-test passed ({len(RULES)} rules)")
    return 0


def print_violations(violations: list[Violation]) -> None:
    for item in violations:
        print(f"{item.rule}: {item.path}: {item.message}")
    rules = sorted({item.rule for item in violations})
    print(f"{len(violations)} violation(s) across {len(rules)} rule(s): {', '.join(rules)}")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Fail the build when a pulled weed grows back.")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repo root to scan")
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="replay historical mistakes and require each rule to catch them",
    )
    parser.add_argument("--rule", help="run a single rule name")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()

    root = args.root.resolve()
    rules = RULES
    if args.rule:
        rules = [rule for rule in RULES if rule.__name__ == args.rule]
        if not rules:
            print(f"unknown rule {args.rule}", file=sys.stderr)
            return 2
    violations: list[Violation] = []
    for rule in rules:
        violations.extend(rule(root))
    if not violations:
        print(f"garden check passed ({len(rules)} rules) at {root}")
        return 0
    print_violations(violations)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
