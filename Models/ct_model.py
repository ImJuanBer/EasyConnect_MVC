from pyautocad import Autocad
import pythoncom
import win32com.client
import time
import re
import math


class CTModel:
    def __init__(self):
        self.delta_x = 0
        self.delta_y = 0

    def calc_amps(
            self,
            kva: float,
            hv_voltage: float,
            lv_voltage: float,
            tv_voltage: float,
    ) -> tuple[str, str, str]:
        """
        I_line = S / (sqrt(3) * V_ll),  S = kVA * 1000

        Regla:
        - cada corriente se calcula de forma independiente
        - si el voltaje de una sección es 0 o vacío, esa corriente queda vacía
        - no obliga a que HV/LV/TV estén todos llenos al mismo tiempo
        """
        kva = self._to_float(kva)
        hv_voltage = self._to_float(hv_voltage)
        lv_voltage = self._to_float(lv_voltage)
        tv_voltage = self._to_float(tv_voltage)

        if kva <= 0:
            return "", "", ""

        def one_amp(voltage: float) -> str:
            if voltage <= 0:
                return ""
            amps = kva * 1000.0 / (1.732 * voltage)
            return f"{amps:.2f}"

        hv_amps = one_amp(hv_voltage)
        lv_amps = one_amp(lv_voltage)
        tv_amps = one_amp(tv_voltage)

        return hv_amps, lv_amps, tv_amps

    # =========================================================
    # HELPERS
    # =========================================================
    @staticmethod
    def _to_float(value) -> float:
        try:
            text = str(value).strip()
            return float(text) if text else 0.0
        except Exception:
            return 0.0

    @staticmethod
    def _is_yes(value: str) -> bool:
        return str(value).strip().upper() == "YES"

    @staticmethod
    def _round_up_next_10(value: float) -> int:
        if value <= 0:
            return 0
        return int(math.ceil(value / 10.0) * 10)

    @staticmethod
    def _format_secondary_leads(leads_value: str) -> str:
        """
        En summary:
        SR -> 2
        DR -> 3
        MR -> Per supplier design
        """
        txt = str(leads_value).strip().upper()

        if txt == "SR":
            return "2"
        if txt == "DR":
            return "3"
        if txt == "MR":
            return "Per supplier design"
        return leads_value

    def _get_ct_internal_diameter(self, bushing_od, bushing_angled) -> str:
        """
        CT ID general para cualquier CT montado sobre el bushing de su fase.

        Regla:
        - si el bushing está angled -> sumar 1.75"
        - si no está angled -> sumar 1.00"
        """
        od = self._to_float(bushing_od)
        if od <= 0:
            return ""

        extra = 1.75 if self._is_yes(bushing_angled) else 1.0
        ct_id = od + extra

        if float(ct_id).is_integer():
            return f'{int(ct_id)}"'
        return f'{ct_id:.2f}"'

    def calc_wti_ratio(self, kva, hv_voltage, pct_down, cooling_class) -> str:
        """
        Usa el mínimo voltaje por taps:
        Vmin = HV * (1 - %Down/100)

        Corriente base:
        I = kVA*1000 / (sqrt(3)*Vmin)

        Factor:
        ONAN -> 1.25
        ONAN/ONAF o ONAN/ONAF/ONAF -> 1.1875

        Luego redondea al siguiente 10.
        """
        kva = self._to_float(kva)
        hv_voltage = self._to_float(hv_voltage)
        pct_down = self._to_float(pct_down)

        if kva <= 0 or hv_voltage <= 0:
            return ""

        min_voltage = hv_voltage * (1.0 - pct_down / 100.0)
        if min_voltage <= 0:
            return ""

        hv_current = kva * 1000.0 / (1.732 * min_voltage)

        cooling_txt = str(cooling_class).strip().upper()
        if cooling_txt == "ONAN":
            factor = 1.25
        elif cooling_txt in ("ONAN/ONAF", "ONAN/ONAF/ONAF"):
            factor = 1.1875
        else:
            factor = 1.25

        ratio_primary = self._round_up_next_10(hv_current * factor)

        if ratio_primary <= 0:
            return ""

        return f"{ratio_primary} / 5"

    def _get_phase_ct_tags_text(self, table_data):
        """
        Extrae los CT tags individuales por fase desde table_data
        y los devuelve en una sola cadena.

        Formato esperado de table_data:
        fila 0 -> counts
        fila 1..n -> tags individuales
        columnas -> H0, H1, H2, H3
        """
        if not table_data:
            return ""

        phase_names = ["H0", "H1", "H2", "H3"]
        phase_parts = []

        for col in range(min(4, len(table_data[0]))):
            phase_tags = []

            for row in range(1, len(table_data)):
                value = table_data[row][col] if col < len(table_data[row]) else ""
                value = str(value).strip()
                if value:
                    phase_tags.append(value)

            if phase_tags:
                phase_parts.append(f'{phase_names[col]}: {", ".join(phase_tags)}')

        return " | ".join(phase_parts)

    def build_ct_summary_table(self, ct_groups_info_list, frequency):
        """
        Build grouped CT summary table for any CT family (CTH / CTX / CTT).
        Devuelve una lista donde cada elemento representa una columna CT
        con el mismo formato que ya usa la tabla summary actual.
        """
        table_data = []

        for group in ct_groups_info_list:
            index = group.get("index", 0)
            tag = group.get("tag", "")
            counts = group.get("counts", [0, 0, 0, 0])
            raw_table_data = group.get("table_data", [])

            # datos extra dinámicos: detecta el prefijo real cth / ctx / ctt
            prefix = None
            for key in group.keys():
                if key.endswith("_tag") and (key.startswith("cth") or key.startswith("ctx") or key.startswith("ctt")):
                    prefix = key[:-4]  # quita "_tag"
                    break

            if not prefix:
                continue

            application = group.get(f"{prefix}_application", "")
            ct_type = group.get(f"{prefix}_type", "")
            bushing_od = group.get(f"{prefix}_bushing_od", "")
            bushing_angled = group.get(f"{prefix}_bushing_angled", "")
            ct_id = self._get_ct_internal_diameter(bushing_od, bushing_angled)
            ct_od = "Per supplier design"
            ct_std = group.get(f"{prefix}_std", "")
            height_override = group.get(f"{prefix}_height_override", "")
            ratio_override = group.get(f"{prefix}_ratio_override", "")
            accuracy_override = group.get(f"{prefix}_accuracy_override", "")
            ratio_type = group.get(f"{prefix}_ratio_type", "")
            secondary_leads = group.get(f"{prefix}_secondary_leads", "")
            thermal_factor = group.get(f"{prefix}_thermal_factor", "")
            notes = group.get(f"{prefix}_notes", "")

            # juntar todos los tags individuales de la tabla
            ct_individual_tags = []
            for row_idx, row in enumerate(raw_table_data):
                if row_idx == 0:
                    continue
                for value in row:
                    value = str(value).strip()
                    if value:
                        ct_individual_tags.append(value)

            ct_individual_tags_text = ", ".join(ct_individual_tags)
            counts_text = ", ".join(str(x) for x in counts)

            one_ct_column = [
                tag,
                application,
                ct_type,
                ratio_override,
                ratio_type,
                accuracy_override,
                ct_std,
                frequency,
                thermal_factor,
                ct_id,
                ct_od,
                bushing_angled,
                height_override,
                secondary_leads,
                counts_text,
                ct_individual_tags_text,
                notes,
            ]

            table_data.append(one_ct_column)

        return table_data

    def build_hv_ct_summary_table(self, hv_cts_info_list, frequency):
        """
        Compatibilidad con tu código actual.
        """
        return self.build_ct_summary_table(hv_cts_info_list, frequency)