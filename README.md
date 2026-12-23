# Analizador de documentos PDF

## 1. Propósito

Proyecto Python para procesar documentos PDF mediante OCR y obtener una transcripción textual reconstruida.

El objetivo de esta etapa es disponer de una base reutilizable que permita:

1. Recibir un PDF desde el equipo local o Google Drive.
2. Leer sus páginas y obtener su contenido textual.
3. Aplicar OCR cuando sea necesario.
4. Reconstruir los fragmentos reconocidos en líneas, bloques y páginas.
5. Exportar el resultado a un archivo TXT.
6. Aplicar una limpieza conservadora de caracteres corruptos sobre la transcripción.

El resultado de esta etapa es texto reconstruido y limpio. La identificación de campos, la interpretación del contenido y la extracción de datos específicos pertenecen a etapas posteriores.

## 2. Alcance actual

### Incluido

- Lectura y procesamiento de documentos PDF.
- Reconocimiento de texto mediante PaddleOCR.
- Extracción de texto nativo y tratamiento de fragmentos OCR.
- Conservación de la información de página, geometría y procedencia disponible.
- Reconstrucción del orden textual en líneas y bloques.
- Exportación de la reconstrucción a TXT.
- Limpieza conservadora de caracteres inequívocamente corruptos.
- Cliente reutilizable para descargar documentos desde Google Drive.
- Pruebas automatizadas mediante `unittest`.

### Excluido

- Interpretación semántica de documentos.
- Detección y asociación de matrículas inmobiliarias.
- Identificación de torres, apartamentos u otros campos específicos.
- Resultados OCR, transcripciones, checkpoints y datos reales de documentos.
- Credenciales y tokens de autenticación.

El proyecto no debe asumir que el texto reconocido es correcto en todos los casos. La reconstrucción organiza el contenido disponible, pero no garantiza por sí sola la precisión del OCR.

## 3. Arquitectura

Código principal: `src/analizador_pdf/`

| Módulo                      | Responsabilidad                                                            |
| --------------------------- | -------------------------------------------------------------------------- |
| `pdf_reader.py`             | Abrir PDF, consultar páginas, extraer texto nativo y renderizar páginas.   |
| `ocr.py`                    | Ejecutar el reconocimiento OCR sobre imágenes.                             |
| `analyzer.py`               | Coordinar el procesamiento de páginas y combinar los resultados obtenidos. |
| `extractor.py`              | Proporcionar operaciones de organización y reconstrucción de fragmentos.   |
| `table_layout.py`           | Calcular límites y asignar fragmentos a filas y columnas.                  |
| `document_reconstructor.py` | Agrupar fragmentos en líneas, bloques y páginas.                           |
| `document_exporter.py`      | Exportar la reconstrucción textual a TXT.                                  |
| `application.py`            | Punto de entrada y coordinación de la aplicación.                          |
| `drive_client.py`           | Autenticar contra Google Drive y descargar archivos PDF.                   |

### Limpieza de texto

` scripts/clean_corrupted_characters.py`

Herramienta auxiliar que trabaja sobre una transcripción TXT ya generada. Su objetivo es retirar caracteres inequívocamente corruptos o inválidos, conservando el contenido legítimo.

No vuelve a ejecutar OCR, no interpreta palabras y no debe corregir nombres, matrículas o números por conjetura.

La transcripción original debe permanecer intacta. La limpieza produce un archivo independiente.

## 4. Requisitos

- Python 3.11 recomendado. Es la versión utilizada en las validaciones actuales.
- Compatibilidad declarada desde Python 3.10 en `pyproject.toml`.
- pip.

Las dependencias se declaran en `pyproject.toml`. Entre las tecnologías utilizadas se encuentran:

- PyMuPDF para lectura y renderizado de PDF.
- PaddleOCR y PaddlePaddle para reconocimiento de texto.
- OpenCV y NumPy para operaciones sobre imágenes.
- Google API Client y Google Auth para integración con Drive.

Restricciones relevantes de las dependencias:

- `paddleocr>=3.8.0`
- `paddlepaddle>=3.2.0,<3.3.0`
- `numpy>=2.3.5`
- `opencv-contrib-python>=4.10.0.84,<5`
- `pymupdf>=2.2`
- `google-api-python-client>=2.204.1`
- `google-auth>=2.63.6`
- `google-auth-oauthlib>=1.5.0`

La restricción de PaddlePaddle evita la rama 3.3.x, que presentó un error durante la inferencia OCR en CPU. La versión validada para el proyecto es PaddlePaddle 3.2.0.

No es necesario instalar manualmente cada dependencia si el proyecto está correctamente configurado: la instalación editable debe resolverlas desde `pyproject.toml`.

## 5. Instalación

Clonar el repositorio y entrar en su directorio:

```powershell
git clone <URL_DEL_REPOSITORIO>
cd analizador-documentos-pdf
```

Crear un entorno virtual:

```powershell
python -m venv .venv
```

Activarlo en Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea la activación por la política de ejecución, se puede habilitar únicamente para la sesión actual:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

Instalar el proyecto y sus dependencias:

```powershell
python -m pip install --upgrade pip
python -m pip install -e .
```

