#!/usr/bin/env python3
import argparse
import re
import zipfile
from pathlib import Path


def read_header(filepath: Path) -> str:
    """Read slicer metadata from the top/bottom of .gcode or inside a .3mf archive."""
    suffix = filepath.suffix.lower()
    if suffix == ".gcode":
        text = filepath.read_text(errors="ignore")
        return text[:20000] + "\n" + text[-20000:]
    elif suffix == ".3mf":
        chunks = []
        with zipfile.ZipFile(filepath, "r") as zf:
            for name in zf.namelist():
                if name.endswith(".gcode"):
                    gcode = zf.read(name).decode("utf-8", errors="ignore")
                    chunks.append(gcode[:20000] + "\n" + gcode[-20000:])
                elif name.endswith("slice_info.config"):
                    chunks.append(zf.read(name).decode("utf-8", errors="ignore"))
        return "\n".join(chunks)
    return ""


def extract_metadata(header: str) -> tuple[str, str]:
    """Extract filament type and estimated print duration from slicer metadata."""
    # 1. Material: match '; filament_type = PETG' or XML 'type="PETG"'
    mat_match = re.search(r";\s*filament_type\s*=\s*([^\r\n]+)", header)
    if mat_match:
        materials = [m.strip() for m in mat_match.group(1).split(";") if m.strip()]
        unique_mats = list(dict.fromkeys(materials))
        material = "-".join(unique_mats).replace(" ", "") if unique_mats else "UnknownMat"
    else:
        xml_mats = re.findall(r'<filament[^>]*type="([^"]+)"', header)
        unique_mats = list(dict.fromkeys(xml_mats))
        material = "-".join(unique_mats).replace(" ", "") if unique_mats else "UnknownMat"

    # 2. Time: match G-code '; estimated printing time ... = 1h 23m 45s'
    #    OR '; total estimated time: 1h 23m 45s' OR slice_info.config 'prediction="5025"'
    time_match = re.search(
        r";\s*(?:total )?estimated (?:printing )?time[^=:]*[=:]\s*([^\r\n]+)",
        header,
        re.IGNORECASE,
    )
    if time_match:
        raw_time = time_match.group(1).strip()
        hm = re.findall(r"\d+[dhm]", raw_time)
        duration = "".join(hm) if hm else raw_time.replace(" ", "")
    else:
        sec_match = re.search(r'key="prediction"\s+value="(\d+)"', header)
        if sec_match:
            total_mins = int(sec_match.group(1)) // 60
            hours, mins = divmod(total_mins, 60)
            duration = f"{hours}h{mins}m" if hours else f"{mins}m"
        else:
            duration = "UnknownTime"

    return material, duration


def rename_file(filepath: Path) -> None:
    """Rename a single sliced file using its extracted material and print time."""
    if not filepath.exists():
        print(f"Error: File '{filepath}' does not exist.")
        return

    header = read_header(filepath)
    if not header:
        print(f"Skipping '{filepath.name}': No slicer G-code metadata found.")
        return

    material, duration = extract_metadata(header)

    # Preserve compound extensions like .gcode.3mf
    if filepath.name.lower().endswith(".gcode.3mf"):
        stem = filepath.name[:-10]
        ext = filepath.name[-10:]
    else:
        stem = filepath.stem
        ext = filepath.suffix

    new_name = f"{stem}_{material}_{duration}{ext}"
    new_path = filepath.with_name(new_name)

    if new_path == filepath:
        print(f"Unchanged: {filepath.name}")
        return

    filepath.rename(new_path)
    print(f"Renamed: {filepath.name} -> {new_name}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Rename 3D print files exported from Bambu Studio, PrusaSlicer, or OrcaSlicer with material and print time."
    )
    parser.add_argument("files", nargs="+", help="One or more .gcode or sliced .3mf files to rename")
    args = parser.parse_args()

    for f in args.files:
        rename_file(Path(f))


if __name__ == "__main__": 
    main() 
                 