import logging
import os
import re
import shlex
import subprocess

from edalize.tools.edatool import Edatool
from edalize.utils import EdaCommands

logger = logging.getLogger(__name__)


class Naja_schematic(Edatool):

    description = "Interactive schematic viewer for Verilog, SystemVerilog and VHDL. Setting VHDL generics requires naja-schematic 0.9.0 or later"

    TOOL_OPTIONS = {
        "naja_schematic_options": {
            "type": "str",
            "desc": "Additional options for the interactive naja-schematic viewer",
            "list": True,
        },
        "render_options": {
            "type": "str",
            "desc": "Options for naja-schematic render, which draws parts of the design to an image file without opening the viewer. Must select what to draw with at least one of *--instance*, *--net* and *--trace*. When set, the image becomes the default target and the viewer is still available as the build-gui target",
            "list": True,
        },
        "render_format": {
            "type": "str",
            "desc": "Image format used with render_options. Allowed values are *svg* (default) and *png*",
        },
    }

    def get_version(self):
        """
        Get tool version.

        This gets the version by running "naja-schematic --version" and parsing
        the output. Releases before 0.9.0 don't have that option, for them
        "<0.9.0" is returned. If the version can't be found, e.g. because
        naja-schematic isn't installed, "unknown" is returned.
        """
        try:
            result = subprocess.run(
                ["naja-schematic", "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            return "unknown"
        if "unrecognized arguments: --version" in result.stderr:
            return "<0.9.0"
        match = re.match(r"naja-schematic (\S+)", result.stdout)
        return match.group(1) if match else "unknown"

    def _check_generic_support(self):
        # With a launcher, the tool that will run is not necessarily the one
        # that is installed here
        if os.environ.get("EDALIZE_LAUNCHER"):
            return
        if self.get_version() == "<0.9.0":
            logger.warning(
                "Setting VHDL generics requires naja-schematic 0.9.0 or later, "
                "but the installed version is older"
            )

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
                self._check_generic_support()
            design = ["--vhdl"] + vhdl_files
            for k, v in self.generic.items():
                # Values are VHDL expressions, or plain text for string generics
                generic = f"{k}={self._param_value_str(v, bool_is_str=True)}"
                # Quote for the shell, and escape $ for make
                design += ["--generic", shlex.quote(generic).replace("$", "$$")]
            depfiles = vhdl_files
        else:
            raise RuntimeError("naja-schematic needs Verilog or VHDL source files")

        if self.toplevel:
            design += ["--top", self.toplevel]

        commands = EdaCommands()

        # The viewer is interactive and has no output file. The target is never
        # created, so that make opens the viewer every time.
        target = "build-gui"
        commands.add(
            ["naja-schematic"]
            + design
            + ["--open"]
            + self.tool_options.get("naja_schematic_options", []),
            [target],
            depfiles,
        )

        render_options = self.tool_options.get("render_options", [])
        if render_options:
            render_format = self.tool_options.get("render_format", "svg")
            if render_format not in ("svg", "png"):
                raise RuntimeError(
                    f"Invalid render_format '{render_format}' for naja-schematic. "
                    "Allowed values are svg and png"
                )
            target = f"{self.name}.{render_format}"
            commands.add(
                ["naja-schematic", "render"]
                + design
                + [f"--{render_format}", target]
                + render_options,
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
