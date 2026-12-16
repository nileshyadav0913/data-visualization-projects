"""
Generate a professional Star-Schema ER Diagram in both draw.io (.drawio XML)
and high-resolution PNG (.png) formats.

Outputs:
    docs/diagrams/star_schema_er.drawio
    docs/diagrams/star_schema_er.png
"""

from __future__ import annotations

from html import escape
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


BASE_DIR = Path(__file__).resolve().parents[1]
DIAGRAM_DIR = BASE_DIR / "docs" / "diagrams"


TABLES = {
    "dim_borrower": {
        "title": "dim_borrower (4,200 rows)",
        "kind": "DIMENSION",
        "header_color": "#0F766E",
        "body_color": "#F0FDFA",
        "border_color": "#115E59",
        "pos": (40, 40),
        "width": 310,
        "columns": [
            ("PK", "borrower_key", "INTEGER"),
            ("UK", "borrower_id", "VARCHAR2(20)"),
            ("", "annual_income", "NUMBER(12,2)"),
            ("", "income_band", "VARCHAR2(30)"),
            ("", "income_imputed_flag", "NUMBER(1)"),
            ("", "home_ownership", "VARCHAR2(15)"),
            ("", "emp_length_years", "NUMBER(3)"),
            ("", "region", "VARCHAR2(20)"),
            ("", "state_code", "CHAR(2)"),
        ],
    },
    "dim_loan_product": {
        "title": "dim_loan_product (190 rows)",
        "kind": "DIMENSION",
        "header_color": "#0F766E",
        "body_color": "#F0FDFA",
        "border_color": "#115E59",
        "pos": (870, 40),
        "width": 290,
        "columns": [
            ("PK", "product_key", "INTEGER"),
            ("UK", "grade", "CHAR(1)"),
            ("UK", "sub_grade", "VARCHAR2(4)"),
            ("UK", "purpose", "VARCHAR2(30)"),
            ("UK", "term_months", "NUMBER(2)"),
        ],
    },
    "dim_risk_band": {
        "title": "dim_risk_band (4 rows)",
        "kind": "DIMENSION",
        "header_color": "#0F766E",
        "body_color": "#F0FDFA",
        "border_color": "#115E59",
        "pos": (40, 470),
        "width": 310,
        "columns": [
            ("PK", "risk_band_key", "NUMBER(2)"),
            ("UK", "risk_band", "VARCHAR2(20)"),
            ("", "risk_tier_order", "NUMBER(1)"),
            ("", "score_rule", "VARCHAR2(100)"),
            ("", "recommended_action", "VARCHAR2(200)"),
        ],
    },
    "dim_date": {
        "title": "dim_date (1,096 rows)",
        "kind": "DIMENSION",
        "header_color": "#0F766E",
        "body_color": "#F0FDFA",
        "border_color": "#115E59",
        "pos": (870, 430),
        "width": 290,
        "columns": [
            ("PK", "date_key", "NUMBER(8)"),
            ("UK", "full_date", "DATE"),
            ("", "year", "NUMBER(4)"),
            ("", "quarter", "VARCHAR2(2)"),
            ("", "month_num", "NUMBER(2)"),
            ("", "month_name", "VARCHAR2(10)"),
            ("", "year_month", "VARCHAR2(7)"),
        ],
    },
    "fact_loans": {
        "title": "fact_loans (5,000 rows)",
        "kind": "FACT TABLE",
        "header_color": "#1E3A8A",
        "body_color": "#EFF6FF",
        "border_color": "#1E40AF",
        "pos": (450, 140),
        "width": 325,
        "columns": [
            ("PK", "loan_id", "VARCHAR2(20)"),
            ("FK", "borrower_key", "NUMBER(10)"),
            ("FK", "product_key", "NUMBER(10)"),
            ("FK", "risk_band_key", "NUMBER(2)"),
            ("FK", "date_key", "NUMBER(8)"),
            ("", "issue_date", "DATE"),
            ("", "loan_amount", "NUMBER(12,2)"),
            ("", "interest_rate", "NUMBER(5,2)"),
            ("", "dti", "NUMBER(5,2)"),
            ("", "installment", "NUMBER(10,2)"),
            ("", "total_payment", "NUMBER(12,2)"),
            ("", "risk_score", "NUMBER(3)"),
            ("", "amount_outlier_flag", "NUMBER(1)"),
            ("", "loan_status", "VARCHAR2(20)"),
            ("", "is_default", "NUMBER(1)"),
        ],
    },
}

