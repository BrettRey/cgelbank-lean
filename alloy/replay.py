"""Optional differential replay against local CGELBank and FHT implementations."""
import argparse
from contextlib import redirect_stderr
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("cgel", type=Path, help="directory containing cgel.py")
    cli.add_argument("--fht", type=Path, help="directory containing fusion_standard.py")
    args = cli.parse_args()
    if not __debug__:
        cli.error("the reference checks require Python assertions")
    sys.path.insert(0, str(args.cgel.resolve()))
    import cgel
    modules = [cgel]
    if args.fht:
        sys.path.insert(0, str(args.fht.resolve()))
        import fusion_standard as converter
        modules.append(converter)
    for module in modules:
        path = Path(module.__file__)
        print(path.name, sha256(path.read_bytes()).hexdigest())
    files = sorted(args.directory.glob("*.cgel"))
    if not files:
        cli.error("no .cgel files found")
    for file in files:
        block = file.read_text()
        cgel.nWarn = 0
        log = StringIO()
        try:
            with redirect_stderr(log):
                tree, = cgel.trees(StringIO(block), check_format=False)
                tree.draw()
                warnings = tree.validate()
            print(file.stem, warnings, "notices")
        except AssertionError as error:
            print(file.stem, "assertion", str(error).splitlines()[:1])
        if log.getvalue():
            print(log.getvalue().strip()[:400])
    if args.fht:
        def erase(block):
            return converter.canonicalize(block, superlatives=False)[0]
        a, b = [(args.directory/f"collision_removed-{k}.cgel").read_text() for k in "AB"]
        assert a != b and erase(a) == erase(b), "collision did not reproduce"
        print("Distinct source trees have identical §5.1 output.")
        for key in ("fusion_added", "fusion_removed", "fusion_control"):
            block = (args.directory/f"{key}-A.cgel").read_text()
            assert converter.cgelbank_view(erase(block)) == block, key
        print("All three fusion examples recover their source labels.")


if __name__ == "__main__":
    main()
