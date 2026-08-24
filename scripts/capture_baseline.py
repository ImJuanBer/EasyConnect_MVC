"""Capture the current view contract so the UI rewrite can be verified against it.

Run this BEFORE replacing the Qt Designer UI. It records every attribute name the
controllers rely on, the full get_data() key set, and the combo box option lists so
the rebuilt view can be compared field by field.
"""

import json
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from PyQt6.QtWidgets import (  # noqa: E402
    QApplication,
    QComboBox,
    QLineEdit,
    QTableWidget,
    QTextEdit,
)

BASELINE_PATH = os.path.join(PROJECT_ROOT, "scripts", "baseline_contract.json")

CT_FIELD_SUFFIXES = [
    "i_{base}_tag",
    "box_{base}_Application",
    "box_{base}_Type",
    "i_{base}_Bushing_OD",
    "box_{base}_bushing_angled",
    "box_{base}_STD",
    "i_{base}_height_override",
    "i_{base}_ratio_override",
    "i_{base}_accuracy_override",
    "box_{base}_ratio_type",
    "i_{base}_secondary_leads",
    "i_{base}_thermal_factor",
    "i_{base}_notes",
    "table{base}",
    "label_ID_{base}",
    "label_OD_{base}",
    "label_H_{base}",
]

GENERAL_ATTRS = [
    "i_so",
    "i_ct_groups_qty",
    "i_transformer_kVA",
    "i_HV_voltage",
    "i_LV_voltage",
    "i_TV_voltage",
    "box_Cooling_Class",
    "i_frequency",
    "i_ct_pocket_H",
    "i_ct_pocket_H0",
    "i_pct_down_hv",
    "i_pct_down_lv",
    "i_pct_down_tv",
    "o_HV_amps",
    "o_LV_amps",
    "o_TV_amps",
    "tab_general",
    "actionOpen_ACAD",
    "actionExport_PDF",
    "btn_reset_CTH",
    "btn_reset_CTX",
    "btn_reset_CTT",
    "tableCTHStacked",
    "tableCTXStacked",
    "tableCTTStacked",
    "tableHVCTSummary",
    "tableLVCTSummary",
    "tableTVCTSummary",
]


def expected_attribute_names() -> list[str]:
    names = list(GENERAL_ATTRS)
    for prefix in ("CTH", "CTX", "CTT"):
        for index in (1, 2, 3):
            base = f"{prefix}{index}"
            names.extend(pattern.format(base=base) for pattern in CT_FIELD_SUFFIXES)
    return names


def describe_widget(widget) -> dict:
    info = {"class": type(widget).__name__}

    if isinstance(widget, QComboBox):
        info["items"] = [widget.itemText(i) for i in range(widget.count())]
        info["current_text"] = widget.currentText()
    elif isinstance(widget, QLineEdit):
        info["text"] = widget.text()
        info["placeholder"] = widget.placeholderText()
        info["read_only"] = widget.isReadOnly()
    elif isinstance(widget, QTextEdit):
        info["text"] = widget.toPlainText()
    elif isinstance(widget, QTableWidget):
        info["rows"] = widget.rowCount()
        info["columns"] = widget.columnCount()
        info["h_headers"] = [
            widget.horizontalHeaderItem(c).text() if widget.horizontalHeaderItem(c) else ""
            for c in range(widget.columnCount())
        ]

    return info


def main() -> int:
    app = QApplication(sys.argv)  # noqa: F841 - required for widget construction

    from Views.main_app import MainApp

    view = MainApp()
    data = view.get_data()

    widgets = {}
    missing = []
    for name in expected_attribute_names():
        widget = getattr(view, name, None)
        if widget is None:
            missing.append(name)
            continue
        widgets[name] = describe_widget(widget)

    baseline = {
        "get_data_keys": sorted(data.keys()),
        "get_data_key_count": len(data),
        "get_data_values": data,
        "widgets": widgets,
        "missing_attributes": missing,
        "tab_texts": [view.tab_general.tabText(i) for i in range(view.tab_general.count())],
        "tab_default_index": view.tab_general.currentIndex(),
        "window_size": [view.size().width(), view.size().height()],
    }

    with open(BASELINE_PATH, "w", encoding="utf-8") as handle:
        json.dump(baseline, handle, indent=2, ensure_ascii=False)

    print(f"get_data keys      : {len(data)}")
    print(f"widgets captured   : {len(widgets)}")
    print(f"missing attributes : {missing or 'none'}")
    print(f"baseline written to: {BASELINE_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
