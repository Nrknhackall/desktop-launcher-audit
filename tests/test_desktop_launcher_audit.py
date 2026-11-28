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


if __name__ == "__main__":
    unittest.main()
