"""Consolidated SUMMARY tab: the report that goes out to the CT supplier.

It mirrors, in one place, the tables the HV/LV/TV tabs generate, plus a header
with the transformer data the supplier needs to quote. The tables here are
copies (a QWidget can only live under one parent), refreshed lazily when the tab
becomes visible so typing in the form stays responsive.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from Views.widgets import card_title, field_label, make_card, primary_button, section_title

# (attribute on the view, caption) for the report header.
HEADER_FIELDS = [
    ("summary_val_so", "Sales Order"),
    ("summary_val_kva", "Rated power [kVA]"),
    ("summary_val_cooling", "Cooling class"),
    ("summary_val_frequency", "Frequency [Hz]"),
    ("summary_val_hv", "HV voltage / current"),
    ("summary_val_lv", "LV voltage / current"),
    ("summary_val_tv", "TV voltage / current"),
    ("summary_val_pocket", "CT pocket H / H0"),
]

# (family label, source summary table, source stacked table, mirror names)
SUMMARY_SECTIONS = [
    ("HV", "tableHVCTSummary", "tableCTHStacked", "tableSummaryHV", "tableSummaryHVStacked"),
    ("LV", "tableLVCTSummary", "tableCTXStacked", "tableSummaryLV", "tableSummaryLVStacked"),
    ("TV", "tableTVCTSummary", "tableCTTStacked", "tableSummaryTV", "tableSummaryTVStacked"),
]


def _new_value_label() -> QLabel:
    label = QLabel("—")
    label.setObjectName("pillLabel")
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return label


def build_summary_tab(view) -> QWidget:
    """Build the SUMMARY page and register its widgets on `view`."""
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)

    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(10, 10, 10, 10)
    layout.setSpacing(12)

    # ------------------------------------------------------------------
    # Report header
    # ------------------------------------------------------------------
    header_card, header_layout = make_card("generalCard", margins=(16, 14, 16, 14), spacing=10)

    title_row = QHBoxLayout()
    title = card_title("CT quotation summary")
    title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
    title_row.addWidget(title)
    title_row.addStretch(1)

    view.btn_summary_export = primary_button(
        "Export to Excel + Outlook",
        icon="excel.png",
        tooltip="Save this report as Excel and open an Outlook draft ready to send to the supplier.",
    )
    title_row.addWidget(view.btn_summary_export)
    header_layout.addLayout(title_row)

    caption = field_label(
        "Consolidated view of the HV, LV and TV tabs. This is the report sent to the supplier."
    )
    caption.setWordWrap(True)
    header_layout.addWidget(caption)

    header_grid = QGridLayout()
    header_grid.setHorizontalSpacing(14)
    header_grid.setVerticalSpacing(8)

    for position, (attr_name, caption_text) in enumerate(HEADER_FIELDS):
        column = position % 4
        row = (position // 4) * 2
        value_label = _new_value_label()
        setattr(view, attr_name, value_label)
        header_grid.addWidget(field_label(caption_text), row, column)
        header_grid.addWidget(value_label, row + 1, column)
        header_grid.setColumnStretch(column, 1)

    header_layout.addLayout(header_grid)
    layout.addWidget(header_card)

    # ------------------------------------------------------------------
    # One section per winding
    # ------------------------------------------------------------------
    for family_label, _src_summary, _src_stacked, mirror_summary, mirror_stacked in SUMMARY_SECTIONS:
        card, card_layout = make_card("generalCard", margins=(14, 12, 14, 14), spacing=10)
        card_layout.addWidget(card_title(f"{family_label} CTs"))

        tables_row = QHBoxLayout()
        tables_row.setSpacing(12)

        summary_column = QVBoxLayout()
        summary_column.setSpacing(6)
        summary_column.addWidget(section_title(f"{family_label} CT summary"))
        summary_table = QTableWidget()
        summary_table.setObjectName(mirror_summary)
        summary_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        summary_table.setMinimumHeight(430)
        setattr(view, mirror_summary, summary_table)
        summary_column.addWidget(summary_table)
        tables_row.addLayout(summary_column, 5)

        stacked_column = QVBoxLayout()
        stacked_column.setSpacing(6)
        stacked_column.addWidget(section_title("Stack arrangement"))
        stacked_table = QTableWidget()
        stacked_table.setObjectName(mirror_stacked)
        stacked_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        stacked_table.setMinimumHeight(430)
        setattr(view, mirror_stacked, stacked_table)
        stacked_column.addWidget(stacked_table)
        tables_row.addLayout(stacked_column, 3)

        card_layout.addLayout(tables_row)
        layout.addWidget(card)

    layout.addStretch(1)
    scroll.setWidget(container)
    return scroll


def clone_table(source: QTableWidget, target: QTableWidget) -> None:
    """Copy contents, headers and sizing from one table into another."""
    target.blockSignals(True)
    try:
        target.clear()
        target.setRowCount(source.rowCount())
        target.setColumnCount(source.columnCount())

        h_labels = []
        for column in range(source.columnCount()):
            item = source.horizontalHeaderItem(column)
            h_labels.append(item.text() if item else "")
        target.setHorizontalHeaderLabels(h_labels)

        v_labels = []
        has_v_labels = False
        for row in range(source.rowCount()):
            item = source.verticalHeaderItem(row)
            text = item.text() if item else ""
            if text.strip():
                has_v_labels = True
            v_labels.append(text)
        if has_v_labels:
            target.setVerticalHeaderLabels(v_labels)
        target.verticalHeader().setVisible(has_v_labels)

        target.setWordWrap(True)

        for row in range(source.rowCount()):
            for column in range(source.columnCount()):
                source_item = source.item(row, column)
                text = source_item.text() if source_item else ""
                new_item = QTableWidgetItem(text)
                new_item.setTextAlignment(
                    source_item.textAlignment()
                    if source_item
                    else int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                )
                new_item.setFlags(new_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                target.setItem(row, column, new_item)

            target.setRowHeight(row, source.rowHeight(row))

        for column in range(source.columnCount()):
            target.setColumnWidth(column, source.columnWidth(column))

        target.verticalHeader().setMinimumWidth(source.verticalHeader().minimumWidth())
    finally:
        target.blockSignals(False)