Comprobar que las dependencias estén correctamente instaladas:

```powershell
python -m pip check
```

## 6. Ejecución

### Aplicación

El punto de entrada de la aplicación es `application.py`.

Consultar los argumentos disponibles:

```powershell
python -m analizador_pdf.application --help
```

Los argumentos concretos para procesar un PDF deben corresponder a la ayuda de la versión vigente de `application.py`. No se deben asumir nombres de parámetros ni rutas que no estén implementados.

### Limpieza de una transcripción

El limpiador se encuentra en:

```text
scripts/clean_corrupted_characters.py
```

Trabaja sobre una transcripción TXT previamente generada y produce una versión limpia independiente.

La ruta de entrada, la ruta de salida y la forma exacta de invocación deben comprobarse en la versión vigente del script antes de ejecutarlo. No se deben copiar al repositorio los TXT ni los resultados reales utilizados durante el desarrollo.

## 7. Google Drive

`drive_client.py` se conserva como componente reutilizable, aunque la aplicación también pueda trabajar con PDF locales.

La autenticación utiliza OAuth y requiere una configuración propia de cada desarrollador.

Para configurar la conexión:

1. Crear o utilizar un proyecto en Google Cloud.
2. Habilitar Google Drive API.
3. Configurar OAuth para una aplicación de escritorio.
4. Descargar el archivo de credenciales OAuth.
5. Colocar el archivo `credentials.json` en la raíz del proyecto.

El cliente utiliza los siguientes archivos:

```text
credentials.json
token.json
```

`credentials.json` contiene la configuración de la aplicación OAuth. `token.json` se genera durante el proceso de autenticación y contiene los datos de autorización del usuario.

**Ninguno de estos archivos debe incluirse en Git.** Cada desarrollador debe configurar sus propias credenciales. El token no debe copiarse ni compartirse.

El cliente utiliza permisos de solo lectura sobre Google Drive.

## 8. Pruebas

El proyecto utiliza la biblioteca estándar `unittest`.

Ejecutar toda la suite:

```powershell
python -m unittest discover -v
```

Ejecutar una prueba específica:

```powershell
python -m unittest tests.test_analyzer -v
```

La suite completa cuenta con **150 pruebas automatizadas**, todas aprobadas en la validación del 22/12/2026 con PaddlePaddle 3.2.0.

Las pruebas cubren las responsabilidades de lectura de PDF, OCR, análisis, reconstrucción, exportación, aplicación y utilidades auxiliares que forman parte del alcance.

Las pruebas no deben depender de documentos reales, tokens OAuth ni resultados locales de ejecución.

## 9. Estructura del repositorio

```text
analizador-documentos-pdf/
│
├── src/
│   └── analizador_pdf/
│       ├── __init__.py
│       ├── application.py
│       ├── analyzer.py
│       ├── pdf_reader.py
│       ├── ocr.py
│       ├── extractor.py
│       ├── table_layout.py
│       ├── document_reconstructor.py
│       ├── document_exporter.py
│       └── drive_client.py
│
├── scripts/
│   └── clean_corrupted_characters.py
│
├── tests/
│   └── ...
│
├── .gitignore
├── pyproject.toml
└── README.md
```

La estructura muestra los componentes previstos para la entrega. Los archivos de pruebas se mantienen dentro de `tests/` y deben corresponder exclusivamente a módulos incluidos.

## 10. Archivos que no deben versionarse

No incluir en el repositorio:

- `.venv/`
- `outputs/`
- `*.egg-info/`
- `credentials.json`
- `token.json`
- `token_expirado.json`
- JSON con resultados OCR o información de documentos reales.
- Transcripciones y checkpoints generados durante el procesamiento.

Los archivos de muestra utilizados por las pruebas sí pueden versionarse cuando sean datos de prueba apropiados y no contengan información documental privada.

## 11. Estado del proyecto y continuidad

### Objetivo alcanzado

Se ha implementado y probado el procesamiento OCR de documentos PDF, la organización de fragmentos y la generación de resultados textuales.

La ejecución real del procesamiento reanudable de BALCONES completó 135 páginas, produjo 5.657 fragmentos y terminó sin errores de página. Los resultados de esa ejecución son datos locales y no forman parte de la entrega.

La suite completa ejecutó 150 pruebas automatizadas, todas aprobadas en la validación del 22/12/2026.

### Trabajo pendiente

- Verificar la fidelidad del texto reconstruido frente a distintos PDF originales.
- Evaluar la limpieza conservadora sobre transcripciones reales.
- Revisar los casos en los que el OCR confunde caracteres o altera la lectura.
- Continuar mejorando la reconstrucción sin perder fragmentos ni mezclar páginas o documentos.
- Preparar la base para que otros desarrollos puedan consumir el texto limpio.

### Regla para continuar el desarrollo

Antes de agregar funcionalidades, identificar la responsabilidad del módulo correspondiente y comprobar sus dependencias y pruebas.

No introducir interpretación semántica ni extracción de campos específicos dentro del flujo común de lectura, OCR y reconstrucción.

El siguiente desarrollo debe partir del texto limpio generado por esta base y construir sobre él las funcionalidades específicas que necesite cada caso de uso.
