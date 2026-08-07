import boto3
import os
import io
import zipfile

# Recurso de DynamoDB y cliente de S3. Región y recursos desde el entorno.
dynamodb = boto3.resource("dynamodb", region_name=os.environ["REGION"])
s3 = boto3.client("s3", region_name=os.environ["REGION"])

documents_bucket = os.environ["BUCKET_DOCUMENTS"]
documents_table = dynamodb.Table(os.environ["TABLE_FIA_DOCUMENTS"])

# Prefijo donde vive el corpus que indexa la base de conocimiento. Los
# archivos extraídos se depositan aquí para que entren en la indexación.
CORPUS_PREFIX = "input/"

# Extensiones que la base de conocimiento no admite y que no tiene sentido
# depositar en el corpus.
_SKIP_EXTENSIONS = (".zip",)


def process_zip_document(s3_key):
    """
    Descarga un ZIP de S3 y lo descomprime en memoria.

    NOTA DE RECONSTRUCCIÓN: el manejador solo fija la forma externa de la
    respuesta (result["status"], result["extracted_files"],
    result["folder_structure"] y len(extracted_files)). La estructura interna
    de extracted_files se ha reconstruido de forma coherente, no recuperada
    literalmente; el archivo original se perdió. Cada elemento es un dict con
    filename, content (bytes) y path.

    Retorna:
      {"status": "success", "extracted_files": [...],
       "folder_structure": <texto>, "message": ...}
      o {"status": "error", "message": ...}.
    """
    try:
        response = s3.get_object(Bucket=documents_bucket, Key=s3_key)
        zip_bytes = response["Body"].read()

        extracted_files = []
        folders = set()

        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    folders.add(info.filename.rstrip("/"))
                    continue

                filename = os.path.basename(info.filename)
                if not filename:
                    continue
                if filename.lower().endswith(_SKIP_EXTENSIONS):
                    continue

                content = zf.read(info.filename)
                folder = os.path.dirname(info.filename)
                if folder:
                    folders.add(folder)

                extracted_files.append({
                    "filename": filename,
                    "content": content,
                    "path": folder,
                })

        folder_structure = ", ".join(sorted(folders)) if folders else "(sin subcarpetas)"

        return {
            "status": "success",
            "extracted_files": extracted_files,
            "folder_structure": folder_structure,
            "message": f"{len(extracted_files)} archivo(s) extraído(s).",
        }

    except Exception as e:
        print(f"Error descomprimiendo {s3_key}: {e}")
        return {"status": "error", "message": str(e)}


def save_documents_and_metadata(company, extracted_files, user_name):
    """
    Guarda cada archivo extraído en S3 (bajo el prefijo del corpus) y registra
    su metadato en fia-documents.

    Los atributos que se escriben (company, s3_key, document_name, path_folder)
    son los que get_documents_by_company lee al listar los documentos de una
    empresa.

    Retorna {"status": "success"|"error", "message": ...}.
    """
    try:
        saved = 0
        for item in extracted_files:
            filename = item["filename"]
            content = item["content"]
            subpath = item.get("path", "")

            # Clave S3 dentro del corpus, conservando la subcarpeta si la había.
            parts = [CORPUS_PREFIX.rstrip("/"), company]
            if subpath:
                parts.append(subpath)
            parts.append(filename)
            s3_key = "/".join(p.strip("/") for p in parts if p)

            s3.put_object(Bucket=documents_bucket, Key=s3_key, Body=content)

            documents_table.put_item(
                Item={
                    "company": company,
                    "s3_key": s3_key,
                    "document_name": filename,
                    "path_folder": subpath,
                    "uploaded_by": user_name,
                }
            )
            saved += 1

        print(f"{saved} documento(s) guardado(s) para {company}.")
        return {
            "status": "success",
            "message": f"{saved} documento(s) guardado(s).",
        }

    except Exception as e:
        print(f"Error guardando documentos de {company}: {e}")
        return {"status": "error", "message": str(e)}
