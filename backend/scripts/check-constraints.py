"""Fails if an installed package is not at the version of constraints.txt.

The Dockerfile runs it after each installation, so an image never carries a version that nobody
chose. If it fails, run `make python-lock` and commit the result.

Usage: python check-constraints.py <constraints.txt>
"""

import sys
from importlib.metadata import distributions
from pathlib import Path

from pip._vendor.packaging.requirements import Requirement
from pip._vendor.packaging.utils import canonicalize_name

# They come with the Python image, not from our requirements.
IMAGE_TOOLS = {"pip", "setuptools", "wheel"}


def unpinned(constraints: str, installed: dict[str, str]) -> list[str]:
    lines = [line.split("#")[0].strip() for line in constraints.splitlines()]
    pinned = {
        canonicalize_name(requirement.name): requirement.specifier
        for requirement in map(Requirement, filter(None, lines))
        if requirement.marker is None or requirement.marker.evaluate()
    }
    return sorted(
        f"{name}=={version} (expected {pinned.get(name, 'none')})"
        for name, version in installed.items()
        if name not in IMAGE_TOOLS
        and (name not in pinned or not pinned[name].contains(version, prereleases=True))
    )


if __name__ == "__main__":
    found = {canonicalize_name(item.name): item.version for item in distributions()}
    wrong = unpinned(Path(sys.argv[1]).read_text(encoding="utf-8"), found)
    if wrong:
        sys.exit(
            "Not at the version of constraints.txt: "
            + ", ".join(wrong)
            + ". Run `make python-lock` and commit the result."
        )
