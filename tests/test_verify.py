from patch_ai.verify import Claim, defined_names, is_verified


def claim(kind, owner, name, line=1):
    return Claim(line=line, kind=kind, owner=owner, name=name, reason="x")


def check(c, source, modules=None, paths=None):
    return is_verified(c, source, lambda owner: (modules or {}).get(owner, []),
                       paths or [])


def test_list_has_no_first_or_default():
    src = "x = getmembers(t).FirstOrDefault(f)\n"
    assert check(claim("builtin", "list", "FirstOrDefault"), src)


def test_real_builtin_method_is_dropped():
    assert not check(claim("builtin", "list", "append"), "x.append(1)\n")


def test_str_has_no_strftime_but_datetime_does():
    src = "x.strftime('%H')\n"
    assert check(claim("builtin", "str", "strftime"), src)
    assert not check(claim("builtin", "datetime.datetime", "strftime"), src)


def test_datetime_has_no_add():
    src = "today.add(days=1)\n"
    assert check(claim("builtin", "datetime.datetime", "add"), src)


def test_unknown_owner_is_unverified():
    assert not check(claim("builtin", "Popen", "returncode"), "p.returncode\n")


def test_name_not_on_the_line_is_dropped():
    assert not check(claim("builtin", "list", "FirstOrDefault"), "x = 1\n")


def test_line_out_of_range_is_dropped():
    assert not check(claim("builtin", "list", "FirstOrDefault", line=9), "x\n")


def test_module_missing_name_is_verified():
    store = "def a():\n    pass\n"
    src = "store.b()\n"
    assert check(claim("module", "store", "b"), src, {"store": [store]})


def test_module_defined_name_is_dropped():
    store = "def b():\n    pass\n"
    src = "store.b()\n"
    assert not check(claim("module", "store", "b"), src, {"store": [store]})


def test_module_imported_name_is_dropped():
    store = "from other import b\n"
    assert not check(claim("module", "store", "b"), "store.b()\n",
                     {"store": [store]})


def test_module_not_in_repo_is_unverified():
    assert not check(claim("module", "store", "b"), "store.b()\n")


def test_submodule_file_counts_as_existing():
    paths = ["pkg/store/b.py"]
    assert not check(claim("module", "store", "b"), "store.b()\n",
                     {"store": ["x = 1\n"]}, paths)


def test_dynamic_module_is_unverifiable():
    assert defined_names("def __getattr__(n):\n    return 1\n") is None
    assert defined_names("from x import *\n") is None
    assert defined_names("setattr(m, 'a', 1)\n") is None


def test_class_attribute_assignment_is_known():
    names = defined_names("class A:\n    def f(self):\n        self.k = 1\n")
    assert {"A", "f", "k"} <= names
