# Pasa la clave del OTA a espota sin escribirla en platformio.ini (que si se sube a git):
# la lee de OTA_PASSWORD en src/secrets.cpp, que esta en .gitignore.
import os
import re

Import("env")  # noqa: F821 (lo define PlatformIO)

secrets = os.path.join(env.subst("$PROJECT_DIR"), "src", "secrets.cpp")  # noqa: F821
password = None
if os.path.exists(secrets):
    with open(secrets, encoding="utf-8") as f:
        m = re.search(r'OTA_PASSWORD\s*=\s*"([^"]*)"', f.read())
        if m:
            password = m.group(1)

if password:
    env.Append(UPLOAD_FLAGS=["--auth=" + password])  # noqa: F821
else:
    print("ota_auth.py: falta OTA_PASSWORD en src/secrets.cpp; la subida por WiFi va a fallar")
