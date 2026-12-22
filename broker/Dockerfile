FROM eclipse-mosquitto:2

# Config is baked into the image (not bind-mounted) so file ownership and
# permissions are correct whatever drive the project lives on.
COPY mosquitto.conf /mosquitto/config/mosquitto.conf
COPY acl /mosquitto/config/acl
COPY entrypoint.sh /entrypoint.sh
COPY healthcheck.sh /healthcheck.sh
RUN chmod 0700 /mosquitto/config/acl \
 && chown mosquitto:mosquitto /mosquitto/config/acl \
 && chmod 0755 /entrypoint.sh /healthcheck.sh

EXPOSE 1883
ENTRYPOINT ["/entrypoint.sh"]
