import logging

from edalize.tools.edatool import Edatool
from edalize.utils import EdaCommands

logger = logging.getLogger(__name__)


class Naja_schematic(Edatool):

    description = "Interactive schematic viewer for Verilog, SystemVerilog and VHDL"

    TOOL_OPTIONS = {
        "naja_schematic_options": {
            "type": "str",
            "desc": "Additional options for naja-schematic",
            "list": True,
        },
    }

    def setup(self, edam):
        super().setup(edam)

        incdirs: list[str] = []
        vlog_files = []
        vhdl_files = []
        depfiles = []
        defines = {}

        for f in self.files:
            file_type = f.get("file_type", "")
            if file_type.startswith(("systemVerilogSource", "verilogSource")):
                depfiles.append(f["name"])
                # All files share the same defines, there are none per file
                defines.update(f.get("define", {}))
                if not self._add_include_dir(f, incdirs):
                    vlog_files.append(f["name"])
            elif file_type.startswith("vhdlSource"):
                vhdl_files.append(f["name"])

        self.command_file = None
        if vlog_files:
            if vhdl_files:
                logger.warning(
                    "naja-schematic doesn't support mixed-language designs. "
                    "Ignoring VHDL files"
                )
            defines.update(self.vlogdefine)
            self.command_file = self.name + ".f"
            self.command_file_lines = [f"+incdir+{d}" for d in incdirs]
            for k, v in defines.items():
                self.command_file_lines.append(
                    f"+define+{k}={self._param_value_str(v)}"
                )
            for k, v in self.vlogparam.items():
                self.command_file_lines.append(
                    "-G {}={}".format(k, self._param_value_str(v, '\\"'))
                )
            self.command_file_lines += vlog_files
            design = ["--flist", self.command_file]
            depfiles.insert(0, self.command_file)
        elif vhdl_files:
            if self.generic:
                logger.warning(
                    "naja-schematic doesn't support setting VHDL generics. "
                    "Ignoring them"
                )
            design = ["--vhdl"] + vhdl_files
            depfiles = vhdl_files
        else:
            raise RuntimeError("naja-schematic needs Verilog or VHDL source files")

        if self.toplevel:
            design += ["--top", self.toplevel]

        # The viewer is interactive and has no output file. The target is never
        # created, so that make opens the viewer every time.
        target = "build-gui"
        commands = EdaCommands()
        commands.add(
            ["naja-schematic"]
            + design
            + ["--open"]
            + self.tool_options.get("naja_schematic_options", []),
            [target],
            depfiles,
        )

        commands.set_default_target(target)
        self.commands = commands

    def write_config_files(self):
        if self.command_file:
            self.update_config_file(
                self.command_file, "\n".join(self.command_file_lines) + "\n"
            )
