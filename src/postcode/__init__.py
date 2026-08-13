"""Validate, parse, format, and search UK postcodes.

This package is a Python port of ``postcode-js``.  Validation intentionally
checks the shape of a postcode, not whether the postcode currently exists.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

__version__ = "1.0.0"

DISTRICT_SPLIT_REGEX = re.compile(
    r"^([A-Za-z]{1,2}[0-9])([A-Za-z])$"
)
UNIT_REGEX = re.compile(r"[A-Za-z]{2}$")
INCODE_REGEX = re.compile(r"[0-9][A-Za-z]{2}$")
OUTCODE_REGEX = re.compile(r"^[A-Za-z]{1,2}[0-9][A-Za-z0-9]?$")
POSTCODE_REGEX = re.compile(
    r"^[A-Za-z]{1,2}[0-9][A-Za-z0-9]?\s*[0-9][A-Za-z]{2}$"
)
POSTCODE_CORPUS_REGEX = re.compile(
    r"[A-Za-z]{1,2}[0-9][A-Za-z0-9]?\s*[0-9][A-Za-z]{2}"
)
AREA_REGEX = re.compile(r"^[A-Za-z]{1,2}")
FIXABLE_REGEX = re.compile(
    r"^\s*[A-Za-z01]{1,2}[0-9OoIi][A-Za-z0-9]?"
    r"\s*[0-9OoIi][A-Za-z01]{2}\s*$"
)

SPACE_REGEX = re.compile(r"\s+")


class _PostcodeResult:
    """Shared conveniences for parsed postcode result objects."""

    valid: bool
    postcode: str | None
    incode: str | None
    outcode: str | None
    area: str | None
    district: str | None
    sub_district: str | None
    sector: str | None
    unit: str | None

    @property
    def subDistrict(self) -> str | None:  # noqa: N802
        """JavaScript-compatible alias for :attr:`sub_district`."""

        return self.sub_district

    def __getitem__(self, key: str) -> object:
        """Allow dictionary-style access, as with the JavaScript result object."""

        if key == "subDistrict":
            key = "sub_district"
        try:
            return getattr(self, key)
        except AttributeError as error:
            raise KeyError(key) from error

    def as_dict(self, *, camel_case: bool = False) -> dict[str, object]:
        """Return the parsed result as a dictionary."""

        result: dict[str, object] = {
            "valid": self.valid,
            "postcode": self.postcode,
            "incode": self.incode,
            "outcode": self.outcode,
            "area": self.area,
            "district": self.district,
            "sub_district": self.sub_district,
            "sector": self.sector,
            "unit": self.unit,
        }
        if camel_case:
            result["subDistrict"] = result.pop("sub_district")
        return result


@dataclass(frozen=True)
class ValidPostcode(_PostcodeResult):
    """The normalised components of a valid-looking postcode."""

    valid: Literal[True]
    postcode: str
    incode: str
    outcode: str
    area: str
    district: str
    sub_district: str | None
    sector: str
    unit: str


@dataclass(frozen=True)
class InvalidPostcode(_PostcodeResult):
    """The result returned when a postcode does not have a valid shape."""

    valid: Literal[False] = False
    postcode: None = None
    incode: None = None
    outcode: None = None
    area: None = None
    district: None = None
    sub_district: None = None
    sector: None = None
    unit: None = None


@dataclass(frozen=True)
class ReplaceResult:
    """Postcodes found in a corpus and the text after replacement."""

    match: list[str]
    result: str

    def __getitem__(self, key: str) -> object:
        try:
            return getattr(self, key)
        except AttributeError as error:
            raise KeyError(key) from error


ParsedPostcode = ValidPostcode | InvalidPostcode


def _sanitize(value: str) -> str:
    """Remove whitespace and uppercase a string."""

    return SPACE_REGEX.sub("", value).upper()


def is_valid(postcode: str) -> bool:
    """Return whether *postcode* conforms to a supported UK postcode shape."""

    return POSTCODE_REGEX.match(postcode) is not None


def valid_outcode(outcode: str) -> bool:
    """Return whether *outcode* has a valid outward-code shape."""

    return OUTCODE_REGEX.match(outcode) is not None


def to_normalised(postcode: str) -> str | None:
    """Return an uppercase, correctly spaced postcode, or ``None`` if invalid."""

    outcode = to_outcode(postcode)
    if outcode is None:
        return None
    incode = to_incode(postcode)
    assert incode is not None
    return f"{outcode} {incode}"


def to_outcode(postcode: str) -> str | None:
    """Return the correctly formatted outward code, or ``None`` if invalid."""

    if not is_valid(postcode):
        return None
    return INCODE_REGEX.sub("", _sanitize(postcode))


def to_incode(postcode: str) -> str | None:
    """Return the correctly formatted inward code, or ``None`` if invalid."""

    if not is_valid(postcode):
        return None
    match_result = INCODE_REGEX.search(_sanitize(postcode))
    assert match_result is not None
    return match_result.group(0)


def to_area(postcode: str) -> str | None:
    """Return the postcode area, or ``None`` if invalid."""

    if not is_valid(postcode):
        return None
    match_result = AREA_REGEX.search(_sanitize(postcode))
    assert match_result is not None
    return match_result.group(0)


def to_sector(postcode: str) -> str | None:
    """Return the postcode sector, or ``None`` if invalid."""

    outcode = to_outcode(postcode)
    incode = to_incode(postcode)
    if outcode is None or incode is None:
        return None
    return f"{outcode} {incode[0]}"


def to_unit(postcode: str) -> str | None:
    """Return the postcode unit, or ``None`` if invalid."""

    if not is_valid(postcode):
        return None
    match_result = UNIT_REGEX.search(_sanitize(postcode))
    assert match_result is not None
    return match_result.group(0)


def to_district(postcode: str) -> str | None:
    """Return the postcode district, or ``None`` if invalid."""

    outcode = to_outcode(postcode)
    if outcode is None:
        return None
    split = DISTRICT_SPLIT_REGEX.match(outcode)
    if split is None:
        return outcode
    return split.group(1)


def to_sub_district(postcode: str) -> str | None:
    """Return the sub-district, or ``None`` if absent or the postcode is invalid."""

    outcode = to_outcode(postcode)
    if outcode is None or DISTRICT_SPLIT_REGEX.match(outcode) is None:
        return None
    return outcode


def parse(postcode: str) -> ParsedPostcode:
    """Parse *postcode* into a typed result containing all postcode components."""

    if not is_valid(postcode):
        return InvalidPostcode()

    normalised = to_normalised(postcode)
    incode = to_incode(postcode)
    outcode = to_outcode(postcode)
    area = to_area(postcode)
    district = to_district(postcode)
    sector = to_sector(postcode)
    unit = to_unit(postcode)

    # The validation above guarantees all of these components are present.
    assert normalised is not None
    assert incode is not None
    assert outcode is not None
    assert area is not None
    assert district is not None
    assert sector is not None
    assert unit is not None

    return ValidPostcode(
        valid=True,
        postcode=normalised,
        incode=incode,
        outcode=outcode,
        area=area,
        district=district,
        sub_district=to_sub_district(postcode),
        sector=sector,
        unit=unit,
    )


def match(corpus: str) -> list[str]:
    """Return postcode-shaped matches from a body of text."""

    return [result.group(0) for result in POSTCODE_CORPUS_REGEX.finditer(corpus)]


def replace(corpus: str, replace_with: str = "") -> ReplaceResult:
    """Replace postcode-shaped text and return both the matches and new corpus."""

    return ReplaceResult(
        match=match(corpus),
        result=POSTCODE_CORPUS_REGEX.sub(replace_with, corpus),
    )


_TO_LETTER = {"0": "O", "1": "I"}
_TO_NUMBER = {"O": "0", "I": "1"}


def _coerce(pattern: str, value: str) -> str:
    output = []
    for index, character in enumerate(value):
        target = pattern[index]
        if target == "N":
            output.append(_TO_NUMBER.get(character, character))
        elif target == "L":
            output.append(_TO_LETTER.get(character, character))
        else:
            output.append(character)
    return "".join(output)


def _coerce_outcode(value: str) -> str:
    patterns = {2: "LN", 3: "L??", 4: "LLN?"}
    return _coerce(patterns[len(value)], value)


def fix(value: str) -> str:
    """Correct common O/0 and I/1 mistakes and normalise obvious postcodes.

    If the input cannot be reliably coerced into a postcode shape, it is
    returned unchanged.
    """

    if FIXABLE_REGEX.match(value) is None:
        return value
    sanitized = _sanitize(value.strip())
    inward = sanitized[-3:]
    return f'{_coerce_outcode(sanitized[:-3])} {_coerce("NLL", inward)}'


# Migration aliases matching the original JavaScript named exports.
isValid = is_valid
validOutcode = valid_outcode
toNormalised = to_normalised
toOutcode = to_outcode
toIncode = to_incode
toArea = to_area
toDistrict = to_district
toSubDistrict = to_sub_district
toSector = to_sector
toUnit = to_unit

__all__ = [
    "AREA_REGEX",
    "DISTRICT_SPLIT_REGEX",
    "FIXABLE_REGEX",
    "INCODE_REGEX",
    "InvalidPostcode",
    "OUTCODE_REGEX",
    "POSTCODE_CORPUS_REGEX",
    "POSTCODE_REGEX",
    "ParsedPostcode",
    "ReplaceResult",
    "UNIT_REGEX",
    "ValidPostcode",
    "fix",
    "isValid",
    "is_valid",
    "match",
    "parse",
    "replace",
    "toArea",
    "toDistrict",
    "toIncode",
    "toNormalised",
    "toOutcode",
    "toSector",
    "toSubDistrict",
    "toUnit",
    "to_area",
    "to_district",
    "to_incode",
    "to_normalised",
    "to_outcode",
    "to_sector",
    "to_sub_district",
    "to_unit",
    "validOutcode",
    "valid_outcode",
]
