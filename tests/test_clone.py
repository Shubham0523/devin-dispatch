"""Cloning a repo that uses Git LFS on a machine whose git config names git-lfs but which does not have the program."""
import subprocess

import pytest

from devin_dispatch.backends import clone_repo

POINTER = "version https://git-lfs.github.com/spec/v1\noid sha256:" + "a" * 64 + "\nsize 5\n"


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def lfs_repo(tmp_path, monkeypatch):
    repo = tmp_path / "upstream"
    repo.mkdir()
    git("init", "-q", "-b", "main", cwd=repo)
    (repo / ".gitattributes").write_text("*.bin filter=lfs diff=lfs merge=lfs -text\n")
    (repo / "data.bin").write_text(POINTER)
    config = tmp_path / "gitconfig"
    config.write_text("[user]\n\tname = t\n\temail = t@t\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    git("add", "-A", cwd=repo)
    git("commit", "-qm", "data", cwd=repo)
    config.write_text(config.read_text() + '[filter "lfs"]\n\trequired = true\n\tclean = no-such-lfs clean\n'
                                           "\tsmudge = no-such-lfs smudge\n\tprocess = no-such-lfs process\n")
    monkeypatch.setattr("devin_dispatch.backends.shutil.which", lambda name: None)
    return repo


def test_lfs_files_stay_pointers_when_git_lfs_is_missing(lfs_repo, tmp_path):
    dest = tmp_path / "work" / "base"
    clone_repo(str(lfs_repo), dest)
    assert (dest / "data.bin").read_text() == POINTER
    # worktrees and commits, which come after the clone, must work too
    git("worktree", "add", "-q", "-b", "agent/x", str(tmp_path / "work" / "x"), "origin/main", cwd=dest)
    (tmp_path / "work" / "x" / "data.bin").write_text(POINTER.replace("size 5", "size 6"))
    git("commit", "-qam", "change", cwd=tmp_path / "work" / "x")
    assert git("status", "--porcelain", cwd=tmp_path / "work" / "x") == ""


def test_a_failed_clone_leaves_nothing_behind(tmp_path):
    dest = tmp_path / "work" / "base"
    with pytest.raises(RuntimeError, match="failed"):
        clone_repo(str(tmp_path / "missing"), dest)
    assert not dest.exists()
