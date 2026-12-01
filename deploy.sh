#!/usr/bin/env bash
set -euo pipefail

project=demin-task-manager
server=192.168.1.11
source_dir=$(cd -- "$(dirname -- "$0")" && pwd -P)
target="$HOME/projects/$project"

command -v newproject >/dev/null
docker compose version
newproject "$project"
[[ -d "$target" && ! -L "$target" && -f "$target/.env" && ! -L "$target/.env" ]]
cd "$target"
[[ "$(pwd -P)" == "$target" ]]

port_from_env() {
    local value
    value=$(tr -d '\r' < .env | sed -n "s/^$1=\([0-9][0-9]*\)$/\1/p")
    [[ "$value" =~ ^[0-9]{1,5}$ ]] || return 1
    (( 10#$value >= 1024 && 10#$value <= 65535 && 10#$value != 20470 )) || return 1
    printf '%d' "$((10#$value))"
}

port1=$(port_from_env PORT1) || { echo "Invalid PORT1 in .env" >&2; exit 1; }

if [[ "$source_dir" != "$target" ]]; then
    cp -R -- "$source_dir/task_manager" "$source_dir/tasks" "$source_dir/users" "$source_dir/templates" "$source_dir/static" "$source_dir/manage.py" "$source_dir/requirements.txt" "$source_dir/Dockerfile" \
        "$source_dir/compose.yaml" "$source_dir/.dockerignore" \
        "$source_dir/.gitignore" "$source_dir/README.md" "$0" .
fi
umask 077
set_env() {
    local key=$1 value=$2 temp
    temp=$(mktemp .env.XXXXXX)
    awk -v key="$key" 'index($0, key "=") != 1' .env > "$temp"
    printf '%s=%s\n' "$key" "$value" >> "$temp"
    mv -f -- "$temp" .env
}


if ! grep -Eq '^DJANGO_SECRET_KEY=.+$' .env; then
    if grep -q '^DJANGO_SECRET_KEY=' .env; then
        echo 'Fill DJANGO_SECRET_KEY in .env before retrying.' >&2
        exit 1
    fi
    secret=$(openssl rand -hex 32)
    set_env DJANGO_SECRET_KEY "$secret"
fi
set_env APP_BIND_IP 0.0.0.0
set_env APP_PORT "$port1"
set_env DJANGO_DEBUG False
set_env DJANGO_USE_HTTPS False
set_env DJANGO_ALLOWED_HOSTS "$server,localhost,127.0.0.1"
set_env DJANGO_CSRF_TRUSTED_ORIGINS "http://$server:$port1"
unset DJANGO_SECRET_KEY DJANGO_DEBUG DJANGO_ALLOWED_HOSTS
unset DJANGO_CSRF_TRUSTED_ORIGINS DJANGO_USE_HTTPS
export APP_BIND_IP=0.0.0.0 APP_PORT="$port1"

compose=(docker compose --env-file .env -f compose.yaml -p "$project")
"${compose[@]}" config --quiet
"${compose[@]}" up -d --build --wait
"${compose[@]}" ps
printf 'http://%s:%s/\n' "$server" "$port1"
printf 'Admin: http://%s:%s/admin/\n' "$server" "$port1"
if [[ "${1:-}" == "--admin" ]]; then
    "${compose[@]}" exec web python manage.py createsuperuser
fi
