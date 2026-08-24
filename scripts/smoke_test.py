"""Headless verification for CTs Manager.

Checks that the rebuilt view still honours the contract the controllers rely on:
same get_data() keys, same widget names, same computed values, and a calculation
pipeline that runs end to end without a visible window.

Usage:
    .venv/Scripts/python.exe scripts/smoke_test.py
"""

import json
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

BASELINE_PATH = os.path.join(PROJECT_ROOT, "scripts", "baseline_contract.json")

failures: list[str] = []
checks_run = 0


def check(condition: bool, label: str, detail: str = "") -> bool:
    global checks_run
    checks_run += 1
    if condition:
        print(f"  PASS  {label}")
        return True
    failures.append(f"{label}{f' -> {detail}' if detail else ''}")
    print(f"  FAIL  {label}{f' -> {detail}' if detail else ''}")
    return False


def load_baseline() -> dict:
    if not os.path.exists(BASELINE_PATH):
        print(f"Baseline not found at {BASELINE_PATH}; run scripts/capture_baseline.py first.")
        return {}
    with open(BASELINE_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def main() -> int:
    from PyQt6.QtWidgets import QApplication

    app = QApplication(sys.argv)  # noqa: F841 - needed to build widgets
    baseline = load_baseline()

    print("\n[1] View construction")
    from Views.main_app import MainApp

    view = MainApp()
    check(view is not None, "MainApp builds without error")

    print("\n[2] get_data() contract")
    data = view.get_data()
    expected_keys = set(baseline.get("get_data_keys", []))
    actual_keys = set(data.keys())
    check(
        actual_keys == expected_keys,
        f"get_data() exposes the same {len(expected_keys)} keys",
        f"missing={sorted(expected_keys - actual_keys)} extra={sorted(actual_keys - expected_keys)}",
    )

    print("\n[3] Widget attributes used by the controllers")
    missing = [name for name in baseline.get("widgets", {}) if not hasattr(view, name)]
    check(not missing, "every widget the controllers reference exists", f"missing={missing}")

    print("\n[4] Combo box options preserved")
    combo_mismatch = []
    for name, info in baseline.get("widgets", {}).items():
        if info.get("class") != "QComboBox":
            continue
        widget = getattr(view, name, None)
        if widget is None:
            continue
        actual_items = {widget.itemText(i) for i in range(widget.count())}
        if actual_items != set(info.get("items", [])):
            combo_mismatch.append(name)
    check(not combo_mismatch, "combo boxes offer the same options", f"differs={combo_mismatch}")

    print("\n[5] Calculation pipeline")
    try:
        view.controller.run_all()
        pipeline_ok, pipeline_error = True, ""
    except Exception as error:  # noqa: BLE001 - smoke test reports any failure
        pipeline_ok, pipeline_error = False, repr(error)
    check(pipeline_ok, "controller.run_all() completes", pipeline_error)

    print("\n[6] Calculated values match the previous build")
    baseline_values = baseline.get("get_data_values", {})
    value_diffs = []
    for key, expected in baseline_values.items():
        actual = data.get(key)
        if actual != expected:
            value_diffs.append(f"{key}: {expected!r} -> {actual!r}")
    check(not value_diffs, "default form values unchanged", "; ".join(value_diffs[:6]))

    amps_ok = bool(view.o_HV_amps.text().strip()) and bool(view.o_LV_amps.text().strip())
    check(amps_ok, "HV/LV currents are calculated", f"hv={view.o_HV_amps.text()!r}")

    print("\n[7] Tabs")
    tab_texts = [view.tab_general.tabText(i) for i in range(view.tab_general.count())]
    check(view.tab_general.count() == 4, "four tabs exist (HV, LV, TV, SUMMARY)", str(tab_texts))
    check(view.tab_general.currentIndex() == 0, "opens on the HV tab")
    check("SUMMARY" in [t.strip().upper() for t in tab_texts], "SUMMARY tab present")

    print("\n[8] Summary tab mirrors the winding tables")
    try:
        view.refresh_summary_tab()
        summary_ok, summary_error = True, ""
    except Exception as error:  # noqa: BLE001
        summary_ok, summary_error = False, repr(error)
    check(summary_ok, "refresh_summary_tab() completes", summary_error)

    if summary_ok:
        source = view.tableHVCTSummary
        mirror = view.tableSummaryHV
        check(
            mirror.rowCount() == source.rowCount()
            and mirror.columnCount() == source.columnCount(),
            "HV summary mirror has the same shape",
            f"source={source.rowCount()}x{source.columnCount()} "
            f"mirror={mirror.rowCount()}x{mirror.columnCount()}",
        )

    print("\n[9] SQLite project storage (CRUD round trip)")
    import tempfile

    from Models.ct_quote_db import CTQuoteDB
    from Models.field_map import apply_payload, collect_payload

    with tempfile.TemporaryDirectory(prefix="cts_smoke_") as tmp_dir:
        db = CTQuoteDB(db_path=os.path.join(tmp_dir, "test_projects.db"))

        # CREATE
        view.i_so.setText("99001")
        view.i_transformer_kVA.setText("12345")
        view.i_CTH1_tag.setText("CTH-A")
        view.tableCTH1.item(0, 1).setText("2")
        payload = collect_payload(view)

        project_id = db.save_project("99001", payload)
        check(project_id > 0, "save_project() stores a project")
        check(db.project_exists("99001"), "project_exists() finds it")

        # READ
        check(db.list_project_numbers() == ["99001"], "list_project_numbers() reports it")
        stored = db.get_project("99001")
        check(
            stored["payload"]["form"] == payload["form"],
            "get_project() returns the identical form payload",
        )
        check(
            stored["payload"]["phase_counts"]["CTH1"][1] == "2",
            "per-phase CT counts survive the round trip",
        )

        # UPDATE (same SO overwrites instead of duplicating)
        view.i_transformer_kVA.setText("54321")
        same_id = db.save_project("99001", collect_payload(view))
        check(same_id == project_id, "save_project() overwrites the same SO")
        check(len(db.list_projects()) == 1, "no duplicate row was created")
        check(
            db.get_project("99001")["payload"]["form"]["transformer_kva"] == "54321",
            "updated values are persisted",
        )

        # Restore into the view
        view.i_transformer_kVA.setText("999")
        view.i_CTH1_tag.setText("WRONG")
        apply_payload(view, db.get_project("99001")["payload"])
        check(view.i_transformer_kVA.text() == "54321", "apply_payload() restores the form")
        check(view.i_CTH1_tag.text() == "CTH-A", "apply_payload() restores CT tags")
        check(view.tableCTH1.item(0, 1).text() == "2", "apply_payload() restores phase counts")

        # DUPLICATE onto another SO
        db.duplicate_project("99001", "99002")
        check(sorted(db.list_project_numbers()) == ["99001", "99002"], "duplicate_project() works")
        check(
            db.get_project("99002")["payload"]["form"]["transformer_kva"] == "54321",
            "the duplicate carries the same data",
        )

        # DELETE
        check(db.delete_project("99002"), "delete_project() removes one project")
        check(db.list_project_numbers() == ["99001"], "the other project is untouched")
        check(not db.delete_project("nope"), "deleting a missing SO reports False")
        check(db.delete_project("99001") and not db.list_project_numbers(), "database ends empty")

    print("\n[10] CRUD wiring on the Project data panel")
    for button_name in (
        "btn_save_project",
        "btn_load_project",
        "btn_delete_project",
        "btn_new_project",
        "box_saved_projects",
    ):
        check(hasattr(view, button_name), f"{button_name} exists on the Project data panel")

    check(
        not hasattr(view, "projects_dock"),
        "the separate quotation dock is gone",
    )

    print("\n[11] Application startup wiring (main.py)")
    import main as app_main
    from PyQt6.QtWidgets import QSystemTrayIcon

    from Views.widgets import app_icon

    icon = app_icon()
    check(not icon.isNull(), "the application icon loads")

    # Force the tray branch so its wiring is exercised even headless.
    original_available = QSystemTrayIcon.isSystemTrayAvailable
    QSystemTrayIcon.isSystemTrayAvailable = staticmethod(lambda: True)
    try:
        tray = app_main.build_tray(app, view, icon)
        tray_ok, tray_error = tray is not None, ""
    except Exception as error:  # noqa: BLE001
        tray_ok, tray_error = False, repr(error)
    finally:
        QSystemTrayIcon.isSystemTrayAvailable = original_available

    check(tray_ok, "build_tray() wires the system tray", tray_error)
    check(view._tray_icon is not None, "the view received the tray icon")

    print("\n" + "=" * 60)
    if failures:
        print(f"FAILED  {len(failures)} of {checks_run} checks")
        for item in failures:
            print(f"  - {item}")
        return 1

    print(f"OK      all {checks_run} checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
