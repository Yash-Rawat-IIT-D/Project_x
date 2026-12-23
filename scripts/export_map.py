"""Export validated node and edge data from the Inkscape map."""

import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
import math
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SVG = ROOT / "art" / "vectors" / "map_wip.svg"
WEB_PATHS = ROOT / "public" / "assets" / "art" / "map-paths.svg"
LABEL = "{http://www.inkscape.org/namespaces/inkscape}label"
SVG = "{http://www.w3.org/2000/svg}"
MODES = {
    "Edges_Taxi": ("taxi", "yellow"),
    "Edges_Bus": ("bus", "bus"),
    "Edges_Underground": ("underground", "underground"),
}
ENDPOINT_TOLERANCE = 0.01
NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
PATH_TOKEN = re.compile(rf"{NUMBER}|[A-Za-z]|[^\s,]")
PATH_ARITY = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6}


def node_circle(element):
    x = float(element.attrib["cx"])
    y = float(element.attrib["cy"])
    radius = float(element.attrib["r"])
    transform = element.get("transform")
    if transform:
        match = re.fullmatch(rf"rotate\(\s*({NUMBER})\s*\)", transform)
        if not match:
            raise ValueError(f"unsupported node transform {transform!r}")
        angle = math.radians(float(match[1]))
        c, s = math.cos(angle), math.sin(angle)
        x, y = c * x - s * y, s * x + c * y
    if not all(map(math.isfinite, (x, y, radius))) or radius <= 0:
        raise ValueError("invalid center or radius")
    return (round(x, 10), round(y, 10)), radius


def path_endpoints(data):
    """Read one open path, including implicit and relative commands."""
    tokens = PATH_TOKEN.findall(data)
    x, y = 0.0, 0.0
    start = None
    command = None
    has_segment = False
    i = 0
    while i < len(tokens):
        if tokens[i].isalpha():
            command = tokens[i]
            i += 1
        operation = command.upper() if command else None
        if operation not in PATH_ARITY:
            raise ValueError(f"unsupported path command {command!r}")
        if start is None and operation != "M":
            raise ValueError("path must start with a move")
        count = PATH_ARITY[operation]
        args = tokens[i:i + count]
        if len(args) != count or any(not re.fullmatch(NUMBER, arg) for arg in args):
            raise ValueError(f"malformed coordinates for {command}")
        values = list(map(float, args))
        if not all(map(math.isfinite, values)):
            raise ValueError("nonfinite path coordinates")
        i += count
        relative = command.islower()
        if operation == "H":
            x = (x if relative else 0) + values[0]
        elif operation == "V":
            y = (y if relative else 0) + values[0]
        else:
            x = (x if relative else 0) + values[-2]
            y = (y if relative else 0) + values[-1]
        if operation == "M":
            if start is not None:
                raise ValueError("multiple subpaths")
            start = (x, y)
            command = "l" if relative else "L"
        else:
            has_segment = True
    if not has_segment or start == (x, y) or not all(map(math.isfinite, (x, y))):
        raise ValueError("edge must have distinct, finite endpoints")
    return start, (x, y)


def component_sizes(vertices, edges):
    neighbors = defaultdict(set)
    for edge in edges:
        a, b = edge["from"], edge["to"]
        neighbors[a].add(b)
        neighbors[b].add(a)
    unseen = set(vertices)
    sizes = []
    while unseen:
        stack = [unseen.pop()]
        size = 0
        while stack:
            node = stack.pop()
            size += 1
            new = neighbors[node] & unseen
            unseen.difference_update(new)
            stack.extend(new)
        sizes.append(size)
    return sorted(sizes, reverse=True)


