import pytest

from .edalize_tool_common import get_edam, get_tool

VHDL_FILES = [
    {"name": "vhdl_file.vhd", "file_type": "vhdlSource"},
    {"name": "vhdl2008_file.vhd", "file_type": "vhdlSource-2008"},
]


def test_tool_naja_schematic(tool_fixture):
    tool_options = {
        "naja_schematic_options": ["some", "naja-schematic", "options"],
    }

    tf = tool_fixture("naja_schematic", tool_options=tool_options)

    tf.tool.configure()
    tf.compare_config_files(["design.f"])


def test_tool_naja_schematic_minimal(tool_fixture):
    tf = tool_fixture("naja_schematic", paramtypes=[], ref_subdir="minimal")

    tf.tool.configure()
    tf.compare_config_files(["design.f"])


def test_tool_naja_schematic_vhdl(tool_fixture):
    tf = tool_fixture(
        "naja_schematic", files=VHDL_FILES, paramtypes=["generic"], ref_subdir="vhdl"
    )

    tf.tool.configure()
    assert not (tf.tool.work_root / "design.f").exists()


def test_tool_naja_schematic_no_source_files(tool_fixture):
    with pytest.raises(RuntimeError, match="needs Verilog or VHDL"):
        tool_fixture("naja_schematic", files=[])


@pytest.mark.parametrize("render_format", ["svg", "png"])
def test_tool_naja_schematic_render(tool_fixture, render_format):
    tool_options = {
        "naja_schematic_options": ["--port", "8082"],
        "render_options": ["--instance", "u_sub", "--trace", "q"],
    }
    # svg is the default
    if render_format != "svg":
        tool_options["render_format"] = render_format

    tool_fixture(
        "naja_schematic",
        tool_options=tool_options,
        ref_subdir=f"render_{render_format}",
    )


def test_tool_naja_schematic_render_invalid_format(tool_fixture):
    with pytest.raises(RuntimeError, match="Invalid render_format 'pdf'"):
        tool_fixture(
            "naja_schematic",
            tool_options={
                "render_options": ["--net", "q"],
                "render_format": "pdf",
            },
        )


def test_tool_naja_schematic_generic_quoting(tmp_path):
    values = {"MASK": 'x"00FF"', "MODE": "a b", "PRICE": "$5", "INV": False}
    tool = get_tool("naja_schematic")()
    tool.work_root = tmp_path
    tool.setup(
        {
            "name": "design",
            "files": VHDL_FILES,
            "parameters": {
                k: {"datatype": "str", "default": v, "paramtype": "generic"}
                for k, v in values.items()
            },
            "toplevel": "top_module",
        }
    )
    tool.commands.write(tmp_path / "Makefile")
    makefile = (tmp_path / "Makefile").read_text()

    assert (
        "--generic 'MASK=x\"00FF\"' --generic 'MODE=a b' "
        "--generic 'PRICE=$$5' --generic INV=false "
    ) in makefile


OLD_VERSION = "echo 'error: unrecognized arguments: --version' >&2; exit 2"
NEW_VERSION = "echo 'naja-schematic 0.9.0 (naja 0.8.15 08b65e2)'"


@pytest.mark.parametrize(
    "script, launcher, paramtypes, version, warns",
    [
        (OLD_VERSION, "", ["generic"], "<0.9.0", True),
        (OLD_VERSION, "docker", ["generic"], "<0.9.0", False),
        (OLD_VERSION, "", [], "<0.9.0", False),
        (NEW_VERSION, "", ["generic"], "0.9.0", False),
        ("exit 1", "", ["generic"], "unknown", False),
        (None, "", ["generic"], "unknown", False),
    ],
)
def test_tool_naja_schematic_version(
    tmp_path, monkeypatch, caplog, script, launcher, paramtypes, version, warns
):
    if script:
        exe = tmp_path / "naja-schematic"
        exe.write_text(f"#!/bin/sh\n{script}\n")
        exe.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setenv("EDALIZE_LAUNCHER", launcher)

    tool = get_tool("naja_schematic")()
    assert tool.get_version() == version
    tool.setup(get_edam("naja_schematic", files=VHDL_FILES, paramtypes=paramtypes))
    assert ("requires naja-schematic 0.9.0" in caplog.text) == warns
