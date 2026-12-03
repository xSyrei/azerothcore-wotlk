#!/usr/bin/env bash
# Makes invite links for new testers, run as root on the server from the repository folder:
#   bash modules/mod-titan/invite.sh            one link
#   bash modules/mod-titan/invite.sh 5 "Discord testers"     five links, with a note to find them by later
#   bash modules/mod-titan/invite.sh list       every link: who used it, which are still open
# Each link makes one account (name, email and password of the player's choice) and lasts 14 days.
set -u

db() { docker exec -i ac-database sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -N acore_auth 2>/dev/null'; }
site="${INVITE_SITE:-https://projectemberforge.com}"

if [ "${1:-}" = "list" ]; then
    echo "SELECT i.code, IF(i.used_by IS NULL, IF(i.expires_at > UNIX_TIMESTAMP(), 'open', 'expired'),
        CONCAT('used by ', IFNULL(a.username, '?'))), FROM_UNIXTIME(i.created_at, '%Y-%m-%d'), i.note
        FROM titan_invite i LEFT JOIN account a ON a.id = i.used_by ORDER BY i.created_at;" | db | column -t -s $'\t'
    exit 0
fi

count="${1:-1}"
note="${2:-}"
if ! [[ "$count" =~ ^[0-9]+$ ]] || [ "$count" -lt 1 ] || [ "$count" -gt 50 ]; then
    echo "FAILED: the count must be 1 to 50."
    exit 1
fi
note=$(printf '%s' "$note" | tr -cd 'A-Za-z0-9 ._-' | cut -c1-64)
for _ in $(seq "$count"); do
    code=$(tr -dc 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789' < /dev/urandom | head -c 20)
    echo "INSERT INTO titan_invite (code, note, created_at, expires_at)
        VALUES ('$code', '$note', UNIX_TIMESTAMP(), UNIX_TIMESTAMP() + 14 * 86400);" | db
    if [ -n "$(echo "SELECT code FROM titan_invite WHERE code='$code';" | db)" ]; then
        echo "$site/register?invite=$code"
    else
        echo "FAILED: could not save an invite. Is the server running, and was it updated (titan_accounts.sql)?"
        exit 1
    fi
done
echo "Each link makes one account and lasts 14 days."
