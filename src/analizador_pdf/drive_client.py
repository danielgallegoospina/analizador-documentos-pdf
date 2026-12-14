from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Permisos de solo lectura sobre Google Drive.
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

# Directorio raíz del proyecto.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"
TOKEN_PATH = PROJECT_ROOT / "token.json"


def create_drive_service():
    """Autentica al usuario y devuelve el servicio de Google Drive."""
    credentials = None
    if not CREDENTIALS_PATH.is_file():
        raise FileNotFoundError(f"No se encontraron las credenciales: {CREDENTIALS_PATH}")
    if TOKEN_PATH.is_file():
        credentials = Credentials.from_authorized_user_file(str(TOKEN_PATH),SCOPES)
    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH),SCOPES)
            credentials = flow.run_local_server(port=0)
        TOKEN_PATH.write_text(credentials.to_json(),encoding="utf-8")
    return build("drive","v3",credentials=credentials)

def download_pdf_from_drive(service, file_id: str) -> bytes:
    """Descarga un PDF de Google Drive y devuelve su contenido en memoria."""
    pdf_bytes = service.files().get_media(fileId=file_id).execute()
    return pdf_bytes