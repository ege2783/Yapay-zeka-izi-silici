#!/usr/bin/env bash
# Unutsam mı unutulsam mı komutu: bu becerinin bulunduğu eklenti kökünden unutsam paketini çalıştırır.
KOK="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PYTHONPATH="$KOK${PYTHONPATH:+:$PYTHONPATH}" exec python3 -m unutsam "$@"