def read_map(source):
    root = ET.parse(source).getroot()
    if root.tag != SVG + "svg" or root.get("transform"):
        raise ValueError("expected an untransformed SVG root")
    view_box = list(map(float, re.split(r"[\s,]+", root.attrib["viewBox"].strip())))
    if len(view_box) != 4 or not all(map(math.isfinite, view_box)) or min(view_box[2:]) <= 0:
        raise ValueError("invalid SVG viewBox")
    left, top, width, height = view_box
    errors = []
    warnings = []
    ids = Counter(element.get("id") for element in root.iter() if element.get("id"))
    errors.extend(f"duplicate SVG ID {name}" for name, count in ids.items() if count > 1)
    layers = {}
    for element in root:
        label = element.get(LABEL)
        if label != "Nodes" and not (label or "").startswith("Edges_"):
            continue
        if label not in MODES and label != "Nodes":
            raise ValueError(f"unsupported edge layer {label!r}")
        if label in layers or element.tag != SVG + "g" or element.get("transform"):
            raise ValueError(f"invalid, transformed, or duplicate layer {label!r}")
        layers[label] = element
    if "Nodes" not in layers or not len(layers["Nodes"]):
        raise ValueError("expected a nonempty Nodes layer")

    centers = {}
    radii = {}
    for element in layers["Nodes"]:
        name = element.get("id", "")
        match = re.fullmatch(r"node_([1-9][0-9]*)", name)
        if not match or element.tag != SVG + "circle":
            errors.append(f"expected a named node circle, got {name!r}")
            continue
        node = int(match[1])
        try:
            center, radius = node_circle(element)
        except (ValueError, KeyError) as exc:
            errors.append(f"{name}: {exc}")
            continue
        centers[node], radii[node] = center, radius
        x, y = center
        if not (left + radius <= x <= left + width - radius
                and top + radius <= y <= top + height - radius):
            errors.append(f"{name} extends outside the viewBox")
    for a, b in combinations(sorted(centers), 2):
        if math.dist(centers[a], centers[b]) < radii[a] + radii[b]:
            warnings.append(f"node_{a} and node_{b} circles overlap")

    edges = []
    geometry = {}
    seen = set()
    for layer, (mode, prefix) in MODES.items():
        if layer not in layers:
            continue
        for element in layers[layer]:
            name = element.get("id", "")
            match = re.fullmatch(rf"{prefix}_([1-9][0-9]*)_([1-9][0-9]*)", name)
            if not match or element.tag != SVG + "path" or element.get("transform"):
                errors.append(f"{layer}: invalid ID, element type, or transform for {name!r}")
                continue
            a, b = sorted(map(int, match.groups()))
            if a == b or a not in centers or b not in centers:
                errors.append(f"{name}: self-loop or missing node")
                continue
            key = (mode, a, b)
            if key in seen:
                errors.append(f"{name}: duplicate undirected {mode} edge {a}-{b}")
                continue
            seen.add(key)
            try:
                start, end = path_endpoints(element.get("d", ""))
            except ValueError as exc:
                errors.append(f"{name}: {exc}")
                continue
            assignments = [(start, end), (end, start)]
            p, q = min(assignments, key=lambda pair: max(
                math.dist(pair[0], centers[a]), math.dist(pair[1], centers[b])))
            for point, node in ((p, a), (q, b)):
                deviation = math.dist(point, centers[node])
                if deviation > ENDPOINT_TOLERANCE:
                    nearest = min(centers, key=lambda n: math.dist(point, centers[n]))
                    errors.append(f"{name}: endpoint is {deviation:.5f} SVG units from "
                                  f"node_{node} (nearest node_{nearest})")
            edges.append({"from": a, "to": b, "mode": mode})
            geometry[key] = element.attrib["d"]

    if errors:
        raise ValueError("\n".join(errors))
    if not edges:
        warnings.append("no transport edges found")
    for mode, _ in MODES.values():
        if sizes := network_sizes(edges, mode):
            if len(sizes) > 1:
                warnings.append(f"{mode} network has disconnected components of sizes {sizes}")
    if len(sizes := component_sizes(centers, edges)) > 1:
        warnings.append(f"combined network has disconnected components of sizes {sizes}")
    nodes = [
        {"id": n, "x": centers[n][0], "y": centers[n][1], "r": radii[n]}
        for n in sorted(centers)
    ]
    edges.sort(key=lambda edge: (edge["mode"], edge["from"], edge["to"]))
    return {"viewBox": view_box, "nodes": nodes, "edges": edges}, geometry, warnings


def network_sizes(edges, mode):
    routes = [edge for edge in edges if edge["mode"] == mode]
    stops = {edge[key] for edge in routes for key in ("from", "to")}
    return component_sizes(stops, routes)


def paths_svg(data, geometry):
    view_box = " ".join(map(str, data["viewBox"]))
    root = ET.Element("svg", {"xmlns": SVG[1:-1], "viewBox": view_box})
    for edge in data["edges"]:
        key = (edge["mode"], edge["from"], edge["to"])
        mode, a, b = key
        ET.SubElement(root, "path", {"id": f"{mode}-{a}-{b}", "d": geometry[key]})
    ET.indent(root)
    return ET.tostring(root, encoding="unicode") + "\n"


def write_text(output, content):
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with NamedTemporaryFile(dir=output.parent, mode="w", encoding="utf-8",
                                newline="\n", delete=False) as stream:
            temporary_path = Path(stream.name)
            stream.write(content)
        temporary_path.replace(output)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", nargs="?", type=Path, default=DEFAULT_SVG,
                        help="input SVG (default: art/vectors/map_wip.svg)")
    parser.add_argument("-o", "--output", type=Path,
                        help="output JSON path (default: data/map.json, or data/<svg-stem>.json)")
    args = parser.parse_args()
    source = args.svg
    if source.parent == Path(".") and not source.exists():
        source = DEFAULT_SVG.parent / source
    source = source.resolve()
    output = args.output or ROOT / "data" / (
        "map.json" if source == DEFAULT_SVG.resolve() else f"{source.stem}.json")
    if output.resolve() == source or output.suffix.lower() != ".json":
        parser.error("output must be a separate .json file")
    write_web_paths = source == DEFAULT_SVG.resolve() and output.resolve() == ROOT / "data" / "map.json"
    try:
        data, geometry, warnings = read_map(source)
        for warning in warnings:
            print(f"Warning: {warning}", file=sys.stderr)
        write_text(output, json.dumps(data, indent=2, allow_nan=False) + "\n")
        if write_web_paths:
            write_text(WEB_PATHS, paths_svg(data, geometry))
    except (ET.ParseError, KeyError, ValueError, OSError) as exc:
        parser.exit(1, f"Export failed: {exc}\n")
    print(f"Wrote {len(data['nodes'])} nodes and {len(data['edges'])} edges to {output}")
    if write_web_paths:
        print(f"Wrote browser path geometry to {WEB_PATHS}")
    for mode, _ in MODES.values():
        if sizes := network_sizes(data["edges"], mode):
            count = sum(edge["mode"] == mode for edge in data["edges"])
            print(f"  {mode}: {count} edges, {sum(sizes)} stops, {len(sizes)} component(s)")


if __name__ == "__main__":
    main()
