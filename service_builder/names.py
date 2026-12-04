import re

NAME = re.compile(r"^[a-z0-9-]+@[a-z0-9-]+\.(0|[1-9][0-9]*)\.[0-9]$")
TASK_OR_PROJECT = re.compile(r"^[a-z0-9-]+$")
VERSION = re.compile(r"^(0|[1-9][0-9]*)\.[0-9]$")

TEMPLATE = "task@project.version, such as invoice-extract@finance.1.0"
TASK_AND_PROJECT_RULE = "may only have lowercase letters, digits and hyphens"
VERSION_RULE = "is a whole number, a point and exactly one digit, such as 1.0"


def fits(name: str) -> bool:
    return NAME.fullmatch(name) is not None


def split_project_and_version(rest: str) -> tuple[str, str]:
    pieces = rest.split(".")
    if len(pieces) >= 3:
        return ".".join(pieces[:-2]), ".".join(pieces[-2:])
    if len(pieces) == 2:
        return pieces[0], pieces[1]
    return rest, ""


def next_free_version(name: str, taken: set[str]) -> str:
    task_and_project, whole_number, _ = name.rsplit(".", 2)
    whole_number = int(whole_number) + 1
    while f"{task_and_project}.{whole_number}.0" in taken:
        whole_number += 1
    return f"{task_and_project}.{whole_number}.0"


def what_is_wrong(name: str) -> str | None:
    if fits(name):
        return None
    if name.count("@") != 1:
        return f"A name needs exactly one @, between the task and the project: {TEMPLATE}."
    task, rest = name.split("@")
    project, version = split_project_and_version(rest)
    if not TASK_OR_PROJECT.fullmatch(task):
        return f"The task, `{task}`, does not fit. A task {TASK_AND_PROJECT_RULE}."
    if not TASK_OR_PROJECT.fullmatch(project):
        return f"The project, `{project}`, does not fit. A project {TASK_AND_PROJECT_RULE}."
    if version == "":
        return f"The version is missing. A version {VERSION_RULE}."
    if not VERSION.fullmatch(version):
        return f"The version, `{version}`, does not fit. A version {VERSION_RULE}."
    return f"The name does not fit the template {TEMPLATE}."
