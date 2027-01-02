from pathlib import Path

from .edalize_common import FILES


def test_vivado(flow_fixture):
    flow_options = {"part": "xc7a35tcsg324-1"}
    ff = flow_fixture("vivado", flow_options=flow_options)

    ff.flow.configure()
    ff.compare_config_files(
        [
            "design.tcl",
            "design_netlist.tcl",
            "design_pgm.tcl",
            "design_run.tcl",
            "design_synth.tcl",
            "Makefile",
        ]
    )


def test_vivado_yosys_synth(flow_fixture):
    flow_options = {"part": "xc7a35tcsg324-1", "synth": "yosys"}
    ff = flow_fixture("vivado", flow_options=flow_options, ref_subdir="yosys")

    ff.flow.configure()
    ff.compare_config_files(
        [
            "design.tcl",
            "edalize_yosys_procs.tcl",
            "edalize_yosys_template.tcl",
            "Makefile",
        ]
    )


def test_vivado_netlist_flow_links_toplevel(flow_fixture):
    # A netlist flow must link the design against the toplevel, not the
    # project/core name (gh-425).
    flow_options = {"part": "xc7a35tcsg324-1"}
    files = FILES + [{"name": "netlist.edf", "file_type": "edif"}]
    ff = flow_fixture(
        "vivado", flow_options=flow_options, files=files, toplevel="some_top"
    )

    ff.flow.configure()

    tcl = (Path(ff.flow.work_root) / "design.tcl").read_text()
    assert "link_design -top some_top -part xc7a35tcsg324-1" in tcl
    assert "link_design -top design " not in tcl
