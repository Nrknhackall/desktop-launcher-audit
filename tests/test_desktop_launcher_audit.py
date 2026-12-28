import unittest

from desktop_launcher_audit import audit


class DesktopEntryTests(unittest.TestCase):
    def test_valid_application(self):
        text = "[Desktop Entry]\nType=Application\nName=Editor\nExec=editor --new-window\nCategories=Utility;\n"
        self.assertEqual(audit(text), [])

    def test_application_requires_exec(self):
        result = audit("[Desktop Entry]\nType=Application\nName=Editor\n")
        self.assertTrue(any("requires Exec" in issue for issue in result))

    def test_dbus_application_can_omit_exec(self):
        text = "[Desktop Entry]\nType=Application\nName=Mail\nDBusActivatable=true\n"
        self.assertEqual(audit(text), [])

    def test_link_requires_url(self):
        result = audit("[Desktop Entry]\nType=Link\nName=Docs\n")
        self.assertTrue(any("requires a non-empty URL" in issue for issue in result))

    def test_duplicate_key_and_invalid_boolean(self):
        text = "[Desktop Entry]\nType=Application\nName=App\nExec=app\nTerminal=yes\nName=Again\n"
        result = audit(text)
        self.assertTrue(any("duplicate key 'Name'" in issue for issue in result))
        self.assertTrue(any("Terminal must be true or false" in issue for issue in result))

    def test_invalid_exec_quote(self):
        result = audit('[Desktop Entry]\nType=Application\nName=App\nExec="unterminated\n')
        self.assertTrue(any("invalid Exec quoting" in issue for issue in result))

    def test_unicode_line_separator_inside_value_is_not_a_file_boundary(self):
        for value in ("Editor\u2028Pro", "\u2028Editor", "Editor\u2028"):
            text = f"[Desktop Entry]\nType=Application\nName={value}\nExec=editor\n"
            with self.subTest(value=repr(value)):
                self.assertEqual(audit(text), [])

    def test_common_physical_line_endings(self):
        lf = "[Desktop Entry]\nType=Application\nName=Editor\nExec=editor\n"
        for ending in ("\n", "\r\n", "\r"):
            with self.subTest(ending=repr(ending)):
                self.assertEqual(audit(lf.replace("\n", ending)), [])


if __name__ == "__main__":
    unittest.main()
