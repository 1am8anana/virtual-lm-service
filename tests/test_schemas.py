from service_builder import schemas

TICKET_SCHEMA = {
    "type": "object",
    "properties": {
        "subject": {"type": "string"},
        "body": {"type": "string"},
        "priority": {"type": "string", "enum": ["low", "medium", "high"]},
        "attempts": {"type": "integer"},
        "customer": {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
            "additionalProperties": False,
        },
    },
    "required": ["subject", "body"],
    "additionalProperties": False,
}


def test_a_value_that_fits_has_no_problems():
    assert schemas.problems({"subject": "Hello", "body": "World"}, TICKET_SCHEMA) == []


def test_every_missing_field_is_named_once():
    assert schemas.problems({}, TICKET_SCHEMA) == ["`subject` is missing", "`body` is missing"]


def test_a_field_that_is_not_in_the_schema_is_named():
    found = schemas.problems({"subject": "a", "body": "b", "Colour": "red"}, TICKET_SCHEMA)
    assert found == ["`Colour` is not one of the fields"]


def test_a_wrong_type_is_said_in_plain_words():
    found = schemas.problems({"subject": 5, "body": "b", "attempts": "three"}, TICKET_SCHEMA)
    assert "`subject` must be text" in found
    assert "`attempts` must be a whole number" in found


def test_a_wrong_choice_lists_the_choices():
    found = schemas.problems({"subject": "a", "body": "b", "priority": "urgent"}, TICKET_SCHEMA)
    assert found == ["`priority` must be one of: low, medium, high"]


def test_a_field_inside_a_group_is_named_with_its_group():
    found = schemas.problems({"subject": "a", "body": "b", "customer": {}}, TICKET_SCHEMA)
    assert found == ["`customer.name` is missing"]


def test_a_value_that_is_not_an_object_is_a_problem():
    assert schemas.problems("just text", TICKET_SCHEMA) == ["The value must be a group of fields"]


def test_any_other_rule_is_given_in_the_words_of_the_schema():
    schema = {"type": "object", "properties": {"code": {"type": "string", "maxLength": 3}}}
    assert schemas.problems({"code": "ABCDE"}, schema) == ["`code`: 'ABCDE' is too long"]


def test_the_fields_of_a_schema_are_put_in_the_order_of_a_list():
    schema = {"type": "object", "properties": {"a": {}, "b": {}, "c": {}}, "required": ["c"]}
    ordered = schemas.in_this_order(schema, ["c", "a", "x"])
    assert list(ordered["properties"]) == ["c", "a", "b"]
    assert list(ordered) == ["type", "properties", "required"]
    assert ordered == schema
    assert schemas.order_of(ordered) == ["c", "a", "b"]


def test_a_schema_with_no_list_or_no_fields_is_left_as_it_is():
    schema = {"type": "object", "properties": {"b": {}, "a": {}}}
    assert schemas.in_this_order(schema, None) is schema
    assert schemas.in_this_order({"type": "object"}, ["a"]) == {"type": "object"}
    assert schemas.order_of({"type": "object"}) == []
