import os
from pathlib import Path
import pymel.core as pm
import importlib
import pkgutil
import re

try:
    import pipe_config
except:
    from builder.pipeline import pipe_config

importlib.reload(pipe_config)

def max_number_in_string(test_string):
    match_object = re.split(r"([0-9]+)", test_string)
    match_list_no_digits = re.split(r"[0-9]+", test_string)
    for each in match_list_no_digits:
        match_object.remove(each)
    value=int(match_object[0])
    for each in match_object[1:]:
        if int(each) > value:
            value=int(each)
    return value
def filter_right_file(file_list):
    """
    finds the correct file path to import it will import the smallest in length maya file
    :return:
    """
    return_file = None
    file_name_len = 0
    for each in file_list:
        if each.split('.')[-1] in ['mb', 'ma']:
            if return_file is None:
                return_file = each
                file_name_len = len(each)
            else:
                if len(each) < file_name_len:
                    return_file = each
                    file_name_len = len(each)
    return return_file


class ModuleSplit(object):
    # A very simple class to split the mudles and the function on a path.
    # it accepts a full path for example rig_build.character.build_rig
    # and splits this in to module: rig_build.character
    # and function: build_rig
    def __init__(self, name_function):
        self.tokens = name_function.split('.')

    @property
    def modules(self):
        return '.'.join(self.tokens[:-1])

    @property
    def variable(self):
        return self.tokens[-1]
class Context(object):
    def __init__(self):
        self._asset_type = None
        self._project_path = pipe_config.project_path
        self._asset_path = pipe_config.asset_path
        self._model_path = pipe_config.model_path
        self._rig_path = pipe_config.rig_path
        self._shading_path = pipe_config.shading_path
        self._animation_path = pipe_config.animation_path

    @property
    def model(self):
        return Path(self._project_path, self._asset_type, self._asset_path.format(self.asset),
                    self._model_path.format(self.asset))
    @property
    def rig(self):
        return Path(self._project_path, self._asset_type, self._asset_path.format(self.asset),
                    self._rig_path.format(self.asset))
    @property
    def shading(self):
        return Path(self._project_path, self._asset_type, self._asset_path.format(self.asset),
                    self._shading_path.format(self.asset))
    @property
    def animation(self):
        return Path(self._project_path, self._asset_type, self._asset_path.format(self.asset),
                    self._animation_path.format(self.asset))
    @property
    def env_node(self):
        if pm.ls('environment'):
            self._env_node = pm.ls('environment')[0]
            self._asset = self._env_node.asset.get()
        else:
            self._env_node = pm.group(empty=True, name='environment')
            pm.addAttr(self._env_node, ln='asset', type='string')
            if not self._asset:
                self._asset = self.asset_list[0]
            self._env_node.asset.set(self._asset, type='string')
        self._set_asset_type()
        return self._env_node

    @property
    def asset(self):
        return self.env_node.asset.get()

    @asset.setter
    def asset(self, asset_value):
        if asset_value in self.asset_list:
           self._asset = asset_value
           self.env_node.asset.set(asset_value)
           self._set_asset_type()

