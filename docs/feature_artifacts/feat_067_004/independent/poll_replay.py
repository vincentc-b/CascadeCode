"""Re-run the navigation focus journey with the delivered 10s poll cadence."""
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location(
    "navigation", ROOT / "docs/feature_artifacts/feat_067_004/work-navigation/replay.py"
)
navigation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(navigation)


class PollFixture(navigation.NavigationFixture):
    def __init__(self, *args):
        super().__init__(*args)
        # The qualified fixture's 8s default predated adaptive visible-tab polling.
        self.page.set_default_timeout(25000)


navigation.NavigationFixture = PollFixture
navigation.run(Path(sys.argv[1]), False, [1440, 390], False, False, False, True)
