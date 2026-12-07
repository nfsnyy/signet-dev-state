"""验证 unittest discover 对子目录的收集行为（决定"移出 quick 层"的归档形态是否成立）。"""
import pathlib
import tempfile
import unittest

tmp = pathlib.Path(tempfile.mkdtemp())
(tmp / "test_a.py").write_text(
    "import unittest\n\n\nclass A(unittest.TestCase):\n    layer = 'quick'\n\n"
    "    def test_a(self):\n        pass\n", encoding="utf-8")
sub = tmp / "_retired"
sub.mkdir()
(sub / "test_b.py").write_text(
    "import unittest\n\n\nclass B(unittest.TestCase):\n    layer = 'quick'\n\n"
    "    def test_b(self):\n        pass\n", encoding="utf-8")


def flat(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flat(item)
        else:
            yield item


loader = unittest.TestLoader()
suite = loader.discover(str(tmp))
ids = [c.id() for c in flat(suite)]
print("without __init__.py in subdir ->", ids)
print("subdir collected:", any("_retired" in i for i in ids))
(sub / "__init__.py").write_text("", encoding="utf-8")
ids2 = [c.id() for c in flat(loader.discover(str(tmp)))]
print("after adding __init__.py      ->", ids2)
print("subdir collected:", any("_retired" in i for i in ids2))
print("python:", unittest.__file__)
