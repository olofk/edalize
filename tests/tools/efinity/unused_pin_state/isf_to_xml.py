import os
import sys
import re

sys.path.append(os.environ["EFXPT_HOME"] + "/bin")

from api_service.design import DesignAPI

design = DesignAPI(False)

name = sys.argv[1]
part = sys.argv[2]
workdir = "."
isf_file = sys.argv[3]
design.create(name, part, workdir)
design.import_design(isf_file)
design.generate(enable_bitstream=False)
design.save_as(name + ".peri.xml")

# The unused pin state is not part of the ISF file and the DesignAPI has no
# way to set it, so patch the global_unused_config element of the generated
# peri.xml file directly.
unused_pin_state = "input with weak pulldown"
peri_file = name + ".peri.xml"
with open(peri_file) as f:
    peri_xml = f.read()

pattern = re.compile(r'(<efxpt:global_unused_config\s+state=")[^"]*(")')
if pattern.search(peri_xml):
    peri_xml = pattern.sub(
        lambda m: m.group(1) + unused_pin_state + m.group(2), peri_xml, count=1
    )
elif "</efxpt:gpio_info>" in peri_xml:
    element = '        <efxpt:global_unused_config state="{}"/>\n'.format(
        unused_pin_state
    )
    peri_xml = peri_xml.replace(
        "</efxpt:gpio_info>", element + "    </efxpt:gpio_info>", 1
    )
else:
    raise RuntimeError(
        "Could not set unused pin state: no global_unused_config element "
        "or gpio_info section found in " + peri_file
    )

with open(peri_file, "w") as f:
    f.write(peri_xml)
