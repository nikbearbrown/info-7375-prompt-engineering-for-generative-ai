# Daily backup job for the reminx database (Railway cron service backup-reminx).
# pg_dump must be the same major version as the server (PostgreSQL 18).
FROM postgres:18-alpine

RUN apk add --no-cache aws-cli

COPY backup.sh /usr/local/bin/backup.sh
RUN chmod +x /usr/local/bin/backup.sh

# Do not start a database server: run the job and exit.
ENTRYPOINT []
CMD ["/usr/local/bin/backup.sh", "backup"]
