"""Search necessary nominal-path conditions independently of irrelevant branches."""
from pathlib import Path
import sys
from bounds import series
from interact import HERE
import xml.etree.ElementTree as ET


def decode(path):
    instance = ET.parse(path).getroot().find("instance")
    return {f.get("label"):[[a.get("label") for a in t] for t in f.findall("tuple")]
            for f in instance.findall("field") if f.get("label") not in ("First","Next")}


def jobs():
    for name,expr in {
        "pathLabel": "valid and collision",
        "pathHost": "valid and change and not collision",
        "oneHost": "valid and change and not collision and one fused and lone nps",
        "oneLoose": "baseline and change and not collision and one fused and lone nps",
        "pathLoose": "baseline and collision",
        "pathLooseHost": "baseline and change and not collision",
        "pathActive": "valid and some a.nps and some a.noms",
    }.items():
        yield name,(HERE/"spine.als").read_text(),expr,decode


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True)
    for job in jobs():
        series(job,folder,13,20,30,"glucose")
