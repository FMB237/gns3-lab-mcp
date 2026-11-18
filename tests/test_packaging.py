"""Tests pinning the distribution metadata users install from PyPI."""

import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent


def pyproject() -> dict:
    return tomllib.loads(ROOT.joinpath("pyproject.toml").read_text())


def test_distribution_name_and_script():
    project = pyproject()["project"]
    # gns3-mcp is taken on PyPI by an unrelated project; the distribution and
    # console script are gns3-lab-mcp while the import package stays gns3_mcp.
    assert project["name"] == "gns3-lab-mcp"
    assert project["scripts"] == {"gns3-lab-mcp": "gns3_mcp.server:main"}


def test_metadata_has_readme_and_urls():
    project = pyproject()["project"]
    assert project["readme"] == "README.md"
    assert "Homepage" in project["urls"]
    assert project["urls"]["Homepage"].startswith("https://")


def test_sdist_excludes_internal_artifacts():
    exclude = pyproject()["tool"]["hatch"]["build"]["targets"]["sdist"]["exclude"]
    for internal in [".superpowers", "docs", "uv.lock"]:
        assert internal in exclude


def test_mcp_floor_is_two():
    dependencies = pyproject()["project"]["dependencies"]
    assert "mcp>=2.0.0" in dependencies
