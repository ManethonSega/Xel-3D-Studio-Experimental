"""Pair standard 3MF build transforms with OrcaSlicer project plate membership.

Only handles Xel's own, already validated meshes. No profiles, G-code or scripts
are imported from a third party. Keep slicer evidence separate from production.
"""

import hashlib, io, json, math, re, zipfile
from pathlib import Path
from xml.sax.saxutils import escape

MODEL = "3D/3dmodel.model"
SETTINGS = "Metadata/model_settings.config"
PROJECT = "Metadata/project_settings.config"
INDEX = "Metadata/xel.json"
FILE = "Plates/Xel.3mf"
PRE = '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
SUF = "</build></model>"
TAG = '<metadata name="Application">OrcaSlicer-2.5.5+Xel.0.38.0</metadata><metadata name="Designer">Xel 3D Studio</metadata><metadata name="BambuStudio:3mfVersion">1</metadata>'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def members(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return {k: z.read(k) for k in z.namelist()}


def pack(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as z:
        for name, value in files.items():
            z.writestr(name, value)
    return stream.getvalue()


def metadata(key, value):
    return '<metadata key="%s" value="%s"/>' % (
        key,
        escape(str(value), {'"': "&quot;"}),
    )


def combine(parts, bed):
    w, h, z = bed
    cols = math.ceil(math.sqrt(len(parts)))
    objects, items, settings, plates, records = [], [], [], [], []
    for i, (name, raw, assisted) in enumerate(parts):
        files = members(raw)
        model = files[MODEL].decode()
        dx, dy = (i % cols) * 1.2 * w, -(i // cols) * 1.2 * h
        ids = []
        record = dict(
            number=i + 1,
            file=name,
            origin=[dx, dy],
            assisted=assisted,
            objects=ids,
            modelHash=sha(files[MODEL]),
        )
        resources, build = model.split("</resources><build>")
        materials = re.findall(r"<basematerials .*?</basematerials>", resources)
        if materials:
            objects.append(materials[0].replace('id="900"', f'id="{100000+i}"'))
        source = re.findall(r"<object .*?</object>", resources)
        placements = re.findall(r"<item .*?/>", build)
        if not source or len(source) != len(placements):
            raise ValueError("Incomplete plate")
        tag = (
            metadata("plater_id", i + 1)
            + metadata("plater_name", f"Plate {i+1}")
            + metadata("locked", "false")
        )
        for j, (obj, item) in enumerate(zip(source, placements), 1):
            uid = len(items) + 1
            label = re.search('name="([^"]+)"', obj)[1]
            pos = re.search('transform="([^"]+)"', item)[1].split()
            if len(pos) != 12 or not item.startswith(f'<item objectid="{j}"'):
                raise ValueError("Invalid plate placement")
            ids.append(dict(id=uid, name=label, x=pos[9], y=pos[10]))
            pos[9] = format(float(pos[9]) + dx, ".14g")
            pos[10] = format(float(pos[10]) + dy, ".14g")
            items.append(f'<item objectid="{uid}" transform="{" ".join(pos)}"/>')
            objects.append(
                obj.replace(f'<object id="{j}"', f'<object id="{uid}"', 1).replace(
                    ' pid="900"', f' pid="{100000+i}"'
                )
            )
            settings.append(
                f'<object id="{uid}">'
                + metadata("name", label)
                + metadata("extruder", 1)
                + "</object>"
            )
            tag += (
                "<model_instance>"
                + metadata("object_id", uid)
                + metadata("instance_id", 0)
                + metadata("identify_id", uid)
                + "</model_instance>"
            )
        plates.append("<plate>" + tag + "</plate>")
        records.append(record)
    files[MODEL] = (
        PRE.replace(
            "<model ",
            '<model xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" ',
        )
        + TAG
        + "<resources>"
        + "".join(objects)
        + "</resources><build>"
        + "".join(items)
        + SUF
    )
    files[SETTINGS] = (
        '<?xml version="1.0" encoding="UTF-8"?><config>'
        + "".join(settings + plates)
        + "</config>"
    )
    files[PROJECT] = json.dumps(
        dict(
            printable_area=["0x0", f"{w}x0", f"{w}x{h}", f"0x{h}"],
            printable_height=str(z),
        )
    )
    files[INDEX] = json.dumps(dict(bed=bed, plates=records))
    files["[Content_Types].xml"] = files["[Content_Types].xml"].replace(
        b"</Types>",
        b'<Default Extension="config" ContentType="application/octet-stream"/><Default Extension="json" ContentType="application/json"/></Types>',
    )
    return pack(files), records


def individual(data):
    # Reconstruct per-bed geometry only inside a subsequent slicing trial.
    f = members(data)
    obj = re.findall(r"<object .*?</object>", f[MODEL].decode())
    mats = {
        int(k): v
        for k, v in re.findall(
            r'<basematerials id="(\d+)">(.*?)</basematerials>', f[MODEL].decode()
        )
    }
    for i, p in enumerate(json.loads(f[INDEX])["plates"]):
        res, build = [], []
        if i + 100000 in mats:
            res.append(
                '<basematerials id="900">' + mats[i + 100000] + "</basematerials>"
            )
        for j, part in enumerate(p["objects"], 1):
            uid = part["id"]
            res.append(
                obj[uid - 1]
                .replace(f'<object id="{uid}"', f'<object id="{j}"', 1)
                .replace(f' pid="{100000+i}"', ' pid="900"')
            )
            build.append(
                f'<item objectid="{j}" transform="1 0 0 0 1 0 0 0 1 {part["x"]} {part["y"]} 0"/>'
            )
        model = (
            PRE
            + "<resources>"
            + "".join(res)
            + "</resources><build>"
            + "".join(build)
            + SUF
        ).encode()
        if sha(model) != p["modelHash"]:
            raise ValueError("Plate geometry mismatch")
        yield p, model


def original(z):
    data = z.read(FILE)
    files = members(data)
    for p, model in individual(data):
        if p["assisted"]:
            model = z.read(f'Checks/Clean-{p["number"]}.xml')
        yield pack(
            {k: files[k] for k in ["[Content_Types].xml", "_rels/.rels"]}
            | {MODEL: model}
        )


def finish(result, bed):
    with zipfile.ZipFile("Print.zip") as src:
        names = src.namelist()
        base = sorted(
            (x for x in names if x.startswith("Plates/") and x.endswith(".3mf")),
            key=lambda x: (
                int(re.search(r"(\d+)\.3mf", x)[1])
                if re.search(r"(\d+)\.3mf", x)
                else 0
            ),
        )
        if not base:
            raise ValueError("No print plates")
        extras = {}
        parts = []
        for i, k in enumerate(base, 1):
            alt = "Breakaway/" + Path(k).name
            if alt in names:
                extras[f"Checks/Clean-{i}.xml"] = members(src.read(k))[MODEL]
            parts.append(
                (Path(k).name, src.read(alt if alt in names else k), alt in names)
            )
        data, records = combine(parts, bed)
        # Re-read the finished project and compare the mesh of each bed to its own input.
        if sum(1 for _ in individual(data)) != len(parts):
            raise ValueError("Incomplete project")
        summary = dict(
            file=FILE,
            sha256=sha(data),
            plates=len(records),
            bed=bed,
            breakaway=[p["number"] for p in records if p["assisted"]],
        )
        result["printProject"] = summary
        report = json.loads(src.read("Report.json"))
        report["printProject"] = summary
        with zipfile.ZipFile("Project.zip", "w", zipfile.ZIP_DEFLATED) as dest:
            for k in names:
                if not k.endswith(".3mf") and k != "Report.json":
                    dest.writestr(k, src.read(k))
            for k, b in extras.items():
                dest.writestr(k, b)
            dest.writestr("Report.json", json.dumps(report, indent=2))
            dest.writestr(FILE, data, compress_type=zipfile.ZIP_STORED)
            dest.writestr(
                "Print instructions.txt",
                "Open Plates/Xel.3mf as an OrcaSlicer project. Check printer, material, plate positions and supports before slicing. No printer commands included.\nBreakaway fins included on plates "
                + str(summary["breakaway"])
                + ". STL files are clean. Slice records describe intermediate checks.\n",
            )
    Path("Project.zip").replace("Print.zip")
