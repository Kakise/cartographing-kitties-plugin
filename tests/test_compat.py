"""Tests for storage path resolution helpers."""

from __future__ import annotations

from pathlib import Path

import pytest

from cartograph.compat import (
    derive_project_storage_dir,
    is_plugin_directory,
    resolve_db_dir,
    resolve_project_root,
    resolve_storage_paths,
)


class TestResolveStoragePaths:
    def test_default_layout_uses_local_pawprints_dir(self, tmp_path: Path, monkeypatch):
        monkeypatch.delenv("CHATONS_STORAGE_ROOT", raising=False)
        monkeypatch.delenv("KITTY_STORAGE_ROOT", raising=False)
        monkeypatch.delenv("CARTOGRAPH_STORAGE_ROOT", raising=False)

        paths = resolve_storage_paths(tmp_path)

        assert paths.project_root == tmp_path.resolve()
        assert paths.storage_root == tmp_path.resolve()
        assert paths.data_dir == tmp_path.resolve() / ".pawprints"
        assert paths.db_path == paths.data_dir / "graph.db"
        assert paths.data_dir.exists()

    def test_centralized_layout_uses_project_specific_directory(self, tmp_path: Path):
        project_root = tmp_path / "project"
        storage_root = tmp_path / "storage"
        project_root.mkdir()

        paths = resolve_storage_paths(project_root, storage_root=storage_root)

        assert paths.project_root == project_root.resolve()
        assert paths.storage_root == storage_root.resolve()
        assert paths.data_dir.parent == storage_root.resolve()
        assert paths.data_dir.name.startswith("project-")
        assert paths.db_path == paths.data_dir / "graph.db"
        assert paths.data_dir.exists()

    def test_same_basename_different_roots_get_distinct_storage_dirs(self, tmp_path: Path):
        project_one = tmp_path / "one" / "sample_project"
        project_two = tmp_path / "two" / "sample_project"
        storage_root = tmp_path / "storage"
        project_one.mkdir(parents=True)
        project_two.mkdir(parents=True)

        first = derive_project_storage_dir(project_one, storage_root)
        second = derive_project_storage_dir(project_two, storage_root)

        assert first != second
        assert first.name.startswith("sample-project-")
        assert second.name.startswith("sample-project-")

    def test_moving_project_changes_storage_identity(self, tmp_path: Path):
        original = tmp_path / "old-parent" / "sample_project"
        moved = tmp_path / "new-parent" / "sample_project"
        storage_root = tmp_path / "storage"
        original.mkdir(parents=True)
        moved.mkdir(parents=True)

        original_paths = resolve_storage_paths(original, storage_root=storage_root)
        moved_paths = resolve_storage_paths(moved, storage_root=storage_root)

        assert original_paths.data_dir != moved_paths.data_dir

    def test_project_root_prefers_environment(self, tmp_path: Path, monkeypatch):
        monkeypatch.setenv("CHATONS_PROJECT_ROOT", str(tmp_path))

        paths = resolve_storage_paths()

        assert paths.project_root == tmp_path.resolve()

    def test_storage_root_falls_back_to_legacy_env(self, tmp_path: Path, monkeypatch):
        project_root = tmp_path / "project"
        project_root.mkdir()
        monkeypatch.delenv("CHATONS_STORAGE_ROOT", raising=False)
        monkeypatch.delenv("KITTY_STORAGE_ROOT", raising=False)
        monkeypatch.setenv("CARTOGRAPH_STORAGE_ROOT", str(tmp_path / "central"))

        paths = resolve_storage_paths(project_root)

        assert paths.storage_root == (tmp_path / "central").resolve()

    def test_local_layout_renames_legacy_cartograph_dir(self, tmp_path: Path):
        legacy_dir = tmp_path / ".cartograph"
        legacy_dir.mkdir()

        paths = resolve_storage_paths(tmp_path)

        assert not legacy_dir.exists()
        assert paths.data_dir == tmp_path / ".pawprints"
        assert paths.data_dir.exists()

    def test_local_layout_reuses_existing_pawprints_dir(self, tmp_path: Path):
        data_dir = tmp_path / ".pawprints"
        data_dir.mkdir()

        paths = resolve_storage_paths(tmp_path)

        assert paths.data_dir == data_dir

    def test_resolve_db_dir_wraps_storage_paths(self, tmp_path: Path):
        assert resolve_db_dir(tmp_path) == (tmp_path / ".pawprints")

    def test_blank_project_name_falls_back_to_project_slug(self, tmp_path: Path):
        project_root = tmp_path / "---"
        storage_root = tmp_path / "storage"
        project_root.mkdir()

        derived = derive_project_storage_dir(project_root, storage_root)

        assert derived.name.startswith("project-")


