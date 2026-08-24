class SignalsControllerMixin:
    def connect_signals(self):
        # menu
        self.view.actionOpen_ACAD.triggered.connect(self.open_ACAD_master_file)
        self.view.actionExport_PDF.triggered.connect(self.view.export_to_excel)

        # botones de export en el header y en la pestaña Summary
        for button_name in ("btn_export_excel", "btn_summary_export"):
            button = getattr(self.view, button_name, None)
            if button is not None:
                button.clicked.connect(self.view.export_to_excel)

        # CRUD de proyectos guardados (panel Project data)
        crud_buttons = {
            "btn_save_project": self.save_current_project,
            "btn_load_project": self.load_selected_project,
            "btn_delete_project": self.delete_selected_project,
            "btn_new_project": self.new_project,
        }
        for button_name, handler in crud_buttons.items():
            button = getattr(self.view, button_name, None)
            if button is not None:
                button.clicked.connect(handler)

        # botones reset por devanado
        if hasattr(self.view, "btn_reset_CTH"):
            self.view.btn_reset_CTH.clicked.connect(self.reset_cth_family)

        if hasattr(self.view, "btn_reset_CTX"):
            self.view.btn_reset_CTX.clicked.connect(self.reset_ctx_family)

        if hasattr(self.view, "btn_reset_CTT"):
            self.view.btn_reset_CTT.clicked.connect(self.reset_ctt_family)


        # line edits
        line_edits = [
            # generales
            self.view.i_so,
            self.view.i_ct_groups_qty,
            self.view.i_transformer_kVA,
            self.view.i_HV_voltage,
            self.view.i_LV_voltage,
            self.view.i_TV_voltage,
            self.view.i_frequency,
            self.view.i_ct_pocket_H,
            self.view.i_ct_pocket_H0,

            # CTH1
            self.view.i_CTH1_tag,
            self.view.i_CTH1_Bushing_OD,
            self.view.i_CTH1_height_override,
            self.view.i_CTH1_ratio_override,
            self.view.i_CTH1_accuracy_override,
            self.view.i_CTH1_thermal_factor,

            # CTH2
            self.view.i_CTH2_tag,
            self.view.i_CTH2_Bushing_OD,
            self.view.i_CTH2_height_override,
            self.view.i_CTH2_ratio_override,
            self.view.i_CTH2_accuracy_override,
            self.view.i_CTH2_thermal_factor,

            # CTH3
            self.view.i_CTH3_tag,
            self.view.i_CTH3_Bushing_OD,
            self.view.i_CTH3_height_override,
            self.view.i_CTH3_ratio_override,
            self.view.i_CTH3_accuracy_override,
            self.view.i_CTH3_thermal_factor,

            # CTX1
            self.view.i_CTX1_tag,
            self.view.i_CTX1_Bushing_OD,
            self.view.i_CTX1_height_override,
            self.view.i_CTX1_ratio_override,
            self.view.i_CTX1_accuracy_override,
            self.view.i_CTX1_thermal_factor,

            # CTX2
            self.view.i_CTX2_tag,
            self.view.i_CTX2_Bushing_OD,
            self.view.i_CTX2_height_override,
            self.view.i_CTX2_ratio_override,
            self.view.i_CTX2_accuracy_override,
            self.view.i_CTX2_thermal_factor,

            # CTX3
            self.view.i_CTX3_tag,
            self.view.i_CTX3_Bushing_OD,
            self.view.i_CTX3_height_override,
            self.view.i_CTX3_ratio_override,
            self.view.i_CTX3_accuracy_override,
            self.view.i_CTX3_thermal_factor,

            # CTT1
            self.view.i_CTT1_tag,
            self.view.i_CTT1_Bushing_OD,
            self.view.i_CTT1_height_override,
            self.view.i_CTT1_ratio_override,
            self.view.i_CTT1_accuracy_override,
            self.view.i_CTT1_thermal_factor,

            # CTT2
            self.view.i_CTT2_tag,
            self.view.i_CTT2_Bushing_OD,
            self.view.i_CTT2_height_override,
            self.view.i_CTT2_ratio_override,
            self.view.i_CTT2_accuracy_override,
            self.view.i_CTT2_thermal_factor,

            # CTT3
            self.view.i_CTT3_tag,
            self.view.i_CTT3_Bushing_OD,
            self.view.i_CTT3_height_override,
            self.view.i_CTT3_ratio_override,
            self.view.i_CTT3_accuracy_override,
            self.view.i_CTT3_thermal_factor,
        ]

        for line_edit in line_edits:
            line_edit.textChanged.connect(self.run_all)

        # combo boxes
        combo_boxes = [
            # generales
            self.view.box_Cooling_Class,

            # CTH1
            self.view.box_CTH1_Application,
            self.view.box_CTH1_Type,
            self.view.box_CTH1_bushing_angled,
            self.view.box_CTH1_STD,
            self.view.box_CTH1_ratio_type,

            # CTH2
            self.view.box_CTH2_Application,
            self.view.box_CTH2_Type,
            self.view.box_CTH2_bushing_angled,
            self.view.box_CTH2_STD,
            self.view.box_CTH2_ratio_type,

            # CTH3
            self.view.box_CTH3_Application,
            self.view.box_CTH3_Type,
            self.view.box_CTH3_bushing_angled,
            self.view.box_CTH3_STD,
            self.view.box_CTH3_ratio_type,

            # CTX1
            self.view.box_CTX1_Application,
            self.view.box_CTX1_Type,
            self.view.box_CTX1_bushing_angled,
            self.view.box_CTX1_STD,
            self.view.box_CTX1_ratio_type,

            # CTX2
            self.view.box_CTX2_Application,
            self.view.box_CTX2_Type,
            self.view.box_CTX2_bushing_angled,
            self.view.box_CTX2_STD,
            self.view.box_CTX2_ratio_type,

            # CTX3
            self.view.box_CTX3_Application,
            self.view.box_CTX3_Type,
            self.view.box_CTX3_bushing_angled,
            self.view.box_CTX3_STD,
            self.view.box_CTX3_ratio_type,

            # CTT1
            self.view.box_CTT1_Application,
            self.view.box_CTT1_Type,
            self.view.box_CTT1_bushing_angled,
            self.view.box_CTT1_STD,
            self.view.box_CTT1_ratio_type,

            # CTT2
            self.view.box_CTT2_Application,
            self.view.box_CTT2_Type,
            self.view.box_CTT2_bushing_angled,
            self.view.box_CTT2_STD,
            self.view.box_CTT2_ratio_type,

            # CTT3
            self.view.box_CTT3_Application,
            self.view.box_CTT3_Type,
            self.view.box_CTT3_bushing_angled,
            self.view.box_CTT3_STD,
            self.view.box_CTT3_ratio_type,
        ]

        for combo in combo_boxes:
            combo.currentIndexChanged.connect(self.run_all)

        self.connect_ct_table_signals()

    def connect_ct_table_signals(self):
        if self._ct_signals_connected:
            return

        all_groups = []

        if hasattr(self.view, "cth_tables"):
            all_groups.extend(self.view.cth_tables)

        if hasattr(self.view, "ctx_tables"):
            all_groups.extend(self.view.ctx_tables)

        if hasattr(self.view, "ctt_tables"):
            all_groups.extend(self.view.ctt_tables)

        for table, tag_edit in all_groups:
            table.itemChanged.connect(self.on_ct_table_changed)
            tag_edit.textChanged.connect(self.on_ct_tag_changed)

        self._ct_signals_connected = True

    def on_ct_table_changed(self, item):
        # solo cuando cambia la fila de cantidades
        if item.row() != 0:
            return

        self.get_variables_from_view()

        self.view.rebuild_all_ct_tables()
        self.view.rebuild_all_ctx_tables()
        self.view.rebuild_all_ctt_tables()

        self.update_CTH_cache()
        self.update_CTX_cache()
        self.update_CTT_cache()

        self.update_hv_ct_summary_table()
        self.update_lv_ct_summary_table()
        self.update_tv_ct_summary_table()

    def on_ct_tag_changed(self, *_):
        self.get_variables_from_view()

        self.view.rebuild_all_ct_tables()
        self.view.rebuild_all_ctx_tables()
        self.view.rebuild_all_ctt_tables()

        self.update_CTH_cache()
        self.update_CTX_cache()
        self.update_CTT_cache()

        self.update_hv_ct_summary_table()
        self.update_lv_ct_summary_table()
        self.update_tv_ct_summary_table()