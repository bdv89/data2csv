"""The default process_folder() in method_protocol.py.

New methods only write process_file(); everything else — extension filtering,
callbacks, error capture — comes from here, so it is worth pinning down.
"""

import os

import pytest

from method_protocol import MethodProtocol, ProcessInfo, ProcessCallbacks


class ToyMethod(MethodProtocol):
    """Two processes, two extensions, and one file it refuses to touch."""

    def get_name(self):
        return "Toy"

    def get_processes(self):
        return [
            ProcessInfo(name="Alpha", description="a", file_extensions=[".aaa"]),
            ProcessInfo(name="Beta", description="b", file_extensions=[".bbb", ".ccc"]),
        ]

    def process_file(self, filepath, process, params=None):
        name = os.path.basename(filepath)
        if name.startswith("skip"):
            return None
        if name.startswith("boom"):
            raise ValueError("exploded")
        output = filepath + f".{process}.out"
        with open(output, "w") as f:
            f.write(str(params))
        return output


@pytest.fixture
def folder(tmp_path):
    for name in (
        "one.aaa", "two.bbb", "three.ccc",
        "skipme.aaa", "boom.aaa",
        "ignored.zzz",  # extension no process declares
    ):
        (tmp_path / name).write_text("data")
    (tmp_path / "subdir.aaa").mkdir()  # a directory must not be treated as input
    return str(tmp_path)


def test_filters_by_declared_extensions(folder):
    results = ToyMethod().process_folder(folder, ["Alpha", "Beta"])

    assert sorted(os.path.basename(r.input_file) for r in results["Alpha"]) == [
        "boom.aaa",
        "one.aaa",
    ]
    assert sorted(os.path.basename(r.input_file) for r in results["Beta"]) == [
        "three.ccc",
        "two.bbb",
    ]


def test_unselected_process_is_not_run(folder):
    results = ToyMethod().process_folder(folder, ["Alpha"])

    assert set(results) == {"Alpha"}


def test_none_skips_and_exception_fails(folder):
    results = ToyMethod().process_folder(folder, ["Alpha"])
    by_file = {os.path.basename(r.input_file): r for r in results["Alpha"]}

    # None -> the file is absent from the results entirely, not a failure
    assert "skipme.aaa" not in by_file

    assert by_file["one.aaa"].success is True
    assert by_file["one.aaa"].output_file.endswith(".Alpha.out")

    assert by_file["boom.aaa"].success is False
    assert "exploded" in by_file["boom.aaa"].error_message
    assert by_file["boom.aaa"].output_file is None


def test_params_reach_process_file(folder):
    results = ToyMethod().process_folder(folder, ["Alpha"], params={"window": 5})
    output = next(r.output_file for r in results["Alpha"] if r.success)

    with open(output) as f:
        assert f.read() == str({"window": 5})


def test_callbacks(folder):
    events = []
    callbacks = ProcessCallbacks()
    callbacks.on_file_start = lambda f: events.append(("start", f))
    callbacks.on_file_complete = lambda r: events.append(("complete", r.success))
    callbacks.on_progress = lambda c, t: events.append(("progress", c, t))

    ToyMethod().process_folder(folder, ["Alpha"], callbacks=callbacks)

    # 3 candidates: boom.aaa, one.aaa, skipme.aaa (sorted)
    assert [e for e in events if e[0] == "progress"] == [
        ("progress", 1, 3),
        ("progress", 2, 3),
        ("progress", 3, 3),
    ]
    # Progress advances for the skipped file too, but it reports no completion.
    assert [e for e in events if e[0] == "complete"] == [
        ("complete", False),  # boom.aaa
        ("complete", True),   # one.aaa
    ]
    assert [e[1] for e in events if e[0] == "start"] == [
        "boom.aaa", "one.aaa", "skipme.aaa",
    ]


def test_missing_folder_and_unknown_process(tmp_path):
    with pytest.raises(FileNotFoundError):
        ToyMethod().process_folder(str(tmp_path / "nope"), ["Alpha"])

    with pytest.raises(ValueError):
        ToyMethod().process_folder(str(tmp_path), ["Gamma"])


def test_process_file_is_required_when_not_overridden(tmp_path):
    """A method that implements neither raises instead of silently doing nothing."""

    class Incomplete(MethodProtocol):
        def get_name(self):
            return "Incomplete"

        def get_processes(self):
            return [ProcessInfo(name="P", description="", file_extensions=[".txt"])]

    (tmp_path / "a.txt").write_text("x")
    results = Incomplete().process_folder(str(tmp_path), ["P"])

    assert results["P"][0].success is False
    assert "process_file" in results["P"][0].error_message
