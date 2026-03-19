import sys
from PyQt6.QtWidgets import QApplication
from Views.main_app import MainApp


def exception_hook(exctype, value, traceback):
    traceback_formatted = traceback.format_exception(exctype, value, traceback)
    traceback_string = "".join(traceback_formatted)
    print(traceback_string, file=sys.stderr)
    sys.exit(1)

def main():
    app = QApplication(sys.argv)
    window = MainApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":

    sys._excepthook = sys.excepthook
    sys.excepthook = exception_hook
    main()