def test_workspace_environment_precedence(tmp_path: Path, monkeypatch) -> None:
    from cartograph.compat import resolve_project_root

    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("KITTY_PROJECT_ROOT", raising=False)
    monkeypatch.setenv("CHATONS_PROJECT_ROOT", "${CLAUDE_PROJECT_DIR}")
    monkeypatch.setenv("CARTOGRAPH_PROJECT_ROOT", " ")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path / "workspace"))
    assert resolve_project_root() == tmp_path / "workspace"
    monkeypatch.setenv("CARTOGRAPH_PROJECT_ROOT", str(tmp_path / "legacy"))
    assert resolve_project_root() == tmp_path / "legacy"
    monkeypatch.setenv("CHATONS_PROJECT_ROOT", str(tmp_path / "explicit"))
    assert resolve_project_root() == tmp_path / "explicit"
    assert resolve_project_root(tmp_path) == tmp_path


class TestLegacyEnvironmentVariables:
    """``CHATONS_*`` is canonical since the rebrand; ``KITTY_*`` and ``CARTOGRAPH_*`` stay honoured."""

    @pytest.fixture(autouse=True)
    def _clear_workspace_env(self, monkeypatch):
        for name in (
            "CHATONS_PROJECT_ROOT",
            "KITTY_PROJECT_ROOT",
            "CARTOGRAPH_PROJECT_ROOT",
            "CHATONS_STORAGE_ROOT",
            "KITTY_STORAGE_ROOT",
            "CARTOGRAPH_STORAGE_ROOT",
            "CHATONS_PLUGIN_ROOT",
            "KITTY_PLUGIN_ROOT",
            "CLAUDE_PROJECT_DIR",
        ):
            monkeypatch.delenv(name, raising=False)

    def test_project_root_prefers_chatons_then_kitty_then_cartograph(self, tmp_path, monkeypatch):
        monkeypatch.setenv("CARTOGRAPH_PROJECT_ROOT", str(tmp_path / "cartograph"))
        monkeypatch.setenv("KITTY_PROJECT_ROOT", str(tmp_path / "kitty"))
        monkeypatch.setenv("CHATONS_PROJECT_ROOT", str(tmp_path / "chatons"))

        assert resolve_project_root() == tmp_path / "chatons"

        monkeypatch.delenv("CHATONS_PROJECT_ROOT")
        assert resolve_project_root() == tmp_path / "kitty"

        monkeypatch.delenv("KITTY_PROJECT_ROOT")
        assert resolve_project_root() == tmp_path / "cartograph"

    def test_storage_root_prefers_chatons_then_kitty_then_cartograph(self, tmp_path, monkeypatch):
        monkeypatch.setenv("CARTOGRAPH_STORAGE_ROOT", str(tmp_path / "cartograph"))
        monkeypatch.setenv("KITTY_STORAGE_ROOT", str(tmp_path / "kitty"))
        monkeypatch.setenv("CHATONS_STORAGE_ROOT", str(tmp_path / "chatons"))

        assert resolve_storage_paths(tmp_path).storage_root == tmp_path / "chatons"

        monkeypatch.delenv("CHATONS_STORAGE_ROOT")
        assert resolve_storage_paths(tmp_path).storage_root == tmp_path / "kitty"

        monkeypatch.delenv("KITTY_STORAGE_ROOT")
        assert resolve_storage_paths(tmp_path).storage_root == tmp_path / "cartograph"

    def test_plugin_directory_prefers_chatons_plugin_root(self, tmp_path, monkeypatch):
        cache = tmp_path / "chatons-cache"
        monkeypatch.setenv("KITTY_PLUGIN_ROOT", str(tmp_path / "kitty-cache"))
        monkeypatch.setenv("CHATONS_PLUGIN_ROOT", str(cache))

        assert is_plugin_directory(cache) is True
        assert is_plugin_directory(tmp_path / "kitty-cache") is False

    def test_plugin_directory_falls_back_to_kitty_plugin_root(self, tmp_path, monkeypatch):
        cache = tmp_path / "kitty-cache"
        monkeypatch.setenv("KITTY_PLUGIN_ROOT", str(cache))

        assert is_plugin_directory(cache) is True
        assert is_plugin_directory(tmp_path) is False
