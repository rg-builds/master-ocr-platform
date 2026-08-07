"""Schema validation and type coercion."""
from __future__ import annotations

import pytest

from utils.validation import SchemaError, validate_output, validate_schema


class TestContract:
    def test_declared_field_missing_from_output_becomes_null(self):
        schema = {"a": {"type": "string"}, "b": {"type": "string"}}
        data, warnings = validate_output({"a": "found"}, schema)
        assert data == {"a": "found", "b": None}
        assert warnings == []

    def test_undeclared_keys_are_dropped(self):
        schema = {"wanted": {"type": "string"}}
        data, _ = validate_output({"wanted": "yes", "unwanted": "no"}, schema)
        assert data == {"wanted": "yes"}

    def test_empty_schema_passes_data_through_untouched(self):
        model_output = {"whatever": {"the": "model", "chose": [1, 2, 3]}}
        data, warnings = validate_output(model_output, {})
        assert data == model_output
        assert warnings == []

    def test_non_object_output_nulls_every_field_with_a_warning(self):
        data, warnings = validate_output(["not", "an", "object"], {"a": {}, "b": {}})
        assert data == {"a": None, "b": None}
        assert len(warnings) == 1
        assert warnings[0].expected == "object"


class TestNumberCoercion:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("1,26,000", 126000),
            ("126000.50", 126000.5),
            ("\u20b9 45,000", 45000),
            ("$1,200", 1200),
            ("126000/-", 126000),
            ("(2,500)", -2500),
            (1500, 1500),
            (1500.0, 1500.0),
        ],
    )
    def test_numbers_normalize(self, raw, expected):
        data, warnings = validate_output({"amount": raw}, {"amount": {"type": "number"}})
        assert data["amount"] == expected
        assert warnings == []

    def test_integer_truncates(self):
        data, _ = validate_output({"qty": "3.0"}, {"qty": {"type": "integer"}})
        assert data["qty"] == 3
        assert isinstance(data["qty"], int)

    def test_unparseable_number_passes_through_and_warns(self):
        data, warnings = validate_output(
            {"amount": "not a number"}, {"amount": {"type": "number"}}
        )
        assert data["amount"] == "not a number"
        assert len(warnings) == 1
        assert warnings[0].field == "amount"
        assert warnings[0].expected == "number"

    def test_boolean_is_not_silently_read_as_a_number(self):
        data, warnings = validate_output({"amount": True}, {"amount": {"type": "number"}})
        assert data["amount"] is True
        assert len(warnings) == 1


class TestBooleanCoercion:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [("yes", True), ("Y", True), ("true", True), ("1", True),
         ("no", False), ("N", False), ("false", False), ("0", False)],
    )
    def test_boolean_words_normalize(self, raw, expected):
        data, warnings = validate_output({"flag": raw}, {"flag": {"type": "boolean"}})
        assert data["flag"] is expected
        assert warnings == []

    def test_unrecognized_boolean_warns(self):
        data, warnings = validate_output({"flag": "maybe"}, {"flag": {"type": "boolean"}})
        assert data["flag"] == "maybe"
        assert len(warnings) == 1


class TestEnumCoercion:
    def test_exact_match_is_kept(self):
        schema = {"mode": {"type": "enum", "values": ["cash", "upi"]}}
        data, warnings = validate_output({"mode": "upi"}, schema)
        assert data["mode"] == "upi"
        assert warnings == []

    def test_case_mismatch_is_rescued_to_the_declared_casing(self):
        schema = {"mode": {"type": "enum", "values": ["cash", "upi"]}}
        data, warnings = validate_output({"mode": "UPI"}, schema)
        assert data["mode"] == "upi"
        assert warnings == []

    def test_out_of_range_enum_is_nulled_and_warned(self):
        schema = {"mode": {"type": "enum", "values": ["cash", "upi"]}}
        data, warnings = validate_output({"mode": "barter"}, schema)
        assert data["mode"] is None
        assert len(warnings) == 1


class TestNestedStructures:
    def test_object_properties_are_coerced_recursively(self):
        schema = {
            "vendor": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "rating": {"type": "number"},
                    "missing": {"type": "string"},
                },
            }
        }
        data, warnings = validate_output(
            {"vendor": {"name": "Acme", "rating": "4.5", "extra": "dropped"}}, schema
        )
        assert data["vendor"] == {"name": "Acme", "rating": 4.5, "missing": None}
        assert warnings == []

    def test_array_of_objects_is_coerced_per_element(self):
        schema = {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"name": {"type": "string"}, "qty": {"type": "integer"}},
                },
            }
        }
        data, _ = validate_output(
            {"items": [{"name": "A", "qty": "2"}, {"name": "B", "qty": "3"}]}, schema
        )
        assert data["items"] == [{"name": "A", "qty": 2}, {"name": "B", "qty": 3}]

    def test_warning_paths_identify_the_offending_element(self):
        schema = {
            "items": {
                "type": "array",
                "items": {"type": "object", "properties": {"qty": {"type": "integer"}}},
            }
        }
        _, warnings = validate_output({"items": [{"qty": "ok"}, {"qty": "2"}]}, schema)
        assert [w.field for w in warnings] == ["items[0].qty"]

    def test_scalar_where_object_expected_warns(self):
        data, warnings = validate_output(
            {"vendor": "Acme"}, {"vendor": {"type": "object", "properties": {"n": {}}}}
        )
        assert data["vendor"] == "Acme"
        assert warnings[0].expected == "object"


class TestFreeFormTypes:
    def test_unrecognized_type_is_returned_verbatim(self):
        schema = {"table": {"type": "json array of objects with keys name and price"}}
        payload = [{"name": "A", "price": 10}]
        data, warnings = validate_output({"table": payload}, schema)
        assert data["table"] == payload
        assert warnings == []


class TestSchemaValidation:
    def test_valid_schema_passes(self):
        validate_schema({"a": {"type": "string"}, "b": {"type": "number"}})

    def test_enum_without_values_is_rejected(self):
        with pytest.raises(SchemaError, match="non-empty list"):
            validate_schema({"mode": {"type": "enum"}})

    def test_non_object_field_spec_is_rejected(self):
        with pytest.raises(SchemaError, match="must map to an object"):
            validate_schema({"a": "string"})

    def test_non_string_type_is_rejected(self):
        with pytest.raises(SchemaError, match="non-string 'type'"):
            validate_schema({"a": {"type": 5}})

    def test_nested_error_reports_a_dotted_path(self):
        schema = {"vendor": {"type": "object", "properties": {"mode": {"type": "enum"}}}}
        with pytest.raises(SchemaError, match="vendor.mode"):
            validate_schema(schema)

    def test_array_item_properties_are_checked(self):
        schema = {
            "items": {
                "type": "array",
                "items": {"type": "object", "properties": {"mode": {"type": "enum"}}},
            }
        }
        with pytest.raises(SchemaError, match=r"items\[\].mode"):
            validate_schema(schema)

    def test_runaway_nesting_is_rejected(self):
        # Build a schema deeper than the guard allows.
        spec: dict = {"type": "string"}
        for _ in range(20):
            spec = {"type": "object", "properties": {"child": spec}}
        with pytest.raises(SchemaError, match="nests deeper"):
            validate_schema({"root": spec})
