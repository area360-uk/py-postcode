import json
from pathlib import Path

import pytest

import postcode

DATA_DIRECTORY = Path(__file__).parent / "data"


def load_tests(filename: str) -> list[dict[str, object]]:
    with (DATA_DIRECTORY / filename).open(encoding="utf-8") as fixture:
        return json.load(fixture)["tests"]


@pytest.mark.parametrize("case", load_tests("validation.json"))
def test_validation_fixtures(case: dict[str, object]) -> None:
    base = str(case["base"])
    expected = bool(case["expected"])
    assert postcode.is_valid(base) is expected
    assert postcode.parse(base).valid is expected


@pytest.mark.parametrize(
    ("fixture", "function", "attribute"),
    [
        ("normalisation.json", postcode.to_normalised, "postcode"),
        ("incodes.json", postcode.to_incode, "incode"),
        ("outcodes.json", postcode.to_outcode, "outcode"),
        ("areas.json", postcode.to_area, "area"),
        ("districts.json", postcode.to_district, "district"),
        ("sub-districts.json", postcode.to_sub_district, "sub_district"),
        ("sectors.json", postcode.to_sector, "sector"),
        ("units.json", postcode.to_unit, "unit"),
    ],
)
def test_component_fixtures(
    fixture: str,
    function: object,
    attribute: str,
) -> None:
    for case in load_tests(fixture):
        base = str(case["base"])
        expected = case["expected"]
        assert callable(function)
        assert function(base) == expected
        assert getattr(postcode.parse(base), attribute) == expected


@pytest.mark.parametrize(
    "function",
    [
        postcode.to_normalised,
        postcode.to_incode,
        postcode.to_outcode,
        postcode.to_area,
        postcode.to_district,
        postcode.to_sub_district,
        postcode.to_sector,
        postcode.to_unit,
    ],
)
def test_component_functions_return_none_for_invalid_postcode(function: object) -> None:
    assert callable(function)
    assert function("Definitely bogus") is None


def test_valid_outcode() -> None:
    for case in load_tests("outcodes.json"):
        assert postcode.valid_outcode(str(case["expected"]))

    for invalid in ("BOGUS", "Hello there", "12345"):
        assert not postcode.valid_outcode(invalid)


def test_validation_matches_javascript_whitespace_and_ascii_rules() -> None:
    assert postcode.is_valid("SW1A\N{NO-BREAK SPACE}2AA")
    assert not postcode.is_valid("\N{KELVIN SIGN}W1A 2AA")
    assert not postcode.is_valid("\N{LATIN SMALL LETTER LONG S}W1A 2AA")


def test_parse_valid_postcode() -> None:
    result = postcode.parse("Sw1A     2aa")

    assert isinstance(result, postcode.ValidPostcode)
    assert result == postcode.ValidPostcode(
        valid=True,
        postcode="SW1A 2AA",
        incode="2AA",
        outcode="SW1A",
        area="SW",
        district="SW1",
        sub_district="SW1A",
        sector="SW1A 2",
        unit="AA",
    )
    assert result.subDistrict == "SW1A"
    assert result["subDistrict"] == "SW1A"
    assert result["outcode"] == "SW1A"
    assert result.as_dict() == {
        "valid": True,
        "postcode": "SW1A 2AA",
        "incode": "2AA",
        "outcode": "SW1A",
        "area": "SW",
        "district": "SW1",
        "sub_district": "SW1A",
        "sector": "SW1A 2",
        "unit": "AA",
    }
    assert result.as_dict(camel_case=True)["subDistrict"] == "SW1A"


def test_parse_invalid_postcode_returns_fresh_result() -> None:
    first = postcode.parse("foo")
    second = postcode.parse("bar")

    assert isinstance(first, postcode.InvalidPostcode)
    assert first == postcode.InvalidPostcode()
    assert first is not second
    assert first.subDistrict is None
    assert first["postcode"] is None
    assert first.as_dict(camel_case=True)["subDistrict"] is None


def test_result_dictionary_access_rejects_unknown_key() -> None:
    with pytest.raises(KeyError, match="missing"):
        _ = postcode.parse("SW1A 2AA")["missing"]

    with pytest.raises(KeyError, match="missing"):
        _ = postcode.replace("SW1A 2AA")["missing"]


