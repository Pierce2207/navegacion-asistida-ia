# Prueba de Huawei Cloud MaaS (modelos de lenguaje) para MURDOCK 2.0.
#
# Qué prueba:
#   1. Qué modelos tiene habilitados la cuenta.
#   2. Una respuesta corta en español y cuánto tarda.
#   3. Uso de herramientas: "llévame a la Plaza de Armas" debe devolver una llamada a iniciar_ruta.
#   4. (opcional) Visión: describir una foto, si el modelo acepta imágenes.
#
# Uso (PowerShell, desde la raíz del repo):
#   python huawei\prueba_maas.py
#   python huawei\prueba_maas.py --modelo <id> --imagen ruta\foto.jpg
#
# La clave va en huawei\.env (está en .gitignore). Ver huawei\README.md.
import argparse, base64, json, os, sys, time
import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE_DEF = "https://api-ap-southeast-1.modelarts-maas.com/openai/v1"


def cargar_env():
    ruta = os.path.join(AQUI, ".env")
    if os.path.exists(ruta):
        for linea in open(ruta, encoding="utf-8"):
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                k, v = linea.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


def post(base, clave, cuerpo, timeout=60):
    t0 = time.time()
    r = requests.post(base + "/chat/completions", json=cuerpo, timeout=timeout,
                      headers={"Authorization": "Bearer " + clave, "Content-Type": "application/json"})
    dt = time.time() - t0
    if r.status_code != 200:
        raise RuntimeError("HTTP %d: %s" % (r.status_code, r.text[:300]))
    return r.json(), dt


HERRAMIENTAS = [
    {"type": "function", "function": {
        "name": "iniciar_ruta", "description": "Inicia la guía a pie hacia un lugar.",
        "parameters": {"type": "object", "properties": {"destino": {"type": "string"}}, "required": ["destino"]}}},
    {"type": "function", "function": {
        "name": "peligros_cerca", "description": "Lista los peligros reportados cerca del usuario.",
        "parameters": {"type": "object", "properties": {"radio_m": {"type": "number"}}}}},
    {"type": "function", "function": {
        "name": "llamar_contacto", "description": "Avisa o llama a un contacto de emergencia.",
        "parameters": {"type": "object", "properties": {"motivo": {"type": "string"}}, "required": ["motivo"]}}},
]
SISTEMA = ("Eres MURDOCK, el asistente de una persona ciega que camina por Lima. Responde en español, "
           "en una o dos frases cortas. Usa las herramientas cuando corresponda.")


def main():
    cargar_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", default=os.environ.get("HUAWEI_MAAS_MODEL"))
    ap.add_argument("--imagen")
    a = ap.parse_args()
    clave = os.environ.get("HUAWEI_MAAS_API_KEY")
    base = os.environ.get("HUAWEI_MAAS_BASE_URL", BASE_DEF).rstrip("/")
    if not clave:
        sys.exit("Falta HUAWEI_MAAS_API_KEY en huawei\\.env (ver huawei\\README.md).")
    print("Endpoint:", base)

    # 1. modelos
    try:
        r = requests.get(base + "/models", headers={"Authorization": "Bearer " + clave}, timeout=30)
        ids = [m.get("id") for m in r.json().get("data", [])] if r.status_code == 200 else []
        print("1. Modelos habilitados:", ids or "(no se pudo listar: HTTP %d)" % r.status_code)
    except Exception as e:
        ids = []
        print("1. No se pudo listar modelos:", e)
    modelo = a.modelo or (ids[0] if ids else None)
    if not modelo:
        sys.exit("Indica el modelo con --modelo <id> (lo ves en la consola de MaaS).")
    print("   Usando:", modelo)

    resultados = []
    # 2. respuesta simple
    try:
        j, dt = post(base, clave, {"model": modelo, "max_tokens": 120, "messages": [
            {"role": "system", "content": SISTEMA},
            {"role": "user", "content": "Hay un poste a dos metros a mi izquierda y un hueco al frente. ¿Qué hago?"}]})
        txt = j["choices"][0]["message"].get("content")
        print("2. Español (%.2f s): %s" % (dt, txt))
        resultados.append(("respuesta en español", True, dt))
    except Exception as e:
        print("2. Falló:", e); resultados.append(("respuesta en español", False, 0))

    # 3. herramientas
    try:
        j, dt = post(base, clave, {"model": modelo, "max_tokens": 200, "tools": HERRAMIENTAS, "messages": [
            {"role": "system", "content": SISTEMA},
            {"role": "user", "content": "Llévame a la Plaza de Armas de Lima"}]})
        llamadas = j["choices"][0]["message"].get("tool_calls") or []
        desc = [(c["function"]["name"], c["function"]["arguments"]) for c in llamadas]
        ok = any(n == "iniciar_ruta" for n, _ in desc)
        print("3. Herramientas (%.2f s): %s" % (dt, desc or j["choices"][0]["message"].get("content")))
        resultados.append(("uso de herramientas", ok, dt))
    except Exception as e:
        print("3. Falló:", e); resultados.append(("uso de herramientas", False, 0))

    # 4. visión (opcional)
    if a.imagen:
        try:
            b64 = base64.b64encode(open(a.imagen, "rb").read()).decode()
            j, dt = post(base, clave, {"model": modelo, "max_tokens": 150, "messages": [
                {"role": "system", "content": SISTEMA},
                {"role": "user", "content": [
                    {"type": "text", "text": "Describe los obstáculos de esta vereda para alguien que no ve."},
                    {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}}]}]})
            print("4. Visión (%.2f s): %s" % (dt, j["choices"][0]["message"].get("content")))
            resultados.append(("visión", True, dt))
        except Exception as e:
            print("4. Visión falló (puede que el modelo no acepte imágenes):", e)
            resultados.append(("visión", False, 0))

    print("\nResumen")
    for nombre, ok, dt in resultados:
        print("  %-22s %s  %.2f s" % (nombre, "OK " if ok else "NO ", dt))


if __name__ == "__main__":
    main()
