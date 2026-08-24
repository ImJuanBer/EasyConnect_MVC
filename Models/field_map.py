"""Translation between the view widgets and a plain, storable dictionary.

`get_data()` in the view already produces the flat dict the controllers read.
This module provides the inverse (writing a saved dict back into the widgets)
and adds the per-phase CT counts, which live in the tables rather than in
`get_data()` but are essential quotation data.
"""

PAYLOAD_VERSION = 1

FAMILIES = ("CTH", "CTX", "CTT")
GROUP_INDEXES = (1, 2, 3)

# get_data() key -> (view attribute, widget kind)
GENERAL_FIELDS = {
    "so": ("i_so", "line"),
    "ct_groups_qty": ("i_ct_groups_qty", "line"),
    "transformer_kva": ("i_transformer_kVA", "line"),
    "hv_voltage": ("i_HV_voltage", "line"),
    "lv_voltage": ("i_LV_voltage", "line"),
    "tv_voltage": ("i_TV_voltage", "line"),
    "cooling_class": ("box_Cooling_Class", "combo"),
    "frequency": ("i_frequency", "line"),
    "ct_pocket_h": ("i_ct_pocket_H", "line"),
    "ct_pocket_h0": ("i_ct_pocket_H0", "line"),
    "pct_down_hv": ("i_pct_down_hv", "line"),
    "pct_down_lv": ("i_pct_down_lv", "line"),
    "pct_down_tv": ("i_pct_down_tv", "line"),
}

# key suffix -> (attribute suffix pattern, widget kind)
GROUP_FIELDS = {
    "tag": ("i_{base}_tag", "line"),
    "application": ("box_{base}_Application", "combo"),
    "type": ("box_{base}_Type", "combo"),
    "bushing_od": ("i_{base}_Bushing_OD", "line"),
    "bushing_angled": ("box_{base}_bushing_angled", "combo"),
    "std": ("box_{base}_STD", "combo"),
    "height_override": ("i_{base}_height_override", "line"),
    "ratio_override": ("i_{base}_ratio_override", "line"),
    "accuracy_override": ("i_{base}_accuracy_override", "line"),
    "ratio_type": ("box_{base}_ratio_type", "combo"),
    "secondary_leads": ("i_{base}_secondary_leads", "line"),
    "thermal_factor": ("i_{base}_thermal_factor", "line"),
    "notes": ("i_{base}_notes", "text"),
}


def build_field_map() -> dict[str, tuple[str, str]]:
    """Full mapping of the 130 get_data() keys to widgets."""
    field_map = dict(GENERAL_FIELDS)

    for family in FAMILIES:
        for index in GROUP_INDEXES:
            base = f"{family}{index}"
            key_prefix = base.lower()
            for key_suffix, (attr_pattern, kind) in GROUP_FIELDS.items():
                field_map[f"{key_prefix}_{key_suffix}"] = (
                    attr_pattern.format(base=base),
                    kind,
                )

    return field_map


FIELD_MAP = build_field_map()


def read_phase_counts(view) -> dict[str, list[str]]:
    """Row 0 of every CT table: how many CTs sit on each phase."""
    counts = {}
    for family in FAMILIES:
        for index in GROUP_INDEXES:
            base = f"{family}{index}"
            table = getattr(view, f"table{base}", None)
            if table is None:
                continue

            row_values = []
            for column in range(table.columnCount()):
                item = table.item(0, column)
                row_values.append(item.text().strip() if item else "")
            counts[base] = row_values

    return counts


def write_phase_counts(view, counts: dict) -> None:
    """Restore the per-phase CT counts, letting the view rebuild the tags."""
    from PyQt6.QtWidgets import QTableWidgetItem

    for base, row_values in (counts or {}).items():
        table = getattr(view, f"table{base}", None)
        if table is None:
            continue

        table.blockSignals(True)
        try:
            for column, value in enumerate(row_values):
                if column >= table.columnCount():
                    break
                item = table.item(0, column)
                if item is None:
                    item = QTableWidgetItem("")
                    table.setItem(0, column, item)
                item.setText(str(value or ""))
        finally:
            table.blockSignals(False)


def collect_payload(view) -> dict:
    """Everything needed to restore a quotation later."""
    return {
        "version": PAYLOAD_VERSION,
        "form": view.get_data(),
        "phase_counts": read_phase_counts(view),
    }


def apply_payload(view, payload: dict) -> list[str]:
    """Write a saved payload back into the view.

    Returns the list of keys that could not be applied, so the caller can warn
    the user instead of failing silently when a saved quote predates a field.
    """
    payload = payload or {}

    # Older payloads stored the flat form dict directly.
    form = payload.get("form") if isinstance(payload.get("form"), dict) else payload
    phase_counts = payload.get("phase_counts") or {}

    skipped = []

    for key, (attr_name, kind) in FIELD_MAP.items():
        if key not in form:
            skipped.append(key)
            continue

        widget = getattr(view, attr_name, None)
        if widget is None:
            skipped.append(key)
            continue

        value = "" if form[key] is None else str(form[key])

        widget.blockSignals(True)
        try:
            if kind == "combo":
                # setCurrentText on an editable-less combo only works for known
                # entries; add unknown saved values so nothing is lost.
                if value and widget.findText(value) < 0:
                    widget.addItem(value)
                widget.setCurrentText(value)
            elif kind == "text":
                widget.setPlainText(value)
            else:
                widget.setText(value)
        finally:
            widget.blockSignals(False)

    write_phase_counts(view, phase_counts)
    return skipped
