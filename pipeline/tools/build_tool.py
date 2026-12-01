import maya.cmds as cmds
import maya.OpenMayaUI as mui
from maya.app.general.mayaMixin import MayaQWidgetDockableMixin
from PySide6.QtCore import *
from PySide6 import QtCore
from PySide6.QtGui import *
from PySide6.QtWidgets import *
from PySide6 import __version__
from shiboken6 import wrapInstance
from builder.pipeline.tools.UI import buildForm
from builder.pipeline.tools import error_report
import maya.mel as mel
from builder.pipeline.mgear import io
from RMPY.core import data_save_load

import importlib
from builder.pipeline import pipe_config
from builder.pipeline import environment
import os
import pkgutil
from pathlib import Path

importlib.reload(io)
importlib.reload(pipe_config)
importlib.reload(environment)
importlib.reload(buildForm)
importlib.reload(error_report)
importlib.reload(data_save_load)


class BuildStep(QListWidgetItem):
    def __init__(self, *args, **kargs):
        super().__init__(*args, **kargs)
        self.evaluate = None

    def toggle_item(self):
        # print(self.flags() & Qt.ItemIsEnabled)
        if Qt.ItemIsEnabled in self.flags():
            self.setFlags(self.flags() & ~Qt.ItemIsEnabled)
        else:
            self.setFlags(self.flags() | Qt.ItemIsEnabled)

    @property
    def is_enabled(self):
        #print(self.flags() & Qt.ItemIsEnabled)
        if Qt.ItemIsEnabled in self.flags():
            return True
        else:
            return False

def getMayaWindow():
    ptr = mui.MQtUtil.mainWindow()
    return wrapInstance(int(ptr), QMainWindow)


class Main(error_report.ErrorReportMixin, MayaQWidgetDockableMixin, QDialog):
    def __init__(self, parent=None):
        super(Main, self).__init__(parent=getMayaWindow())
        self.build_step_list = []

        self.ui = buildForm.Ui_Form()
        self.ui.setupUi(self)
        self.setWindowTitle('Builder')
        self.env = self.run_safely('Initializing the environment', environment.Environment)
        self.ui.save_guides_button.clicked.connect(io.export_template)
        self.ui.save_skin_button.clicked.connect(data_save_load.save_skin_cluster)
        self.ui.load_skin_button.clicked.connect(data_save_load.load_skin_cluster)
        self.ui.save_shapes_button.clicked.connect(data_save_load.save_curve)
        self.ui.load_shapes_button.clicked.connect(data_save_load.load_curves)
        # self.ui.save_reference_file_btn.clicked.connect(self.save_reference_file)
        self.ui.file_name_lineEdit.setVisible(False)
        self.ui.file_name_lineEdit.setText('reference_points')
        self.ui.listWidget.itemDoubleClicked.connect(self.build_clicked)
        self.ui.asset_name_combo_box.currentIndexChanged.connect(self.update_env)
        if self.env:
            self._fill_asset_combo_box()
            self._load_environment()
        self.show_errors_later()

    def _fill_asset_combo_box(self):
        self.ui.asset_name_combo_box.blockSignals(True)
        self.ui.asset_name_combo_box.clear()
        for index, each in enumerate(self.env.asset_list):
            self.ui.asset_name_combo_box.insertItem(index, each)
        self.ui.asset_name_combo_box.blockSignals(False)

    def _load_environment(self):
        for each_problem in self.env.validate():
            self.report_error('Checking the project folders', each_problem)
        self.run_safely('Loading the reference files', self.initialize_reference_files)
        self.run_safely('Loading the build steps', self.add_build_steps)

    def initialize_reference_files(self):
        # self.ui.reference_files_combo_box.insertItem(0, 'custom new')
        self.ui.reference_files_combo_box.clear()
        for index,  each in enumerate(data_save_load.available_maya_files()):
            self.ui.reference_files_combo_box.insertItem(index, each[0:-3])

    def update_env(self):
        # print(f'the index changed {self.ui.asset_name_combo_box.currentIndex()}')
        # print(self.env.asset_list[self.ui.asset_name_combo_box.currentIndex()])
        if not self.env:
            self.env = self.run_safely('Initializing the environment', environment.Environment)
            if not self.env:
                self.show_errors()
                return
            self._fill_asset_combo_box()
        self.ui.listWidget.clear()
        self.env.asset = self.env.asset_list[self.ui.asset_name_combo_box.currentIndex()]
        self.build_step_list = []
        self._load_environment()
        self.show_errors()

    @QtCore.Slot()
    def on_save_reference_file_btn_clicked(self):
        selection = cmds.ls(selection=True)[0]
        data_save_load.export_maya_file(file_name=str(selection))# self.ui.file_name_lineEdit.text())
        self.initialize_reference_files()

    @QtCore.Slot()
    def on_load_reference_file_btn_clicked(self):
        print(f'{self.ui.reference_files_combo_box.currentText()}.mb')
        data_save_load.import_maya_file(f'{self.ui.reference_files_combo_box.currentText()}.mb')


    @QtCore.Slot()
    def on_reloadButton_clicked(self):
        print('reload pressed')
        self.update_env()


    def build_clicked(self):
        index = 0
        run_till = self.ui.listWidget.currentItem()
        if run_till.is_enabled:
            if run_till.evaluate is not None:
                index = self.ui.listWidget.currentRow()
            else:
                print('run button evaluate is none')
        else:
            print('button not enabled')
            return

        for each_widget in self.build_step_list[:index+1]:
            if each_widget.is_enabled:
                if each_widget.evaluate:
                    each_widget.evaluate()
                each_widget.toggle_item()

    def add_build_steps(self):
        self.env.import_environment_modules()
        # from pprint import pprint as pp
        # pp(self.env.build_config_file.build)

        if self.env.build_config_file:
            for each in self.env.build_config_file.build_order:
                self.build_step_list.append(BuildStep(each))
                for step_text, step_function in self.env.build_config_file.build[each]:
                    self.build_step_list.append(BuildStep(f'    {step_text}'))
                    # One broken step shouldn't stop the rest of the list from loading.
                    self.build_step_list[-1].evaluate = self.run_safely(
                        f'Loading build step "{step_text}" ({step_function[0]})',
                        self.env.get_variables_from_path, step_function[0])

        for each in self.build_step_list:
            self.ui.listWidget.addItem(each)


if __name__ == '__main__':
    w = Main()
    w.show()
