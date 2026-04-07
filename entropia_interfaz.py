import sys
import subprocess
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QGridLayout, QDialog, QProgressBar, QMessageBox, QHBoxLayout, QFrame, QSizePolicy, QSplitter)
from PyQt5.QtCore import QThread, pyqtSignal, Qt

# Módulos para incrustar Matplotlib
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from formato import (LabelText, LabelTitle, InputText, OutputText, GroupParametros, Button, LabelText_Sub)

# Clase para ejecutar el algoritmo LDA desde el archivo LDA_ARG.exe
class AlgoritmoLDA(QThread):
    progress_update = pyqtSignal(int, str)
    simulation_finished = pyqtSignal(list)
    simulation_error = pyqtSignal(str)

    def __init__(self, num_topics, num_top_topics, iter_start, iter_end, iter_step):
        super().__init__()
        self.NUM_TOPICS = num_topics
        self.NUM_TOP_TOPICS = num_top_topics
        self.ITERATION_RANGE = list(range(iter_start, iter_end + 1, iter_step))
        self.LDA_EXECUTABLE = "LDA_ARG.exe" if os.name == 'nt' else "./LDA"
        self.LDA_OUTPUT_CSV = "lda_terms_in_topics.csv"
        self.RESULTS_CSV = "entropia_vs_iteraciones.csv"
        self.TOPIC_COLUMNS_TO_SKIP = 1

    def calcular_entropia(self, probabilities):
        non_zero_probs = probabilities[probabilities > 0]
        log_probs = np.log2(non_zero_probs)
        entropy = -np.sum(non_zero_probs * log_probs)
        return entropy

    def ejecutar_lda_entropia(self, iterations):
        message = f"--> Ejecutando LDA para {iterations} iteraciones (k={self.NUM_TOPICS})"
        self.progress_update.emit(-1, message)

        try:
            command = [self.LDA_EXECUTABLE, str(self.NUM_TOPICS), str(iterations), str(self.NUM_TOP_TOPICS)]
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=True
            )
            output_summary = "\n".join(result.stdout.splitlines()[-5:])
            self.progress_update.emit(-1, f"Salida de LDA.c (resumen):\n{output_summary}")

        except FileNotFoundError:
            error_msg = f"Error: No se encontró el ejecutable '{self.LDA_EXECUTABLE}'."
            self.progress_update.emit(-1, error_msg)
            raise FileNotFoundError(error_msg)
        except subprocess.CalledProcessError as e:
            error_msg = f"Error al ejecutar LDA.c: Código {e.returncode}\nStderr: {e.stderr.strip()}"
            self.progress_update.emit(-1, error_msg)
            raise subprocess.CalledProcessError(e.returncode, e.cmd, output=e.stdout, stderr=e.stderr)

        if not os.path.exists(self.LDA_OUTPUT_CSV):
            error_msg = f"Error: {self.LDA_OUTPUT_CSV} no fue generado."
            self.progress_update.emit(-1, error_msg)
            raise FileNotFoundError(error_msg)

        df_phi = pd.read_csv(self.LDA_OUTPUT_CSV)
        prob_matrix = df_phi.iloc[:, self.TOPIC_COLUMNS_TO_SKIP:].values

        entropy_values = []
        for _ in range(self.NUM_TOPICS):
            probs = prob_matrix[_, :]
            H_k = self.calcular_entropia(probs)
            entropy_values.append(H_k)

        mean_entropy = np.mean(entropy_values)
        self.progress_update.emit(-1, f"Entropía calculada: {mean_entropy:.4f}")

        return mean_entropy

    def run(self):
        results = []
        try:
            total_iterations = len(self.ITERATION_RANGE)
            for i, iters in enumerate(self.ITERATION_RANGE):
                self.progress_update.emit(i + 1, f"Calculando para {iters} iteraciones...")
                mean_h = self.ejecutar_lda_entropia(iters)
                if mean_h is not None:
                    results.append({'Iteraciones': iters, 'Entropia': mean_h})

            if not results:
                self.simulation_error.emit("No se obtuvieron resultados válidos. Finalizando.")
                return

            df_results = pd.DataFrame(results)
            df_results.to_csv(self.RESULTS_CSV, index=False)
            self.progress_update.emit(-1, f"\nResultados guardados en '{self.RESULTS_CSV}'.")

            self.simulation_finished.emit(results)

        except Exception as e:
            self.simulation_error.emit(f"Un error inesperado ocurrió: {str(e)}")

