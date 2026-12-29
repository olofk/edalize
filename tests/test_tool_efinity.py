import os
import subprocess
import sys

import pytest

TOOL_OPTIONS = {"family": "Trion", "part": "T8F81", "timing": "C2"}
FILES_WITH_ISF = [
    {"name": "vlog_file.v", "file_type": "verilogSource"},
    {"name": "isf_file.isf", "file_type": "ISF"},
]


def test_tool_efinity(tool_fixture):
    tool_options = {"family": "Trion", "part": "T8F81", "timing": "C2"}

    orig_env = os.environ.copy()
    os.environ["EFINITY_HOME"] = "path/to/efinity/intallation"
    tf = tool_fixture("efinity", tool_options=tool_options)
    os.environ = orig_env

    name = "design"

    tf.tool.configure()
    tf.compare_config_files(
        [
            name + ".xml",
        ]
    )


def test_tool_efinity_no_env(tool_fixture):
    with pytest.raises(RuntimeError) as e:
        tool_fixture("efinity")
    assert "The environment variable EFINITY_HOME is not set" in str(e.value)


def test_tool_efinity_unused_pin_state(tool_fixture, monkeypatch):
    monkeypatch.setenv("EFINITY_HOME", "path/to/efinity/intallation")
    tool_options = dict(TOOL_OPTIONS, unused_pin_state="input with weak pulldown")
    tf = tool_fixture(
        "efinity",
        tool_options=tool_options,
        files=FILES_WITH_ISF,
        ref_subdir="unused_pin_state",
    )

    tf.tool.configure()
    tf.compare_config_files(["isf_to_xml.py"])


@pytest.mark.parametrize(
    "peri_xml",
    [
        # Element present with the Efinity default state
        """<?xml version="1.0" encoding="UTF-8"?>
<efxpt:design_db xmlns:efxpt="http://www.efinixinc.com/peri_design_db">
    <efxpt:gpio_info device_def="T8F81">
        <efxpt:global_unused_config state="input with weak pullup"/>
    </efxpt:gpio_info>
</efxpt:design_db>
""",
        # Element absent: it must be inserted into the gpio_info section
        """<?xml version="1.0" encoding="UTF-8"?>
<efxpt:design_db xmlns:efxpt="http://www.efinixinc.com/peri_design_db">
    <efxpt:gpio_info device_def="T8F81">
    </efxpt:gpio_info>
</efxpt:design_db>
""",
    ],
)
def test_isf_to_xml_sets_unused_pin_state(
    tool_fixture, monkeypatch, tmp_path, peri_xml
):
    # Run the generated isf_to_xml.py against a fake DesignAPI whose save_as
    # writes a peri.xml like Efinity's, and check the state is patched.
    monkeypatch.setenv("EFINITY_HOME", "path/to/efinity/intallation")
    tool_options = dict(TOOL_OPTIONS, unused_pin_state="input with weak pulldown")
    tf = tool_fixture(
        "efinity",
        tool_options=tool_options,
        files=FILES_WITH_ISF,
        ref_subdir="unused_pin_state",
    )
    tf.tool.configure()

    api_dir = tmp_path / "pt" / "bin" / "api_service"
    api_dir.mkdir(parents=True)
    (api_dir / "__init__.py").write_text("")
    (api_dir / "design.py").write_text(
        "class DesignAPI:\n"
        "    def __init__(self, gui):\n"
        "        pass\n"
        "    def create(self, name, part, workdir):\n"
        "        pass\n"
        "    def import_design(self, isf_file):\n"
        "        pass\n"
        "    def generate(self, enable_bitstream):\n"
        "        pass\n"
        "    def save_as(self, peri_file):\n"
        f"        with open(peri_file, 'w') as f:\n"
        f"            f.write({peri_xml!r})\n"
    )

    env = dict(os.environ, EFXPT_HOME=str(tmp_path / "pt"))
    subprocess.run(
        [sys.executable, "isf_to_xml.py", "design", "T8F81", "isf_file.isf"],
        cwd=tf.tool.work_root,
        env=env,
        check=True,
    )

    patched = (tf.tool.work_root / "design.peri.xml").read_text()
    assert '<efxpt:global_unused_config state="input with weak pulldown"/>' in patched
    assert "pullup" not in patched


def test_tool_efinity_invalid_unused_pin_state(tool_fixture, monkeypatch):
    monkeypatch.setenv("EFINITY_HOME", "path/to/efinity/intallation")
    tool_options = dict(TOOL_OPTIONS, unused_pin_state="input floating")
    with pytest.raises(RuntimeError) as e:
        tool_fixture("efinity", tool_options=tool_options, files=FILES_WITH_ISF)
    assert "Invalid unused_pin_state 'input floating'" in str(e.value)
    assert "input with weak pullup, input with weak pulldown" in str(e.value)


def test_tool_efinity_unused_pin_state_without_isf(tool_fixture, monkeypatch):
    monkeypatch.setenv("EFINITY_HOME", "path/to/efinity/intallation")
    tool_options = dict(TOOL_OPTIONS, unused_pin_state="input with weak pulldown")
    with pytest.raises(RuntimeError) as e:
        tool_fixture("efinity", tool_options=tool_options)
    assert "unused_pin_state option requires an ISF file" in str(e.value)
