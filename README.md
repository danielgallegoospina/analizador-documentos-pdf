# Analizador de documentos PDF

Aplicación desarrollada en Python para analizar documentos PDF, tanto digitales como escaneados, con el objetivo de identificar matrículas inmobiliarias y relacionarlas con los inmuebles descritos en los documentos.

El proyecto está orientado inicialmente a documentos relacionados con propiedad horizontal (RPH) en Colombia.

## Objetivo

Procesar documentos PDF para:

- Obtener el texto de sus páginas digitales.
- Reconocer texto en páginas escaneadas mediante OCR.
- Identificar matrículas inmobiliarias.
- Relacionar las matrículas con los inmuebles correspondientes.
- Conservar la trazabilidad de cada resultado, incluyendo el documento de origen y el número de página.
- Acceder a documentos almacenados en Google Drive sin requerir una descarga manual previa.

Un documento puede contener múltiples inmuebles y matrículas inmobiliarias.

## Tecnologías

- **Python 3.11:** lenguaje principal.
- **PyMuPDF:** lectura de documentos PDF, extracción de texto y renderizado de páginas.
- **OpenCV:** procesamiento y decodificación de imágenes.
- **PaddleOCR:** reconocimiento óptico de caracteres.
- **Google Drive API v3:** búsqueda y descarga de documentos almacenados en Drive.
- **Google OAuth 2.0:** autenticación para acceder a Google Drive.
- **unittest:** pruebas automatizadas.

## Estructura del proyecto

```text
analizador-documentos-pdf/
│
├── credentials.json
├── token.json
├── src/
│   └── analizador_pdf/
│       ├── __init__.py
│       ├── ocr.py
│       ├── pdf_reader.py
│       ├── analyzer.py
│       └── drive_client.py
│
├── tests/
│   ├── __init__.py
│   ├── test_pdf_reader.py
│   ├── test_ocr.py
│   ├── test_analyzer.py
│   ├── documento_prueba.pdf
│   ├── pagina_prueba.png
│   └── pagina_renderizada.png
│
├── docs/
├── .gitignore
└── README.md
```

### Responsabilidades de los módulos

| Módulo            | Responsabilidad                                                                                          |
| ----------------- | -------------------------------------------------------------------------------------------------------- |
| `pdf_reader.py`   | Abrir documentos PDF, contar páginas, renderizar páginas y servir como base para la extracción de texto. |
| `ocr.py`          | Reconocer texto en imágenes utilizando PaddleOCR.                                                        |
| `analyzer.py`     | Coordinar el procesamiento de las páginas y recopilar resultados e incidencias.                          |
| `drive_client.py` | Autenticarse en Google Drive, buscar documentos y descargarlos en memoria.                               |

## Configuración del entorno

Se recomienda utilizar un entorno virtual de Python.

Crear el entorno:

```powershell
python -m venv .venv
```

Activarlo en PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Instalar las dependencias utilizadas por el proyecto:

```powershell
python -m pip install pymupdf opencv-python paddleocr google-api-python-client google-auth-httplib2 google-auth-oauthlib
```

Comprobar las dependencias:

```powershell
python -m pip check
```

## Integración con Google Drive

El proyecto utiliza Google Drive API v3 y autenticación OAuth 2.0 para acceder a los documentos.

### Configuración inicial

1. Crear un proyecto en Google Cloud.
2. Habilitar Google Drive API.
3. Configurar la pantalla de consentimiento OAuth.
4. Crear credenciales OAuth de tipo aplicación de escritorio.
5. Descargar el archivo de credenciales y guardarlo en la raíz del proyecto con el nombre `credentials.json`.
6. Agregar la cuenta de Google que utilizará la aplicación como usuario de prueba, si la aplicación OAuth permanece en modo de pruebas.

### Autenticación

El módulo `drive_client.py` contiene la función:

```python
create_drive_service()
```

Esta función:

- Comprueba la existencia de las credenciales.
- Recupera el token de autenticación cuando ya existe.
- Renueva las credenciales cuando es necesario.
- Inicia el flujo OAuth cuando no existe una sesión reutilizable.
- Guarda el token para futuras ejecuciones.
- Construye el servicio de Google Drive.

El archivo `token.json` se genera automáticamente después de autenticar la cuenta.

### Búsqueda y descarga

El cliente permite buscar documentos PDF en Google Drive y descargarlos mediante su identificador.

La función:

```python
download_pdf_from_drive(service, file_id)
```

devuelve el contenido del documento como bytes, permitiendo procesarlo directamente en memoria sin crear una copia local permanente.

El acceso utiliza el permiso:

```python
https://www.googleapis.com/auth/drive.readonly
```

Esto permite consultar y descargar archivos, sin permisos para modificarlos.

### Seguridad

Los archivos `credentials.json` y `token.json` contienen información sensible y no deben compartirse ni incluirse en repositorios públicos.

Ambos deben permanecer excluidos del control de versiones mediante `.gitignore`.

## Procesamiento de documentos

### Lectura de PDF

El módulo `pdf_reader.py` centraliza la apertura de documentos y admite distintas fuentes:

- Rutas de archivos.
- Objetos `Path`.
- Contenido PDF recibido como bytes.

También permite contar páginas y renderizarlas como imágenes PNG.

### Reconocimiento OCR

El módulo `ocr.py` recibe imágenes desde diferentes fuentes y utiliza OpenCV para prepararlas antes de enviarlas a PaddleOCR.

### Análisis

El módulo `analyzer.py` coordina el procesamiento del documento.

Actualmente, `analyze_pdf()`:

- Recibe un PDF desde una ruta o desde memoria.
- Obtiene la cantidad de páginas.
- Renderiza las páginas.
- Ejecuta el reconocimiento OCR.
- Recopila los resultados.
- Registra incidencias por página y permite continuar con las siguientes cuando ocurre un error.
- Conserva el nombre del documento de origen en los resultados.

La extracción de texto digital como primera alternativa todavía está pendiente de integración en el flujo principal.

## Pruebas automatizadas

El proyecto utiliza `unittest`.

Para ejecutar todas las pruebas:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

Las pruebas cubren los módulos de lectura PDF, OCR y análisis.

**Último resultado registrado:** 19 pruebas superadas el 14 de diciembre de 2026.

## Validación con documentos reales

Se realizó una prueba con el documento:

`Copy of RPH ALBOR.pdf`

El archivo se obtuvo directamente desde Google Drive y se procesó en memoria.

Resultados de la extracción directa de texto:

- 218 páginas.
- 218 páginas con texto extraíble.
- 542.450 caracteres extraídos.

La exploración permitió identificar relaciones entre lotes, matrículas y torres:

| Inmueble | Matrícula inmobiliaria | Referencia                                                      |
| -------- | ---------------------- | --------------------------------------------------------------- |
| Lote 4   | 020-210868             | Torre 1. Asociación probable, pendiente de confirmación visual. |
| Lote 5   | 020-                   |