class Environment(object):
    asset_module = None
    inherit_module = None
    build_config_file = None

    def __init__(self):
        super().__init__()
        self.asset_list = pipe_config.asset_list
        self._env_node = None
        self._asset = None
        self._asset_type = None
        self._project_path = pipe_config.project_path
        self._asset_path = pipe_config.asset_path
        self._model_path = pipe_config.model_path
        self._rig_path = pipe_config.rig_path
        self._publish_folder = pipe_config.publish_folder
        self._data_path = pipe_config.data_path
        self.env_node.asset.get()
        # print(f'initializing... {self.env_node}')

    @property
    def model(self):
        print(self._project_path)
        print(self._asset_type)
        print(self._asset_path.format(self.asset))
        return Path(self._project_path, self._asset_type, self._asset_path.format(self.asset),
                    self._model_path.format(self.asset))

    @property
    def rig(self):
        return Path(self._project_path, self._asset_type, self._asset_path.format(self.asset),
                    self._rig_path.format(self.asset))

    @property
    def data(self):
        return Path(self._project_path, self._asset_type, self._asset_path.format(self.asset),
                    self._rig_path.format(self.asset), self._data_path)

    @property
    def env_node(self):
        if pm.ls('environment'):
            self._env_node = pm.ls('environment')[0]
            self._asset = self._env_node.asset.get()
        else:
            self._env_node = pm.group(empty=True, name='environment')
            pm.addAttr(self._env_node, ln='asset', type='string')
            if not self._asset:
                self._asset = self.asset_list[0]
            self._env_node.asset.set(self._asset, type='string')
        self._set_asset_type()
        return self._env_node

    @property
    def asset(self):
        return self.env_node.asset.get()

    @asset.setter
    def asset(self, asset_value):
        if asset_value in self.asset_list:
           self._asset = asset_value
           self.env_node.asset.set(asset_value)
           self._set_asset_type()
        # else:
        #     print(f'not  valid asset {asset_value}, needs to be inside {self.asset_list}')

    def _set_asset_type(self):
        file_path = Path(pipe_config.project_path)
        asset_found = False
        if not file_path.is_dir():
            # Don't raise here: this runs every time env_node is accessed, so raising would make the
            # whole environment unusable. Problems are reported to the user through validate().
            self._asset_type = None
            print(f'Project path not found: {file_path}')
            return
        dir_list = [each for each in os.listdir(file_path) if os.path.isdir(Path(file_path, each))]
        for each_folder in dir_list:
            if self._asset_path.format(self._asset) in (os.listdir(file_path.joinpath(each_folder))):
                self._asset_type = each_folder
                asset_found = True
        if not asset_found:
            print(f'Asset not found {self._asset} on any folder on {file_path}')

    def get_latest_version(self, modelling=False, rigging=False):
        if modelling == True:
            list_of_publish_dir = os.listdir(Path(self.model, self._publish_folder))
        elif rigging == True:
            list_of_publish_dir = os.listdir(Path(self.rig, self._publish_folder))
        else:
            list_of_publish_dir = os.listdir(Path(self.model, self._publish_folder))
        latest_version_folder = None
        index = 0
        for each in list_of_publish_dir:
            if not latest_version_folder:
                try:
                    index = max_number_in_string(each)
                    latest_version_folder = each
                except:
                    pass
            else:
                try:
                    current_index = max_number_in_string(each)
                    if current_index > index:
                        index = current_index
                        latest_version_folder = each
                except:
                    pass
        # print(f'{self.model=}, {self._publish_folder=}, {latest_version_folder=}')
        files_list = os.listdir(Path(self.model, self._publish_folder, latest_version_folder))
        return Path(self.model, self._publish_folder, latest_version_folder, filter_right_file(files_list))

    def get_available_versions(self, context=''):
        list_of_publish_dir = os.listdir(Path(self.model, self._publish_folder))



    def validate(self):
        """
        Checks that the folders and python modules the environment depends on exist.
        :return: a list of human readable problems, empty if everything was found.
        """
        problems = []
        project_path = Path(self._project_path)
        if not project_path.is_dir():
            problems.append(f'The project folder does not exist:\n    {project_path}\n'
                            f'Check "project_path" in pipe_config.py.')
        else:
            if self._asset_type is None:
                problems.append(f'The asset folder "{self._asset_path.format(self._asset)}" was not found inside '
                                f'any asset type folder of:\n    {project_path}')
            else:
                try:
                    data_path = self.data
                    if not data_path.is_dir():
                        problems.append(f'The data folder does not exist:\n    {data_path}')
                except Exception as e:
                    problems.append(f'Could not resolve the data folder: {e}')
        return problems

    def _import_build_module(self, module_name):
        full_name = f'{pipe_config.modules_path}.{module_name}'
        try:
            return importlib.import_module(full_name)
        except ModuleNotFoundError as e:
            raise ModuleNotFoundError(f'Could not import the build module "{full_name}".\n'
                                      f'Make sure it exists and that its parent package is on the python path.\n'
                                      f'({e})') from e

    def import_environment_modules(self):
        # print(pipe_config.modules_path)
        self.asset_module = self._import_build_module(self.asset)

        if 'inherit' in vars(self.asset_module):
            self.inherit_module = self._import_build_module(self.asset_module.inherit)
        else:
            self.inherit_module = self._import_build_module(pipe_config.default_module)

        importlib.reload(self.asset_module)
        importlib.reload(self.inherit_module)
        self.build_config_file = None
        for each in pkgutil.iter_modules(self.asset_module.__path__):
            if not each.ispkg:
                if each.name.split('_')[-1] == 'config':
                    self.build_config_file = importlib.import_module(f'{self.asset_module.__name__}.{each.name}')
        if not self.build_config_file:
            for each in pkgutil.iter_modules(self.inherit_module.__path__):
                if not each.ispkg:
                    if each.name.split('_')[-1] == 'config':
                        self.build_config_file = importlib.import_module(f'{self.inherit_module.__name__}.{each.name}')

        if not self.build_config_file:
            raise ImportError(f'No "*_config" module was found in "{self.asset_module.__name__}" '
                              f'or in "{self.inherit_module.__name__}".')
        importlib.reload(self.build_config_file)
        return self.asset_module, self.inherit_module, self.build_config_file

    def get_variables_from_path(self, step_function):
        # gets variables from path accepts a string in the form of a path and it is going to return the corresponding
        # variable(function)
        # from the path provided in Context
        self.import_environment_modules()
        function_path = ModuleSplit(step_function)
        if function_path.modules:
            try:
                new_module = importlib.import_module(f'{self.asset_module.__name__}.{function_path.modules}')
            except ModuleNotFoundError as e:
                print(f'module not found {e}')
                new_module = importlib.import_module(f'{self.inherit_module.__name__}.{function_path.modules}')
        else:
            try:
                new_module = importlib.import_module(f'{self.asset_module.__name__}.{function_path.variable}')
                importlib.reload(new_module)
                return new_module
            except ModuleNotFoundError as e:
                new_module = importlib.import_module(f'{self.inherit_module.__name__}.{function_path.variable}')
                importlib.reload(new_module)
                return new_module

        importlib.reload(new_module)
        if function_path.variable in dir(new_module):
            importlib.reload(new_module)
            return getattr(new_module, function_path.variable)
        else:
            new_module = importlib.import_module(f'{self.inherit_module.__name__}.{function_path.modules}')
            importlib.reload(new_module)
            if function_path.variable in dir(new_module):
                return getattr(new_module, function_path.variable)
            else:
                print(f'couldnt import function  {function_path.variable}\n'
                      f'from any of this paths {self.asset_module.__name__} {self.inherit_module.__name__}')
                print(dir(self.inherit_module))


if __name__ == '__main__':
    env = Environment()
    # print(env.data)
    # env.import_environment_modules()
    # facial_definition = env.get_variables_from_path('facial_definition')
    # print(facial_definition)
    # print(env.rig)
    env.get_latest_version(modelling=True)
    # print(str(env.get_latest_version(modelling=True)))
    # import pymel.core as pm
    # pm.importFile(env.get_latest_version(modelling=True))
    # print(facial_definition.definition)




