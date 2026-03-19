import os
import time

from pyautocad import Autocad
import win32com.client


class AcadControllerMixin:
    @staticmethod
    def regeneration(doc):
        try:
            doc.Regen(1)
        except Exception:
            try:
                doc.SendCommand("REGEN\n")
            except Exception:
                pass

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