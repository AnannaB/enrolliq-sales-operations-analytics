"""Keep temporary SQLite fixtures separate from shared Windows temp folders."""
import os


def pytest_configure(config):
    if "PYTEST_DEBUG_TEMPROOT" not in os.environ:
        root = config.rootpath / ".cache" / "pytest" / "tmp"
        root.mkdir(parents=True, exist_ok=True)
        os.environ["PYTEST_DEBUG_TEMPROOT"] = str(root)
