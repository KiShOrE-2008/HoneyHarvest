#!/bin/sh
# Healthy = the observer user can log in and read one $SYS message.
mosquitto_sub -h 127.0.0.1 -p 1883 -u observer -P "$MQTT_PW_OBSERVER" \
    -t '$SYS/broker/uptime' -C 1 -W 5 > /dev/null
