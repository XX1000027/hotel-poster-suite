import importlib.util
from pathlib import Path
import sys
import unittest


SCRIPT_DIR = Path(__file__).parents[1] / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
SPEC = importlib.util.spec_from_file_location("poster_render_validator", SCRIPT_DIR / "poster_render_validator.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)


class RenderRuntimeContractTests(unittest.TestCase):
    def test_chrome_uses_the_isolated_profile_created_for_the_run(self):
        command = MODULE.build_chrome_command(
            Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            Path("/tmp/render-probe.html"),
            Path("/tmp/poster-render-profile"),
        )

        profile_arguments = [argument for argument in command if argument.startswith("--user-data-dir=")]
        self.assertEqual(profile_arguments, ["--user-data-dir=/tmp/poster-render-profile"])


if __name__ == "__main__":
    unittest.main()
