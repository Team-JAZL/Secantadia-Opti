# Verify the app launcher starts Flask only when executed as a script.
from pathlib import Path
import runpy
import unittest
from unittest.mock import Mock, patch


LAUNCHER = Path(__file__).resolve().parents[1] / "main.py"


class LauncherTests(unittest.TestCase):
    # Start the complete application on the documented local address.
    def test_direct_execution_runs_the_factory_application(self):
        application = Mock()
        with patch("app.create_app", return_value=application) as factory:
            runpy.run_path(str(LAUNCHER), run_name="__main__")
        factory.assert_called_once_with()
        application.run.assert_called_once_with(host="127.0.0.1", port=5000)

    # Export an application for Vercel without starting the development server.
    def test_import_exports_the_application_without_starting_a_server(self):
        application = Mock()
        with patch("app.create_app", return_value=application) as factory:
            namespace = runpy.run_path(str(LAUNCHER), run_name="launcher_import")
        factory.assert_called_once_with()
        self.assertIs(namespace["app"], application)
        application.run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
