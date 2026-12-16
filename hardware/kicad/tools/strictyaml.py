"""YAML loader for library sources: no YAML 1.1 boolean coercion.

PyYAML's SafeLoader resolves yes/no/on/off/y/n (any case) to booleans, so a
pin named ``ON`` (TPS22918 pin 3) silently became ``True``.  This loader
keeps only ``true``/``false`` as booleans; every other plain scalar that is
not a number or null stays a string.  Library tools (symgen, fpgen,
lib_check, lib_catalog) load their YAML through ``load()``, and pin names
are additionally required to be strings (symgen, lib_check PIN_NAME).
"""
from __future__ import annotations

import re

import yaml

BOOL_TAG = "tag:yaml.org,2002:bool"


class Loader(yaml.SafeLoader):
    pass


Loader.yaml_implicit_resolvers = {
    k: [(tag, rx) for tag, rx in v if tag != BOOL_TAG]
    for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
Loader.add_implicit_resolver(BOOL_TAG, re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"),
                             list("tTfF"))


def load(text):
    return yaml.load(text, Loader=Loader)
