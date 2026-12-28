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

    def test_dbus_activatable_action_can_omit_exec(self):
        text = (
            "[Desktop Entry]\nType=Application\nName=Mail\nDBusActivatable=true\nActions=Compose;\n"
            "[Desktop Action Compose]\nName=Compose\n"
        )
        self.assertEqual(audit(text), [])

    def test_actions_reference_missing_group(self):
        text = "[Desktop Entry]\nType=Application\nName=Editor\nExec=editor\nActions=Open;Print;\n"
        text += "[Desktop Action Open]\nName=Open\nExec=editor --open\n"
        result = audit(text)
        self.assertTrue(any("Actions references missing action group 'Desktop Action Print'" in issue for issue in result))

    def test_unlisted_action_group_is_reported(self):
        text = "[Desktop Entry]\nType=Application\nName=Editor\nExec=editor\n"
        text += "[Desktop Action Open]\nName=Open\nExec=editor --open\n"
        result = audit(text)
        self.assertTrue(any("action group 'Desktop Action Open' is not listed in Actions" in issue for issue in result))

    def test_non_dbus_action_requires_exec(self):
        text = "[Desktop Entry]\nType=Application\nName=Editor\nExec=editor\nActions=Open;\n"
        text += "[Desktop Action Open]\nName=Open\n"
        result = audit(text)
        self.assertTrue(any("action requires Exec" in issue for issue in result))

    def test_action_requires_name_and_non_empty_valid_exec_when_provided(self):
        text = "[Desktop Entry]\nType=Application\nName=Editor\nExec=editor\nDBusActivatable=true\nActions=Open;\n"
        text += '[Desktop Action Open]\nExec="unterminated\n'
        result = audit(text)
        self.assertTrue(any("action requires a non-empty Name" in issue for issue in result))
        self.assertTrue(any("invalid Exec quoting" in issue for issue in result))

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
