#!/bin/sh
# Builds the Mosquitto password file from MQTT_PW_<USER> environment variables,
# e.g. MQTT_PW_SOIL_01=secret  ->  user "soil_01".
set -eu

PW=/mosquitto/config/passwd
rm -f "$PW"
touch "$PW"
chmod 0700 "$PW"

count=0
for kv in $(env | grep '^MQTT_PW_' | cut -d= -f1); do
    user=$(echo "${kv#MQTT_PW_}" | tr 'A-Z' 'a-z')
    eval "pass=\${$kv}"
    if [ -z "$pass" ]; then
        echo "entrypoint: $kv is empty, refusing to start" >&2
        exit 1
    fi
    mosquitto_passwd -b "$PW" "$user" "$pass"
    count=$((count + 1))
done

if [ "$count" -eq 0 ]; then
    echo "entrypoint: no MQTT_PW_* variables set, refusing to start" >&2
    exit 1
fi
echo "entrypoint: created $count broker users"

chown -R mosquitto:mosquitto "$PW" /mosquitto/data /mosquitto/log
exec /usr/sbin/mosquitto -c /mosquitto/config/mosquitto.conf