RELATIONSHIPS = [
    ("dim_borrower", "borrower_key", "fact_loans", "borrower_key", "1 : N"),
    ("dim_loan_product", "product_key", "fact_loans", "product_key", "1 : N"),
    ("dim_risk_band", "risk_band_key", "fact_loans", "risk_band_key", "1 : N"),
    ("dim_date", "date_key", "fact_loans", "date_key", "1 : N"),
]


def build_drawio_xml() -> str:
    """Create a draw.io mxGraph XML file with ER tables and Crow's Foot edges."""
    cells: list[str] = [
        '<mxCell id="0"/>',
        '<mxCell id="1" parent="0"/>',
    ]
    row_h = 24
    head_h = 34
    table_ids: dict[str, str] = {}
    col_ids: dict[tuple[str, str], str] = {}
    next_id = 2

    for t_name, meta in TABLES.items():
        t_id = str(next_id)
        next_id += 1
        table_ids[t_name] = t_id
        x, y = meta["pos"]
        w = meta["width"]
        h = head_h + len(meta["columns"]) * row_h

        style = (
            f"shape=table;startSize={head_h};container=1;collapsible=1;childLayout=tableLayout;"
            f"fixedRows=1;rowLines=0;fontStyle=1;align=center;resizeLast=1;"
            f"fillColor={meta['header_color']};fontColor=#FFFFFF;strokeColor={meta['border_color']};"
            f"swimlaneFillColor={meta['body_color']};rounded=1;arcSize=6;"
        )
        cells.append(
            f'<mxCell id="{t_id}" value="{escape(meta["title"])}" style="{style}" '
            f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'
        )

        for idx, (key_tag, col_name, dtype) in enumerate(meta["columns"]):
            r_id = str(next_id)
            next_id += 1
            col_ids[(t_name, col_name)] = r_id
            ry = head_h + idx * row_h
            label = f"[{key_tag}] {col_name} : {dtype}" if key_tag else f"     {col_name} : {dtype}"
            font_style = "1" if key_tag in ("PK", "FK") else "0"
            font_color = "#991B1B" if key_tag == "PK" else ("#1E40AF" if key_tag == "FK" else "#1E293B")
            row_fill = "#FEF2F2" if key_tag == "PK" else ("#DBEAFE" if key_tag == "FK" else meta["body_color"])
            r_style = (
                f"shape=partialRectangle;collapsible=0;dropTarget=0;pointerEvents=0;"
                f"fillColor={row_fill};top=0;left=0;bottom=1;right=0;points=[[0,0.5],[1,0.5]];"
                f"portConstraint=eastwest;fontStyle={font_style};fontColor={font_color};"
                f"align=left;spacingLeft=8;strokeColor=#CBD5E1;fontSize=11;"
            )
            cells.append(
                f'<mxCell id="{r_id}" value="{escape(label)}" style="{r_style}" '
                f'vertex="1" parent="{t_id}"><mxGeometry y="{ry}" width="{w}" height="{row_h}" as="geometry"/></mxCell>'
            )

    for src_tbl, src_col, dst_tbl, dst_col, label in RELATIONSHIPS:
        e_id = str(next_id)
        next_id += 1
        src_id = col_ids[(src_tbl, src_col)]
        dst_id = col_ids[(dst_tbl, dst_col)]
        e_style = (
            "edgeStyle=entityRelationEdgeStyle;fontSize=11;html=1;"
            "endArrow=ERmany;startArrow=ERone;endFill=0;startFill=0;"
            "strokeColor=#334155;strokeWidth=1.8;fontStyle=1;labelBackgroundColor=#FFFFFF;"
        )
        cells.append(
            f'<mxCell id="{e_id}" value="{escape(label)}" style="{e_style}" '
            f'edge="1" parent="1" source="{src_id}" target="{dst_id}">'
            f'<mxGeometry relative="1" as="geometry"/></mxCell>'
        )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<mxfile host="app.diagrams.net" modified="2026-12-15T00:00:00.000Z" agent="Antigravity" version="24.0.0">\n'
        '  <diagram id="star_schema_er" name="Star Schema ER Diagram">\n'
        '    <mxGraphModel dx="1280" dy="760" grid="1" gridSize="10" guides="1" tooltips="1" '
        'connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1220" pageHeight="760" math="0" shadow="0">\n'
        '      <root>\n        '
        + "\n        ".join(cells)
        + "\n      </root>\n    </mxGraphModel>\n  </diagram>\n</mxfile>\n"
    )
    return xml


