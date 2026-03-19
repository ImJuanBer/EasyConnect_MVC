import os
import time

from Models.templates_model import TemplateModel
from Models.ct_model import CTModel

from pyautocad import Autocad
import win32com.client


def regeneration(doc):
    try:
        doc.Regen(1)
    except Exception:
        try:
            doc.SendCommand("REGEN\n")
        except Exception:
            pass


class Controller:
    def __init__(self, view):
        self.view = view

        # models
        self.templatesModel = TemplateModel()
        self.ctModel = CTModel()

        # AutoCAD refs
        self.pyacad = None
        self.acad = None
        self.acadModel = None
        self.doc = None

        self._ct_signals_connected = False

        self.init_ACAD()
        self.connect_signals()
        self.run_all()

        if self.doc is not None:
            regeneration(self.doc)

    # =========================================================
    # AUTOCAD
    # =========================================================
    def init_ACAD(self):
        try:
            self.pyacad = Autocad()
            self.acad = win32com.client.Dispatch("AutoCAD.Application")
            self.acadModel = self.acad.ActiveDocument.ModelSpace
            self.doc = self.acad.ActiveDocument
        except Exception:
            self.pyacad = None
            self.acad = None
            self.acadModel = None
            self.doc = None

    def open_ACAD_master_file(self):
        acad_file_path = "main_scaled_acad.dwg"
        current_dir = os.path.dirname(os.path.abspath(__file__))
        autocad_file_path = os.path.join(current_dir, acad_file_path)

        if not os.path.exists(autocad_file_path):
            self.view.pop_up(f"AutoCAD file not found:\n{autocad_file_path}", "Error")
            return

        self.acad = win32com.client.Dispatch("AutoCAD.Application")
        self.acad.Visible = True
        self.acad.Documents.Open(autocad_file_path)
        time.sleep(2)

        max_retries = 5
        self.doc = None

        for _ in range(max_retries):
            try:
                self.doc = self.acad.ActiveDocument
                self.acadModel = self.doc.ModelSpace
                break
            except AttributeError:
                time.sleep(1.5)

        if self.doc is None:
            self.view.pop_up(
                f"Failed to open AutoCAD document after {max_retries} retries.",
                "Error",
            )
            return

        self.view.pop_up("Autocad was successfully opened!")

    # =========================================================
    # SIGNALS
    # =========================================================
    def connect_signals(self):
        # menu
        self.view.actionOpen_ACAD.triggered.connect(self.open_ACAD_master_file)
        self.view.actionExport_PDF.triggered.connect(self.view.export_to_excel)

        # botón principal
        self.view.run_button.clicked.connect(self.run_all)

        # line edits que recalculan
        line_edits = [
            # =========================
            # DATOS GENERALES
            # =========================
            self.view.i_so,
            self.view.i_ct_groups_qty,
            self.view.i_transformer_kVA,
            self.view.i_HV_voltage,
            self.view.i_LV_voltage,
            self.view.i_TV_voltage,
            self.view.i_frequency,
            self.view.i_ct_pocket_H,
            self.view.i_ct_pocket_H0,

            # =========================
            # CTH1
            # =========================
            self.view.i_CTH1_tag,
            self.view.i_CTH1_Bushing_OD,
            self.view.i_CTH1_height_override,
            self.view.i_CTH1_ratio_override,
            self.view.i_CTH1_accuracy_override,
            self.view.i_CTH1_thermal_factor,

            # =========================
            # CTH2
            # =========================
            self.view.i_CTH2_tag,
            self.view.i_CTH2_Bushing_OD,
            self.view.i_CTH2_height_override,
            self.view.i_CTH2_ratio_override,
            self.view.i_CTH2_accuracy_override,
            self.view.i_CTH2_thermal_factor,

            # =========================
            # CTH3
            # =========================
            self.view.i_CTH3_tag,
            self.view.i_CTH3_Bushing_OD,
            self.view.i_CTH3_height_override,
            self.view.i_CTH3_ratio_override,
            self.view.i_CTH3_accuracy_override,
            self.view.i_CTH3_thermal_factor,
        ]

        for line_edit in line_edits:
            line_edit.textChanged.connect(self.run_all)

        # combo boxes
        combo_boxes = [
            # =========================
            # DATOS GENERALES
            # =========================
            self.view.box_Cooling_Class,

            # =========================
            # CTH1
            # =========================
            self.view.box_CTH1_Application,
            self.view.box_CTH1_Type,
            self.view.box_CTH1_bushing_angled,
            self.view.box_CTH1_STD,
            self.view.box_CTH1_ratio_type,

            # =========================
            # CTH2
            # =========================
            self.view.box_CTH2_Application,
            self.view.box_CTH2_Type,
            self.view.box_CTH2_bushing_angled,
            self.view.box_CTH2_STD,
            self.view.box_CTH2_ratio_type,

            # =========================
            # CTH3
            # =========================
            self.view.box_CTH3_Application,
            self.view.box_CTH3_Type,
            self.view.box_CTH3_bushing_angled,
            self.view.box_CTH3_STD,
            self.view.box_CTH3_ratio_type,
        ]

        for combo in combo_boxes:
            combo.currentIndexChanged.connect(self.run_all)

        # tablas CT
        self.connect_ct_table_signals()

    def connect_ct_table_signals(self):
        if self._ct_signals_connected:
            return

        for table, tag_edit in self.view.cth_tables:
            table.itemChanged.connect(self.on_ct_table_changed)
            tag_edit.textEdited.connect(self.on_ct_tag_changed)

        self._ct_signals_connected = True

    # =========================================================
    # MAIN FLOW
    # =========================================================
    def run_all(self):

        self.get_variables_from_view()
        self.view.rebuild_all_ct_tables()
        self.update_CTH_cache()
        self.run_model_calcs()
        self.update_hv_ct_summary_table()
        self.update_all_cth_dimension_labels()

    def get_variables_from_view(self):
        data = self.view.get_data()
        # =====================================================
        # DATOS GENERALES
        # =====================================================
        self.so = data["so"]
        self.ct_groups_qty = self._to_float(data["ct_groups_qty"])
        self.kva = self._to_float(data["transformer_kva"])
        self.hv = self._to_float(data["hv_voltage"])
        self.lv = self._to_float(data["lv_voltage"])
        self.tv = self._to_float(data["tv_voltage"])
        self.frequency = self._to_float(data["frequency"])
        self.ct_pocket_h = self._to_float(data["ct_pocket_h"])
        self.ct_pocket_h0 = self._to_float(data["ct_pocket_h0"])
        self.cooling_class = data["cooling_class"]
        self.pct_down_hv = self._to_float(data["pct_down_hv"])
        self.pct_down_Lv = self._to_float(data["pct_down_lv"])
        self.pct_down_Tv = self._to_float(data["pct_down_tv"])

        # =====================================================
        # CTH1
        # =====================================================
        self.cth1_tag = data["cth1_tag"]
        self.cth1_bushing_od = self._to_float(data["cth1_bushing_od"])
        self.cth1_height_override = self._to_float(data["cth1_height_override"])
        self.cth1_ratio_override = data["cth1_ratio_override"]
        self.cth1_accuracy_override = data["cth1_accuracy_override"]
        self.cth1_ratio_type = data["cth1_ratio_type"]
        self.cth1_secondary_leads = data["cth1_secondary_leads"]
        self.cth1_thermal_factor = self._to_float(data["cth1_thermal_factor"])
        self.cth1_notes = data["cth1_notes"]

        self.cth1_application = data["cth1_application"]
        self.cth1_type = data["cth1_type"]
        self.cth1_bushing_angled = data["cth1_bushing_angled"]
        self.cth1_std = data["cth1_std"]

        # =====================================================
        # CTH2
        # =====================================================
        self.cth2_tag = data["cth2_tag"]
        self.cth2_bushing_od = self._to_float(data["cth2_bushing_od"])
        self.cth2_height_override = self._to_float(data["cth2_height_override"])
        self.cth2_ratio_override = data["cth2_ratio_override"]
        self.cth2_accuracy_override = data["cth2_accuracy_override"]
        self.cth2_ratio_type = data["cth2_ratio_type"]
        self.cth2_secondary_leads = data["cth2_secondary_leads"]
        self.cth2_thermal_factor = self._to_float(data["cth2_thermal_factor"])
        self.cth2_notes = data["cth2_notes"]

        self.cth2_application = data["cth2_application"]
        self.cth2_type = data["cth2_type"]
        self.cth2_bushing_angled = data["cth2_bushing_angled"]
        self.cth2_std = data["cth2_std"]

        # =====================================================
        # CTH3
        # =====================================================
        self.cth3_tag = data["cth3_tag"]
        self.cth3_bushing_od = self._to_float(data["cth3_bushing_od"])
        self.cth3_height_override = self._to_float(data["cth3_height_override"])
        self.cth3_ratio_override = data["cth3_ratio_override"]
        self.cth3_accuracy_override = data["cth3_accuracy_override"]
        self.cth3_ratio_type = data["cth3_ratio_type"]
        self.cth3_secondary_leads = data["cth3_secondary_leads"]
        self.cth3_thermal_factor = self._to_float(data["cth3_thermal_factor"])
        self.cth3_notes = data["cth3_notes"]

        self.cth3_application = data["cth3_application"]
        self.cth3_type = data["cth3_type"]
        self.cth3_bushing_angled = data["cth3_bushing_angled"]
        self.cth3_std = data["cth3_std"]

    def update_CTH_cache(self):
        """
        Centraliza la lectura de tablas + datos individuales de cada CT.
        El primer diccionario toma los datos de CTH1,
        el segundo los de CTH2,
        el tercero los de CTH3.
        """
        self.hv_cts_info_list = []
        data = self.view.get_data()

        for index in range(1, len(self.view.cth_tables) + 1):
            # Esta parte obtiene un diccionario con {"index": table_index, "tag": tag, "counts": counts,"table_data": table_data}
            dict_info_from_tables = self.view.get_one_cth_table(index)

            if dict_info_from_tables is None:
                continue

            #Esta parte inserta el resto de variables para cada diccionario distinto

            if index == 1:
                dict_info_from_tables["cth1_tag"] = data["cth1_tag"]
                dict_info_from_tables["cth1_application"] = data["cth1_application"]
                dict_info_from_tables["cth1_type"] = data["cth1_type"]
                dict_info_from_tables["cth1_bushing_od"] = data["cth1_bushing_od"]
                dict_info_from_tables["cth1_bushing_angled"] = data["cth1_bushing_angled"]
                dict_info_from_tables["cth1_std"] = data["cth1_std"]
                dict_info_from_tables["cth1_height_override"] = data["cth1_height_override"]
                dict_info_from_tables["cth1_ratio_override"] = data["cth1_ratio_override"]
                dict_info_from_tables["cth1_accuracy_override"] = data["cth1_accuracy_override"]
                dict_info_from_tables["cth1_ratio_type"] = data["cth1_ratio_type"]
                dict_info_from_tables["cth1_thermal_factor"] = data["cth1_thermal_factor"]
                dict_info_from_tables["cth1_notes"] = data["cth1_notes"]

            elif index == 2:
                dict_info_from_tables["cth2_tag"] = data["cth2_tag"]
                dict_info_from_tables["cth2_application"] = data["cth2_application"]
                dict_info_from_tables["cth2_type"] = data["cth2_type"]
                dict_info_from_tables["cth2_bushing_od"] = data["cth2_bushing_od"]
                dict_info_from_tables["cth2_bushing_angled"] = data["cth2_bushing_angled"]
                dict_info_from_tables["cth2_std"] = data["cth2_std"]
                dict_info_from_tables["cth2_height_override"] = data["cth2_height_override"]
                dict_info_from_tables["cth2_ratio_override"] = data["cth2_ratio_override"]
                dict_info_from_tables["cth2_accuracy_override"] = data["cth2_accuracy_override"]
                dict_info_from_tables["cth2_ratio_type"] = data["cth2_ratio_type"]
                dict_info_from_tables["cth2_thermal_factor"] = data["cth2_thermal_factor"]
                dict_info_from_tables["cth2_notes"] = data["cth2_notes"]

            elif index == 3:
                dict_info_from_tables["cth3_tag"] = data["cth3_tag"]
                dict_info_from_tables["cth3_application"] = data["cth3_application"]
                dict_info_from_tables["cth3_type"] = data["cth3_type"]
                dict_info_from_tables["cth3_bushing_od"] = data["cth3_bushing_od"]
                dict_info_from_tables["cth3_bushing_angled"] = data["cth3_bushing_angled"]
                dict_info_from_tables["cth3_std"] = data["cth3_std"]
                dict_info_from_tables["cth3_height_override"] = data["cth3_height_override"]
                dict_info_from_tables["cth3_ratio_override"] = data["cth3_ratio_override"]
                dict_info_from_tables["cth3_accuracy_override"] = data["cth3_accuracy_override"]
                dict_info_from_tables["cth3_ratio_type"] = data["cth3_ratio_type"]
                dict_info_from_tables["cth3_thermal_factor"] = data["cth3_thermal_factor"]
                dict_info_from_tables["cth3_notes"] = data["cth3_notes"]

            print(dict_info_from_tables)
            self.hv_cts_info_list.append(dict_info_from_tables)

        print("------------------------------------------------------------------")

    def run_model_calcs(self):
        """
        Corre cálculos del modelo y aplica reglas automáticas de UI/modelo.
        """

        # =========================================================
        # WTI LOGIC INSIDE run_model_calcs
        # =========================================================
        wti_groups = [
            (1, self.cth1_application),
            (2, self.cth2_application),
            (3, self.cth3_application),
        ]

        for index, application in wti_groups:
            is_wti = str(application).strip().upper() == "WTI"
            is_ldc = str(application).strip().upper() == "LDC"

            tag_edit = getattr(self.view, f"i_CTH{index}_tag")
            type_box = getattr(self.view, f"box_CTH{index}_Type")
            ratio_edit = getattr(self.view, f"i_CTH{index}_ratio_override")

            if is_wti:
                # fuerza CT TAG
                tag_edit.blockSignals(True)
                tag_edit.setText("CTHWTI")
                tag_edit.setReadOnly(True)
                tag_edit.blockSignals(False)

                # fuerza CT TYPE
                type_box.blockSignals(True)
                type_box.setCurrentText("PROTECTION")
                type_box.setEnabled(False)
                type_box.blockSignals(False)

                # calcula ratio automático con %Down HV
                forced_ratio = self.ctModel.calc_wti_ratio(
                    kva=self.kva,
                    hv_voltage=self.hv,
                    pct_down=self.pct_down_hv,
                    cooling_class=self.cooling_class,
                )

                ratio_edit.blockSignals(True)
                ratio_edit.setText(forced_ratio)
                ratio_edit.setReadOnly(True)
                ratio_edit.blockSignals(False)
            elif is_ldc:
                # fuerza CT TAG
                tag_edit.blockSignals(True)
                tag_edit.setText("CTHLDC")
                tag_edit.setReadOnly(True)
                tag_edit.blockSignals(False)

                # fuerza CT TYPE
                type_box.blockSignals(True)
                type_box.setCurrentText("PROTECTION")
                type_box.setEnabled(False)
                type_box.blockSignals(False)

                # calcula ratio automático con %Down HV
                forced_ratio = self.ctModel.calc_wti_ratio(
                    kva=self.kva,
                    hv_voltage=self.hv,
                    pct_down=self.pct_down_hv,
                    cooling_class=self.cooling_class,
                )

                ratio_edit.blockSignals(True)
                ratio_edit.setText(forced_ratio)
                ratio_edit.setReadOnly(True)
                ratio_edit.blockSignals(False)

            else:
                tag_edit.setReadOnly(False)
                type_box.setEnabled(True)
                ratio_edit.setReadOnly(False)

        # =========================================================
        # RECARGAR VARIABLES DESPUÉS DE FORZAR LA UI
        # =========================================================
        self.get_variables_from_view()
        self.update_CTH_cache()

        # =========================================================
        # CÁLCULOS EXISTENTES
        # =========================================================
        hv_amps, lv_amps, tv_amps = self.ctModel.calc_amps(
            self.kva,
            self.hv,
            self.lv,
            self.tv,
        )

        self.view.o_HV_amps.setText(hv_amps)
        self.view.o_LV_amps.setText(lv_amps)
        self.view.o_TV_amps.setText(tv_amps)

    def update_hv_ct_summary_table(self):
        self.get_variables_from_view()
        self.view.rebuild_all_ct_tables()
        self.update_CTH_cache()

        table_data = self.ctModel.build_hv_ct_summary_table(
            self.hv_cts_info_list,
            self.frequency
        )
        print(table_data)

        self.view.update_hv_ct_summary_table(table_data)
        self.view.update_cth_stacked_table()

    def update_all_cth_dimension_labels(self):
        """
        Actualiza los labels ID / OD / H de todos los CTH de alta.
        """
        for group in self.hv_cts_info_list:
            index = group.get("index", 0)

            if index == 1:
                id_value = group.get("cth1_bushing_od", "")
                od_value = "Per Supplier design."
                h_value = group.get("cth1_height_override", "")

            elif index == 2:
                id_value = group.get("cth2_bushing_od", "")
                od_value = "Per Supplier design."
                h_value = group.get("cth2_height_override", "")

            elif index == 3:
                id_value = group.get("cth3_bushing_od", "")
                od_value = "Per Supplier design."
                h_value = group.get("cth3_height_override", "")

            else:
                continue

            if id_value != "":
                id_value = f'{id_value}"'

            if h_value != "":
                h_value = f'{h_value}"'

            self.view.set_cth_dimension_labels(index, id_value, od_value, h_value)
    # =========================================================
    # TABLE EVENTS
    # =========================================================
    def on_ct_table_changed(self, item):
        # Solo reconstruye cuando cambian cantidades de la primera fila
        if item.row() != 0:
            return

        self.view.rebuild_all_ct_tables()
        self.update_CTH_cache()
        self.run_all()
    def on_ct_tag_changed(self, *_):
        self.view.rebuild_all_ct_tables()
        self.update_CTH_cache()
        self.run_all()


    # =========================================================
    # HELPERS
    # =========================================================

    def _is_wti(self, application: str) -> bool:
        return str(application).strip().upper() == "WTI"
    def _is_ldc(self, application: str) -> bool:
        return str(application).strip().upper() == "LDC"
    @staticmethod
    def _to_float(value):
        try:
            text = str(value).strip()
            return float(text) if text else 0.0
        except Exception:
            return 0.0