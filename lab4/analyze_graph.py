#!/usr/bin/env python3
"""Calculate graph metrics and render graph.svg from adjacency.csv."""

import csv
from collections import deque
from html import escape
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
MATRIX_PATH = BASE_DIR / "adjacency.csv"
SVG_PATH = BASE_DIR / "graph.svg"
SOURCE = "BUYER"
GOAL = "TASKS"
SELECTED_FAILURE = "ANALYZER"

LABELS = {
    "BUYER": "Покупатели",
    "PLATFORM": "Маркетплейс",
    "REVIEW_SET": "Партия отзывов",
    "ANALYZER": "AI-анализатор",
    "MANAGER": "Менеджер",
    "TASKS": "Реестр задач",
    "OWNER": "Владелец / команда",
    "SUPPORT": "Поддержка",
    "DRAFT": "Черновик ответа",
}

EDGE_LABELS = {
    ("BUYER", "PLATFORM"): "отзыв",
    ("PLATFORM", "BUYER"): "публичный ответ",
    ("PLATFORM", "REVIEW_SET"): "ручная передача отзывов",
    ("MANAGER", "REVIEW_SET"): "выбор SKU и периода",
    ("REVIEW_SET", "ANALYZER"): "пакет для анализа",
    ("ANALYZER", "MANAGER"): "темы, частота, основания",
    ("MANAGER", "PLATFORM"): "одобренный ответ",
    ("MANAGER", "TASKS"): "решение и приоритет",
    ("MANAGER", "SUPPORT"): "контекст проблемы",
    ("TASKS", "OWNER"): "назначенная проверка",
    ("OWNER", "TASKS"): "статус проверки",
    ("SUPPORT", "DRAFT"): "текст ответа",
    ("DRAFT", "MANAGER"): "черновик на проверку",
}

POSITIONS = {
    "BUYER": (110, 165),
    "PLATFORM": (340, 165),
    "REVIEW_SET": (570, 165),
    "ANALYZER": (800, 165),
    "MANAGER": (1000, 165),
    "TASKS": (1180, 165),
    "OWNER": (1180, 500),
    "SUPPORT": (900, 500),
    "DRAFT": (620, 500),
}

RADIUS = 56
WIDTH = 1300
HEIGHT = 660


def read_matrix(path):
    with path.open(encoding="utf-8", newline="") as source:
        rows = list(csv.reader(source))
    if not rows or rows[0][0] != "node_id":
        raise ValueError("CSV must start with a node_id column")

    nodes = rows[0][1:]
    if not nodes or len(nodes) != len(set(nodes)):
        raise ValueError("Node IDs must be non-empty and unique")
    if [row[0] for row in rows[1:]] != nodes:
        raise ValueError("Matrix row IDs must match column IDs in the same order")

    matrix = []
    for row in rows[1:]:
        if len(row) != len(nodes) + 1:
            raise ValueError(f"Wrong number of columns in row {row[0]}")
        values = [int(value) for value in row[1:]]
        if any(value not in (0, 1) for value in values):
            raise ValueError("This script expects a binary adjacency matrix")
        matrix.append(values)

    if any(matrix[i][i] for i in range(len(nodes))):
        raise ValueError("Self-loops are not used in this model")
    if SOURCE not in nodes or GOAL not in nodes:
        raise ValueError("Source and goal nodes must exist in the matrix")
    if set(nodes) != set(LABELS) or set(nodes) != {node for edge in EDGE_LABELS for node in edge}:
        raise ValueError("Update LABELS and EDGE_LABELS when changing graph nodes")
    return nodes, matrix


def neighbors(nodes, matrix, node, allowed=None):
    allowed = set(nodes) if allowed is None else set(allowed)
    index = {name: i for i, name in enumerate(nodes)}
    row = matrix[index[node]]
    return [target for target in nodes if target in allowed and row[index[target]]]


def shortest_path(nodes, matrix, source, target, removed=()):
    removed = set(removed)
    if source in removed or target in removed:
        return None
    queue = deque([source])
    previous = {source: None}
    while queue:
        current = queue.popleft()
        if current == target:
            path = []
            while current is not None:
                path.append(current)
                current = previous[current]
            return list(reversed(path))
        for adjacent in neighbors(nodes, matrix, current):
            if adjacent not in removed and adjacent not in previous:
                previous[adjacent] = current
                queue.append(adjacent)
    return None


def weak_components(nodes, matrix, removed=()):
    removed = set(removed)
    remaining = set(nodes) - removed
    components = []
    while remaining:
        first = min(remaining)
        component = {first}
        queue = deque([first])
        remaining.remove(first)
        while queue:
            current = queue.popleft()
            linked = set(neighbors(nodes, matrix, current, remaining))
            for candidate in list(remaining):
                if matrix[nodes.index(candidate)][nodes.index(current)]:
                    linked.add(candidate)
            for adjacent in linked:
                remaining.remove(adjacent)
                component.add(adjacent)
                queue.append(adjacent)
        components.append(component)
    return components


