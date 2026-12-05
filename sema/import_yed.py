"""Import directed name pairs from a yEd ``.graphml`` XML file.

GraphML stores node IDs in ``node/@id`` and connections in
``edge/@source`` and ``edge/@target``. The yWorks extension stores the
displayed shape text in ``y:NodeLabel`` and arrowheads in ``y:Arrows``.
See https://docs.yworks.com/yfilesajax/yfiles-for-java/doc/developers-guide/graphml.html
for an example of this format.
"""

import logging
from os import PathLike
from xml.etree import ElementTree as ET


logger = logging.getLogger(__name__)

_GRAPHML = "{http://graphml.graphdrawing.org/xmlns}"
_YWORKS = "{http://www.yworks.com/xml/graphml}"


def _edge_pairs(edge: ET.Element, directed_default: bool) -> list[tuple[str, str]]:
    """Resolve visual arrowheads, falling back to GraphML edge direction."""
    source = edge.get("source")
    target = edge.get("target")
    if source is None or target is None:
        return []

    arrows = edge.find(f"{_GRAPHML}data//{_YWORKS}Arrows")
    if arrows is not None:
        pairs = []
        if arrows.get("target", "none") != "none":
            pairs.append((source, target))
        if arrows.get("source", "none") != "none":
            pairs.append((target, source))
        return pairs

    directed = edge.get("directed")
    is_directed = directed in ("true", "1") if directed is not None else directed_default
    return [(source, target)] if is_directed else []


def import_yed(file_path: str | PathLike[str]) -> list[tuple[str, str]]:
    """Read yEd GraphML and return ``(from_name, to_name)`` for each arrow.

    The first nonempty ``y:NodeLabel`` in a node's own data supplies its
    name; colons are replaced with spaces and surrounding whitespace is removed.
    Nodes without directed connections are ignored. Among connected nodes
    with the same name, keep the first in document order, log an error for
    each later occurrence, and discard every edge incident to that node.
    Connected nodes without a nonempty label are logged and skipped, too.

    A target arrow gives source-to-target direction, a source arrow reverses
    it, and arrows at both ends give two pairs. Explicitly arrowless lines
    are ignored. Without yWorks arrow metadata, use ``edge/@directed`` or
    the enclosing graph's ``edgedefault``. Edge order and parallel arrows
    are preserved. File access and XML parsing errors propagate to callers.
    """
    root = ET.parse(file_path).getroot()
    if root.tag != f"{_GRAPHML}graphml":
        raise ValueError("Expected a GraphML document in the GraphML XML namespace")

    defaults = {
        edge: graph.get("edgedefault") == "directed"
        for graph in root.iter(f"{_GRAPHML}graph")
        for edge in graph.findall(f"{_GRAPHML}edge")
    }
    edges = [
        pair
        for edge in root.iter(f"{_GRAPHML}edge")
        for pair in _edge_pairs(edge, defaults.get(edge, False))
    ]
    connected = {node_id for pair in edges for node_id in pair}

    names_by_id: dict[str, str] = {}
    first_id_by_name: dict[str, str] = {}
    for node in root.iter(f"{_GRAPHML}node"):
        node_id = node.get("id")
        if node_id not in connected:
            continue

        # Search only the node's data, never a nested group's graph.
        labels = node.findall(f"{_GRAPHML}data//{_YWORKS}NodeLabel")
        name = next(
            (
                text
                for label in labels
                if (text := "".join(label.itertext()).replace(":", " ").strip())
            ),
            "",
        )
        if not name:
            logger.error("Connected yEd node %r has no nonempty label; skipping it", node_id)
            continue
        if name in first_id_by_name:
            logger.error(
                "Duplicate yEd node name %r at node %r; keeping node %r and skipping this occurrence",
                name,
                node_id,
                first_id_by_name[name],
            )
            continue

        first_id_by_name[name] = node_id
        names_by_id[node_id] = name

    return [
        (names_by_id[source], names_by_id[target])
        for source, target in edges
        if source in names_by_id and target in names_by_id
    ]