# Ventana de carga para ver las iteraciones
class LoadingWindow(QDialog):
    def __init__(self, total_iterations, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Simulación en Progreso")
        self.setFixedSize(400, 175)
        
        # Eliminar el botón de minimizar, cerrar y de ayuda
        self.setWindowFlags(
            self.windowFlags() & ~Qt.WindowCloseButtonHint & ~Qt.WindowContextHelpButtonHint
        )
        
        layout = QVBoxLayout(self)
        self.label = LabelText_Sub("Iniciando simulación...")
        layout.addWidget(self.label)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, total_iterations)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        layout.addWidget(self.progress_bar)

        self.current_task_label = LabelText("Esperando inicio...")
        layout.addWidget(self.current_task_label)

    # La ventana se cerrará solo cuando simulation_finished o simulation_error llamen a self.loading_dialog.close()

    def update_progress(self, current_iter_index, message):
        if current_iter_index > 0:
            self.progress_bar.setValue(current_iter_index)
            self.label.setText(f"Iteración {current_iter_index} de {self.progress_bar.maximum()}")
        self.current_task_label.setText(message)

# Clase para graficar la entropía
class GraficaEntropia(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(600)
        self.setMinimumHeight(350)
        layout = QVBoxLayout(self)

        self.figure = Figure(figsize=(8, 3.5), tight_layout=True)
        self.canvas = FigureCanvas(self.figure)
        
        self.canvas.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )
        self.canvas.updateGeometry()
        
        layout.addWidget(self.canvas)

    def plot_entropia(self, results, num_topics, iter_range):
        self.figure.clear()
        ax = self.figure.add_subplot(111)

        df_results = pd.DataFrame(results)

        ax.plot(df_results['Iteraciones'], df_results['Entropia'], marker='o', linestyle='-', color='#F59C2A')

        ax.set_title(f'Estabilidad de LDA: Entropía VS Iteraciones (K={num_topics})')
        ax.set_xlabel('Número de Iteraciones (Muestras de Gibbs)')
        ax.set_ylabel('Entropía de Tópicos')
        ax.grid(True, linestyle='--', alpha=0.5)
        ax.tick_params(axis='x', rotation=45)

        if len(iter_range) < 30:
            ax.set_xticks(iter_range)
        else:
            min_i = min(iter_range)
            max_i = max(iter_range)
            step_i = int((max_i - min_i) / 4)
            ticks = sorted(list(set([min_i] + list(range(min_i + step_i, max_i, step_i)) + [max_i])))
            ax.set_xticks(ticks)

        self.figure.tight_layout()
        self.canvas.draw()


