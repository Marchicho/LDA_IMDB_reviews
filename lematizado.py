import os
import pandas as pd
import spacy
import nltk
from nltk.corpus import stopwords
from gensim.corpora import Dictionary
import unicodedata
import numpy as np
from itertools import chain

# Archivos a utilizar
csv_movies = "peliculas.csv"
csv_reviews = "reviews.csv"
output_folder = "lematizado"
os.makedirs(output_folder, exist_ok=True)

# Parámetros de para Gensim
MIN_DOCS = 5             # Mantener palabras que aparecen en al menos MIN_DOCS documentos
MAX_DOC_PORC = 0.25      # Mantener palabras que aparecen en el MAX_DOC_PORC% de los documentos

def remove_accents(text):
    """Convierte vocales acentuadas en vocales planas."""
    if not isinstance(text, str):
        return text
    # Normaliza a NFD (forma de descomposición canónica) y remueve caracteres diacríticos (Mn)
    return ''.join(
        c for c in unicodedata.normalize('NFD', text)
        if unicodedata.category(c) != 'Mn'
    )

def clean_token(token):
    # Limpieza de token: acentos, espacios, saltos de línea, espacios
    if not token:
        return ''
    t = remove_accents(token.strip())
    # Reemplazamos espacios internos por guion bajo
    t = t.replace(" ", "_")
    return t

# Cargamos la última versión de las stopwords de la librería nltk
print("Cargando recursos...")
try:
    nltk.download('stopwords', quiet=True)
except:
    print("Error descargando stopwords. Asegúrate de tener conexión.")

# Inicializamos Spacy
try:
    nlp = spacy.load("es_core_news_sm")
except:
    print("Error cargando el modelo de Spacy")
    exit()

spanish_stopwords = {clean_token(w) for w in stopwords.words('spanish')}
english_stopwords = {clean_token(w) for w in stopwords.words('english')}
stopwords_combinadas = spanish_stopwords.union(english_stopwords)


# Leer archivos CSV
df_movies = pd.read_csv(csv_movies, encoding="utf-8").astype(str)
df_reviews = pd.read_csv(csv_reviews, encoding="utf-8").astype(str)

movies_reviews = {}
for movie_id, group in df_reviews.groupby('movie_id'):
    reviews = group['review_es'].dropna().tolist()
    title_row = df_movies[df_movies['movie_id'] == movie_id]
    if not title_row.empty and reviews: # Asegurar que hay título y reseñas
        title = title_row['title'].iloc[0]
        movies_reviews[title] = reviews

print(f"Se cargaron reseñas de {len(movies_reviews)} películas.")

processed_documents = [] # Lista de listas de tokens por película
movie_titles = [] # Lista de títulos
doc_lengths = [] # Tamaño de los documentos

print("Iniciando lematización")
for title, reviews in movies_reviews.items():
    movie_titles.append(title)
    # Convertir todas las reseñas de la película en un solo documento en minúsculas
    combined_text = " ".join(reviews).lower() 
    doc = nlp(combined_text)

    tokens = []
    for token in doc:
        # Filtro básico de signos de puntuación
        if token.is_alpha: 
            # Lematización y limpieza de acentos y espacios
            lemma = clean_token(token.lemma_) 
            
            # Filtro de stopwords y tokens no vacíos
            if lemma and len(lemma) > 1 and lemma not in stopwords_combinadas:
                tokens.append(lemma)

    processed_documents.append(tokens)
    doc_lengths.append(len(tokens))

print("Preprocesamiento completado. Documentos listos para el diccionario.")

# Creación de diccionario inicial
dictionary = Dictionary(processed_documents)
print(f"Diccionario inicial creado con {len(dictionary)} palabras únicas.")

# Filtrar palabras raras y comunes
dictionary.filter_extremes(no_below=MIN_DOCS, no_above=MAX_DOC_PORC)
print(f"Diccionario filtrado. Palabras restantes: {len(dictionary)}")

# Creación del corpus (Bag of Words)
corpus = [dictionary.doc2bow(doc) for doc in processed_documents] 


# Guardamos los archivos de salida
# Guardar dictionary.txt
dict_path = os.path.join(output_folder, "dictionary.txt")
with open(dict_path, "w", encoding="utf-8") as f:
    for idx, word in dictionary.iteritems():
        f.write(f"{idx}\t{word}\n")

# Guardar corpus.txt
corpus_path = os.path.join(output_folder, "corpus.txt")
with open(corpus_path, "w", encoding="utf-8") as f:
    for bow in corpus:
        line = " ".join([f"{id}:{freq}" for id, freq in bow])
        f.write(line + "\n")

# Guardar titles.txt
titles_path = os.path.join(output_folder, "titles.txt")
with open(titles_path, "w", encoding="utf-8") as f:
    for t in movie_titles:
        f.write(t + "\n")

# Guardar document_lengths.csv (conteo de tokens después de lematización)
lengths_path = os.path.join(output_folder, "document_lengths.csv")
df_lengths = pd.DataFrame({
    "title": movie_titles,
    "num_words": [len(doc) for doc in processed_documents]
})
df_lengths.to_csv(lengths_path, index=False, encoding="utf-8")

# Guardar term_distribution_counts.csv
terms = [dictionary[i] for i in range(len(dictionary))]
num_docs = len(processed_documents)
num_terms = len(dictionary)

# Verificación de resultados
print("-" * 50)
print(f"CONFIRMACIÓN DEL NÚMERO DE TÉRMINOS (Columnas de datos): {len(terms)}")
print(f"CONFIRMACIÓN DEL NÚMERO DE DOCUMENTOS (Filas de datos): {num_docs}")
print("-" * 50)

# Inicializamos la matriz
term_matrix = [[0]*num_terms for _ in range(num_docs)]
for i, doc_bow in enumerate(corpus):
    for term_id, freq in doc_bow:
        # Agregamos los terminos filtrados
        if term_id < num_terms: 
            term_matrix[i][term_id] = freq 

df_term_dist = pd.DataFrame(term_matrix, columns=terms, index=movie_titles)
csv_path = os.path.join(output_folder, "term_distribution_counts.csv")
df_term_dist.to_csv(csv_path, encoding="utf-8")

print("\n--- PROCESAMIENTO FINALIZADO ---")
print(f"Diccionario, corpus y títulos guardados en la carpeta'{output_folder}'.")
print(f"Archivo de distribución de términos guardado en '{csv_path}'")