"""Le pad de commentaires ne doit jamais perdre ce que les gens y ont ecrit.

Exerce la vraie fonction get_method_pad() de web/backend/api/methods.py sur des
dossiers temporaires (pas besoin du share ni du serveur).
"""

import os

import pytest

import api.methods as methods


@pytest.fixture
def share(tmp_path, monkeypatch):
    share_dir = tmp_path / "share"
    share_dir.mkdir()
    monkeypatch.setattr(methods, "SHARE_DESCRIPTIONS_PATH", str(share_dir))
    monkeypatch.setattr(methods, "_resolve_slug", lambda name: "fake_method")
    return share_dir


def test_comments_pad_created_empty(share):
    methods.get_method_pad("Fake")

    pad = share / "fake_method_comments.txt"
    assert pad.is_file()
    assert pad.read_text(encoding="utf-8") == ""


def test_comments_pad_never_overwritten(share):
    pad = share / "fake_method_comments.txt"
    methods.get_method_pad("Fake")
    pad.write_text("commentaire de quelqu'un", encoding="utf-8")

    methods.get_method_pad("Fake")  # 2e ouverture

    assert pad.read_text(encoding="utf-8") == "commentaire de quelqu'un"
