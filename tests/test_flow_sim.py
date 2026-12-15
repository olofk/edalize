import pytest

from edalize.flows.sim import Sim


def test_sim_no_tool(flow_fixture):
    flow_options = {}
    with pytest.raises(RuntimeError) as e:
        flow_fixture("sim", flow_options=flow_options)
    assert "Flow 'sim' requires flow option 'tool' to be set" in str(e.value)


def test_sim(flow_fixture):
    flow_options = {"tool": "icarus"}
    ff = flow_fixture("sim", flow_options=flow_options)

    ff.flow.configure()
    ff.compare_config_files(
        [
            "design.scr",
            "Makefile",
        ]
    )


def test_sim_cocotb(flow_fixture):
    flow_options = {"tool": "verilator", "cocotb_module": "some_cocotb_module"}
    ff = flow_fixture("sim", flow_options=flow_options, ref_subdir="with_cocotb")

    ff.flow.configure()
    ff.compare_config_files(
        [
            "design.vc",
            "Makefile",
        ]
    )


@pytest.mark.parametrize(
    "sim_cmd,sim_args,expected",
    [
        ("./Vtop", ["+seed=3"], ["pre", "./Vtop", "post"]),
        ("make", ["run", "EXTRA_OPTIONS=+seed=3"], ["make", "post"]),
    ],
)
def test_sim_run_hooks(tmp_path, monkeypatch, sim_cmd, sim_args, expected):
    flow = Sim(
        {
            "name": "design",
            "toplevel": "top",
            "files": [],
            "flow_options": {"tool": "icarus"},
            "hooks": {
                "pre_run": [{"name": "setup", "cmd": ["pre", "file name"]}],
                "post_run": [
                    {"name": "report", "cmd": ["post"], "env": {"FORMAT": "xml"}}
                ],
            },
        },
        tmp_path,
    )
    monkeypatch.setattr(
        flow.flow.get_node("icarus").inst, "run", lambda: (sim_cmd, sim_args, tmp_path)
    )

    calls = []

    def record(cmd, args, cwd, env):
        calls.append((cmd, args, cwd, env))

    monkeypatch.setattr(flow, "_run_tool", record)
    flow.run()

    assert [call[0] for call in calls] == expected
    assert (sim_cmd, sim_args, tmp_path, {}) in calls
    assert calls[-1] == ("post", [], tmp_path, {"FORMAT": "xml"})
    if sim_cmd != "make":
        assert calls[0] == ("pre", ["file name"], tmp_path, {})
