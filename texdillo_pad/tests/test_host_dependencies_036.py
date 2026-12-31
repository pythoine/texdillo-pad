"""Dependency discovery and installer-plan contract; never installs software."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from texdillo_pad import host_dependencies as deps


class HostDependencyTests(unittest.TestCase):
    def test_discovery_excludes_relative_and_empty_path_entries(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(deps.sys, "platform", "linux"):
            path = Path(tmp)
            binary = path / "pdflatex"
            binary.write_text("test")
            binary.chmod(0o755)
            with patch.dict(os.environ, {"PATH": os.pathsep.join(("", ".", tmp, tmp, "relative"))}):
                self.assertEqual(deps.search_directories(), (tmp,))
                self.assertEqual(deps.find_tools(), {"pdflatex": str(binary)})

    def test_windows_refresh_discovers_new_registry_and_default_install_paths(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(deps.sys, "platform", "win32"):
            root = Path(tmp)
            original, installed, default = (root / name for name in ("original", "new", "default"))
            for path in (original, installed, default):
                path.mkdir()
            (installed / "pdflatex.exe").touch()
            (default / "biber.exe").touch()
            with patch.dict(os.environ, {"PATH": str(original)}), \
                    patch.object(deps, "_windows_registry_paths", return_value=[str(installed)]), \
                    patch.object(deps, "_windows_known_paths", return_value=[str(default)]):
                self.assertEqual(deps.find_tools(), {"pdflatex": str(installed / "pdflatex.exe"),
                                                     "biber": str(default / "biber.exe")})
                self.assertIn(str(installed), deps.runtime_path())
                self.assertEqual(os.environ["PATH"], str(original))

    def test_windows_winget_plan_and_fallback(self):
        with patch.object(deps.sys, "platform", "win32"), \
                patch.object(deps, "find_tools", return_value={}):
            with patch.object(deps, "_winget", return_value="C:/WinGet/winget.exe"):
                plan = deps.installation_plan()
                self.assertEqual(plan.program, "C:/WinGet/winget.exe")
                self.assertIn("MiKTeX.MiKTeX", plan.arguments)
                self.assertIn("--exact", plan.arguments)
                self.assertIn("--interactive", plan.arguments)
                self.assertNotIn("--ignore-security-hash", plan.arguments)
            with patch.object(deps, "_winget", return_value=None):
                plan = deps.installation_plan()
                self.assertIsNone(plan.program)
                self.assertEqual(plan.help_url, deps.MIKTEX_URL)

    def test_existing_miktex_uses_native_console_not_second_distribution(self):
        with patch.object(deps.sys, "platform", "win32"), \
                patch.object(deps, "find_tools", return_value={"miktex-console": "C:/MiKTeX/miktex-console.exe"}):
            plan = deps.installation_plan()
            self.assertEqual(plan.distribution, "MiKTeX Console")
            self.assertEqual(plan.program, "C:/MiKTeX/miktex-console.exe")
            self.assertEqual(plan.arguments, ())

    def test_linux_plans_use_only_fixed_native_executables(self):
        def system(name):
            return "/usr/bin/" + name
        with patch.object(deps.sys, "platform", "linux"), \
                patch.object(deps.os, "geteuid", return_value=1000, create=True), \
                patch.object(deps, "_system_executable", side_effect=system):
            for info, manager, packages in (
                ({"ID": "fedora"}, "dnf", deps.FEDORA_PACKAGES),
                ({"ID": "linuxmint", "ID_LIKE": "ubuntu debian"}, "apt-get", deps.DEBIAN_PACKAGES),
            ):
                with self.subTest(info=info), patch.object(deps, "_os_release", return_value=info):
                    plan = deps.installation_plan()
                    self.assertEqual(plan.program, "/usr/bin/pkexec")
                    self.assertEqual(plan.arguments, ("/usr/bin/" + manager, "install", "-y", *packages))
                    self.assertIn("biber", plan.packages)
            with patch.object(deps, "_os_release", return_value={"ID": "other"}):
                self.assertIsNone(deps.installation_plan().program)

    def test_linux_without_polkit_uses_guide(self):
        with patch.object(deps.sys, "platform", "linux"), \
                patch.object(deps.os, "geteuid", return_value=1000, create=True), \
                patch.object(deps, "_os_release", return_value={"ID": "debian"}), \
                patch.object(deps, "_system_executable", side_effect=lambda name: "/usr/bin/apt-get" if name == "apt-get" else None):
            plan = deps.installation_plan()
            self.assertIsNone(plan.program)
            self.assertEqual(plan.packages, deps.DEBIAN_PACKAGES)

    def test_linux_native_environment_does_not_inherit_bundle_libraries(self):
        with patch.object(deps.sys, "platform", "linux"), \
                patch.dict(os.environ, {"LD_LIBRARY_PATH": "/bundle/lib", "PYTHONPATH": "/bundle",
                                       "QT_PLUGIN_PATH": "/bundle/plugins", "DISPLAY": ":1"}):
            env = deps.installer_environment()
            self.assertNotIn("LD_LIBRARY_PATH", env)
            self.assertNotIn("PYTHONPATH", env)
            self.assertNotIn("QT_PLUGIN_PATH", env)
            self.assertEqual(env["DISPLAY"], ":1")
            self.assertNotIn("/bundle", env["PATH"])
            self.assertEqual(os.environ["LD_LIBRARY_PATH"], "/bundle/lib")


if __name__ == "__main__":
    unittest.main()