def render_png(out_path: Path) -> None:
    """Render a clean high-DPI Star Schema ER Diagram PNG with PK/FK badges and cardinality."""
    fig, ax = plt.subplots(figsize=(16, 10), dpi=180)
    ax.set_xlim(0, 1200)
    ax.set_ylim(0, 740)
    ax.invert_yaxis()
    ax.axis("off")
    fig.patch.set_facecolor("#F8FAFC")

    ax.text(
        600,
        24,
        "Loan Default Analysis & Risk Dashboard — Star Schema ER Diagram",
        ha="center",
        va="center",
        fontsize=16,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        600,
        46,
        "4 Dimension Tables (1:N) linked to Central Fact Table (fact_loans) | Reconciled across Python, SQLite, Oracle & Power BI",
        ha="center",
        va="center",
        fontsize=10,
        color="#475569",
    )

    row_h = 26
    head_h = 34
    y_offset = 40  # space for page header
    col_anchors: dict[tuple[str, str], tuple[float, float, float]] = {}

    for t_name, meta in TABLES.items():
        x, y_raw = meta["pos"]
        y = y_raw + y_offset
        w = meta["width"]
        h = head_h + len(meta["columns"]) * row_h

        # Shadow + main body
        ax.add_patch(
            FancyBboxPatch(
                (x + 3, y + 3),
                w,
                h,
                boxstyle="round,pad=0,rounding_size=8",
                facecolor="#CBD5E1",
                edgecolor="none",
                alpha=0.45,
                zorder=1,
            )
        )
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0,rounding_size=8",
                facecolor=meta["body_color"],
                edgecolor=meta["border_color"],
                linewidth=1.8,
                zorder=2,
            )
        )
        # Header bar
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                head_h,
                boxstyle="round,pad=0,rounding_size=6",
                facecolor=meta["header_color"],
                edgecolor=meta["border_color"],
                linewidth=1.5,
                zorder=3,
            )
        )
        ax.text(
            x + w / 2,
            y + head_h / 2,
            meta["title"],
            ha="center",
            va="center",
            fontsize=10.5,
            fontweight="bold",
            color="#FFFFFF",
            zorder=4,
        )

        for idx, (key_tag, col_name, dtype) in enumerate(meta["columns"]):
            ry = y + head_h + idx * row_h
            mid_y = ry + row_h / 2
            col_anchors[(t_name, col_name)] = (x, x + w, mid_y)

            if key_tag == "PK":
                ax.add_patch(
                    FancyBboxPatch(
                        (x + 2, ry + 1),
                        w - 4,
                        row_h - 2,
                        boxstyle="square,pad=0",
                        facecolor="#FEE2E2",
                        edgecolor="none",
                        zorder=2.5,
                    )
                )
            elif key_tag == "FK":
                ax.add_patch(
                    FancyBboxPatch(
                        (x + 2, ry + 1),
                        w - 4,
                        row_h - 2,
                        boxstyle="square,pad=0",
                        facecolor="#DBEAFE",
                        edgecolor="none",
                        zorder=2.5,
                    )
                )

            ax.plot([x + 6, x + w - 6], [ry + row_h, ry + row_h], color="#E2E8F0", linewidth=0.7, zorder=3)

            if key_tag:
                badge_color = "#B91C1C" if key_tag == "PK" else ("#1D4ED8" if key_tag == "FK" else "#64748B")
                ax.text(
                    x + 12,
                    mid_y,
                    key_tag,
                    ha="left",
                    va="center",
                    fontsize=8.2,
                    fontweight="bold",
                    color=badge_color,
                    zorder=4,
                )
            ax.text(
                x + 42,
                mid_y,
                col_name,
                ha="left",
                va="center",
                fontsize=9.0,
                fontweight="bold" if key_tag in ("PK", "FK") else "normal",
                color="#0F172A",
                zorder=4,
            )
            ax.text(
                x + w - 10,
                mid_y,
                dtype,
                ha="right",
                va="center",
                fontsize=8.0,
                color="#475569",
                family="monospace",
                zorder=4,
            )

    # Draw 1:N orthogonal connectors
    for idx, (src_tbl, src_col, dst_tbl, dst_col, _) in enumerate(RELATIONSHIPS):
        sx_l, sx_r, sy = col_anchors[(src_tbl, src_col)]
        dx_l, dx_r, dy = col_anchors[(dst_tbl, dst_col)]

        is_left_dim = sx_r < dx_l
        x1 = sx_r if is_left_dim else sx_l
        x2 = dx_l if is_left_dim else dx_r
        dir_s = 1 if is_left_dim else -1
        mid_x = (x1 + x2) / 2 + (12 if idx % 2 == 0 else -12)

        ax.plot([x1, mid_x, mid_x, x2], [sy, sy, dy, dy], color="#334155", linewidth=1.8, zorder=2)

        # '1' tick on dimension side
        tx = x1 + dir_s * 10
        ax.plot([tx, tx], [sy - 6, sy + 6], color="#0F766E", linewidth=2.0, zorder=5)
        ax.text(x1 + dir_s * 18, sy - 9, "1", fontsize=9, fontweight="bold", color="#0F766E", ha="center")

        # Crow's foot 'N' on fact_loans side
        cx = x2 - dir_s * 12
        ax.plot([cx, x2], [dy - 6, dy], color="#1E3A8A", linewidth=1.8, zorder=5)
        ax.plot([cx, x2], [dy + 6, dy], color="#1E3A8A", linewidth=1.8, zorder=5)
        ax.text(x2 - dir_s * 18, dy - 9, "N", fontsize=9, fontweight="bold", color="#1E3A8A", ha="center")

    # Legend
    ax.text(
        600,
        718,
        "Legend:   [PK] Primary Key     [FK] Foreign Key     [UK] Unique Key     1 ---< N  One-to-Many Relationship",
        ha="center",
        va="center",
        fontsize=9.5,
        color="#334155",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#FFFFFF", edgecolor="#CBD5E1"),
    )

    fig.tight_layout()
    fig.savefig(out_path, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    DIAGRAM_DIR.mkdir(parents=True, exist_ok=True)
    drawio_path = DIAGRAM_DIR / "star_schema_er.drawio"
    png_path = DIAGRAM_DIR / "star_schema_er.png"

    drawio_path.write_text(build_drawio_xml(), encoding="utf-8")
    render_png(png_path)
    print(f"Generated draw.io diagram -> {drawio_path}")
    print(f"Generated PNG diagram     -> {png_path}")


if __name__ == "__main__":
    main()
