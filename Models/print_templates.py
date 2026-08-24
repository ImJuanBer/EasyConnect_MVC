import os
import time
import tkinter as tk
from tkinter import filedialog, messagebox

import pythoncom
import pywintypes
import win32com.client


class DWGBatchPDFApp:
    def __init__(self):
        self.acad = None

    @staticmethod
    def _pause(seconds=0.6):
        time.sleep(seconds)
        try:
            pythoncom.PumpWaitingMessages()
        except Exception:
            pass

    @staticmethod
    def _com_retry(func, *args, retries=15, delay=0.6, **kwargs):
        last_err = None
        for _ in range(retries):
            try:
                pythoncom.PumpWaitingMessages()
                return func(*args, **kwargs)
            except pywintypes.com_error as e:
                last_err = e
                msg = str(e)
                if "Call was rejected by callee" in msg or "application is busy" in msg.lower():
                    time.sleep(delay)
                    continue
                raise
        if last_err:
            raise last_err

    @staticmethod
    def _apoint2d(x, y):
        return win32com.client.VARIANT(
            pythoncom.VT_ARRAY | pythoncom.VT_R8,
            (float(x), float(y))
        )

    def init_acad(self):
        try:
            pythoncom.CoInitialize()
        except Exception:
            pass

        self.acad = win32com.client.Dispatch("AutoCAD.Application")
        self.acad.Visible = True
        print("AutoCAD conectado.")

    def _refresh_plot_device_info(self, layout):
        try:
            layout.RefreshPlotDeviceInfo()
        except Exception:
            pass

    def _try_set_media_name(self, layout):
        candidates = [
            "ANSI_full_bleed_B_(11.00_x_17.00_Inches)",
        ]

        last_error = None
        for name in candidates:
            try:
                layout.CanonicalMediaName = name
                return name
            except Exception as e:
                last_error = e
                continue

        raise last_error if last_error else ValueError("No valid media name found.")

    def _get_block_name(self, ent):
        try:
            return str(ent.EffectiveName).strip().upper()
        except Exception:
            try:
                return str(ent.Name).strip().upper()
            except Exception:
                return ""

    def _find_template_bbox(self, doc, template_block_name="MY_TEMPLATE_SMALL"):
        model = doc.ModelSpace
        target = template_block_name.strip().upper()

        for ent in model:
            try:
                if str(ent.ObjectName) != "AcDbBlockReference":
                    continue

                if self._get_block_name(ent) == target:
                    mn, mx = ent.GetBoundingBox()
                    return (mn[0], mn[1]), (mx[0], mx[1])

            except Exception:
                continue

        return None, None

    def _explode_polylines(self, doc):
        """
        Explota polylines para evitar widths geométricos raros en el PDF.
        No guarda cambios al DWG original.
        """
        model = doc.ModelSpace
        exploded = 0
        to_explode = []

        for ent in model:
            try:
                obj_name = str(ent.ObjectName)
                if obj_name in {"AcDbPolyline", "AcDb2dPolyline", "AcDbPolyline2d"}:
                    to_explode.append(ent)
            except Exception:
                continue

        for ent in to_explode:
            try:
                _ = ent.Explode()
                ent.Delete()
                exploded += 1
            except Exception:
                continue

        print(f"Polylines explotadas: {exploded}")

    def _configure_model_plot_window(self, doc, template_block_name="MY_TEMPLATE_SMALL"):
        layout = doc.ActiveLayout

        print("  Paso 1: ConfigName")
        layout.ConfigName = "DWG To PDF.pc3"

        print("  Paso 2: RefreshPlotDeviceInfo")
        self._refresh_plot_device_info(layout)

        print("  Paso 3: CanonicalMediaName")
        used_media = self._try_set_media_name(layout)
        print(f"  Paper usado: {used_media}")

        print("  Paso 4: StyleSheet")
        try:
            layout.StyleSheet = "monochrome.ctb"
        except Exception:
            pass

        print("  Paso 5: buscar bbox del template")
        p1, p2 = self._find_template_bbox(doc, template_block_name)
        if p1 is None or p2 is None:
            raise ValueError(f"No se encontró el bloque template '{template_block_name}' en el DWG.")

        print(f"  Ventana: {p1} -> {p2}")

        pt1 = self._apoint2d(p1[0], p1[1])
        pt2 = self._apoint2d(p2[0], p2[1])

        print("  Paso 6: SetWindowToPlot")
        layout.SetWindowToPlot(pt1, pt2)

        print("  Paso 7: PlotType = Window")
        layout.PlotType = 4  # acWindow

        print("  Paso 8: demás propiedades")
        layout.CenterPlot = True
        layout.UseStandardScale = True
        layout.StandardScale = 0
        layout.PlotRotation = 1
        layout.PlotWithLineweights = False
        layout.PlotWithPlotStyles = True
        layout.PlotHidden = False

        try:
            doc.SetVariable("BACKGROUNDPLOT", 0)
        except Exception:
            pass

        try:
            doc.SetVariable("LWDISPLAY", 0)
        except Exception:
            pass

    def plot_dwg_to_pdf(self, dwg_path, template_block_name="MY_TEMPLATE_SMALL"):
        doc = None
        try:
            folder = os.path.dirname(dwg_path)
            base_name = os.path.splitext(os.path.basename(dwg_path))[0]
            pdf_folder = os.path.join(folder, "pdf")
            os.makedirs(pdf_folder, exist_ok=True)

            pdf_path = os.path.join(pdf_folder, base_name + ".pdf")

            print(f"Abriendo: {dwg_path}")
            doc = self._com_retry(self.acad.Documents.Open, dwg_path)
            self._pause(1.5)

            print("  Explotando polylines...")
            self._explode_polylines(doc)

            self._configure_model_plot_window(doc, template_block_name=template_block_name)

            try:
                doc.Regen(1)
            except Exception:
                pass

            self._pause(1.0)

            if os.path.exists(pdf_path):
                os.remove(pdf_path)

            print(f"Imprimiendo PDF: {pdf_path}")
            self._com_retry(doc.Plot.PlotToFile, pdf_path)
            self._pause(2.5)

            self._com_retry(doc.Close, False)
            doc = None
            self._pause(1.0)

            print(f"PDF generado: {pdf_path}")
            return True, pdf_path

        except Exception as e:
            print(f"Error con {dwg_path}: {e}")
            try:
                if doc is not None:
                    self._com_retry(doc.Close, False)
            except Exception:
                pass
            self._pause(1.5)
            return False, str(e)

    def select_and_print(self):
        root = tk.Tk()
        root.withdraw()

        dwg_files = filedialog.askopenfilenames(
            title="Selecciona uno o varios archivos DWG",
            filetypes=[("AutoCAD DWG", "*.dwg")]
        )

        if not dwg_files:
            messagebox.showinfo("Sin selección", "No se seleccionaron archivos.")
            return

        if self.acad is None:
            self.init_acad()

        ok_files = []
        failed_files = []

        total = len(dwg_files)
        for i, dwg_path in enumerate(dwg_files, start=1):
            print(f"[{i}/{total}]")
            ok, result = self.plot_dwg_to_pdf(
                dwg_path,
                template_block_name="MY_TEMPLATE_SMALL"
            )
            if ok:
                ok_files.append(result)
            else:
                failed_files.append((dwg_path, result))

        msg = f"PDF generados: {len(ok_files)}"
        if failed_files:
            msg += f"\nFallidos: {len(failed_files)}"

        messagebox.showinfo("Proceso terminado", msg)

        if failed_files:
            print("\nArchivos con error:")
            for path, err in failed_files:
                print(f" - {path}\n   {err}")


if __name__ == "__main__":
    app = DWGBatchPDFApp()
    app.select_and_print()