from typing import Annotated

from mcp.server.mcpserver import MCPServer
from pydantic import Field

from service_builder.tools import ServiceName

WhatItDoes = Annotated[
    str,
    Field(
        description=(
            "What the service should do, in your own words. "
            "For example: classify a support ticket by category and priority."
        )
    ),
]

ABOUT_GET_STARTED = (
    "For a first visit: what the Virtual API Service Builder is, which services exist, and what to do first."
)
ABOUT_NEW_SERVICE = (
    "Walks you through a new service one step at a time, from its request and response to its release."
)
ABOUT_CONTINUE_SERVICE = "Shows where a service stands, and what its next step is."

GET_STARTED = (
    "I am new to the Virtual API Service Builder. Please do three things, in plain words. "
    "First, tell me in a few sentences what a virtual API service is, and what I can do with this product. "
    "Second, call list-services and show me the services that exist, each with its status. "
    "Third, give me the usual steps of building a new service, in their order, "
    "each with one sentence on what it is for. "
    "Then ask me whether I want to build a new service or go on with one that exists. "
    "Change nothing yet."
)

NEW_SERVICE = (
    "I want to build a new virtual API service. What it should do: {what_it_does}\n\n"
    "If nothing is written after \"What it should do\", ask me that first. "
    "Then walk me through the service one step at a time, in the usual order of work. "
    "Start with the first step: propose a full name in the form task@project.version, "
    "and the request and the response, with write-spec. "
    "After every step, tell me in one or two sentences what was done and what the next step is, "
    "and wait for my answer before you go on. "
    "When a step needs something from me, such as an instruction or challenges, say exactly what I should give you. "
    "Explain a word of the product the first time you use it. I may not know any of them."
)

CONTINUE_SERVICE = (
    "I want to go on with a service. Its full name: {name}\n\n"
    "If no name is written after \"Its full name\", call list-services, show me the services, "
    "and ask me which one I mean. "
    "Then read what the service has so far: its request and response with read-spec, "
    "its instruction with read-instruction, "
    "its challenges with read-challenges, its validation report with read-validation-report, "
    "and its steering run with read-steering-report. A part that is not there yet comes back empty. "
    "Then tell me in plain words where the service stands, "
    "and what the next step is in the usual order of work. "
    "Change nothing until I say so."
)


def register_prompts(mcp: MCPServer) -> None:
    @mcp.prompt(name="get-started", title="Get started", description=ABOUT_GET_STARTED)
    def get_started() -> str:
        return GET_STARTED

    @mcp.prompt(name="new-service", title="Build a new service", description=ABOUT_NEW_SERVICE)
    def new_service(what_it_does: WhatItDoes = "") -> str:
        return NEW_SERVICE.format(what_it_does=what_it_does)

    @mcp.prompt(name="continue-service", title="Continue a service", description=ABOUT_CONTINUE_SERVICE)
    def continue_service(name: ServiceName = "") -> str:
        return CONTINUE_SERVICE.format(name=name)
