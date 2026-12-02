#!/usr/bin/env bash
set -euo pipefail
umask 077

root=/srv/hero-remote/deploy
export DOCKER_HOST="unix:///run/user/$(id -u)/hero-remote-docker.sock"
mountpoint -q /srv/hero-remote

case "${SSH_ORIGINAL_COMMAND:-}" in
    probe)
        docker info --format '{{.DockerRootDir}}'
        exit 0
        ;;
    deploy) ;;
    *) exit 1 ;;
esac

exec 9>"$root/deploy.lock"
flock -x 9

incoming=$(mktemp -d "$root/incoming.XXXXXXXX")
trap 'rm -rf -- "$incoming"' EXIT
files=(revision image.tar.gz jev_key deepseek_key smtp_username smtp_password
    compose.yaml compose.ai.yaml compose.accounts.yaml compose.deploy.yaml)
tar --extract --file=- --directory "$incoming" --no-same-owner --no-same-permissions -- "${files[@]}"

for file in "${files[@]}"; do
    [[ -f "$incoming/$file" && ! -L "$incoming/$file" && -s "$incoming/$file" ]]
done

revision=$(<"$incoming/revision")
[[ "$revision" =~ ^[0-9a-f]{40}$ ]]
chmod 0644 "$incoming/jev_key" "$incoming/deepseek_key" "$incoming/smtp_password"
docker load --input "$incoming/image.tar.gz"
docker image inspect "hero-remote:$revision" "hero-remote-jev-tunnel:$revision" >/dev/null
rm -- "$incoming/image.tar.gz"

apply_release() {
    local directory=$1
    export HERO_REMOTE_RELEASE
    HERO_REMOTE_RELEASE=$(<"$directory/revision")
    export HERO_REMOTE_JEV_SECRET="$directory/jev_key"
    export HERO_REMOTE_DEEPSEEK_SECRET="$directory/deepseek_key"
    export HERO_REMOTE_POSTGRES_SECRET="$root/secrets/postgres"
    export HERO_REMOTE_ADMIN_SECRET="$root/secrets/admin"
    export HERO_REMOTE_ACCOUNT_SECRET="$root/secrets/account"
    export HERO_REMOTE_SILERO_FILE="$root/voices/v5_6_ru.pt"
    export HERO_REMOTE_JEV_TUNNEL_DIR="$root/jev-tunnel"
    export HERO_REMOTE_SMTP_HOST=smtp.timeweb.ru HERO_REMOTE_SMTP_PORT=587
    export HERO_REMOTE_SMTP_USERNAME HERO_REMOTE_SMTP_FROM
    HERO_REMOTE_SMTP_USERNAME=$(<"$directory/smtp_username")
    HERO_REMOTE_SMTP_FROM=$HERO_REMOTE_SMTP_USERNAME
    export HERO_REMOTE_SMTP_SECRET="$directory/smtp_password"
    local compose=(docker compose --project-name hero-remote --env-file "$root/runtime.env"
        -f "$directory/compose.yaml" -f "$directory/compose.ai.yaml"
        -f "$directory/compose.accounts.yaml" -f "$directory/compose.deploy.yaml")
    "${compose[@]}" config --quiet &&
        "${compose[@]}" up --detach --no-build --wait --wait-timeout 120 &&
        curl --fail --silent --show-error --max-time 10 http://127.0.0.1:8876/api/view |
        python3 -c 'import json, sys; view = json.load(sys.stdin); sys.exit(not (view.get("godot") and view.get("neural_speech")))'
}

release="$root/releases/$revision-$(basename "$incoming")"
mv -- "$incoming" "$release"
if ! apply_release "$release"; then
    printf 'Release %s failed verification.\n' "$revision" >&2
    if [[ -L "$root/current" ]]; then
        apply_release "$root/current" || printf 'Previous release also failed verification.\n' >&2
    fi
    exit 1
fi
ln -s "$release" "$release/current-link"
mv -Tf -- "$release/current-link" "$root/current"
printf 'Deployed %s\n' "$revision"
