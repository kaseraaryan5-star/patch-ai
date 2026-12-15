from patch_ai.scan import scan


def names(source):
    return [(c.line, c.name) for c in scan(source, [])]


def test_finds_missing_library_name():
    src = "import defusedxml.ElementTree as ET\ndef f(x: ET.Element):\n    pass\n"
    assert names(src) == [(2, "Element")]


def test_finds_missing_stdlib_name():
    assert names("import json\njson.parse('1')\n") == [(2, "parse")]


def test_real_names_are_not_reported():
    assert names("import json\nimport logging\njson.loads('1')\n") == []
    assert names("import logging\nlogging.handlers.SysLogHandler\n") == []


def test_rebound_name_is_skipped():
    assert names("import json\ndef f(json):\n    return json.parse()\n") == []


def test_guarded_use_is_skipped():
    src = "import json\ntry:\n    json.parse\nexcept AttributeError:\n    pass\n"
    assert names(src) == []


def test_platform_module_is_skipped():
    assert names("import os\nos.startfile('a')\n") == []


def test_from_import_of_a_class_is_not_treated_as_module():
    assert names("from datetime import datetime\ndatetime.now()\n") == []


def test_private_name_is_skipped():
    assert names("import logging\nlogging._acquireLock()\n") == []
