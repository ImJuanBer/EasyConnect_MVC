import os

from PyQt6.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QLineEdit,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QFileDialog,
    QApplication,
    QGridLayout,
    QHBoxLayout,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QSystemTrayIcon,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtGui import QAction, QFontDatabase, QFont, QColor, QIcon
from PyQt6.QtCore import Qt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from openpyxl.utils import get_column_letter


from Controllers.controller import Controller
from Views import theme
from Views.ct_group_card import build_ct_group_card, phase_headers
from Views.summary_tab import SUMMARY_SECTIONS, build_summary_tab, clone_table
from Views.widgets import (
    APP_ICON_FILE,
    NoWheelComboBox,
    app_icon,
    card_title,
    danger_button,
    field_label,
    image_path,
    logo_label,
    make_card,
    primary_button,
    secondary_button,
    section_title,
    set_button_icon,
)

APP_TITLE = "CTs Manager"
APP_SUBTITLE = "Current transformer selection and supplier quotation tool"

COOLING_CLASS_OPTIONS = ["ONAN", "ONAN/ONAF", "ONAN/ONAF/ONAF"]

DEFAULT_NOTE = "This CT is intended for use inside a transformer filled with mineral oil."

# Values carried over from the previous UI so the app opens with the same
# working example it has always had.
GENERAL_DEFAULTS = {
    "i_so": "22235",
    "i_ct_groups_qty": "2",
    "i_transformer_kVA": "33000",
    "i_HV_voltage": "69000",
    "i_LV_voltage": "6600",
    "i_TV_voltage": "0",
    "i_frequency": "60",
    "i_ct_pocket_H": "18",
    "i_ct_pocket_H0": "20",
    "i_pct_down_hv": "10",
    "i_pct_down_lv": "0",
    "i_pct_down_tv": "0",
}

# Per group index: (tag suffix, bushing OD, height, application)
GROUP_DEFAULTS = {
    1: {"tag": "1", "bushing_od": "4", "height": "4", "application": "PREDEFINED",
        "ratio": "200/100", "accuracy": "10L200", "leads": "2", "thermal": "2"},
    2: {"tag": "", "bushing_od": "4", "height": "3", "application": "WTI",
        "ratio": "", "accuracy": "", "leads": "", "thermal": ""},
    3: {"tag": "2", "bushing_od": "4", "height": "6", "application": "PREDEFINED",
        "ratio": "", "accuracy": "", "leads": "", "thermal": ""},
}

# The LV first group historically used a larger bushing.
BUSHING_OD_OVERRIDES = {("CTX", 1): "5"}

FAMILIES = (
    ("CTH", "HV", "HV CTs"),
    ("CTX", "LV", "LV CTs"),
    ("CTT", "TV", "TV CTs"),
)


