class CTControllerMixin:
    def run_model_calcs(self):
        """
        Aplica lógica WTI/LDC para todas las familias disponibles:
        CTH / CTX / CTT

        También calcula corrientes HV/LV/TV de forma independiente.
        """

        def apply_auto_logic(prefix: str, index: int, voltage: float, pct_down: float):
            app_attr = f"{prefix.lower()}{index}_application"

            if not hasattr(self, app_attr):
                return

            application = getattr(self, app_attr, "")
            application_txt = str(application).strip().upper()

            is_wti = application_txt == "WTI"
            is_ldc = application_txt == "LDC"

            tag_edit = getattr(self.view, f"i_{prefix}{index}_tag", None)
            type_box = getattr(self.view, f"box_{prefix}{index}_Type", None)
            ratio_edit = getattr(self.view, f"i_{prefix}{index}_ratio_override", None)

            if tag_edit is None or type_box is None or ratio_edit is None:
                return

            forced_tag_wti = f"{prefix}WTI"
            forced_tag_ldc = f"{prefix}LDC"

            if is_wti or is_ldc:
                forced_tag = forced_tag_wti if is_wti else forced_tag_ldc

                forced_ratio = self.ctModel.calc_wti_ratio(
                    kva=self.kva,
                    hv_voltage=voltage,
                    pct_down=pct_down,
                    cooling_class=self.cooling_class,
                )

                tag_edit.blockSignals(True)
                tag_edit.setText(forced_tag)
                tag_edit.setReadOnly(True)
                tag_edit.blockSignals(False)

                type_box.blockSignals(True)
                type_box.setCurrentText("PROTECTION")
                type_box.setEnabled(False)
                type_box.blockSignals(False)

                ratio_edit.blockSignals(True)
                ratio_edit.setText(forced_ratio)
                ratio_edit.setReadOnly(True)
                ratio_edit.blockSignals(False)

            else:
                tag_edit.setReadOnly(False)
                type_box.setEnabled(True)
                ratio_edit.setReadOnly(False)

        # =========================================================
        # LÓGICA AUTOMÁTICA PARA TODAS LAS FAMILIAS CT
        # =========================================================
        for index in range(1, 4):
            # HV -> CTH
            apply_auto_logic(
                prefix="CTH",
                index=index,
                voltage=self.hv,
                pct_down=self.pct_down_hv,
            )

            # LV -> CTX
            apply_auto_logic(
                prefix="CTX",
                index=index,
                voltage=self.lv,
                pct_down=self.pct_down_Lv,
            )

            # TV -> CTT
            # si TV voltage = 0, calc_wti_ratio devolverá ""
            # así que no calcula corriente/ratio real para TV
            apply_auto_logic(
                prefix="CTT",
                index=index,
                voltage=self.tv,
                pct_down=self.pct_down_Tv,
            )

        # =========================================================
        # RECARGAR VARIABLES DESPUÉS DE FORZAR LA UI
        # =========================================================
        self.get_variables_from_view()

        if hasattr(self, "update_CTH_cache"):
            self.update_CTH_cache()

        if hasattr(self, "update_CTX_cache"):
            self.update_CTX_cache()

        if hasattr(self, "update_CTT_cache"):
            self.update_CTT_cache()

        # =========================================================
        # CÁLCULO DE CORRIENTES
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

        table_data = self.ctModel.build_ct_summary_table(
            self.hv_cts_info_list,
            self.frequency,
        )

        self.view.update_hv_ct_summary_table(table_data)
        self.view.update_cth_stacked_table()
        self.update_all_cth_dimension_labels()

    def update_lv_ct_summary_table(self):
        self.get_variables_from_view()
        self.view.rebuild_all_ctx_tables()
        self.update_CTX_cache()

        table_data = self.ctModel.build_ct_summary_table(
            self.lv_cts_info_list,
            self.frequency,
        )

        self.view.update_lv_ct_summary_table(table_data)
        self.view.update_ctx_stacked_table()
        self.update_all_ctx_dimension_labels()

    def update_tv_ct_summary_table(self):
        self.get_variables_from_view()
        self.view.rebuild_all_ctt_tables()
        self.update_CTT_cache()

        table_data = self.ctModel.build_ct_summary_table(
            self.tv_cts_info_list,
            self.frequency,
        )

        self.view.update_tv_ct_summary_table(table_data)
        self.view.update_ctt_stacked_table()
        self.update_all_ctt_dimension_labels()



    def update_all_cth_dimension_labels(self):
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

    def update_all_ctx_dimension_labels(self):
        for group in self.lv_cts_info_list:
            index = group.get("index", 0)

            if index == 1:
                id_value = group.get("ctx1_bushing_od", "")
                od_value = "Per Supplier design."
                h_value = group.get("ctx1_height_override", "")
            elif index == 2:
                id_value = group.get("ctx2_bushing_od", "")
                od_value = "Per Supplier design."
                h_value = group.get("ctx2_height_override", "")
            elif index == 3:
                id_value = group.get("ctx3_bushing_od", "")
                od_value = "Per Supplier design."
                h_value = group.get("ctx3_height_override", "")
            else:
                continue

            if id_value != "":
                id_value = f'{id_value}"'

            if h_value != "":
                h_value = f'{h_value}"'

            self.view.set_ctx_dimension_labels(index, id_value, od_value, h_value)

    def update_all_ctt_dimension_labels(self):
        for group in self.tv_cts_info_list:
            index = group.get("index", 0)

            if index == 1:
                id_value = group.get("ctt1_bushing_od", "")
                od_value = "Per Supplier design."
                h_value = group.get("ctt1_height_override", "")
            elif index == 2:
                id_value = group.get("ctt2_bushing_od", "")
                od_value = "Per Supplier design."
                h_value = group.get("ctt2_height_override", "")
            elif index == 3:
                id_value = group.get("ctt3_bushing_od", "")
                od_value = "Per Supplier design."
                h_value = group.get("ctt3_height_override", "")
            else:
                continue

            if id_value != "":
                id_value = f'{id_value}"'

            if h_value != "":
                h_value = f'{h_value}"'

            self.view.set_ctt_dimension_labels(index, id_value, od_value, h_value)





    def _reset_one_ct_family(self, prefix: str):
        """
        Resetea todos los parámetros de una familia de CT:
        CTH / CTX / CTT
        """
        # evita cascadas de señales mientras limpia
        self.view.blockSignals(True)

        try:
            for idx in range(1, 4):
                # -----------------------------
                # line edits
                # -----------------------------
                line_edit_names = [
                    f"i_{prefix}{idx}_tag",
                    f"i_{prefix}{idx}_Bushing_OD",
                    f"i_{prefix}{idx}_height_override",
                    f"i_{prefix}{idx}_ratio_override",
                    f"i_{prefix}{idx}_accuracy_override",
                    f"i_{prefix}{idx}_thermal_factor",
                    f"i_{prefix}{idx}_notes",
                ]

                for name in line_edit_names:
                    widget = getattr(self.view, name, None)
                    if widget is not None:
                        widget.clear()
                        if hasattr(widget, "setReadOnly"):
                            widget.setReadOnly(False)

                # -----------------------------
                # combo boxes -> reset a vacío
                # -----------------------------
                combo_names = [
                    f"box_{prefix}{idx}_Application",
                    f"box_{prefix}{idx}_Type",
                    f"box_{prefix}{idx}_bushing_angled",
                    f"box_{prefix}{idx}_STD",
                    f"box_{prefix}{idx}_ratio_type",
                ]

                for name in combo_names:
                    combo = getattr(self.view, name, None)
                    if combo is not None:
                        combo.blockSignals(True)
                        combo.setEnabled(True)
                        combo.setCurrentIndex(-1)  # deja currentText() == ""
                        combo.blockSignals(False)

                # -----------------------------
                # tabla del grupo
                # -----------------------------
                table_attr = f"table{prefix}{idx}"
                table = getattr(self.view, table_attr, None)

                if table is not None:
                    table.blockSignals(True)
                    try:
                        for row in range(table.rowCount()):
                            for col in range(table.columnCount()):
                                item = table.item(row, col)
                                if item is not None:
                                    item.setText("")
                    finally:
                        table.blockSignals(False)

            # -----------------------------
            # outputs visuales del devanado
            # -----------------------------
            family_outputs = {
                "CTH": [
                    "o_CTH1_inner_diameter",
                    "o_CTH2_inner_diameter",
                    "o_CTH3_inner_diameter",
                    "o_CTH1_window_height",
                    "o_CTH2_window_height",
                    "o_CTH3_window_height",
                ],
                "CTX": [
                    "o_CTX1_inner_diameter",
                    "o_CTX2_inner_diameter",
                    "o_CTX3_inner_diameter",
                    "o_CTX1_window_height",
                    "o_CTX2_window_height",
                    "o_CTX3_window_height",
                ],
                "CTT": [
                    "o_CTT1_inner_diameter",
                    "o_CTT2_inner_diameter",
                    "o_CTT3_inner_diameter",
                    "o_CTT1_window_height",
                    "o_CTT2_window_height",
                    "o_CTT3_window_height",
                ],
            }

            for name in family_outputs.get(prefix, []):
                widget = getattr(self.view, name, None)
                if widget is not None and hasattr(widget, "setText"):
                    widget.setText("")

        finally:
            self.view.blockSignals(False)

        self.run_all()

    def reset_cth_family(self):
        self._reset_one_ct_family("CTH")

    def reset_ctx_family(self):
        self._reset_one_ct_family("CTX")

    def reset_ctt_family(self):
        self._reset_one_ct_family("CTT")