"""Unit tests for public_key.store (an EGS's key is written once, and never commits).

Plain unittest, no frappe import: runs under `bench run-tests --module
zatca_erpgulf.zatca_erpgulf.test_public_key` and under `python -m unittest`.
"""

import ast
import pathlib
import unittest

from zatca_erpgulf.zatca_erpgulf import public_key

PEM = "-----BEGIN PUBLIC KEY-----\nAAAA\n-----END PUBLIC KEY-----\n"
OTHER = PEM.replace("AAAA", "BBBB")


class Holder(dict):
    """Only what store may use: a save, a commit or any other call is an AttributeError."""

    def __init__(self, key=None):
        super().__init__(custom_public_key=key)
        self.writes = []

    def db_set(self, field, value, **how):
        self[field] = value
        self.writes.append((field, value, how))


class TestStore(unittest.TestCase):
    def test_the_same_key_is_not_written(self):
        for kept in (PEM, PEM.strip()):  # a form may have trimmed the last line end
            holder = Holder(kept)
            self.assertFalse(public_key.store(holder, PEM))
            self.assertEqual(holder.writes, [])

    def test_a_first_key_and_another_certificate_s_key_are_written_without_a_commit(self):
        for kept in (None, "", OTHER):
            holder = Holder(kept)
            self.assertTrue(public_key.store(holder, PEM))
            self.assertEqual(holder.writes, [(public_key.FIELD, PEM, {"update_modified": False, "notify": False, "commit": False})])


class TestSigners(unittest.TestCase):
    def test_create_public_key_neither_saves_nor_commits(self):
        here = pathlib.Path(public_key.__file__).parent
        for name in ("sign_invoice_first.py", "createxml_advance.py"):
            tree = ast.parse((here / name).read_text(encoding="utf-8"))
            (made,) = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "create_public_key"]
            called = {n.func.attr for n in ast.walk(made) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
            self.assertIn("store", called, name)
            self.assertFalse(called & {"save", "commit", "insert", "db_set", "set_value"}, name)


if __name__ == "__main__":
    unittest.main()
