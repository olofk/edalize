def test_tool_vivado(tool_fixture):
    tf = tool_fixture("vivado")

    name = "design"

    tf.tool.configure()
    tf.compare_config_files(
        [
            name + ".tcl",
            name + "_netlist.tcl",
            name + "_run.tcl",
            name + "_synth.tcl",
            name + "_pgm.tcl",
        ]
    )


def test_tool_vivado_tags(tool_fixture):
    from .edalize_tool_common import FILES

    files = FILES.copy()
    files.append(
        {"name": "testbench.v", "file_type": "verilogSource", "tags": "simulation"}
    )

    tf = tool_fixture("vivado", files=files, ref_subdir="tags")

    name = "design"

    tf.tool.configure()
    tf.compare_config_files(
        [
            name + ".tcl",
            name + "_netlist.tcl",
            name + "_run.tcl",
            name + "_synth.tcl",
            name + "_pgm.tcl",
        ]
    )


def test_tool_vivado_shared_xci_directory(tool_fixture, caplog, tmp_path):
    files = [
        {"name": "ip/fifo.xci", "file_type": "xci"},
        {"name": str(tmp_path / "ip" / "pll.xci"), "file_type": "xci"},
        {"name": "uart/uart.xci", "file_type": "xci"},
    ]
    tool_fixture("vivado", files=files, has_makefile=False)

    [record] = caplog.records
    assert record.levelname == "WARNING"
    message = record.getMessage()
    assert str(tmp_path / "ip") in message
    assert "fifo.xci" in message
    assert "pll.xci" in message
    assert "uart.xci" not in message


def test_tool_vivado_separate_xci_directories(tool_fixture, caplog):
    files = [
        {"name": "first/core.xci", "file_type": "xci"},
        {"name": "second/core.xci", "file_type": "xci"},
        {"name": "second/../first/core.xci", "file_type": "xci"},
        {"name": "first/header.xci", "file_type": "xci", "is_include_file": True},
    ]
    tool_fixture("vivado", files=files, has_makefile=False)

    assert not caplog.messages
