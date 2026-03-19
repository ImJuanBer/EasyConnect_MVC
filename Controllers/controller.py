from Models.templates_model import TemplateModel
from Models.ct_model import CTModel

from Controllers.acad_controller_mixin import AcadControllerMixin
from Controllers.signals_controller_mixin import SignalsControllerMixin
from Controllers.data_controller_mixin import DataControllerMixin
from Controllers.ct_controller_mixin import CTControllerMixin


class Controller(
    AcadControllerMixin,
    SignalsControllerMixin,
    DataControllerMixin,
    CTControllerMixin,
):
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

        self.hv_cts_info_list = []
        self.lv_cts_info_list = []
        self.tv_cts_info_list = []

        self.init_ACAD()
        self.connect_signals()
        self.run_all()

        if self.doc is not None:
            self.regeneration(self.doc)

    def run_all(self):
        self.get_variables_from_view()

        self.view.rebuild_all_ct_tables()
        self.view.rebuild_all_ctx_tables()
        self.view.rebuild_all_ctt_tables()

        self.update_CTH_cache()
        self.update_CTX_cache()
        self.update_CTT_cache()

        self.run_model_calcs()

        self.update_hv_ct_summary_table()
        self.update_lv_ct_summary_table()
        self.update_tv_ct_summary_table()

        self.update_all_cth_dimension_labels()
        self.update_all_ctx_dimension_labels()
        self.update_all_ctt_dimension_labels()