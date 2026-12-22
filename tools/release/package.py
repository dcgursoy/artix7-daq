"""Collects the Rev A release in release/RevA and writes MANIFEST.sha256.

  python tools/release/package.py

Run it after the output jobs, check_fab.py, make_bom.py and assembly_drawing.py. The output folder is not in git, so
the release is a copy. The script stops when a file is missing or older than the board or a sheet."""
import hashlib, shutil, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Project Outputs for Artix7_DAQ"
FAB, ASM, DOCS = (OUT / "Outputs" / n for n in ("Fab", "Assembly", "Docs"))
REL, NAME = ROOT / "release" / "RevA", "Artix7_DAQ_RevA"
GERBERS = [FAB / f"Artix7_DAQ.{e}" for e in "GTO GTP GTS GTL G1 G2 G3 G4 GBL GBS GBP GBO GM1".split()]
DRILLS = [FAB / f"Artix7_DAQ{e}" for e in ("-RoundHoles-Plated.TXT", "-RoundHoles-NonPlated.TXT", "-SlotHoles-Plated.TXT", ".DRR")]
NOTES = ROOT / "docs" / "fab_notes.md"
COPIES = {f"{NAME}_ODB.zip": FAB / "Artix7_DAQ.zip", f"{NAME}_Board.step": ASM / "Artix7_DAQ.step",
          f"{NAME}_Schematics.pdf": OUT / "Schematic Prints.PDF", f"{NAME}_Assembly.pdf": DOCS / f"{NAME}_Assembly.pdf",
          "FAB_NOTES_ADQ-FAB-A.md": NOTES, "README.md": ROOT / "docs" / "release_notes.md",
          **{f"{NAME}_{n}.csv": ASM / f"{NAME}_{n}.csv" for n in ("BOM_JLCPCB", "BOM_full", "CPL_JLCPCB")}}


def main():
    made = GERBERS + DRILLS + [p for p in COPIES.values() if p.suffix != ".md"]
    board = (ROOT / "Artix7_DAQ.PcbDoc").stat().st_mtime
    sheets = max(p.stat().st_mtime for p in ROOT.glob("*.SchDoc"))
    bad = [f"missing {p.name}" for p in made if not p.exists()]
    for p in made:
        if p.exists() and p.stat().st_mtime < (sheets if p.suffix == ".PDF" else board if p in GERBERS + DRILLS else max(board, sheets)):
            bad.append(f"{p.name} is older than the design")
    if bad:
        print("\n".join(bad))
        return 1
    REL.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(REL / f"{NAME}_Gerber_Drill.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for p in GERBERS + DRILLS:
            z.write(p, p.name)
        z.write(NOTES, "FAB_NOTES_ADQ-FAB-A.md")
    for name, p in COPIES.items():
        shutil.copyfile(p, REL / name)
    (REL / ".gitattributes").write_bytes(b"# The files are kept byte for byte, so that MANIFEST.sha256 stays true in every checkout\n* -text\n")
    files = sorted(p for p in REL.iterdir() if p.name not in ("MANIFEST.sha256", ".gitattributes"))
    extra = [p.name for p in files if p.name not in COPIES and p.name != f"{NAME}_Gerber_Drill.zip"]
    (REL / "MANIFEST.sha256").write_bytes("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files).encode())
    with zipfile.ZipFile(REL / f"{NAME}_Gerber_Drill.zip") as z:
        same = all(z.read(p.name) == p.read_bytes() for p in GERBERS + DRILLS)
    print(f"{len(files)} files, {sum(p.stat().st_size for p in files) / 1e6:.1f} MB, zip holds {len(GERBERS)} Gerber and {len(DRILLS)} drill files, {'equal to' if same else 'DIFFERENT FROM'} the checked ones")
    if extra:
        print("not from this script", extra)
    return 0 if same and not extra else 1


if __name__ == "__main__":
    sys.exit(main())
