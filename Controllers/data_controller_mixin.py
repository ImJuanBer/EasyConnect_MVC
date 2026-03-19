class DataControllerMixin:
    def get_variables_from_view(self):
        data = self.view.get_data()

        # generales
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

        # CTH1..CTH3
        self._load_ct_group_variables(data, "cth", 3)

        # CTX1..CTX3
        self._load_ct_group_variables(data, "ctx", 3)

        # CTT1..CTT3
        self._load_ct_group_variables(data, "ctt", 3)

    def _load_ct_group_variables(self, data, prefix: str, count: int):
        for index in range(1, count + 1):
            base = f"{prefix}{index}"

            setattr(self, f"{base}_tag", data.get(f"{base}_tag", ""))
            setattr(self, f"{base}_bushing_od", self._to_float(data.get(f"{base}_bushing_od", "")))
            setattr(self, f"{base}_height_override", self._to_float(data.get(f"{base}_height_override", "")))
            setattr(self, f"{base}_ratio_override", data.get(f"{base}_ratio_override", ""))
            setattr(self, f"{base}_accuracy_override", data.get(f"{base}_accuracy_override", ""))
            setattr(self, f"{base}_ratio_type", data.get(f"{base}_ratio_type", ""))
            setattr(self, f"{base}_secondary_leads", data.get(f"{base}_secondary_leads", ""))
            setattr(self, f"{base}_thermal_factor", self._to_float(data.get(f"{base}_thermal_factor", "")))
            setattr(self, f"{base}_notes", data.get(f"{base}_notes", ""))
            setattr(self, f"{base}_application", data.get(f"{base}_application", ""))
            setattr(self, f"{base}_type", data.get(f"{base}_type", ""))
            setattr(self, f"{base}_bushing_angled", data.get(f"{base}_bushing_angled", ""))
            setattr(self, f"{base}_std", data.get(f"{base}_std", ""))

    def _update_ct_cache(self, table_getter_name: str, count: int, prefix: str, target_attr: str):
        output = []
        data = self.view.get_data()

        getter = getattr(self.view, table_getter_name)

        for index in range(1, count + 1):
            dict_info_from_tables = getter(index)

            if dict_info_from_tables is None:
                continue

            base = f"{prefix}{index}"

            dict_info_from_tables[f"{base}_tag"] = data.get(f"{base}_tag", "")
            dict_info_from_tables[f"{base}_application"] = data.get(f"{base}_application", "")
            dict_info_from_tables[f"{base}_type"] = data.get(f"{base}_type", "")
            dict_info_from_tables[f"{base}_bushing_od"] = data.get(f"{base}_bushing_od", "")
            dict_info_from_tables[f"{base}_bushing_angled"] = data.get(f"{base}_bushing_angled", "")
            dict_info_from_tables[f"{base}_std"] = data.get(f"{base}_std", "")
            dict_info_from_tables[f"{base}_height_override"] = data.get(f"{base}_height_override", "")
            dict_info_from_tables[f"{base}_ratio_override"] = data.get(f"{base}_ratio_override", "")
            dict_info_from_tables[f"{base}_accuracy_override"] = data.get(f"{base}_accuracy_override", "")
            dict_info_from_tables[f"{base}_ratio_type"] = data.get(f"{base}_ratio_type", "")
            dict_info_from_tables[f"{base}_secondary_leads"] = data.get(f"{base}_secondary_leads", "")
            dict_info_from_tables[f"{base}_thermal_factor"] = data.get(f"{base}_thermal_factor", "")
            dict_info_from_tables[f"{base}_notes"] = data.get(f"{base}_notes", "")

            output.append(dict_info_from_tables)

        setattr(self, target_attr, output)

    def update_CTH_cache(self):
        self._update_ct_cache("get_one_cth_table", 3, "cth", "hv_cts_info_list")

    def update_CTX_cache(self):
        self._update_ct_cache("get_one_ctx_table", 3, "ctx", "lv_cts_info_list")

    def update_CTT_cache(self):
        self._update_ct_cache("get_one_ctt_table", 3, "ctt", "tv_cts_info_list")

    @staticmethod
    def _to_float(value):
        try:
            text = str(value).strip()
            return float(text) if text else 0.0
        except Exception:
            return 0.0