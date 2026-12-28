import pytest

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
