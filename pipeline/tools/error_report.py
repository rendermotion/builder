import traceback
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMessageBox


class ErrorReportMixin(object):
    """
    Collects errors that happen while a tool window loads and shows them to the user in a pop-up,
    so the window can still open instead of failing.
    Use run_safely to run code that might fail, then call show_errors (or show_errors_later from __init__).
    """
    def _error_list(self):
        if not hasattr(self, '_errors'):
            self._errors = []
        return self._errors

    def report_error(self, description, error, trace=''):
        self._error_list().append((description, error, trace))

    def run_safely(self, description, function, *args, **kwargs):
        """
        Runs function and, if it fails, stores the error to be shown to the user instead of raising.
        :return: the function's return value, or None if it raised.
        """
        try:
            return function(*args, **kwargs)
        except Exception as e:
            trace = traceback.format_exc()
            self.report_error(description, e, trace)
            print(f'{description} failed:\n{trace}')
            return None

    def show_errors_later(self):
        # Wait until the window is on screen, so the pop-up doesn't block it from opening.
        QTimer.singleShot(0, self.show_errors)

    def show_errors(self):
        errors = self._error_list()
        if not errors:
            return
        self._errors = []
        summary = '\n\n'.join(f'{description}:\n{error}' for description, error, _ in errors)
        details = '\n\n'.join(f'{description}:\n{trace or error}' for description, error, trace in errors)
        message_box = QMessageBox(self)
        message_box.setIcon(QMessageBox.Warning)
        message_box.setWindowTitle(f'{self.windowTitle()} - problems found')
        message_box.setText(f'{self.windowTitle()} could not load everything it needs. '
                            'The window will stay open, but some features may not work.')
        message_box.setInformativeText(summary)
        message_box.setDetailedText(details)
        message_box.exec()