# Ventana principal de la interfaz
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Análisis de Entropía LDA (Gibbs Sampling)")
        self.setMinimumSize(1200, 750) 
        self.worker = None
        self.log_content = "" 
        self.init_ui()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.main_layout = QHBoxLayout(central_widget) 

        # Panel izquierdo para los parametros
        parametros_izq = QVBoxLayout()
        parametros_izq.setAlignment(Qt.AlignTop)

        titulo = LabelTitle("Algoritmo LDA")

        # Grupo de parámetros de entrada
        param_group = GroupParametros("Parámetros de Simulación")
        #param_group.setFixedWidth(400) 
        param_layout = QGridLayout(param_group)

        self.input_num_topics = InputText("150", weightLabel=80)
        param_layout.addWidget(LabelText("Número de tópicos (K):"), 0, 0)
        param_layout.addWidget(self.input_num_topics, 0, 1)

        self.input_num_top_topics = InputText("20", weightLabel=80)
        param_layout.addWidget(LabelText("Términos por tópico a guardar:"), 1, 0)
        param_layout.addWidget(self.input_num_top_topics, 1, 1)

        # Grupo para las iteraciones

        iter_group = GroupParametros("Iteraciones")
        iter_layout = QGridLayout(iter_group)

        self.input_iter_start = InputText("100", weightLabel=80)
        iter_layout.addWidget(LabelText("Límite inferior:"), 0, 0)
        iter_layout.addWidget(self.input_iter_start, 0, 1)

        self.input_iter_end = InputText("1000", weightLabel=80)
        iter_layout.addWidget(LabelText("Límite superior:"), 1, 0)
        iter_layout.addWidget(self.input_iter_end, 1, 1)

        self.input_iter_step = InputText("100", weightLabel=80)
        iter_layout.addWidget(LabelText("Salto de paso:"), 2, 0)
        iter_layout.addWidget(self.input_iter_step, 2, 1)

        parametros_izq.addWidget(titulo)
        parametros_izq.addSpacing(20)
        parametros_izq.addWidget(param_group)
        parametros_izq.addSpacing(10)
        parametros_izq.addWidget(iter_group)
        parametros_izq.addSpacing(20)

        # Botón paa la ejecución
        boton_iniciar = QHBoxLayout()
        boton_iniciar.addStretch()
        self.run_button = Button("Iniciar simulación")
        self.run_button.clicked.connect(self.start_simulation)
        boton_iniciar.addWidget(self.run_button)
        boton_iniciar.addStretch()
        parametros_izq.addLayout(boton_iniciar)
        parametros_izq.addSpacing(10)
        
        # Botón para cerrar la gráfica
        boton_cerrar_graph = QHBoxLayout()
        boton_cerrar_graph.addStretch()
        self.close_plot_button = Button("Cerrar gráfica")
        self.close_plot_button.clicked.connect(self.hide_plot_container)
        self.close_plot_button.setEnabled(False)
        boton_cerrar_graph.addWidget(self.close_plot_button)
        boton_cerrar_graph.addStretch()
        parametros_izq.addLayout(boton_cerrar_graph)
        parametros_izq.addSpacing(25)

        # Botón para guardar la gráfica
        boton_guardar_graph = QHBoxLayout()
        boton_guardar_graph.addStretch()
        self.save_plot_button = Button("Guardar gráfica")
        self.save_plot_button.clicked.connect(self.save_plot_image)
        self.save_plot_button.setEnabled(False)  # solo activar cuando exista una gráfica
        self.save_plot_button.hide()
        boton_guardar_graph.addWidget(self.save_plot_button)
        boton_guardar_graph.addStretch()
        parametros_izq.addLayout(boton_guardar_graph)

        left_widget = QWidget()
        left_widget.setLayout(parametros_izq)
        left_widget.setFixedWidth(450)


        # Panel derecho para la gráfica y la consola
        consola_graph_der = QSplitter(Qt.Vertical) 
        consola_graph_der.setHandleWidth(8) 

        # Contenedor de la gráfica
        self.plot_container = QFrame()
        self.plot_container.setFrameShape(QFrame.StyledPanel)
        self.plot_container.setLineWidth(2)
        plot_layout = QVBoxLayout(self.plot_container)
        
        self.lda_grafica = GraficaEntropia(self.plot_container)
        plot_layout.addWidget(self.lda_grafica)
        
        # Desactivamos la gráfica
        self.plot_container.hide() 

        # Salida de Consola
        console_group = GroupParametros("Salida de consola")
        console_layout = QVBoxLayout(console_group)
        self.output_console = OutputText() 
        
        # Configuramos el tamaño para que se pueda expandir
        console_group.setSizePolicy(
            QSizePolicy.Expanding, 
            QSizePolicy.Expanding
        )
        
        console_layout.addWidget(self.output_console)
        
        # Agregamos los contenedores al deslizador
        splitter_plot_widget = QWidget()
        splitter_plot_layout = QVBoxLayout(splitter_plot_widget)
        splitter_plot_layout.setContentsMargins(0, 0, 0, 0)
        splitter_plot_layout.addWidget(self.plot_container)
        
        consola_graph_der.addWidget(splitter_plot_widget)
        consola_graph_der.addWidget(console_group)

        # Ajustamos tamaños iniciales
        consola_graph_der.setSizes([1, 1000]) 
        
        self.main_layout.addWidget(left_widget)
        self.main_layout.addWidget(consola_graph_der)


    def hide_plot_container(self):
        self.plot_container.hide()
        self.close_plot_button.setEnabled(False)

        # Ocultar completamente el botón
        self.save_plot_button.hide()

        # Ajustar el tamaño del splitter
        self.centralWidget().findChild(QSplitter).setSizes([1, 1000])

    def show_plot_container(self):
        self.plot_container.show()
        self.close_plot_button.setEnabled(True)

        # Mostrar completamente el botón
        self.save_plot_button.show()
        self.save_plot_button.setEnabled(True)

        self.centralWidget().findChild(QSplitter).setSizes([500, 250])

    def save_plot_image(self):
        from PyQt5.QtWidgets import QFileDialog

        # Abrir el navegador de archivos para elegir ubicación
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar gráfica como imagen",
            "grafica_entropia.png",           # nombre sugerido
            "Imagen PNG (*.png);;Imagen JPG (*.jpg);;PDF (*.pdf)"
        )

        if filename:
            try:
                self.lda_grafica.figure.savefig(filename, dpi=300)
                QMessageBox.information(self, "Guardado exitoso",
                                        f"La gráfica se guardó correctamente en:\n{filename}")
            except Exception as e:
                QMessageBox.critical(self, "Error al guardar",
                                     f"Ocurrió un error al guardar la imagen:\n{str(e)}")

    def actualizar_consola(self, new_message=None):
        # Actualizamos la consola
        if new_message:
            self.log_content += new_message + "\n"
        
        self.output_console.setPlainText(self.log_content)
        
        self.output_console.ensureCursorVisible()
        QApplication.processEvents()

    def start_simulation(self):
        try:
            num_topics = int(self.input_num_topics.text())
            num_top_topics = int(self.input_num_top_topics.text())
            iter_start = int(self.input_iter_start.text())
            iter_end = int(self.input_iter_end.text())
            iter_step = int(self.input_iter_step.text())

            if iter_step <= 0 or iter_start > iter_end:
                raise ValueError("El paso debe ser positivo y el inicio debe ser menor o igual al fin")

            total_iterations = len(list(range(iter_start, iter_end + 1, iter_step)))
            if total_iterations == 0:
                QMessageBox.warning(self, "Error de Parámetros", "El rango de iteraciones es inválido o no contiene valores.")
                return

        except ValueError as e:
            QMessageBox.critical(self, "Error de Parámetros", f"Asegúrate de que todos los campos sean números enteros válidos.\nDetalle: {e}")
            return

        self.loading_dialog = LoadingWindow(total_iterations, self)
        self.loading_dialog.show()
        self.run_button.setEnabled(False)
        
        # Al inicio, asegurar que la gráfica esté oculta y la consola grande
        self.hide_plot_container() 
        
        self.log_content = ""
        self.actualizar_consola(f"Iniciando simulación con K={num_topics}, Iters: {iter_start}-{iter_end} (paso {iter_step})...")

        self.worker = AlgoritmoLDA(num_topics, num_top_topics, iter_start, iter_end, iter_step)
        self.worker.progress_update.connect(self.update_progress)
        self.worker.simulation_finished.connect(self.simulation_finished)
        self.worker.simulation_error.connect(self.simulation_error)
        self.worker.start()

    def update_progress(self, current_iter_index, message):
        self.actualizar_consola(message)
        self.loading_dialog.update_progress(current_iter_index, message)

    def show_final_results(self, results):
        df_results = pd.DataFrame(results)
        
        num_iters = len(results)
        max_entropy = df_results['Entropia'].max()
        min_entropy = df_results['Entropia'].min()

        resumen = (
            f"Análisis Completo\n"
            f"Número total de puntos calculados: {num_iters}\n"
            f"Entropía Máxima: {max_entropy:.4f}\n"
            f"Entropía Mínima: {min_entropy:.4f}\n"
        )
        
        self.output_console.setPlainText(resumen)
        QApplication.processEvents()

    def simulation_finished(self, results):
        if self.loading_dialog:
            self.loading_dialog.close()

        self.run_button.setEnabled(True)
        self.show_final_results(results)

        QMessageBox.information(self, "Simulación Exitosa",
                                "El análisis de entropía LDA ha finalizado con éxito.\n"
                                f"Resultados guardados en '{self.worker.RESULTS_CSV}'.")

        num_topics = int(self.input_num_topics.text())
        self.lda_grafica.plot_entropia(results, num_topics, self.worker.ITERATION_RANGE)
        
        # Mostrar la gráfica al finalizar
        self.show_plot_container() 

    def simulation_error(self, error_message):
        if self.loading_dialog:
            self.loading_dialog.close()

        self.run_button.setEnabled(True)
        
        error_text = (
            f"Error en la simulación\n"
            f"Detalle del error:\n"
            f"{error_message}"
        )
        self.output_console.setPlainText(error_text)
        QApplication.processEvents()

        QMessageBox.critical(self, "Error de Simulación",
                             f"La simulación ha fallado.\n\n"
                             f"Detalle: {error_message}")

# Ejecución de la interfaz
if __name__ == "__main__":
    if not QApplication.instance():
        app = QApplication(sys.argv)
    else:
        app = QApplication.instance()
    
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec_())