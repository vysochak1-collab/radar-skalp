#!/bin/sh
# Випуск нової версії: збирає підписаний APK і кладе його в apk/ разом з описом, який читає додаток.
# Перед запуском: змініть versionCode і versionName в app/build.gradle.kts та опишіть зміни в ZMINY.md. Після: git add -A, commit, push.
set -e
cd "$(dirname "$0")"
[ -f kliuch.jks ] || { echo "Немає kliuch.jks: без нього оновлення не стане поверх"; exit 1; }
python3 navchannia/zapas.py app/src/main/assets/svichky.bin
${GRADLE:-./gradlew} :core:test :app:testDebugUnitTest :app:assembleRelease
v=$(sed -n 's/.*versionName = "\(.*\)".*/\1/p' app/build.gradle.kts)
mkdir -p apk; rm -f apk/*.apk; cp app/build/outputs/apk/release/app-release.apk "apk/Radar-Skalp-$v.apk"
python3 - "$v" <<'PY'
import hashlib, json, sys
v = sys.argv[1]; f = f"Radar-Skalp-{v}.apk"; b = open("apk/" + f, "rb").read()
json.dump({"version": v, "file": f, "size": len(b), "sha256": hashlib.sha256(b).hexdigest(), "notes": open("ZMINY.md", encoding="utf-8").read().strip()}, open("apk/versiia.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
PY
echo "Готово: apk/Radar-Skalp-$v.apk"
