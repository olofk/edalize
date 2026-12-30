from __future__ import annotations

import pytest


def test_tool_xcelium(tool_fixture):

    tool_options = {
        "32bit": True,
        "timescale": "2beardseconds/1fortnight",
        "xrun_options": ["some", "xrun", "options"],
        "xmsim_options": ["-svseed", "314159"],
    }

    tf = tool_fixture("xcelium", tool_options=tool_options)

    tf.tool.configure()
    tf.compare_config_files(
        [
            "xrun.f",
        ]
    )

    cmd, args, _ = tf.tool.run()
    assert cmd == "xrun"
    assert args[0] == "-R"
    assert args[1:3] == tool_options["xmsim_options"]
    assert not set(tool_options["xrun_options"]) & set(args)
    assert "-input" in args
    assert args[args.index("-input") + 1] == "tcl_file.tcl"
    assert "-sv_lib" in args
    assert args[args.index("-sv_lib") + 1] == "libdpi.so"


def test_tool_xcelium_minimal(tool_fixture):
    tf = tool_fixture("xcelium", tool_options={}, paramtypes=[], ref_subdir="minimal")

    tf.tool.configure()
    tf.compare_config_files(
        [
            "xrun.f",
        ]
    )

    cmd, args, _ = tf.tool.run()
    assert cmd == "xrun"
    assert "-R" in args
    assert "-input" in args
    assert args[args.index("-input") + 1] == "tcl_file.tcl"
    assert "-sv_lib" in args
    assert args[args.index("-sv_lib") + 1] == "libdpi.so"


@pytest.mark.parametrize("gui", (None, False, True))
def test_tool_xcelium_gui(tool_fixture, gui: bool | None) -> None:
    """Test if the Xcelium backend will add the ``-gui`` option."""
    tool_options = {}

    if gui is not None:
        tool_options["gui"] = gui

    tf = tool_fixture("xcelium", tool_options=tool_options, paramtypes=[])

    tf.tool.configure()
    command, args, _ = tf.tool.run()

    assert command == "xrun"

    if gui:
        assert "-gui" in args
    else:
        assert "-gui" not in args