def render_svg(nodes, matrix):
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">',
        "<defs><marker id=\"arrow\" markerWidth=\"10\" markerHeight=\"10\" refX=\"8\" refY=\"3\" orient=\"auto\"><path d=\"M0,0 L0,6 L9,3 z\" fill=\"#334155\"/></marker></defs>",
        "<style>.node{fill:#fff;stroke:#1e3a8a;stroke-width:2}.edge{fill:none;stroke:#475569;stroke-width:2;marker-end:url(#arrow)}.label{font:13px Arial,sans-serif;fill:#334155}.nlabel{font:14px Arial,sans-serif;fill:#0f172a}.title{font:bold 22px Arial,sans-serif;fill:#0f172a}</style>",
        '<rect width="100%" height="100%" fill="#fff"/>',
        '<text x="32" y="36" class="title">Граф ручного разбора отзывов</text>',
        '<text x="32" y="60" class="label">Направленные ребра показывают передачу данных, решения и задач</text>',
    ]
    edges = []
    for i, source in enumerate(nodes):
        for j, target in enumerate(nodes):
            if matrix[i][j]:
                edges.append((source, target))

    for source, target in edges:
        x1, y1 = POSITIONS[source]
        x2, y2 = POSITIONS[target]
        dx, dy = x2 - x1, y2 - y1
        length = (dx * dx + dy * dy) ** 0.5
        ux, uy = dx / length, dy / length
        start = (x1 + ux * RADIUS, y1 + uy * RADIUS)
        end = (x2 - ux * RADIUS, y2 - uy * RADIUS)
        reciprocal = (target, source) in edges
        offset = 24 if reciprocal and source < target else (-24 if reciprocal else 0)
        control = ((start[0] + end[0]) / 2 - uy * offset, (start[1] + end[1]) / 2 + ux * offset)
        path = f"M{start[0]:.1f},{start[1]:.1f} Q{control[0]:.1f},{control[1]:.1f} {end[0]:.1f},{end[1]:.1f}"
        elements.append(f'<path d="{path}" class="edge"/>')
        label_x = 0.25 * start[0] + 0.5 * control[0] + 0.25 * end[0]
        label_y = 0.25 * start[1] + 0.5 * control[1] + 0.25 * end[1] - 5
        text = escape(EDGE_LABELS[(source, target)])
        elements.append(f'<text x="{label_x:.1f}" y="{label_y:.1f}" text-anchor="middle" class="label">{text}</text>')

    for node in nodes:
        x, y = POSITIONS[node]
        elements.append(f'<circle cx="{x}" cy="{y}" r="{RADIUS}" class="node"/>')
        elements.append(f'<text x="{x}" y="{y - 2}" text-anchor="middle" class="nlabel">{escape(LABELS[node])}</text>')
        elements.append(f'<text x="{x}" y="{y + 18}" text-anchor="middle" class="label">{node}</text>')
    elements.append("</svg>")
    SVG_PATH.write_text("\n".join(elements) + "\n", encoding="utf-8")


def main():
    nodes, matrix = read_matrix(MATRIX_PATH)
    index = {node: i for i, node in enumerate(nodes)}
    if set(EDGE_LABELS) != {
        (source, target)
        for i, source in enumerate(nodes)
        for j, target in enumerate(nodes)
        if matrix[i][j]
    }:
        raise ValueError("EDGE_LABELS must describe every and only non-zero matrix entry")

    print(f"Вершин: {len(nodes)}; направленных ребер: {sum(map(sum, matrix))}")
    print("\nСтепени вершин (направленный граф):")
    for node in nodes:
        out_degree = sum(matrix[index[node]])
        in_degree = sum(matrix[row][index[node]] for row in range(len(nodes)))
        print(f"- {node}: входящая={in_degree}, исходящая={out_degree}, всего={in_degree + out_degree}")

    path = shortest_path(nodes, matrix, SOURCE, GOAL)
    print(f"\nКратчайший путь {SOURCE} -> {GOAL}: {' -> '.join(path) if path else 'нет пути'}")
    baseline_components = weak_components(nodes, matrix)
    print(f"Слабосвязных компонент до отказа: {len(baseline_components)}")

    cut_nodes = []
    print("\nПроверка отказа внутренних вершин:")
    for node in nodes:
        if node in {SOURCE, GOAL}:
            continue
        alternate_path = shortest_path(nodes, matrix, SOURCE, GOAL, removed={node})
        component_count = len(weak_components(nodes, matrix, removed={node}))
        print(
            f"- без {node}: путь до {GOAL} {'есть' if alternate_path else 'пропал'}, "
            f"слабых компонент={component_count}"
        )
        if alternate_path is None:
            cut_nodes.append(node)

    if SELECTED_FAILURE not in cut_nodes:
        raise ValueError(f"Selected failure node {SELECTED_FAILURE} is not a calculated cut node")
    critical = SELECTED_FAILURE
    print(f"\nВнутренние точки разрыва пути: {', '.join(cut_nodes) if cut_nodes else 'нет'}")
    print(f"Выбранная продуктовая точка отказа: {critical} (единственный узел AI-группировки и анализа)")
    print(f"Слабосвязных компонент без {critical}: {len(weak_components(nodes, matrix, removed={critical}))}")
    render_svg(nodes, matrix)
    print(f"Граф записан в {SVG_PATH}")


if __name__ == "__main__":
    main()
