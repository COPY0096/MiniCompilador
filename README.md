JEREMY SURIEL 1-20-2049

---

# 🧩 Mini Compilador — Proyecto Académico

Este proyecto implementa un **mini compilador educativo**, desarrollado con el propósito de comprender el funcionamiento interno de un compilador real. Incluye las etapas fundamentales: análisis léxico, análisis sintáctico, análisis semántico (opcional), generación de tabla de símbolos y generación de código intermedio.

El compilador procesa un archivo de entrada `.txt` con instrucciones simples y muestra el resultado de cada fase en la consola.

---

## 🚀 Características del Compilador

El compilador está compuesto por varios módulos:

### 🔹 1. Analizador Léxico (Lexer)

Se encarga de leer el archivo de entrada carácter por carácter y convertirlo en **tokens** significativos para el análisis sintáctico.
Detecta identificadores, números, operadores aritméticos, paréntesis y palabras clave.

Mensajes destacados:

* `Tokenización iniciada…`
* `Tokenización completada exitosamente.`

---

### 🔹 2. Analizador Sintáctico (Parser)

Toma los tokens generados por el analizador léxico y construye una estructura válida según la gramática definida.
Detecta errores de sintaxis como:

* Tokens inesperados
* Estructuras incompletas
* Expresiones mal formadas

Mensajes mostrados:

* `Análisis sintáctico iniciado…`
* `Estructura sintáctica válida.`
* `Error sintáctico en línea X: …`

---

### 🔹 3. Analizador Semántico (Opcional)

Valida reglas lógicas como:

* Uso de variables no declaradas
* Tipos inconsistentes
* Operaciones inválidas

Mensajes:

* `Análisis semántico iniciado…`
* `No se encontraron errores semánticos.`

---

### 🔹 4. Tabla de Símbolos

El compilador genera una tabla donde almacena:

* Identificadores
* Tipo de dato
* Valor
* Línea donde aparece
* Ámbito (global/local)

Esta tabla se muestra en consola al finalizar el análisis.

---

### 🔹 5. Generador de Código Intermedio

Produce una representación de nivel medio del programa, normalmente en forma de **tripletas, cuádruplas o código de tres direcciones**.

Ejemplo del output:

```
t1 = a + b
t2 = t1 * 5
```

---

## 📁 Estructura del Proyecto

```
📦 mini-compilador
 ┣ lexer.py
 ┣ parser.py
 ┣ semantic.py
 ┣ symbol_table.py
 ┣ codegen.py
 ┣ main.py
 ┣ input.txt
 ┗ README.md
```

---

## 📝 Sintaxis del Lenguaje Soportado

El lenguaje aceptado por este compilador incluye:

* Declaraciones simples
* Expresiones aritméticas
* Variables
* Asignaciones

### Ejemplo de entrada (input.txt):

```
a = 5 + 3
b = a * 2
c = b - 1
```

---

## ▶️ Cómo Usar el Compilador

### 1️⃣ Coloca tu código fuente en un archivo:

```
programa_ejemplo.txt
```

### 2️⃣ Ejecuta el compilador:

```
python compiler_full.py programa_ejemplo.txt
```

### 3️⃣ La consola mostrará:

* Tokens generados
* Árbol sintáctico o validación
* Tabla de símbolos
* Código intermedio
* Mensajes como:

  * `Tokenizado exitosamente.`
  * `Análisis completado sin errores.`

### 4️⃣ Si hay errores, se mostrarán en consola:

```
Error sintáctico en línea 2: se esperaba un identificador.
```

---

## 🛠️ Tecnologías Usadas

* Python
* Manejo de archivos `.txt`
* Expresiones regulares
* Estructuras de datos (listas, diccionarios)

---

