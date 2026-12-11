import sys
from PySide6.QtWidgets import QApplication
from dashboard import Window
if __name__=="__main__":
    app=QApplication(sys.argv)
    w=Window()
    w.show()
    sys.exit(app.exec())
