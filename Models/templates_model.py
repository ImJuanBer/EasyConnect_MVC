import os
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QMessageBox, QLabel
from PyQt5 import QtCore
from pyautocad import Autocad
import pythoncom
import win32com.client
import re
import time


class TemplateModel:

    @staticmethod
    def APoint(x, y, z=0):
        return win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, (x, y, z))

    @staticmethod
    def aDouble(xyz):
        return win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, xyz)

    @staticmethod
    def aDispatch(vObject):
        return win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, vObject)

    def __init__(self):

        self.pyacad = Autocad()

    @staticmethod
    def pop_up(error):
        message_box2 = QMessageBox()
        current_dir = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"

        # Set the window icon using a relative path
        relative_icon_path = "Images/mess.png"  # Replace this with the relative path of your icon image
        window_icon_path = os.path.join(current_dir, relative_icon_path)

        # Set the message box properties
        window_icon = QIcon(window_icon_path)
        message_box2.setWindowIcon(window_icon)
        message_box2.setWindowTitle("INFORMATIVE MESSAGE")
        text_widget = message_box2.findChild(QLabel)
        if text_widget:
            text_widget.setAlignment(QtCore.Qt.AlignCenter)  # Center-align the text
        message_box2.setText(error)
        message_box2.exec_()

    @staticmethod
    def pop_up_yes_no(confirmation):
        message_box = QMessageBox()
        current_dir = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"

        # Set the window icon using a relative path
        relative_icon_path = "Images/warning.png"  # Replace this with the relative path of your icon image
        window_icon_path = os.path.join(current_dir, relative_icon_path)

        # Set the message box properties
        window_icon = QIcon(window_icon_path)
        message_box.setWindowIcon(window_icon)
        message_box.setWindowTitle("Confirmation")
        message_box.setIcon(QMessageBox.Question)
        message_box.setText(confirmation)
        message_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        message_box.setDefaultButton(QMessageBox.No)

        # Show the message box and wait for the user response
        response = message_box.exec_()

        # Process the user response
        if response == QMessageBox.Yes:
            return True
        else:
            return False



    def create_templates(self, acadModel, y_base=0, espaciado_horizontal_entre_templates=90,
                         block_name="MY_TEMPLATE_SMALL"):

        self.templates_list = []
        templates_config = {
            "03-N22453-AC": {
                "DESIGNER_NAME": "Juan Gomez",
                "PO_NUMBER": "235992",
                "Q_NO": "Q22453",
                "ULTIMATE_LOC": "IDAHO POWER",
                "TITLE": "CURRENT TRANSFORMERS",
                "SO_NO": "N22453",
                "CUSTOMER": "IDAHO POWER",
                "DRAWING_NO": "",
                "R": "0"

            },
            "03-N22453-CT": {
                "DESIGNER_NAME": "Juan Gomez",
                "PO_NUMBER": "235992",
                "Q_NO": "Q22453",
                "ULTIMATE_LOC": "IDAHO POWER",
                "TITLE": "CURRENT TRANSFORMERS",
                "SO_NO": "N22453",
                "CUSTOMER": "IDAHO POWER",
                "DRAWING_NO": "",
                "R": "0",
            },

            "03-N22453-WIR1": {
                "DESIGNER_NAME": "Juan Gomez",
                "PO_NUMBER": "235992",
                "Q_NO": "Q22453",
                "ULTIMATE_LOC": "IDAHO POWER",
                "TITLE": "WIRING DIAGRAM 1",
                "SO_NO": "N22453",
                "CUSTOMER": "IDAHO POWER",
                "DRAWING_NO": "",
                "R": "0",
            },
        }

        # Recorremos cada grupo

        for group, (key, config) in enumerate(templates_config.items()):
            x_pos = group * espaciado_horizontal_entre_templates  # template horizontal

            block = acadModel.InsertBlock(self.APoint(x_pos, y_base), block_name, 1, 1, 1, 0)
            block.XScaleFactor = 1
            block.YScaleFactor = 1
            block.ZScaleFactor = 1

            # Actualizar atributos, saltando TITLE
            for template_attributes in block.GetAttributes():
                attribute = template_attributes.TagString.strip().upper()

                # Busca el valor por TAG (acepta mayúsculas o Title-case)
                val = (config.get(attribute) or config.get(attribute.title()) or "")
                template_attributes.TextString = str(val)
                template_attributes.Update()

                if template_attributes.TagString.strip().upper() == "DRAWING_NO":
                    template_attributes.TextString = f"{key}"
                if template_attributes.TagString.strip().upper() == "ID":
                    template_attributes.TextString = f"{key}"

            self.templates_list.append((key, x_pos, y_base))
        print(self.templates_list)

    def print_templates_to_pdf_fixed_window(self, acad_doc, output_dir,
                                            W=80.0, H=55.0,  # <-- AJUSTA ESTO
                                            x0=0.0, y0=0.0,  # offset desde el punto de inserción
                                            pc3="DWG To PDF.pc3",
                                            paper="ANSI full bleed A (8.50 x 11.00 Inches)",
                                            ctb="monochrome.ctb"):
        """
        Imprime cada template usando una ventana FIJA (sin bounding box).
        Usa las posiciones guardadas en self.templates_list: [(key, x_pos, y_base), ...]
        """

        if not hasattr(self, "templates_list") or not self.templates_list:
            raise RuntimeError("templates_list está vacío. Ejecuta create_templates() primero.")

        os.makedirs(output_dir, exist_ok=True)
        layouts = acad_doc.Layouts
        pdfs = []

        for i, item in enumerate(self.templates_list, start=1):
            # item = (key, x_pos, y_base)
            key, x_pos, y_base = item

            # Ventana fija
            ll = self.aDouble((x_pos + x0, y_base + y0, 0.0))
            ur = self.aDouble((x_pos + x0 + W, y_base + y0 + H, 0.0))

            pdf_path = os.path.join(output_dir, f"{key}.pdf")

            # Layout temporal
            layout_name = f"_TMP_{i}"
            try:
                layouts.Item(layout_name).Delete()
            except Exception:
                pass

            lo = layouts.Add(layout_name)
            acad_doc.ActiveLayout = lo

            # Config plot
            lo.ConfigName = pc3
            lo.CanonicalMediaName = paper
            lo.PlotType = 4  # Window
            lo.SetWindowToPlot(ll, ur)
            lo.UseStandardScale = True
            lo.StandardScale = 0  # Fit
            lo.CenterPlot = True

            if ctb:
                lo.StyleSheet = ctb
            lo.PlotWithPlotStyles = True

            # Plot
            acad_doc.Plot.PlotToFile(pdf_path, pc3)

            # Limpiar layout
            acad_doc.ActiveLayout = layouts.Item("Model")
            lo.Delete()

            pdfs.append(pdf_path)
            time.sleep(0.25)

        return pdfs