def test_match_returns_postcodes_in_original_form() -> None:
    corpus = (
        "SW1A2Aa is the residence of the Prime Minister. SW1a 2AB is the "
        "residence of her no.2. SW1A   1AA is another address. The SW1A "
        "outcode is not a complete postcode."
    )

    matches = postcode.match(corpus)
    assert matches == ["SW1A2Aa", "SW1a 2AB", "SW1A   1AA"]
    assert [postcode.to_normalised(value) for value in matches] == [
        "SW1A 2AA",
        "SW1A 2AB",
        "SW1A 1AA",
    ]
    assert postcode.match("SW1 NW1 E1 E2") == []


def test_replace_returns_matches_and_replaced_text() -> None:
    corpus = "One address is SW1A2Aa and another is SW1a 2AB."

    removed = postcode.replace(corpus)
    assert removed.match == ["SW1A2Aa", "SW1a 2AB"]
    assert removed.result == "One address is  and another is ."
    assert removed["result"] == removed.result

    replaced = postcode.replace(corpus, "POSTCODE")
    assert replaced.match == ["SW1A2Aa", "SW1a 2AB"]
    assert replaced.result == "One address is POSTCODE and another is POSTCODE."

    unchanged = postcode.replace("SW1 NW1 E1 E2")
    assert unchanged.match == []
    assert unchanged.result == "SW1 NW1 E1 E2"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (" SW1A 2AA ", "SW1A 2AA"),
        (" Sw1A 2aa ", "SW1A 2AA"),
        (" Sw1A2aa ", "SW1A 2AA"),
        (" Sw1A  2aa ", "SW1A 2AA"),
        (" 1A2aa ", " 1A2aa "),
        ("01 OAA", "O1 0AA"),
        ("SO OAA", "S0 0AA"),
        ("0W1 OAA", "OW1 0AA"),
        ("S01 OAA", "S01 0AA"),
        ("SO1 OAA", "SO1 0AA"),
        ("SWO OAA", "SWO 0AA"),
        ("SW0 OAA", "SW0 0AA"),
        ("0W1A OAA", "OW1A 0AA"),
        ("S01A OAA", "SO1A 0AA"),
        ("SWOA OAA", "SW0A 0AA"),
        ("SW10 OAA", "SW10 0AA"),
        ("SW1O OAA", "SW1O 0AA"),
        ("SW1A OAA", "SW1A 0AA"),
        ("SW1A 20A", "SW1A 2OA"),
        ("SW1A 2A0", "SW1A 2AO"),
        ("SWIA 2AA", "SW1A 2AA"),
        ("1W1A 2AA", "IW1A 2AA"),
    ],
)
def test_fix(value: str, expected: str) -> None:
    assert postcode.fix(value) == expected


def test_javascript_migration_aliases() -> None:
    aliases = {
        postcode.isValid: postcode.is_valid,
        postcode.validOutcode: postcode.valid_outcode,
        postcode.toNormalised: postcode.to_normalised,
        postcode.toOutcode: postcode.to_outcode,
        postcode.toIncode: postcode.to_incode,
        postcode.toArea: postcode.to_area,
        postcode.toDistrict: postcode.to_district,
        postcode.toSubDistrict: postcode.to_sub_district,
        postcode.toSector: postcode.to_sector,
        postcode.toUnit: postcode.to_unit,
    }
    assert all(alias is canonical for alias, canonical in aliases.items())


def test_exported_regular_expressions() -> None:
    assert postcode.POSTCODE_REGEX.match("SW1A 2AA")
    assert postcode.POSTCODE_CORPUS_REGEX.search("Address: SW1A 2AA")
    assert postcode.OUTCODE_REGEX.match("SW1A")
    assert postcode.INCODE_REGEX.search("2AA")
    assert postcode.AREA_REGEX.search("SW1A")
    assert postcode.DISTRICT_SPLIT_REGEX.match("SW1A")
    assert postcode.UNIT_REGEX.search("2AA")
    assert postcode.FIXABLE_REGEX.match("SW1A 2A0")
