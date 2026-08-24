"""Builder for one CT group card (CTH1..3 / CTX1..3 / CTT1..3).

The old Qt Designer file repeated the same ~40 widgets nine times in XML. This
module builds that block once and is called nine times with a different prefix,
registering every widget on the view under the exact attribute names the
controllers already expect (i_CTH1_tag, box_CTH1_Application, tableCTH1, ...).
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSizePolicy,
    QTableWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from Views import theme
from Views.widgets import (
    NoWheelComboBox,
    card_title,
    field_label,
    logo_label,
    make_card,
    section_title,
)

# Option lists captured from the original UI so behaviour stays identical.
APPLICATION_OPTIONS = ["PREDEFINED", "LDC", "WTI"]
TYPE_OPTIONS = ["PROTECTION", "METERING"]
YES_NO_OPTIONS = ["YES", "NO"]
STD_OPTIONS = ["CSA", "ANSI", "IEC"]
RATIO_TYPE_OPTIONS = ["SR", "DR", "MR"]

# Phase column letter per CT family (H0..H3, X0..X3, T0..T3).
FAMILY_PHASE_LETTER = {"CTH": "H", "CTX": "X", "CTT": "T"}

MAX_CT_PER_PHASE = 4


def phase_headers(prefix: str) -> list[str]:
    letter = FAMILY_PHASE_LETTER.get(prefix, "H")
    return [f"{letter}{i}" for i in range(4)]


def _new_combo(view, attr_name: str, options: list[str], default: str = "") -> NoWheelComboBox:
    combo = NoWheelComboBox()
    combo.addItems(options)
    if default:
        combo.setCurrentText(default)
    combo.setObjectName(attr_name)
    setattr(view, attr_name, combo)
    return combo


def _new_line_edit(view, attr_name: str, placeholder: str = "", default: str = "") -> QLineEdit:
    line_edit = QLineEdit()
    line_edit.setObjectName(attr_name)
    if placeholder:
        line_edit.setPlaceholderText(placeholder)
    if default:
        line_edit.setText(default)
    setattr(view, attr_name, line_edit)
    return line_edit


def _dimension_value_label(view, attr_name: str) -> QLabel:
    label = QLabel("")
    label.setObjectName("dimensionValue")
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setMinimumWidth(120)
    setattr(view, attr_name, label)
    return label


def _build_phase_table(view, attr_name: str, prefix: str) -> QTableWidget:
    """Create the per-phase CT count table.

    Row 0 holds the editable CT-per-phase counts; the rows below are filled with
    generated CT tags by MainApp.rebuild_all_* and stay read-only.
    """
    table = QTableWidget()
    table.setObjectName(attr_name)
    table.setColumnCount(4)
    table.setRowCount(1 + MAX_CT_PER_PHASE)
    table.setHorizontalHeaderLabels(phase_headers(prefix))
    table.setAlternatingRowColors(False)
    table.setMinimumHeight(190)
    table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    table.horizontalHeader().setStretchLastSection(True)
    table.verticalHeader().setDefaultSectionSize(30)
    setattr(view, attr_name, table)
    return table


def build_ct_group_card(view, prefix: str, index: int, family_label: str) -> QWidget:
    """Build one CT group card and register its widgets on `view`.

    prefix: "CTH" | "CTX" | "CTT"
    index:  1 | 2 | 3
    family_label: "HV" | "LV" | "TV" (shown in the card heading)
    """
    base = f"{prefix}{index}"
    accent = theme.FAMILY_COLORS.get(prefix, theme.ACCENT)

    card, layout = make_card("ctGroupCard", margins=(14, 12, 14, 14), spacing=10)
    card.setStyleSheet(f"QFrame#ctGroupCard {{ border-left: 4px solid {accent}; }}")

    # ------------------------------------------------------------------
    # Heading: family + group number, with the CT tag beside it
    # ------------------------------------------------------------------
    heading = QHBoxLayout()
    heading.setSpacing(10)
    title = card_title(f"{family_label} · CT Group {index}")
    heading.addWidget(title)
    heading.addStretch(1)

    tag_caption = field_label("CT Tag")
    tag_edit = _new_line_edit(view, f"i_{base}_tag", placeholder=base)
    tag_edit.setMaximumWidth(190)
    tag_edit.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
    heading.addWidget(tag_caption)
    heading.addWidget(tag_edit)
    layout.addLayout(heading)

    # ------------------------------------------------------------------
    # Specification grid
    # ------------------------------------------------------------------
    layout.addWidget(section_title("CT specification"))

    grid = QGridLayout()
    grid.setHorizontalSpacing(10)
    grid.setVerticalSpacing(7)
    grid.setColumnStretch(1, 1)
    grid.setColumnStretch(3, 1)

    application = _new_combo(view, f"box_{base}_Application", APPLICATION_OPTIONS)
    application.setToolTip(
        "PREDEFINED keeps manual values. WTI and LDC force the tag, type and ratio automatically."
    )
    ct_type = _new_combo(view, f"box_{base}_Type", TYPE_OPTIONS)
    bushing_od = _new_line_edit(view, f"i_{base}_Bushing_OD", placeholder='inches')
    bushing_od.setToolTip("Bushing outside diameter in inches. Drives the CT inner diameter.")
    bushing_angled = _new_combo(view, f"box_{base}_bushing_angled", YES_NO_OPTIONS)
    bushing_angled.setToolTip('Angled bushing adds 1.75" to the CT ID; straight adds 1.00".')
    std = _new_combo(view, f"box_{base}_STD", STD_OPTIONS)

    grid.addWidget(field_label("Application"), 0, 0)
    grid.addWidget(application, 0, 1)
    grid.addWidget(field_label("Type"), 0, 2)
    grid.addWidget(ct_type, 0, 3)

    grid.addWidget(field_label("Bushing OD"), 1, 0)
    grid.addWidget(bushing_od, 1, 1)
    grid.addWidget(field_label("Bushing angled"), 1, 2)
    grid.addWidget(bushing_angled, 1, 3)

    grid.addWidget(field_label("Standard"), 2, 0)
    grid.addWidget(std, 2, 1)
    layout.addLayout(grid)

    # ------------------------------------------------------------------
    # Ratings / overrides
    # ------------------------------------------------------------------
    layout.addWidget(section_title("Ratings and overrides"))

    ratings = QGridLayout()
    ratings.setHorizontalSpacing(10)
    ratings.setVerticalSpacing(7)
    ratings.setColumnStretch(1, 1)
    ratings.setColumnStretch(3, 1)

    ratio_override = _new_line_edit(view, f"i_{base}_ratio_override", placeholder="200/100")
    ratio_type = _new_combo(view, f"box_{base}_ratio_type", RATIO_TYPE_OPTIONS)
    ratio_type.setToolTip("SR single ratio, DR dual ratio, MR multi ratio.")
    accuracy_override = _new_line_edit(view, f"i_{base}_accuracy_override", placeholder="10L200")
    thermal_factor = _new_line_edit(view, f"i_{base}_thermal_factor", placeholder="1.0")
    secondary_leads = _new_line_edit(view, f"i_{base}_secondary_leads", placeholder="2")
    height_override = _new_line_edit(view, f"i_{base}_height_override", placeholder="inches")
    height_override.setToolTip("Manual CT window height in inches.")

    ratings.addWidget(field_label("Ratio override"), 0, 0)
    ratings.addWidget(ratio_override, 0, 1)
    ratings.addWidget(field_label("Ratio type"), 0, 2)
    ratings.addWidget(ratio_type, 0, 3)

    ratings.addWidget(field_label("Accuracy override"), 1, 0)
    ratings.addWidget(accuracy_override, 1, 1)
    ratings.addWidget(field_label("Thermal factor [95°C]"), 1, 2)
    ratings.addWidget(thermal_factor, 1, 3)

    ratings.addWidget(field_label("Secondary leads"), 2, 0)
    ratings.addWidget(secondary_leads, 2, 1)
    ratings.addWidget(field_label("Height override"), 2, 2)
    ratings.addWidget(height_override, 2, 3)
    layout.addLayout(ratings)

    # ------------------------------------------------------------------
    # Phase counts + calculated dimensions, side by side
    # ------------------------------------------------------------------
    lower = QHBoxLayout()
    lower.setSpacing(12)

    counts_column = QVBoxLayout()
    counts_column.setSpacing(6)
    counts_column.addWidget(section_title("CTs per phase"))
    table = _build_phase_table(view, f"table{base}", prefix)
    counts_column.addWidget(table)
    counts_hint = field_label("First row: quantity per phase. Tags below are generated.")
    counts_hint.setWordWrap(True)
    counts_column.addWidget(counts_hint)
    lower.addLayout(counts_column, 3)

    dims_frame, dims_layout = make_card("subCard", margins=(10, 10, 10, 10), spacing=6)
    dims_layout.addWidget(section_title("Calculated dimensions"))

    diagram = logo_label("ct_dimensions.png", size=132)
    diagram.setAlignment(Qt.AlignmentFlag.AlignCenter)
    dims_layout.addWidget(diagram, alignment=Qt.AlignmentFlag.AlignCenter)

    dims_grid = QGridLayout()
    dims_grid.setHorizontalSpacing(8)
    dims_grid.setVerticalSpacing(6)
    for row_index, (caption, attr) in enumerate(
        (
            ("ID (inner)", f"label_ID_{base}"),
            ("OD (outer)", f"label_OD_{base}"),
            ("H (height)", f"label_H_{base}"),
        )
    ):
        dims_grid.addWidget(field_label(caption), row_index, 0)
        dims_grid.addWidget(_dimension_value_label(view, attr), row_index, 1)
    dims_layout.addLayout(dims_grid)
    dims_layout.addStretch(1)
    dims_frame.setMinimumWidth(240)
    lower.addWidget(dims_frame, 2)

    layout.addLayout(lower)

    # ------------------------------------------------------------------
    # Notes
    # ------------------------------------------------------------------
    layout.addWidget(section_title("Notes"))
    notes = QTextEdit()
    notes.setObjectName(f"i_{base}_notes")
    notes.setPlaceholderText("Notes sent to the supplier for this CT group.")
    notes.setMinimumHeight(64)
    notes.setMaximumHeight(88)
    setattr(view, f"i_{base}_notes", notes)
    layout.addWidget(notes)

    return card