class MainApp(QMainWindow):
    def __init__(self):
        super().__init__()

        # Tray state: the window hides instead of closing while a tray icon exists.
        self._tray_icon = None
        self._allow_exit = False
        self._tray_hide_notice_shown = False
        self._summary_dirty = True

        # UI built entirely in code (the Qt Designer file is gone)
        self._build_ui()
        theme.apply_theme(self)
        self._apply_default_values()

        # init visual
        self.init_fonts()
        self.init_lineedit_select_all()

        # init tables
        self.init_ct_high_tables()
        self.init_ct_low_tables()
        self.init_ct_tertiary_tables()

        # controller principal
        self.controller = Controller(self)

    # =========================================================
    # UI CONSTRUCTION
    # =========================================================
    def _build_ui(self):
        """Create the whole window: header, general panel, CT tabs and menu."""
        self.setWindowTitle(f"{APP_TITLE} — PTI Transformers")
        self.setMinimumSize(1280, 820)
        self.resize(1670, 1000)

        self.setWindowIcon(app_icon())

        central = QWidget()
        central.setObjectName("centralRoot")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        root.addWidget(self._build_hero())

        # Left: project/transformer data. Right: the CT tabs.
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._build_general_panel())
        splitter.addWidget(self._build_tabs())
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([380, 1240])
        root.addWidget(splitter, 1)

        self._build_menu()
        self._build_status_bar()

    def _build_hero(self) -> QWidget:
        card, layout = make_card("heroCard", margins=(16, 12, 16, 12), spacing=14)
        row = QHBoxLayout()
        row.setSpacing(14)

        row.addWidget(logo_label(APP_ICON_FILE, size=48))

        text_column = QVBoxLayout()
        text_column.setSpacing(2)
        title = QLabel(APP_TITLE)
        title.setObjectName("heroTitle")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        subtitle = QLabel(APP_SUBTITLE)
        subtitle.setObjectName("heroSubtitle")
        text_column.addWidget(title)
        text_column.addWidget(subtitle)
        row.addLayout(text_column)
        row.addStretch(1)

        self.btn_export_excel = primary_button(
            "Export to Excel + Outlook",
            icon="excel.png",
            tooltip="Build the supplier report, save it as Excel and open an Outlook draft.",
        )
        row.addWidget(self.btn_export_excel)

        layout.addLayout(row)
        return card

    def _build_general_panel(self) -> QWidget:
        """Left column: order data, transformer ratings and calculated currents."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setMinimumWidth(340)
        scroll.setMaximumWidth(460)

        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 6, 0)
        container_layout.setSpacing(10)

        card, layout = make_card("generalCard", margins=(14, 12, 14, 14), spacing=10)
        layout.addWidget(card_title("Project data"))

        order_grid = QGridLayout()
        order_grid.setHorizontalSpacing(10)
        order_grid.setVerticalSpacing(7)
        order_grid.setColumnStretch(1, 1)

        self.i_so = QLineEdit()
        self.i_so.setPlaceholderText("SO number")
        self.i_so.setToolTip("Sales Order number. This is what identifies a saved project.")
        self.i_ct_groups_qty = QLineEdit()
        self.i_ct_groups_qty.setPlaceholderText("2")

        order_grid.addWidget(field_label("Sales Order (SO)"), 0, 0)
        order_grid.addWidget(self.i_so, 0, 1)
        order_grid.addWidget(field_label("CT groups qty"), 1, 0)
        order_grid.addWidget(self.i_ct_groups_qty, 1, 1)
        layout.addLayout(order_grid)

        layout.addWidget(self._build_project_crud())

        layout.addWidget(section_title("Transformer ratings"))
        ratings = QGridLayout()
        ratings.setHorizontalSpacing(10)
        ratings.setVerticalSpacing(7)
        ratings.setColumnStretch(1, 1)

        self.i_transformer_kVA = QLineEdit()
        self.i_HV_voltage = QLineEdit()
        self.i_LV_voltage = QLineEdit()
        self.i_TV_voltage = QLineEdit()
        self.box_Cooling_Class = NoWheelComboBox()
        self.box_Cooling_Class.addItems(COOLING_CLASS_OPTIONS)
        self.i_frequency = QLineEdit()

        for row_index, (caption, widget) in enumerate(
            (
                ("Rated power [kVA]", self.i_transformer_kVA),
                ("HV nominal voltage [V]", self.i_HV_voltage),
                ("LV nominal voltage [V]", self.i_LV_voltage),
                ("TV nominal voltage [V]", self.i_TV_voltage),
                ("Cooling class", self.box_Cooling_Class),
                ("Frequency [Hz]", self.i_frequency),
            )
        ):
            ratings.addWidget(field_label(caption), row_index, 0)
            ratings.addWidget(widget, row_index, 1)
        layout.addLayout(ratings)

        layout.addWidget(section_title("Tap regulation (% down)"))
        pct = QGridLayout()
        pct.setHorizontalSpacing(10)
        pct.setVerticalSpacing(7)
        pct.setColumnStretch(1, 1)

        self.i_pct_down_hv = QLineEdit()
        self.i_pct_down_lv = QLineEdit()
        self.i_pct_down_tv = QLineEdit()
        for row_index, (caption, widget) in enumerate(
            (
                ("HV % down", self.i_pct_down_hv),
                ("LV % down", self.i_pct_down_lv),
                ("TV % down", self.i_pct_down_tv),
            )
        ):
            pct.addWidget(field_label(caption), row_index, 0)
            pct.addWidget(widget, row_index, 1)
        layout.addLayout(pct)

        layout.addWidget(section_title("Calculated line currents"))
        amps = QGridLayout()
        amps.setHorizontalSpacing(10)
        amps.setVerticalSpacing(7)
        amps.setColumnStretch(1, 1)

        self.o_HV_amps = QLineEdit()
        self.o_LV_amps = QLineEdit()
        self.o_TV_amps = QLineEdit()
        for row_index, (caption, widget) in enumerate(
            (
                ("HV max amps", self.o_HV_amps),
                ("LV max amps", self.o_LV_amps),
                ("TV max amps", self.o_TV_amps),
            )
        ):
            widget.setObjectName("outputField")
            widget.setReadOnly(True)
            widget.setToolTip("Calculated as kVA x 1000 / (sqrt(3) x nominal voltage).")
            amps.addWidget(field_label(caption), row_index, 0)
            amps.addWidget(widget, row_index, 1)
        layout.addLayout(amps)

        layout.addWidget(section_title("CT pocket"))
        pocket = QGridLayout()
        pocket.setHorizontalSpacing(10)
        pocket.setVerticalSpacing(7)
        pocket.setColumnStretch(1, 1)

        self.i_ct_pocket_H = QLineEdit()
        self.i_ct_pocket_H0 = QLineEdit()
        pocket.addWidget(field_label("Pocket H"), 0, 0)
        pocket.addWidget(self.i_ct_pocket_H, 0, 1)
        pocket.addWidget(field_label("Pocket H0"), 1, 0)
        pocket.addWidget(self.i_ct_pocket_H0, 1, 1)
        layout.addLayout(pocket)

        container_layout.addWidget(card)
        container_layout.addStretch(1)
        scroll.setWidget(container)
        return scroll

    def _build_project_crud(self) -> QWidget:
        """Save / load / delete the whole project, keyed by its SO number.

        The project data on this panel *is* the record: there is no separate
        quotation entity to name.
        """
        frame, layout = make_card("subCard", margins=(10, 10, 10, 10), spacing=8)
        layout.addWidget(section_title("Saved projects"))

        self.box_saved_projects = NoWheelComboBox()
        self.box_saved_projects.setToolTip("Projects already stored in the local database.")
        self.box_saved_projects.setPlaceholderText("No saved projects yet")
        layout.addWidget(self.box_saved_projects)

        top_row = QHBoxLayout()
        top_row.setSpacing(6)
        self.btn_load_project = secondary_button(
            "Load", icon="folder.png", tooltip="Load the selected project into the form."
        )
        self.btn_save_project = primary_button(
            "Save",
            icon="add.png",
            tooltip="Save the current form under the SO number above, overwriting it if it exists.",
        )
        top_row.addWidget(self.btn_load_project)
        top_row.addWidget(self.btn_save_project)
        layout.addLayout(top_row)

        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(6)
        self.btn_new_project = secondary_button(
            "New", icon="refresh.png", tooltip="Clear the form to start a new project."
        )
        self.btn_delete_project = danger_button(
            "Delete",
            icon="warning.png",
            tooltip="Delete the selected project from the database.",
        )
        bottom_row.addWidget(self.btn_new_project)
        bottom_row.addWidget(self.btn_delete_project)
        layout.addLayout(bottom_row)

        return frame

    def set_saved_projects(self, project_numbers: list, keep_current: str = ""):
        """Refresh the saved-project selector without firing signals."""
        combo = self.box_saved_projects
        previous = keep_current or combo.currentText().strip()

        combo.blockSignals(True)
        try:
            combo.clear()
            combo.addItems([str(number) for number in project_numbers])
            if previous and combo.findText(previous) >= 0:
                combo.setCurrentText(previous)
            elif combo.count():
                combo.setCurrentIndex(0)
        finally:
            combo.blockSignals(False)

    def selected_project_no(self) -> str:
        return self.box_saved_projects.currentText().strip()

    def _build_tabs(self) -> QWidget:
        """Right column: one tab per winding plus the consolidated Summary tab."""
        self.tab_general = QTabWidget()
        self.tab_general.setObjectName("tab_general")
        self.tab_general.setDocumentMode(False)

        tab_icon_path = image_path("current-transformer.png")
        icon = QIcon(tab_icon_path) if os.path.exists(tab_icon_path) else QIcon()

        for prefix, family_label, tab_label in FAMILIES:
            self.tab_general.addTab(self._build_family_tab(prefix, family_label), icon, tab_label)

        # Summary tab is created by MainApp._build_summary_tab (Views/summary_tab.py)
        self.tab_general.addTab(self._build_summary_tab(), icon, "SUMMARY")

        # Bugfix: the old UI opened on the TV tab.
        self.tab_general.setCurrentIndex(0)
        self.tab_general.currentChanged.connect(self._on_tab_changed)
        return self.tab_general

    def _build_family_tab(self, prefix: str, family_label: str) -> QWidget:
        """One winding tab: editable CT cards on the left, generated tables right."""
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(8, 10, 8, 8)
        page_layout.setSpacing(8)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # ---------------- left: the three CT group cards ----------------
        cards_scroll = QScrollArea()
        cards_scroll.setWidgetResizable(True)
        cards_container = QWidget()
        cards_layout = QVBoxLayout(cards_container)
        cards_layout.setContentsMargins(2, 2, 8, 2)
        cards_layout.setSpacing(10)

        for index in (1, 2, 3):
            cards_layout.addWidget(build_ct_group_card(self, prefix, index, family_label))

        reset_button = secondary_button(
            f"Reset all {prefix} groups",
            icon="refresh.png",
            tooltip=f"Clear every field, combo and table of the three {prefix} groups.",
        )
        setattr(self, f"btn_reset_{prefix}", reset_button)
        cards_layout.addWidget(reset_button)
        cards_layout.addStretch(1)

        cards_scroll.setWidget(cards_container)
        splitter.addWidget(cards_scroll)

        # ---------------- right: generated output tables ----------------
        output_scroll = QScrollArea()
        output_scroll.setWidgetResizable(True)
        output_container = QWidget()
        output_layout = QVBoxLayout(output_container)
        output_layout.setContentsMargins(8, 2, 2, 2)
        output_layout.setSpacing(10)

        stacked_card, stacked_layout = make_card("generalCard", margins=(12, 10, 12, 12), spacing=8)
        stacked_layout.addWidget(card_title(f"{family_label} CT stack arrangement"))
        stacked_table = QTableWidget()
        stacked_table.setObjectName(f"table{prefix}Stacked")
        stacked_table.setColumnCount(4)
        stacked_table.setHorizontalHeaderLabels(phase_headers(prefix))
        stacked_table.setMinimumHeight(220)
        setattr(self, f"table{prefix}Stacked", stacked_table)
        stacked_layout.addWidget(stacked_table)
        output_layout.addWidget(stacked_card)

        summary_card, summary_layout = make_card("generalCard", margins=(12, 10, 12, 12), spacing=8)
        summary_layout.addWidget(card_title(f"{family_label} CT summary"))
        summary_table = QTableWidget()
        summary_table.setObjectName(f"table{family_label}CTSummary")
        summary_table.setMinimumHeight(420)
        setattr(self, f"table{family_label}CTSummary", summary_table)
        summary_layout.addWidget(summary_table)
        output_layout.addWidget(summary_card, 1)

        output_scroll.setWidget(output_container)
        splitter.addWidget(output_scroll)

        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 4)
        page_layout.addWidget(splitter)
        return page

    def _build_summary_tab(self) -> QWidget:
        """Consolidated supplier report (see Views/summary_tab.py)."""
        self._summary_dirty = True
        return build_summary_tab(self)

    def _on_tab_changed(self, index: int):
        """Refresh the SUMMARY tab only when the user actually opens it."""
        if self.tab_general.tabText(index).strip().upper() == "SUMMARY":
            self.refresh_summary_tab()

    def refresh_summary_tab(self):
        """Mirror the per-winding tables and header values into the SUMMARY tab."""
        for _family, source_summary, source_stacked, mirror_summary, mirror_stacked in SUMMARY_SECTIONS:
            source = getattr(self, source_summary, None)
            target = getattr(self, mirror_summary, None)
            if source is not None and target is not None:
                clone_table(source, target)

            source = getattr(self, source_stacked, None)
            target = getattr(self, mirror_stacked, None)
            if source is not None and target is not None:
                clone_table(source, target)

        self._refresh_summary_header()
        self._summary_dirty = False

    def _refresh_summary_header(self):
        def pair(voltage_widget, amps_widget) -> str:
            voltage = voltage_widget.text().strip() or "—"
            amps = amps_widget.text().strip()
            return f"{voltage} V / {amps} A" if amps else f"{voltage} V"

        values = {
            "summary_val_so": self.i_so.text().strip() or "—",
            "summary_val_kva": self.i_transformer_kVA.text().strip() or "—",
            "summary_val_cooling": self.box_Cooling_Class.currentText().strip() or "—",
            "summary_val_frequency": self.i_frequency.text().strip() or "—",
            "summary_val_hv": pair(self.i_HV_voltage, self.o_HV_amps),
            "summary_val_lv": pair(self.i_LV_voltage, self.o_LV_amps),
            "summary_val_tv": pair(self.i_TV_voltage, self.o_TV_amps),
            "summary_val_pocket": (
                f"{self.i_ct_pocket_H.text().strip() or '—'} / "
                f"{self.i_ct_pocket_H0.text().strip() or '—'}"
            ),
        }

        for attr_name, text in values.items():
            label = getattr(self, attr_name, None)
            if label is not None:
                label.setText(text)

    def mark_summary_dirty(self):
        """Flag the SUMMARY tab as stale; it refreshes when the user opens it."""
        self._summary_dirty = True
        if self.tab_general.tabText(self.tab_general.currentIndex()).strip().upper() == "SUMMARY":
            self.refresh_summary_tab()

    # =========================================================
    # WINDOW BEHAVIOUR
    # =========================================================
    def _toggle_always_on_top(self):
        """Pin or unpin the window so it stays above other applications."""
        pinned = self.btn_pin_window.isChecked()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, pinned)
        # Changing window flags detaches the native window on Windows.
        self.show()

        self.btn_pin_window.setProperty("active", pinned)
        self.btn_pin_window.setToolTip(
            "Window pinned on top. Click to unpin."
            if pinned
            else "Keep this window always on top of other applications."
        )
        self.btn_pin_window.style().unpolish(self.btn_pin_window)
        self.btn_pin_window.style().polish(self.btn_pin_window)

    # ---------------------------------------------------------
    # System tray / background operation
    # ---------------------------------------------------------
    def set_tray_icon(self, tray_icon):
        """Receive the tray icon created in main.py."""
        self._tray_icon = tray_icon

    def restore_from_tray(self, *_args):
        """Bring the window back from the notification area."""
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def on_tray_activated(self, reason):
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.restore_from_tray()

    def export_from_tray(self, *_args):
        """Run the export from the tray menu, showing the window first."""
        self.restore_from_tray()
        self.export_to_excel()

    def exit_from_tray(self, *_args):
        """The only path that actually terminates the application."""
        self._allow_exit = True
        if self._tray_icon is not None:
            self._tray_icon.hide()
        QApplication.instance().quit()

    def closeEvent(self, event):
        """Hide to the tray instead of quitting, so work in progress survives."""
        tray_available = self._tray_icon is not None and self._tray_icon.isVisible()

        if tray_available and not self._allow_exit:
            self.hide()
            event.ignore()

            if not self._tray_hide_notice_shown:
                self._tray_hide_notice_shown = True
                self._tray_icon.showMessage(
                    APP_TITLE,
                    "Still running in the notification area. "
                    "Double-click the icon to reopen, or use Exit to close it.",
                    QSystemTrayIcon.MessageIcon.Information,
                    4000,
                )
            return

        super().closeEvent(event)

    def _build_menu(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("File")

        self.actionOpen_ACAD = QAction("Open ACAD master drawing", self)
        self.actionOpen_ACAD.setStatusTip("Open the master DWG file in AutoCAD.")
        set_button_icon(self.actionOpen_ACAD, "folder.png")
        file_menu.addAction(self.actionOpen_ACAD)

        self.actionExport_PDF = QAction("Export summary to Excel + Outlook", self)
        self.actionExport_PDF.setStatusTip(
            "Save the CT report as Excel and open an Outlook draft with the tables embedded."
        )
        set_button_icon(self.actionExport_PDF, "excel.png")
        file_menu.addAction(self.actionExport_PDF)

        # Pin button lives in the menu bar corner, like TemplateManager.
        self.btn_pin_window = QToolButton()
        self.btn_pin_window.setText("📌")
        self.btn_pin_window.setCheckable(True)
        self.btn_pin_window.setToolTip("Keep this window always on top of other applications.")
        self.btn_pin_window.clicked.connect(self._toggle_always_on_top)
        menubar.setCornerWidget(self.btn_pin_window, Qt.Corner.TopRightCorner)

    def _build_status_bar(self):
        self.status_hint = QLabel("Ready.")
        self.statusBar().addWidget(self.status_hint)

    def _apply_default_values(self):
        """Seed the form with the sample values the tool has always opened with."""
        for attr_name, value in GENERAL_DEFAULTS.items():
            widget = getattr(self, attr_name, None)
            if widget is not None:
                widget.setText(value)

        self.box_Cooling_Class.setCurrentText("ONAN")

        for prefix, _family_label, _tab_label in FAMILIES:
            for index, values in GROUP_DEFAULTS.items():
                base = f"{prefix}{index}"
                tag_suffix = values["tag"]
                if tag_suffix:
                    getattr(self, f"i_{base}_tag").setText(f"{prefix}{tag_suffix}")

                bushing_od = BUSHING_OD_OVERRIDES.get((prefix, index), values["bushing_od"])
                getattr(self, f"i_{base}_Bushing_OD").setText(bushing_od)
                getattr(self, f"i_{base}_height_override").setText(values["height"])
                getattr(self, f"i_{base}_ratio_override").setText(values["ratio"])
                getattr(self, f"i_{base}_accuracy_override").setText(values["accuracy"])
                getattr(self, f"i_{base}_secondary_leads").setText(values["leads"])
                getattr(self, f"i_{base}_thermal_factor").setText(values["thermal"])
                getattr(self, f"i_{base}_notes").setPlainText(DEFAULT_NOTE)
                getattr(self, f"box_{base}_Application").setCurrentText(values["application"])

    # =========================================================
    # UI HELPERS
    # =========================================================
    def init_fonts(self):
        """
        Load the monospaced font used for generated/calculated values.

        It is applied only to output widgets so the rest of the UI keeps the
        system font, which reads better in dense forms.
        """
        current_dir = os.path.dirname(os.path.abspath(__file__))
        relative_font_path = r"Fonts\JetBrainsMono-Bold.ttf"
        whole_path = os.path.join(current_dir, relative_font_path).replace("\\", "/")

        font_id = QFontDatabase.addApplicationFont(whole_path)
        if font_id == -1:
            return

        font_family = QFontDatabase.applicationFontFamilies(font_id)[0]
        mono_font = QFont(font_family, 9)

        for widget_name in ("o_HV_amps", "o_LV_amps", "o_TV_amps"):
            widget = getattr(self, widget_name, None)
            if widget is not None:
                widget.setFont(mono_font)

        for prefix, _family_label, _tab_label in FAMILIES:
            for index in (1, 2, 3):
                for kind in ("ID", "OD", "H"):
                    label = getattr(self, f"label_{kind}_{prefix}{index}", None)
                    if label is not None:
                        label.setFont(mono_font)

    def init_lineedit_select_all(self):
        """
        Make every QLineEdit select all text when clicked.
        """
        for child in self.findChildren(QLineEdit):
            original = child.mousePressEvent

            def handler(event, le=child, orig=original):
                orig(event)
                le.selectAll()

            child.mousePressEvent = handler

    def pop_up(self, msg: str, title: str = "Info") -> None:
        """
        Show a basic information popup.
        """
        QMessageBox.information(self, title, msg)

    def show_status(self, message: str) -> None:
        """Write a short confirmation into the status bar."""
        if hasattr(self, "status_hint"):
            self.status_hint.setText(str(message or "Ready."))

    # =========================================================
    # OUTPUT SETTERS
    # =========================================================
    def set_hv_amps(self, value) -> None:
        """
        Set the calculated HV current output.
        """
        self.o_HV_amps.setText("" if value is None else str(value))

    def set_lv_amps(self, value) -> None:
        """
        Set the calculated LV current output.
        """
        self.o_LV_amps.setText("" if value is None else str(value))

    def set_tv_amps(self, value) -> None:
        """
        Set the calculated TV current output.
        """
        self.o_TV_amps.setText("" if value is None else str(value))

    def set_cth_dimension_labels(self, index, id_value="", od_value="", h_value=""):
        """
        Actualiza los labels de dimensiones para CTH1, CTH2 o CTH3.

        index:
            1 -> CTH1
            2 -> CTH2
            3 -> CTH3
        """
        label_id = getattr(self, f"label_ID_CTH{index}", None)
        label_od = getattr(self, f"label_OD_CTH{index}", None)
        label_h = getattr(self, f"label_H_CTH{index}", None)

        if label_id is not None:
            label_id.setText(str(id_value))

        if label_od is not None:
            label_od.setText(str(od_value))

        if label_h is not None:
            label_h.setText(str(h_value))

    def set_ctx_dimension_labels(self, index, id_value="", od_value="", h_value=""):
        label_id = getattr(self, f"label_ID_CTX{index}", None)
        label_od = getattr(self, f"label_OD_CTX{index}", None)
        label_h = getattr(self, f"label_H_CTX{index}", None)

        if label_id is not None:
            label_id.setText(str(id_value))

        if label_od is not None:
            label_od.setText(str(od_value))

        if label_h is not None:
            label_h.setText(str(h_value))

    def set_ctt_dimension_labels(self, index, id_value="", od_value="", h_value=""):
        label_id = getattr(self, f"label_ID_CTT{index}", None)
        label_od = getattr(self, f"label_OD_CTT{index}", None)
        label_h = getattr(self, f"label_H_CTT{index}", None)

        if label_id is not None:
            label_id.setText(str(id_value))

        if label_od is not None:
            label_od.setText(str(od_value))

        if label_h is not None:
            label_h.setText(str(h_value))

    # =========================================================
    # MAIN VIEW DATA
    # =========================================================
    def get_data(self) -> dict:
        """
        Return the full input state of the view as a single dictionary.
        Used by the controller as the central read point.
        """
        return {
            # =========================
            # DATOS GENERALES
            # =========================
            "so": self.i_so.text().strip(),
            "ct_groups_qty": self.i_ct_groups_qty.text().strip(),
            "transformer_kva": self.i_transformer_kVA.text().strip(),
            "hv_voltage": self.i_HV_voltage.text().strip(),
            "lv_voltage": self.i_LV_voltage.text().strip(),
            "tv_voltage": self.i_TV_voltage.text().strip(),
            "cooling_class": self.box_Cooling_Class.currentText().strip(),
            "frequency": self.i_frequency.text().strip(),
            "ct_pocket_h": self.i_ct_pocket_H.text().strip(),
            "ct_pocket_h0": self.i_ct_pocket_H0.text().strip(),
            "pct_down_hv": self.i_pct_down_hv.text().strip(),
            "pct_down_lv": self.i_pct_down_lv.text().strip(),
            "pct_down_tv": self.i_pct_down_tv.text().strip(),

            # =========================
            # CTH1
            # =========================
            "cth1_tag": self.i_CTH1_tag.text().strip(),
            "cth1_application": self.box_CTH1_Application.currentText().strip(),
            "cth1_type": self.box_CTH1_Type.currentText().strip(),
            "cth1_bushing_od": self.i_CTH1_Bushing_OD.text().strip(),
            "cth1_bushing_angled": self.box_CTH1_bushing_angled.currentText().strip(),
            "cth1_std": self.box_CTH1_STD.currentText().strip(),
            "cth1_height_override": self.i_CTH1_height_override.text().strip(),
            "cth1_ratio_override": self.i_CTH1_ratio_override.text().strip(),
            "cth1_accuracy_override": self.i_CTH1_accuracy_override.text().strip(),
            "cth1_ratio_type": self.box_CTH1_ratio_type.currentText().strip(),
            "cth1_secondary_leads": self.i_CTH1_secondary_leads.text().strip(),
            "cth1_thermal_factor": self.i_CTH1_thermal_factor.text().strip(),
            "cth1_notes": self.i_CTH1_notes.toPlainText().strip(),

            # =========================
            # CTH2
            # =========================
            "cth2_tag": self.i_CTH2_tag.text().strip(),
            "cth2_application": self.box_CTH2_Application.currentText().strip(),
            "cth2_type": self.box_CTH2_Type.currentText().strip(),
            "cth2_bushing_od": self.i_CTH2_Bushing_OD.text().strip(),
            "cth2_bushing_angled": self.box_CTH2_bushing_angled.currentText().strip(),
            "cth2_std": self.box_CTH2_STD.currentText().strip(),
            "cth2_height_override": self.i_CTH2_height_override.text().strip(),
            "cth2_ratio_override": self.i_CTH2_ratio_override.text().strip(),
            "cth2_accuracy_override": self.i_CTH2_accuracy_override.text().strip(),
            "cth2_ratio_type": self.box_CTH2_ratio_type.currentText().strip(),
            "cth2_secondary_leads": self.i_CTH2_secondary_leads.text().strip(),
            "cth2_thermal_factor": self.i_CTH2_thermal_factor.text().strip(),
            "cth2_notes": self.i_CTH2_notes.toPlainText().strip(),

            # =========================
            # CTH3
            # =========================
            "cth3_tag": self.i_CTH3_tag.text().strip(),
            "cth3_application": self.box_CTH3_Application.currentText().strip(),
            "cth3_type": self.box_CTH3_Type.currentText().strip(),
            "cth3_bushing_od": self.i_CTH3_Bushing_OD.text().strip(),
            "cth3_bushing_angled": self.box_CTH3_bushing_angled.currentText().strip(),
            "cth3_std": self.box_CTH3_STD.currentText().strip(),
            "cth3_height_override": self.i_CTH3_height_override.text().strip(),
            "cth3_ratio_override": self.i_CTH3_ratio_override.text().strip(),
            "cth3_accuracy_override": self.i_CTH3_accuracy_override.text().strip(),
            "cth3_ratio_type": self.box_CTH3_ratio_type.currentText().strip(),
            "cth3_secondary_leads": self.i_CTH3_secondary_leads.text().strip(),
            "cth3_thermal_factor": self.i_CTH3_thermal_factor.text().strip(),
            "cth3_notes": self.i_CTH3_notes.toPlainText().strip(),

            # =========================
            # CTX1
            # =========================
            "ctx1_tag": self.i_CTX1_tag.text().strip(),
            "ctx1_application": self.box_CTX1_Application.currentText().strip(),
            "ctx1_type": self.box_CTX1_Type.currentText().strip(),
            "ctx1_bushing_od": self.i_CTX1_Bushing_OD.text().strip(),
            "ctx1_bushing_angled": self.box_CTX1_bushing_angled.currentText().strip(),
            "ctx1_std": self.box_CTX1_STD.currentText().strip(),
            "ctx1_height_override": self.i_CTX1_height_override.text().strip(),
            "ctx1_ratio_override": self.i_CTX1_ratio_override.text().strip(),
            "ctx1_accuracy_override": self.i_CTX1_accuracy_override.text().strip(),
            "ctx1_ratio_type": self.box_CTX1_ratio_type.currentText().strip(),
            "ctx1_secondary_leads": self.i_CTX1_secondary_leads.text().strip(),
            "ctx1_thermal_factor": self.i_CTX1_thermal_factor.text().strip(),
            "ctx1_notes": self.i_CTX1_notes.toPlainText().strip(),

            # =========================
            # CTX2
            # =========================
            "ctx2_tag": self.i_CTX2_tag.text().strip(),
            "ctx2_application": self.box_CTX2_Application.currentText().strip(),
            "ctx2_type": self.box_CTX2_Type.currentText().strip(),
            "ctx2_bushing_od": self.i_CTX2_Bushing_OD.text().strip(),
            "ctx2_bushing_angled": self.box_CTX2_bushing_angled.currentText().strip(),
            "ctx2_std": self.box_CTX2_STD.currentText().strip(),
            "ctx2_height_override": self.i_CTX2_height_override.text().strip(),
            "ctx2_ratio_override": self.i_CTX2_ratio_override.text().strip(),
            "ctx2_accuracy_override": self.i_CTX2_accuracy_override.text().strip(),
            "ctx2_ratio_type": self.box_CTX2_ratio_type.currentText().strip(),
            "ctx2_secondary_leads": self.i_CTX2_secondary_leads.text().strip(),
            "ctx2_thermal_factor": self.i_CTX2_thermal_factor.text().strip(),
            "ctx2_notes": self.i_CTX2_notes.toPlainText().strip(),

            # =========================
            # CTX3
            # =========================
            "ctx3_tag": self.i_CTX3_tag.text().strip(),
            "ctx3_application": self.box_CTX3_Application.currentText().strip(),
            "ctx3_type": self.box_CTX3_Type.currentText().strip(),
            "ctx3_bushing_od": self.i_CTX3_Bushing_OD.text().strip(),
            "ctx3_bushing_angled": self.box_CTX3_bushing_angled.currentText().strip(),
            "ctx3_std": self.box_CTX3_STD.currentText().strip(),
            "ctx3_height_override": self.i_CTX3_height_override.text().strip(),
            "ctx3_ratio_override": self.i_CTX3_ratio_override.text().strip(),
            "ctx3_accuracy_override": self.i_CTX3_accuracy_override.text().strip(),
            "ctx3_ratio_type": self.box_CTX3_ratio_type.currentText().strip(),
            "ctx3_secondary_leads": self.i_CTX3_secondary_leads.text().strip(),
            "ctx3_thermal_factor": self.i_CTX3_thermal_factor.text().strip(),
            "ctx3_notes": self.i_CTX3_notes.toPlainText().strip(),

            # =========================
            # CTT1
            # =========================
            "ctt1_tag": self.i_CTT1_tag.text().strip(),
            "ctt1_application": self.box_CTT1_Application.currentText().strip(),
            "ctt1_type": self.box_CTT1_Type.currentText().strip(),
            "ctt1_bushing_od": self.i_CTT1_Bushing_OD.text().strip(),
            "ctt1_bushing_angled": self.box_CTT1_bushing_angled.currentText().strip(),
            "ctt1_std": self.box_CTT1_STD.currentText().strip(),
            "ctt1_height_override": self.i_CTT1_height_override.text().strip(),
            "ctt1_ratio_override": self.i_CTT1_ratio_override.text().strip(),
            "ctt1_accuracy_override": self.i_CTT1_accuracy_override.text().strip(),
            "ctt1_ratio_type": self.box_CTT1_ratio_type.currentText().strip(),
            "ctt1_secondary_leads": self.i_CTT1_secondary_leads.text().strip(),
            "ctt1_thermal_factor": self.i_CTT1_thermal_factor.text().strip(),
            "ctt1_notes": self.i_CTT1_notes.toPlainText().strip(),

            # =========================
            # CTT2
            # =========================
            "ctt2_tag": self.i_CTT2_tag.text().strip(),
            "ctt2_application": self.box_CTT2_Application.currentText().strip(),
            "ctt2_type": self.box_CTT2_Type.currentText().strip(),
            "ctt2_bushing_od": self.i_CTT2_Bushing_OD.text().strip(),
            "ctt2_bushing_angled": self.box_CTT2_bushing_angled.currentText().strip(),
            "ctt2_std": self.box_CTT2_STD.currentText().strip(),
            "ctt2_height_override": self.i_CTT2_height_override.text().strip(),
            "ctt2_ratio_override": self.i_CTT2_ratio_override.text().strip(),
            "ctt2_accuracy_override": self.i_CTT2_accuracy_override.text().strip(),
            "ctt2_ratio_type": self.box_CTT2_ratio_type.currentText().strip(),
            "ctt2_secondary_leads": self.i_CTT2_secondary_leads.text().strip(),
            "ctt2_thermal_factor": self.i_CTT2_thermal_factor.text().strip(),
            "ctt2_notes": self.i_CTT2_notes.toPlainText().strip(),

            # =========================
            # CTT3
            # =========================
            "ctt3_tag": self.i_CTT3_tag.text().strip(),
            "ctt3_application": self.box_CTT3_Application.currentText().strip(),
            "ctt3_type": self.box_CTT3_Type.currentText().strip(),
            "ctt3_bushing_od": self.i_CTT3_Bushing_OD.text().strip(),
            "ctt3_bushing_angled": self.box_CTT3_bushing_angled.currentText().strip(),
            "ctt3_std": self.box_CTT3_STD.currentText().strip(),
            "ctt3_height_override": self.i_CTT3_height_override.text().strip(),
            "ctt3_ratio_override": self.i_CTT3_ratio_override.text().strip(),
            "ctt3_accuracy_override": self.i_CTT3_accuracy_override.text().strip(),
            "ctt3_ratio_type": self.box_CTT3_ratio_type.currentText().strip(),
            "ctt3_secondary_leads": self.i_CTT3_secondary_leads.text().strip(),
            "ctt3_thermal_factor": self.i_CTT3_thermal_factor.text().strip(),
            "ctt3_notes": self.i_CTT3_notes.toPlainText().strip(),
        }

    # =========================================================
    # SHARED CT TABLE HELPERS
    # =========================================================
    def _setup_one_ct_table(self, table: QTableWidget):
        """
        Configure one CT table:
        - 4 columns for H0/H1/H2/H3
        - first row editable for CT/phase count
        - remaining rows read-only for generated CT tags
        """
        table.horizontalHeader().setVisible(True)
        table.verticalHeader().setVisible(True)
        table.setColumnCount(4)

        max_ct_per_phase = 4
        table.setRowCount(1 + max_ct_per_phase)

        labels = ["CT / PH"] + [""] * (table.rowCount() - 1)
        table.setVerticalHeaderLabels(labels)

        vh = table.verticalHeader()
        vh.setSectionsClickable(False)
        vh.setHighlightSections(False)

        # primera fila editable
        for col in range(4):
            item = table.item(0, col)
            if item is None:
                item = QTableWidgetItem("")
                table.setItem(0, col, item)

            item.setFlags(
                Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsEditable
            )

        # resto readonly
        for row in range(1, table.rowCount()):
            for col in range(4):
                item = table.item(row, col)
                if item is None:
                    item = QTableWidgetItem("")
                    table.setItem(row, col, item)

                item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)

    def _fill_ct_table_column_with_offset(self, table: QTableWidget, col: int, n: int, tag: str, start_k: int):
        """
        Fill one CT table column from row 1 using offset numbering, then clear unused rows.
        """

        # Cantidad máxima de filas útiles para salida.
        # Se resta 1 porque la fila 0 se usa para encabezado o conteo.
        max_rows_out = table.rowCount() - 1

        # Si n supera las filas disponibles, se recorta al máximo permitido.
        n = min(n, max_rows_out)

        # Llenar las primeras n filas de la columna indicada.
        for k in range(n):
            row = 1 + k  # Se empieza desde la fila 1
            idx = col + 4 * (start_k + k)  # Índice con desplazamiento por bloques de 4

            # Si hay tag, se usa formato TAG-indice; si no, solo el número.
            text = f"{tag}-{idx}" if tag else str(idx)

            # Escribir el texto en la celda correspondiente.
            table.item(row, col).setText(text)

        # Limpiar las filas sobrantes en esa misma columna.
        for row in range(1 + n, table.rowCount()):
            table.item(row, col).setText("")

    # =========================================================
    #                       CT HIGH TABLES
    # =========================================================
    # =========================================================
    # INIT
    # =========================================================
    def init_ct_high_tables(self):
        """
        Create the CT high-table registry, initialize each table, and build its contents.
        """
        self.cth_tables = [
            (self.tableCTH1, self.i_CTH1_tag),
            (self.tableCTH2, self.i_CTH2_tag),
            (self.tableCTH3, self.i_CTH3_tag),
        ]

        for table, _tag_edit in self.cth_tables:
            self._setup_one_ct_table(table)

        self.rebuild_all_ct_tables()

    # =========================================================
    # CT HIGH TABLES - REBUILD / FILL
    # =========================================================
    def rebuild_all_ct_tables(self):
        """
        Rebuild all CT tables from the first-row counts.
        Keeps a running offset per phase so numbering continues across groups.
        """
        used = [0, 0, 0, 0]

        for table, _ in self.cth_tables:
            table.blockSignals(True)

        try:
            for table, tag_edit in self.cth_tables:
                tag = (tag_edit.text() or "").strip()

                n_list = []
                for col in range(4):
                    top_item = table.item(0, col)
                    txt = (top_item.text() if top_item else "").strip()

                    if txt == "":
                        n = 0
                    else:
                        try:
                            n = int(txt)
                        except ValueError:
                            n = 0
                            if top_item:
                                top_item.setText("")

                    if n < 0:
                        n = 0

                    n_list.append(n)

                for col in range(4):
                    self._fill_ct_table_column_with_offset(
                        table=table,
                        col=col,
                        n=n_list[col],
                        tag=tag,
                        start_k=used[col],
                    )
                    used[col] += n_list[col]
        finally:
            for table, _ in self.cth_tables:
                table.blockSignals(False)

    # =========================================================
    # CT HIGH TABLES - READ HELPERS
    # =========================================================
    def get_cth_groups_inputs(self):
        """
        Return all CT high-table inputs as raw (tag, counts) pairs.
        """
        raw = []
        for table, tag_edit in self.cth_tables:
            tag = (tag_edit.text() or "").strip()

            n_list = []
            for col in range(4):
                item = table.item(0, col)
                txt = (item.text() if item else "").strip()
                try:
                    n = int(txt) if txt else 0
                except ValueError:
                    n = 0

                n_list.append(max(0, n))

            raw.append((tag, n_list))

        return raw

    def get_one_cth_table(self, table_index: int):
        """
        Return one CT table as a structured dictionary:
        index, tag, per-column counts, and full table text data.
        """
        if table_index < 1 or table_index > len(self.cth_tables):
            return None

        table, tag_edit = self.cth_tables[table_index - 1]
        tag = (tag_edit.text() or "").strip()

        counts = []
        for col in range(table.columnCount()):
            item = table.item(0, col)
            txt = (item.text() if item else "").strip()
            try:
                n = int(txt) if txt else 0
            except ValueError:
                n = 0
            counts.append(n)

        table_data = []
        for row in range(table.rowCount()):
            row_data = []
            for col in range(table.columnCount()):
                item = table.item(row, col)
                row_data.append(item.text().strip() if item and item.text() else "")
            table_data.append(row_data)

        return {
            "index": table_index,
            "tag": tag,
            "counts": counts,
            "table_data": table_data,
        }

    # =========================================================
    #                       CT LOW TABLES
    # =========================================================
    def init_ct_low_tables(self):
        """
        Create the CT low-table registry, initialize each table, and build its contents.
        """
        self.ctx_tables = [
            (self.tableCTX1, self.i_CTX1_tag),
            (self.tableCTX2, self.i_CTX2_tag),
            (self.tableCTX3, self.i_CTX3_tag),
        ]

        for table, _tag_edit in self.ctx_tables:
            self._setup_one_ct_table(table)

        # Ajustar headers visibles en LV
        for table in (self.tableCTX1, self.tableCTX2, self.tableCTX3):
            table.setHorizontalHeaderLabels(["X0", "X1", "X2", "X3"])

        self.rebuild_all_ctx_tables()

    def rebuild_all_ctx_tables(self):
        """
        Rebuild all LV CT tables from the first-row counts.
        Keeps a running offset per phase so numbering continues across groups.
        """
        used = [0, 0, 0, 0]

        for table, _ in self.ctx_tables:
            table.blockSignals(True)

        try:
            for table, tag_edit in self.ctx_tables:
                tag = (tag_edit.text() or "").strip()

                n_list = []
                for col in range(4):
                    top_item = table.item(0, col)
                    txt = (top_item.text() if top_item else "").strip()

                    if txt == "":
                        n = 0
                    else:
                        try:
                            n = int(txt)
                        except ValueError:
                            n = 0
                            if top_item:
                                top_item.setText("")

                    if n < 0:
                        n = 0

                    n_list.append(n)

                for col in range(4):
                    self._fill_ct_table_column_with_offset(
                        table=table,
                        col=col,
                        n=n_list[col],
                        tag=tag,
                        start_k=used[col],
                    )
                    used[col] += n_list[col]
        finally:
            for table, _ in self.ctx_tables:
                table.blockSignals(False)

    def get_ctx_groups_inputs(self):
        raw = []
        for table, tag_edit in self.ctx_tables:
            tag = (tag_edit.text() or "").strip()

            n_list = []
            for col in range(4):
                item = table.item(0, col)
                txt = (item.text() if item else "").strip()
                try:
                    n = int(txt) if txt else 0
                except ValueError:
                    n = 0

                n_list.append(max(0, n))

            raw.append((tag, n_list))

        return raw

    def get_one_ctx_table(self, table_index: int):
        if table_index < 1 or table_index > len(self.ctx_tables):
            return None

        table, tag_edit = self.ctx_tables[table_index - 1]
        tag = (tag_edit.text() or "").strip()

        counts = []
        for col in range(table.columnCount()):
            item = table.item(0, col)
            txt = (item.text() if item else "").strip()
            try:
                n = int(txt) if txt else 0
            except ValueError:
                n = 0
            counts.append(n)

        table_data = []
        for row in range(table.rowCount()):
            row_data = []
            for col in range(table.columnCount()):
                item = table.item(row, col)
                row_data.append(item.text().strip() if item and item.text() else "")
            table_data.append(row_data)

        return {
            "index": table_index,
            "tag": tag,
            "counts": counts,
            "table_data": table_data,
        }

    # =========================================================
    #                    CT TERTIARY TABLES
    # =========================================================
    def init_ct_tertiary_tables(self):
        self.ctt_tables = [
            (self.tableCTT1, self.i_CTT1_tag),
            (self.tableCTT2, self.i_CTT2_tag),
            (self.tableCTT3, self.i_CTT3_tag),
        ]

        for table, _tag_edit in self.ctt_tables:
            self._setup_one_ct_table(table)

        self.rebuild_all_ctt_tables()

    def rebuild_all_ctt_tables(self):
        used = [0, 0, 0, 0]

        for table, _ in self.ctt_tables:
            table.blockSignals(True)

        try:
            for table, tag_edit in self.ctt_tables:
                tag = (tag_edit.text() or "").strip()

                n_list = []
                for col in range(4):
                    top_item = table.item(0, col)
                    txt = (top_item.text() if top_item else "").strip()

                    if txt == "":
                        n = 0
                    else:
                        try:
                            n = int(txt)
                        except ValueError:
                            n = 0
                            if top_item:
                                top_item.setText("")

                    if n < 0:
                        n = 0

                    n_list.append(n)

                for col in range(4):
                    self._fill_ct_table_column_with_offset(
                        table=table,
                        col=col,
                        n=n_list[col],
                        tag=tag,
                        start_k=used[col],
                    )
                    used[col] += n_list[col]
        finally:
            for table, _ in self.ctt_tables:
                table.blockSignals(False)

    def get_ctt_groups_inputs(self):
        raw = []
        for table, tag_edit in self.ctt_tables:
            tag = (tag_edit.text() or "").strip()

            n_list = []
            for col in range(4):
                item = table.item(0, col)
                txt = (item.text() if item else "").strip()
                try:
                    n = int(txt) if txt else 0
                except ValueError:
                    n = 0

                n_list.append(max(0, n))

            raw.append((tag, n_list))

        return raw

    def get_one_ctt_table(self, table_index: int):
        if table_index < 1 or table_index > len(self.ctt_tables):
            return None

        table, tag_edit = self.ctt_tables[table_index - 1]
        tag = (tag_edit.text() or "").strip()

        counts = []
        for col in range(table.columnCount()):
            item = table.item(0, col)
            txt = (item.text() if item else "").strip()
            try:
                n = int(txt) if txt else 0
            except ValueError:
                n = 0
            counts.append(n)

        table_data = []
        for row in range(table.rowCount()):
            row_data = []
            for col in range(table.columnCount()):
                item = table.item(row, col)
                row_data.append(item.text().strip() if item and item.text() else "")
            table_data.append(row_data)

        return {
            "index": table_index,
            "tag": tag,
            "counts": counts,
            "table_data": table_data,
        }


    # =========================================================
    # STACKED TABLE
    # =========================================================

    def _update_one_stacked_ct_table(self, target_table: QTableWidget, source_tables: list, rebuild_callback, get_one_table_callback,):
        """
        Une varias tablas CT (ej. CTH1..3 / CTX1..3 / CTT1..3) en una sola tabla apilada por fase.
        No modifica headers ya creados en la UI.
        """
        # reconstruye las tablas individuales antes de leerlas
        rebuild_callback()

        # lee la información de cada tabla existente
        groups = []
        for idx in range(1, len(source_tables) + 1):
            group = get_one_table_callback(idx)
            if group:
                groups.append(group)

        # una lista por fase: col 0,1,2,3
        phase_data = [[], [], [], []]

        # extrae los CT tags individuales y los apila por fase
        for group in groups:
            table_data = group.get("table_data", [])
            if not table_data:
                continue

            # fila 0 = counts
            # fila 1 en adelante = tags
            for col in range(4):
                for row in range(1, len(table_data)):
                    value = ""
                    if col < len(table_data[row]):
                        value = str(table_data[row][col]).strip()

                    if value:
                        phase_data[col].append(value)

        # número de filas necesarias
        max_rows = max((len(col_data) for col_data in phase_data), default=0)
        if max_rows == 0:
            max_rows = 1

        # solo limpiar contenido, sin tocar headers existentes
        target_table.clearContents()
        target_table.setRowCount(max_rows)

        # mostrar headers existentes
        target_table.horizontalHeader().show()
        target_table.verticalHeader().setVisible(False)

        # propiedades visuales parecidas a summary
        target_table.setWordWrap(True)

        COL_WIDTH = 170
        DEFAULT_ROW_HEIGHT = 34
        LONG_TEXT_ROW_HEIGHT = 54
        HEADER_HEIGHT = 34

        header_h = target_table.horizontalHeader()
        header_h.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header_h.setFixedHeight(HEADER_HEIGHT)

        # fijar ancho solo de las 4 columnas ya existentes
        for col in range(4):
            target_table.setColumnWidth(col, COL_WIDTH)

        # llenar la tabla sin tocar nombres de columnas
        for col in range(4):
            for row in range(max_rows):
                text = phase_data[col][row] if row < len(phase_data[col]) else ""

                item = QTableWidgetItem(text)
                item.setForeground(QColor(theme.TABLE_TEXT))
                item.setBackground(QColor(theme.TABLE_BG))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)

                target_table.setItem(row, col, item)

        # altura de fila según longitud del texto
        for row in range(max_rows):
            has_long_text = False

            for col in range(4):
                item = target_table.item(row, col)
                if item and len(item.text()) > 18:
                    has_long_text = True
                    break

            if has_long_text:
                target_table.setRowHeight(row, LONG_TEXT_ROW_HEIGHT)
            else:
                target_table.setRowHeight(row, DEFAULT_ROW_HEIGHT)

    def update_cth_stacked_table(self):
        """
        Une CTH1, CTH2 y CTH3 en una sola tabla apilada por fase.
        No modifica headers ya creados en la UI.
        """
        self._update_one_stacked_ct_table(
            target_table=self.tableCTHStacked,
            source_tables=self.cth_tables,
            rebuild_callback=self.rebuild_all_ct_tables,
            get_one_table_callback=self.get_one_cth_table,
        )

    def update_ctx_stacked_table(self):
        """
        Une CTX1, CTX2 y CTX3 en una sola tabla apilada por fase.
        No modifica headers ya creados en la UI.
        """
        self._update_one_stacked_ct_table(
            target_table=self.tableCTXStacked,
            source_tables=self.ctx_tables,
            rebuild_callback=self.rebuild_all_ctx_tables,
            get_one_table_callback=self.get_one_ctx_table,
        )

    def update_ctt_stacked_table(self):
        """
        Une CTT1, CTT2 y CTT3 en una sola tabla apilada por fase.
        No modifica headers ya creados en la UI.
        """
        self._update_one_stacked_ct_table(
            target_table=self.tableCTTStacked,
            source_tables=self.ctt_tables,
            rebuild_callback=self.rebuild_all_ctt_tables,
            get_one_table_callback=self.get_one_ctt_table,
        )
    # =========================================================
    # SUMMARY TABLES
    # =========================================================

    def update_hv_ct_summary_table(self, table_data):
        """
        Update the LV CT summary table using grouped CT data.
        """
        self._update_one_ct_summary_table(self.tableHVCTSummary, table_data)
    def update_lv_ct_summary_table(self, table_data):
        """
        Update the LV CT summary table using grouped CT data.
        """
        self._update_one_ct_summary_table(self.tableLVCTSummary, table_data)

    def update_tv_ct_summary_table(self, table_data):
        """
        Update the TV CT summary table using grouped CT data.
        """
        self._update_one_ct_summary_table(self.tableTVCTSummary, table_data)

    def _update_one_ct_summary_table(self, table, table_data):
        from PyQt6.QtWidgets import QTableWidgetItem, QHeaderView
        from PyQt6.QtGui import QColor
        from PyQt6.QtCore import Qt

        row_headers = [
            "Application",
            "Type",
            "Ratio",
            "Ratio Type",
            "Accuracy",
            "STD",
            "Frequency",
            "Thermal Factor",
            "CT ID (Inner Diameter)",
            "CT OD",
            "Is Bushing Angled",
            "Height Override",
            "Secondary Leads",
            "Phase Counts",
            "CT Individual Tags",
            "Notes",
        ]

        DEFAULT_ROW_HEIGHT = 28
        LONG_TEXT_ROW_HEIGHT = 70
        VERTICAL_HEADER_WIDTH = 190
        DATA_COL_WIDTH = 180
        HEADER_HEIGHT = 34

        # =====================================================
        # FILTRAR COLUMNAS VACIAS:
        # si CT TAG no existe, no se muestra esa columna
        # =====================================================
        filtered_table_data = []
        for one_ct in table_data:
            tag = ""
            if one_ct and len(one_ct) > 0 and one_ct[0] is not None:
                tag = str(one_ct[0]).strip()

            if tag != "":
                filtered_table_data.append(one_ct)

        table.blockSignals(True)
        try:
            table.clearContents()
            table.setRowCount(len(row_headers))
            table.setColumnCount(len(filtered_table_data))

            # -----------------------------
            # HEADERS REALES
            # -----------------------------
            horizontal_headers = []
            for one_ct in filtered_table_data:
                horizontal_headers.append(str(one_ct[0]) if len(one_ct) > 0 else "")

            table.setHorizontalHeaderLabels(horizontal_headers)
            table.setVerticalHeaderLabels(row_headers)

            table.horizontalHeader().setVisible(True)
            table.verticalHeader().setVisible(True)

            # -----------------------------
            # ESTILO / TAMAÑOS
            # -----------------------------
            header_h = table.horizontalHeader()
            header_h.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
            header_h.setFixedHeight(HEADER_HEIGHT)

            header_v = table.verticalHeader()
            header_v.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
            header_v.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            header_v.setHighlightSections(False)

            table.verticalHeader().setMinimumWidth(VERTICAL_HEADER_WIDTH)
            table.verticalHeader().setDefaultSectionSize(DEFAULT_ROW_HEIGHT)

            for col in range(len(filtered_table_data)):
                table.setColumnWidth(col, DATA_COL_WIDTH)

            table.setWordWrap(True)

            # -----------------------------
            # DATOS
            # -----------------------------
            for col, one_ct in enumerate(filtered_table_data):
                for row in range(len(row_headers)):
                    value_index = row + 1
                    text = ""

                    if value_index < len(one_ct) and one_ct[value_index] is not None:
                        text = str(one_ct[value_index])

                    item = QTableWidgetItem(text)
                    item.setForeground(QColor(theme.TABLE_TEXT))
                    item.setBackground(QColor(theme.TABLE_BG if col % 2 == 0 else theme.TABLE_ALT_BG))
                    item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)

                    table.setItem(row, col, item)

            long_text_rows = {
                row_headers.index("Secondary Leads"),
                row_headers.index("CT Individual Tags"),
                row_headers.index("Notes"),
            }

            for row in range(len(row_headers)):
                if row in long_text_rows:
                    table.setRowHeight(row, LONG_TEXT_ROW_HEIGHT)
                else:
                    table.setRowHeight(row, DEFAULT_ROW_HEIGHT)

        finally:
            table.blockSignals(False)



    # =========================================================
    # EXPORT TO EXCEL
    # =========================================================
    def export_to_excel(self):
        """
        Guarda un archivo Excel con las tablas CT y abre un borrador de Outlook
        con las tablas embebidas en el cuerpo del correo y el Excel adjunto.
        """
        import os
        from html import escape
        from PyQt6.QtWidgets import QFileDialog, QMessageBox
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
        from openpyxl.utils import get_column_letter

        xlsx_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Excel Report",
            "ct_report.xlsx",
            "Excel Files (*.xlsx)"
        )

        if not xlsx_path:
            return

        if not xlsx_path.lower().endswith(".xlsx"):
            xlsx_path += ".xlsx"

        wb = Workbook()
        ws = wb.active
        ws.title = "CT Report"

        # =========================
        # ESTILOS EXCEL
        # =========================
        dark_fill = PatternFill("solid", fgColor="1E2831")
        light_fill = PatternFill("solid", fgColor="F5F5F5")
        blue_fill = PatternFill("solid", fgColor="AAAAFF")
        thin_gray = Side(style="thin", color="A0A0A0")

        header_font = Font(color="FFFFFF", bold=True)
        subheader_font = Font(color="000000", bold=True)
        body_font = Font(color="000000", bold=False)

        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        body_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        all_border = Border(
            left=thin_gray,
            right=thin_gray,
            top=thin_gray,
            bottom=thin_gray
        )

        current_row = 1

        def estimate_row_height(text, col_width):
            if text is None:
                return 18

            text = str(text)
            if not text:
                return 18

            approx_chars_per_line = max(int(col_width * 1.1), 1)
            line_count = 0

            for raw_line in text.splitlines() or [""]:
                raw_line = raw_line if raw_line else " "
                wrapped_lines = (len(raw_line) // approx_chars_per_line) + 1
                line_count += wrapped_lines

            return max(18, min(line_count * 15, 90))

        def autofit_columns_and_rows(start_row, end_row, start_col, col_count):
            col_widths = {}

            for c in range(start_col, start_col + col_count):
                max_len = 0
                for r in range(start_row, end_row + 1):
                    value = ws.cell(r, c).value
                    if value is None:
                        continue

                    for part in str(value).splitlines():
                        max_len = max(max_len, len(part))

                adjusted_width = min(max(max_len + 2, 12), 35)
                col_widths[c] = adjusted_width
                ws.column_dimensions[get_column_letter(c)].width = adjusted_width

            for r in range(start_row, end_row + 1):
                max_height = 18
                for c in range(start_col, start_col + col_count):
                    value = ws.cell(r, c).value
                    col_width = col_widths[c]
                    estimated_height = estimate_row_height(value, col_width)
                    max_height = max(max_height, estimated_height)

                ws.row_dimensions[r].height = max_height

        def write_table_to_excel(table_widget, title_text, start_row, start_col):
            row_ptr = start_row
            table_start_row = row_ptr
            col_count = table_widget.columnCount()
            row_count = table_widget.rowCount()

            if col_count == 0:
                return row_ptr, 0

            # detectar vertical headers
            has_vertical_headers = False
            vertical_headers = []
            for row in range(row_count):
                vh_item = table_widget.verticalHeaderItem(row)
                vh_text = vh_item.text() if vh_item else ""
                vertical_headers.append(vh_text)
                if vh_text.strip():
                    has_vertical_headers = True

            total_excel_cols = col_count + 1 if has_vertical_headers else col_count

            # título
            ws.merge_cells(
                start_row=row_ptr,
                start_column=start_col,
                end_row=row_ptr,
                end_column=start_col + total_excel_cols - 1
            )
            title_cell = ws.cell(row=row_ptr, column=start_col, value=title_text)
            title_cell.fill = dark_fill
            title_cell.font = header_font
            title_cell.alignment = header_alignment
            title_cell.border = all_border
            ws.row_dimensions[row_ptr].height = 24
            row_ptr += 1

            # headers horizontales
            has_horizontal_headers = False
            header_row = row_ptr

            if has_vertical_headers:
                cell = ws.cell(row=row_ptr, column=start_col, value="")
                cell.fill = blue_fill
                cell.font = subheader_font
                cell.alignment = header_alignment
                cell.border = all_border

            for col in range(col_count):
                header_item = table_widget.horizontalHeaderItem(col)
                header_text = header_item.text() if header_item else ""

                if header_text.strip():
                    has_horizontal_headers = True

                excel_col = start_col + col + (1 if has_vertical_headers else 0)
                cell = ws.cell(row=row_ptr, column=excel_col, value=header_text)
                cell.fill = blue_fill
                cell.font = subheader_font
                cell.alignment = header_alignment
                cell.border = all_border

            if has_horizontal_headers:
                row_ptr += 1

            # datos
            for r in range(row_count):
                if has_vertical_headers:
                    cell = ws.cell(row=row_ptr, column=start_col, value=vertical_headers[r])
                    cell.fill = blue_fill
                    cell.font = subheader_font
                    cell.alignment = header_alignment
                    cell.border = all_border

                for c in range(col_count):
                    item = table_widget.item(r, c)
                    value = item.text() if item else ""

                    excel_col = start_col + c + (1 if has_vertical_headers else 0)
                    cell = ws.cell(row=row_ptr, column=excel_col, value=value)
                    cell.fill = light_fill
                    cell.font = body_font
                    cell.alignment = body_alignment
                    cell.border = all_border

                row_ptr += 1

            table_end_row = row_ptr - 1
            autofit_columns_and_rows(table_start_row, table_end_row, start_col, total_excel_cols)

            if not has_horizontal_headers:
                ws.row_dimensions[header_row].height = 18

            return row_ptr, total_excel_cols

        def write_section_side_by_side(summary_table, summary_title, stacked_table, stacked_title, start_row):
            left_next_row, left_width = write_table_to_excel(
                summary_table, summary_title, start_row, 1
            )

            right_start_col = 1 + left_width + 2
            right_next_row, _ = write_table_to_excel(
                stacked_table, stacked_title, start_row, right_start_col
            )

            return max(left_next_row, right_next_row) + 3

        def qtable_to_html(table_widget, title_text):
            col_count = table_widget.columnCount()
            row_count = table_widget.rowCount()

            if col_count == 0:
                return ""

            # headers horizontales
            horizontal_headers = []
            has_horizontal_headers = False
            for col in range(col_count):
                item = table_widget.horizontalHeaderItem(col)
                text = item.text() if item else ""
                horizontal_headers.append(text)
                if text.strip():
                    has_horizontal_headers = True

            # headers verticales
            vertical_headers = []
            has_vertical_headers = False
            for row in range(row_count):
                item = table_widget.verticalHeaderItem(row)
                text = item.text() if item else ""
                vertical_headers.append(text)
                if text.strip():
                    has_vertical_headers = True

            html = []
            html.append(
                "<table style='border-collapse:collapse;font-family:Arial,sans-serif;font-size:10pt;margin-bottom:12px;'>"
            )

            total_cols = col_count + (1 if has_vertical_headers else 0)
            html.append(
                f"<tr><th colspan='{total_cols}' "
                "style='border:1px solid #A0A0A0;background:#1E2831;color:#FFFFFF;padding:6px;text-align:center;'>"
                f"{escape(title_text)}</th></tr>"
            )

            if has_horizontal_headers:
                html.append("<tr>")
                if has_vertical_headers:
                    html.append(
                        "<th style='border:1px solid #A0A0A0;background:#AAAAFF;color:#000;padding:4px;'></th>"
                    )

                for text in horizontal_headers:
                    html.append(
                        "<th style='border:1px solid #A0A0A0;background:#AAAAFF;color:#000;padding:4px;text-align:center;'>"
                        f"{escape(str(text))}</th>"
                    )
                html.append("</tr>")

            for r in range(row_count):
                html.append("<tr>")

                if has_vertical_headers:
                    html.append(
                        "<th style='border:1px solid #A0A0A0;background:#AAAAFF;color:#000;padding:4px;text-align:left;vertical-align:top;'>"
                        f"{escape(str(vertical_headers[r]))}</th>"
                    )

                for c in range(col_count):
                    item = table_widget.item(r, c)
                    value = item.text() if item else ""
                    value_html = escape(str(value)).replace("\n", "<br>")
                    html.append(
                        "<td style='border:1px solid #A0A0A0;background:#F5F5F5;color:#000;padding:4px;vertical-align:top;'>"
                        f"{value_html}</td>"
                    )

                html.append("</tr>")

            html.append("</table>")
            return "".join(html)

        def section_pair_html(summary_table, summary_title, stacked_table, stacked_title):
            left_html = qtable_to_html(summary_table, summary_title)
            right_html = qtable_to_html(stacked_table, stacked_title)

            return (
                "<table style='border-collapse:collapse;width:100%;margin-bottom:18px;'>"
                "<tr>"
                f"<td style='vertical-align:top;padding-right:12px;width:62%;'>{left_html}</td>"
                f"<td style='vertical-align:top;width:38%;'>{right_html}</td>"
                "</tr>"
                "</table>"
            )

        # =========================
        # ESCRIBIR EXCEL
        # =========================
        current_row = write_section_side_by_side(
            self.tableHVCTSummary,
            "HV CT SUMMARY",
            self.tableCTHStacked,
            "CTH STACK ARRANGEMENT",
            current_row
        )

        current_row = write_section_side_by_side(
            self.tableLVCTSummary,
            "LV CT SUMMARY",
            self.tableCTXStacked,
            "CTX STACK ARRANGEMENT",
            current_row
        )

        current_row = write_section_side_by_side(
            self.tableTVCTSummary,
            "TV CT SUMMARY",
            self.tableCTTStacked,
            "CTT STACK ARRANGEMENT",
            current_row
        )

        ws.sheet_view.showGridLines = False
        wb.save(xlsx_path)

        # =========================
        # ARMAR HTML DEL CORREO
        # =========================
        so_value = self.i_so.text().strip()

        html_body = f"""
        <html>
        <body style="font-family:Arial,sans-serif;font-size:10pt;color:#000;">
            <p>Hello,</p>
            <p>Please quote the following CT arrangement.</p>
            <p><b>SO:</b> {escape(so_value)}</p>

            {section_pair_html(self.tableHVCTSummary, "HV CT SUMMARY", self.tableCTHStacked, "CTH STACK ARRANGEMENT")}
            {section_pair_html(self.tableLVCTSummary, "LV CT SUMMARY", self.tableCTXStacked, "CTX STACK ARRANGEMENT")}
            {section_pair_html(self.tableTVCTSummary, "TV CT SUMMARY", self.tableCTTStacked, "CTT STACK ARRANGEMENT")}

            <p>The Excel file is attached for reference.</p>
            <p>Best regards,</p>
        </body>
        </html>
        """

        # =========================
        # ABRIR OUTLOOK CON ADJUNTO
        # =========================
        try:
            import win32com.client

            outlook = win32com.client.Dispatch("Outlook.Application")
            mail = outlook.CreateItem(0)

            # Puedes dejar el To vacío para que el usuario lo escoja
            mail.Subject = f"CT RFQ - {so_value}" if so_value else "CT RFQ"
            mail.HTMLBody = html_body
            mail.Attachments.Add(os.path.abspath(xlsx_path))
            mail.Display()

        except Exception as e:
            QMessageBox.warning(
                self,
                "Outlook Warning",
                f"Excel file was created successfully, but Outlook could not be opened.\n\n{e}\n\nFile:\n{xlsx_path}"
            )
            return

        QMessageBox.information(
            self,
            "Export Complete",
            f"Excel successfully created and Outlook draft opened:\n{xlsx_path}"
        )

