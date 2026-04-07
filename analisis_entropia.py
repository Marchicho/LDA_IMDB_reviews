import subprocess
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Ruta al ejecutable de C
LDA_EXECUTABLE = "LDA_ARG.exe" if os.name == 'nt' else "./LDA"

# Parámetros fijos
NUM_TOPICS = 100
NUM_TOP_TOPICS = 30
TOPIC_COLUMNS_TO_SKIP = 1  # La primera columna es "Topic"

# Rango de iteraciones a probar (de 100 a 1000, con paso de 100)
ITERATION_RANGE = range(2000, 2001, 10)

# Archivo de salida generado por LDA.c que contiene Phi (p(w|k))
LDA_OUTPUT_CSV = "lda_terms_in_topics.csv"
RESULTS_CSV = "entropia_vs_iteraciones.csv"

# Función para calcular la entropía
def calculate_entropy(probabilities):
    # Filtra las probabilidades cero para evitar log(0)
    non_zero_probs = probabilities[probabilities > 0]
    
    log_probs = np.log2(non_zero_probs)
    
    entropy = -np.sum(non_zero_probs * log_probs)
    return entropy

def run_lda_and_calculate_entropy(iterations):
    print(f"--- Ejecutando LDA para {iterations} iteraciones ---")
    
    try:
        # Ejecutar LDA.c con los argumentos
        command = [LDA_EXECUTABLE, str(NUM_TOPICS), str(iterations), str(NUM_TOP_TOPICS)]
        
        # Ejecutamos el comando con subprocess
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True 
        )
        print("Salida de LDA.c (resumen):\n", "\n".join(result.stdout.splitlines()[-5:]))
        
    except FileNotFoundError:
        print(f"Error: No se encontró el ejecutable '{LDA_EXECUTABLE}'.")
        print("Asegúrate de haber compilado LDA.c a LDA.exe (o ./LDA) y de que esté en el PATH.")
        return None
    except subprocess.CalledProcessError as e:
        print(f"Error al ejecutar LDA.c: {e}")
        print(f"Stderr: {e.stderr}")
        return None

    # 2. Leer la matriz Phi (p(w|k))
    if not os.path.exists(LDA_OUTPUT_CSV):
        print(f"Error: {LDA_OUTPUT_CSV} no fue generado. Revisar la salida de LDA.c.")
        return None

    # Leer el CSV generado
    df_phi = pd.read_csv(LDA_OUTPUT_CSV)
    
    # Selecciona solo las columnas de probabilidad (nos saltamos la primera columna)
    prob_matrix = df_phi.iloc[:, TOPIC_COLUMNS_TO_SKIP:].values
    
    entropy_values = []
    
    # Itera sobre cada fila (cada tópico k)
    for k in range(NUM_TOPICS):
        # La suma de probabilidades para cada tópico debe ser aproximada a 1
        probs = prob_matrix[k, :]
        # Calcula la entropía para la distribución p(w|k)
        H_k = calculate_entropy(probs)
        entropy_values.append(H_k)
        
    mean_entropy = np.mean(entropy_values)
    print(f"Entropía media calculada: {mean_entropy:.4f}")
    
    return mean_entropy

def main():
    print(f"Tópicos fijos (k): {NUM_TOPICS}")
    print(f"Rango de Iteraciones: {min(ITERATION_RANGE)} a {max(ITERATION_RANGE)}")
    print(f"Número de términos a guardar en los resultados: {NUM_TOP_TOPICS}")
    
    results = []

    for iters in ITERATION_RANGE:
        mean_h = run_lda_and_calculate_entropy(iters)
        if mean_h is not None:
            results.append({'Iteraciones': iters, 'Entropia_Media': mean_h})
    
    if not results:
        print("\nNo se obtuvieron resultados válidos. Finalizando.")
        return

    # Guardar resultados en CSV
    df_results = pd.DataFrame(results)
    df_results.to_csv(RESULTS_CSV, index=False)
    print(f"\nResultados guardados en '{RESULTS_CSV}'.")
    
    # Graficar la Entropía
    plt.figure(figsize=(10, 6))
    plt.plot(df_results['Iteraciones'], df_results['Entropia_Media'], marker='o', linestyle='-', color='skyblue')
    plt.title(f'Estabilidad de LDA: Relación entropía VS iteraciones (K={NUM_TOPICS})')
    plt.xlabel('Número de Iteraciones (Muestras de Gibbs)')
    plt.ylabel('Entropía de Tópicos')
    plt.grid(True)
    plt.xticks(ITERATION_RANGE, rotation=45)
    plt.tight_layout()
    plt.show() 
    
if __name__ == "__main__":
    main()