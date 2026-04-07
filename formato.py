from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QLabel, QSizePolicy, QPushButton, QLineEdit, QTextEdit, QFormLayout, QGroupBox, QCheckBox , QWidget , QHBoxLayout, QComboBox, QListView)

class Button(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setFixedSize(150, 50)
        self.setStyleSheet(f"""
        QPushButton {{
            color: #000000;
            border: 2px solid #2F2C2B;
            background-color: #F59C2A;
            font-size: 80 px;
            font-weight: bold;
            font-family: "Century Gothic";
            text-align: center; 
            border-radius: 10px;
        }}
        QPushButton:hover {{
            border: 2px solid #2F2C2B;
            background-color: yellow;
        }}
        """)

class Button_Sub(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setFixedSize(150, 50)
        self.setStyleSheet(f"""
        QPushButton {{
            color: #000000;
            border: 2px solid #2F2C2B;
            background-color: #CCE5DB;
            font-size: 40 px;
            font-weight: bold;
            font-family: "Century Gothic";
            text-align: center; 
            border-radius: 10px;
        }}
        QPushButton:hover {{
            border: 2px solid #2F2C2B;
            background-color: #E4DCC6;
        }}
        """)

class LabelText(QLabel):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setWordWrap(True)
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setStyleSheet("""
        QLabel {
            font-size: 23px;
            font-family: "Times New Roman";
            border: none;
        }
        """)

class LabelTitle(QLabel):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setWordWrap(True)
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setStyleSheet("""
        QLabel {
            font-size: 45px;
            font-family: "Times New Roman";
            font-weight: bold;
            border: none;
        }
        """)

class LabelText_Sub(QLabel):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setWordWrap(True)
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setStyleSheet("""
        QLabel {
            font-size: 24px;
            font-family: "Times New Roman";
            border: none;
        }
        """)

class InputText(QLineEdit):
    def __init__(self, text, weightLabel=100 ,parent=None):
        super().__init__(text,parent)
        self.setFixedWidth(weightLabel)
        self.setStyleSheet("""color: #FDFCF6; font-size: 24px; font-family: "Century Gothic"; background-color: #38556C;""")


class InputText_Sub(QLineEdit):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet("""color: #2F2C2B; font-size: 24px; font-family: "Century Gothic"; background-color: #E4DCC6;""")

class OutputText(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setStyleSheet("color: #2F2C2B; background-color: #CCE5DB; font-size: 24px;")
        #self.setFixedHeight(300)

class GroupParametros(QGroupBox):
    def __init__(self, text , Parameter1="" , Parameter2="" , parent=None):
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            QGroupBox {{
                font-size: 20px;
                font-weight: bold;
                border: 2px solid gray;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 20px;
                {Parameter1}
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top center;
                {Parameter2}
            }}
        """)

class CheckBox(QCheckBox):
    def __init__(self , text , sizeText ="10" ,parent = None):
        super().__init__( text , parent )
        self.setStyleSheet(f"""
        QCheckBox {{
            font-size: {sizeText}pt;
            color: black;
        }}
        """)

class HBox(QWidget):
	def __init__(self , label , input = None, parent= None):
		super().__init__(parent)
		hbox = QHBoxLayout()
		hbox.addStretch()
		hbox.addWidget(label)
		if input:
			hbox.addWidget(input)
		hbox.addStretch()
		self.setLayout(hbox)

class ComboBox(QComboBox):
    def __init__(self, opciones, parent = None):
        super().__init__(parent)
        for opc in opciones:
            self.addItem(opc)
            
        self.setStyleSheet("""
            QComboBox {
                border: 2px solid gray;
                font-size: 20px;
                border-radius: 5px;
                padding: 5px;
                background-color: #E4DCC6;
                font-family: "Century";
            }
            QComboBox QAbstractItemView {
                border: 1px solid gray;
                font-size: 18px;
                selection-background-color: #E4DCC6;
                selection-color: black;
            }
            QComboBox::drop-down {
                    subcontrol-origin: padding;
                    subcontrol-position: top right;
                    width: 25px;
                    border-left: 1px solid gray;
                    background-color: #e0e0e0;
            }
            QComboBox::down-arrow {
                    image: url(Formulas/arrow.png);
                    width: 10px;
                    height: 10px;
            }""")
        