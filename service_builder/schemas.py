from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError, ValidationError

TYPE_IN_WORDS = {
    "string": "text",
    "integer": "a whole number",
    "number": "a number",
    "boolean": "true or false",
    "array": "a list",
    "object": "a group of fields",
    "null": "empty",
}


def field_name(error: ValidationError, last_part: str = "") -> str:
    parts = [str(part) for part in error.absolute_path]
    if last_part:
        parts.append(last_part)
    return ".".join(parts)


def named(error: ValidationError) -> str:
    name = field_name(error)
    if name:
        return f"`{name}`"
    return "The value"


def in_plain_words(error: ValidationError) -> list[str]:
    if error.validator == "required":
        missing = [name for name in error.validator_value if name not in error.instance]
        return [f"`{field_name(error, name)}` is missing" for name in missing]
    if error.validator == "additionalProperties":
        known = error.schema.get("properties", {})
        extra = [name for name in error.instance if name not in known]
        return [f"`{field_name(error, name)}` is not one of the fields" for name in extra]
    if error.validator == "type" and error.validator_value in TYPE_IN_WORDS:
        return [f"{named(error)} must be {TYPE_IN_WORDS[error.validator_value]}"]
    if error.validator == "enum":
        choices = ", ".join(str(choice) for choice in error.validator_value)
        return [f"{named(error)} must be one of: {choices}"]
    return [f"{named(error)}: {error.message}"]


def problem_with_a_schema(schema: object) -> str | None:
    if not isinstance(schema, dict):
        return "it is not a JSON object"
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as error:
        return f"it is not a valid JSON Schema: {error.message}"
    if schema.get("type") != "object":
        return "its type is not object"
    return None


def count_fields(schema: dict) -> int:
    return len(schema.get("properties", {}))


def problems(value: object, schema: dict) -> list[str]:
    found = []
    for error in Draft202012Validator(schema).iter_errors(value):
        for sentence in in_plain_words(error):
            if sentence not in found:
                found.append(sentence)
    return found
