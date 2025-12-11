import os
import subprocess
import uuid
from flask import Flask, request, send_file, jsonify
from flask_cors import CORS  # <- IMPORTANTE

app = Flask(__name__)
CORS(app)  # <- IMPORTANTE, permite que la página en GitHub haga requests

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

LIBREOFFICE_CMD = "soffice"  # o "libreoffice" según el servidor

def convertir_con_libreoffice(input_path, output_format):
    cmd = [
        LIBREOFFICE_CMD,
        "--headless",
        "--convert-to",
        output_format,
        "--outdir",
        OUTPUT_FOLDER,
        input_path,
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as e:
        print("Error en la conversión:", e)
        return None

    base_name = os.path.splitext(os.path.basename(input_path))[0]
    output_path = os.path.join(OUTPUT_FOLDER, f"{base_name}.{output_format}")
    if os.path.exists(output_path):
        return output_path
    return None

@app.route("/")
def home():
    return "OK"  # Para probar rápido que Render sí responde

@app.route("/convert", methods=["POST"])
def convert():
    file = request.files.get("file")
    target = request.form.get("target_format")

    if not file or file.filename == "":
        return jsonify({"error": "No se envió ningún archivo."}), 400

    filename = file.filename
    ext = os.path.splitext(filename)[1].lower()

    if target == "pdf" and ext not in [".doc", ".docx"]:
        return jsonify({"error": "Para convertir a PDF, sube un archivo .doc o .docx."}), 400

    if target == "docx" and ext not in [".pdf"]:
        return jsonify({"error": "Para convertir a Word, sube un archivo .pdf."}), 400

    unique_id = uuid.uuid4().hex
    new_filename = f"{unique_id}{ext}"
    input_path = os.path.join(UPLOAD_FOLDER, new_filename)
    file.save(input_path)

    output_format = "pdf" if target == "pdf" else "docx"
    output_path = convertir_con_libreoffice(input_path, output_format)

    if not output_path:
        return jsonify({"error": "Ocurrió un error en la conversión."}), 500

    return send_file(
        output_path,
        as_attachment=True,
        download_name=os.path.basename(output_path),
    )

if __name__ == "__main__":
    # MUY IMPORTANTE para Render:
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)
