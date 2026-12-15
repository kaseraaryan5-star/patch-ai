from patch_ai.verify import Claim, is_verified

SRC = "import defusedxml.ElementTree as ET\nx: ET.Element\ny = ET.fromstring\n"


def check(owner, name, line, source=SRC, paths=None):
    claim = Claim(line=line, kind="library", owner=owner, name=name, reason="x")
    return is_verified(claim, source, lambda _: [], paths or [])


def test_missing_library_name_is_verified():
    assert check("defusedxml.ElementTree", "Element", 2)


def test_real_library_name_is_dropped():
    assert not check("defusedxml.ElementTree", "fromstring", 3)


def test_from_import_alias_is_followed():
    src = "from defusedxml import ElementTree as ET\nx: ET.Element\n"
    assert check("defusedxml.ElementTree", "Element", 2, src)


def test_line_not_using_the_library_is_dropped():
    src = "import requests\nr.nope()\n"
    assert not check("requests", "nope", 2, src)


def test_untrusted_library_is_not_imported():
    assert not check("antigravity", "x", 1, "antigravity.x\n")


def test_repo_folder_with_same_name_is_dropped():
    paths = ["defusedxml/__init__.py"]
    assert not check("defusedxml.ElementTree", "Element", 2, paths=paths)
