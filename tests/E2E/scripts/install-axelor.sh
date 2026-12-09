#!/usr/bin/env bash
# Local development environment only. Never uses testRigor credentials.
set -euo pipefail
repo=$(cd "$(dirname "$0")/../../.." && pwd -P)
project=${AXELOR_E2E_PROJECT:-axelor-e2e-local}
[[ $project =~ ^axelor-e2e-[a-z0-9][a-z0-9-]*$ ]] || {
  echo 'Use a dedicated project name beginning axelor-e2e-.' >&2; exit 1;
}
runtime="$repo/build/e2e-runtime"
if [[ $project != axelor-e2e-local ]]; then
  runtime="$repo/build/e2e-runtime-$project"
fi
webapp="$runtime/open-suite-webapp"
webapp_revision=dc50bc5a5c4006c607579bafa18c48564a951d6e
source_revision=$(git -C "$repo" rev-parse --verify --end-of-options "${AXELOR_E2E_SOURCE_REV:-HEAD}^{commit}")
requested_port=${AXELOR_E2E_PORT:-18080}
[[ $requested_port =~ ^[0-9]{4,5}$ ]] &&
  (( 10#$requested_port >= 1024 && 10#$requested_port <= 65535 )) || {
    echo 'AXELOR_E2E_PORT must be between 1024 and 65535.' >&2; exit 1;
  }
action=${1:-install}
mkdir -p "$runtime"
command -v docker >/dev/null
command -v git >/dev/null
compose() {
  # Git Bash must not rewrite Linux container paths in Docker arguments.
  MSYS_NO_PATHCONV=1 docker compose --project-name "$project" \
    --env-file "$(native_path "$runtime/local.env")" \
    -f "$(native_path "$repo/tests/E2E/compose.yaml")" "$@"
}
native_path() {
  if command -v cygpath >/dev/null; then cygpath -m "$1"; else printf '%s\n' "$1"; fi
}
prepare() {
  if [[ ! -d "$webapp/.git" ]]; then
    git -c core.autocrlf=false clone --no-checkout https://github.com/axelor/open-suite-webapp.git "$webapp"
    git -C "$webapp" checkout --detach "$webapp_revision"
  fi
  [[ $(git -C "$webapp" rev-parse HEAD) == "$webapp_revision" ]] || {
    echo 'Existing webapp revision differs; use a separate runtime directory.' >&2; exit 1;
  }
  # A pre-existing Windows clone may have CRLF in the Linux Gradle launcher.
  sed -i 's/\r$//' "$webapp/gradlew"
  if [[ -f "$runtime/source.sha" ]]; then
    [[ $(cat "$runtime/source.sha") == "$source_revision" ]] || {
      echo 'Runtime contains a different AOS revision; preserve it and use a separate checkout.' >&2; exit 1;
    }
  else
    # Export tracked source only: no credentials, untracked files or nested runtime.
    if [[ -d "$webapp/modules/axelor-open-suite" ]] &&
      [[ -n $(find "$webapp/modules/axelor-open-suite" -mindepth 1 -maxdepth 1 -print -quit) ]]; then
      echo 'Unmarked source directory is populated; preserve it and choose a fresh project.' >&2
      exit 1
    fi
    mkdir -p "$webapp/modules/axelor-open-suite"
    git -C "$repo" archive --format=tar "$source_revision" > "$runtime/aos-source.tar"
    tar -xf "$runtime/aos-source.tar" -C "$webapp/modules/axelor-open-suite"
    printf '%s\n' "$source_revision" > "$runtime/source.sha"
  fi
  if [[ ! -f "$runtime/local.env" ]]; then
    umask 077
    password=$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')
    {
      printf 'AXELOR_E2E_DB_PASSWORD=%s\n' "$password"
      printf 'AXELOR_E2E_PORT=%s\n' "$requested_port"
      printf 'AXELOR_E2E_SOURCE_REV=%s\n' "$source_revision"
      printf 'AXELOR_E2E_WEBAPP=%s\n' "$(native_path "$webapp")"
      printf 'AXELOR_E2E_CONFIG=%s\n' "$(native_path "$runtime/axelor-config.properties")"
    } > "$runtime/local.env"
  fi
  if [[ -n ${AXELOR_E2E_PORT:-} ]] &&
    [[ $(sed -n 's/^AXELOR_E2E_PORT=//p' "$runtime/local.env") != "$requested_port" ]]; then
    echo 'Existing runtime uses another port; preserve it and choose a new project.' >&2; exit 1;
  fi
  if ! grep -q '^AXELOR_E2E_SOURCE_REV=' "$runtime/local.env"; then
    printf 'AXELOR_E2E_SOURCE_REV=%s\n' "$source_revision" >> "$runtime/local.env"
  fi
  if [[ ! -f "$runtime/axelor-config.properties" ]]; then
    cat > "$runtime/axelor-config.properties" <<'CONFIG'
db.default.url = jdbc:postgresql://db:5432/axelor
db.default.user = axelor
db.default.ddl = update
application.locale = en
application.mode = dev
data.import.demo-data = false
data.upload.dir = /data/attachments
data.upload.temp-dir = /data/temp
CONFIG
  fi
}
ready() {
  # The Gradle run task prints its context path. Check that exact path, not /health.
  local path=${AXELOR_E2E_CONTEXT_PATH:-/axelor-erp/}
  local port
  port=$(sed -n 's/^AXELOR_E2E_PORT=//p' "$runtime/local.env")
  curl --fail --silent --location "http://127.0.0.1:$port$path" >/dev/null
}
case "$action" in
  install|start)
    prepare
    compose run --rm --no-deps seed
    compose up -d --wait db
    compose exec -T db psql -U axelor -d axelor -v ON_ERROR_STOP=1 \
      -c 'CREATE EXTENSION IF NOT EXISTS unaccent'
    compose up -d app
    echo 'Source build started. Inspect logs, then run status and ready.'
    ;;
  status) compose ps ;;
  logs) compose logs --tail=100 app ;;
  ready) ready ;;
  restart) compose restart app ;;
  stop) compose stop ;;
  reset)
    echo 'Reset removes only this Compose project database and attachment volumes.' >&2
    echo 'Credentials, source export and Gradle cache are preserved.' >&2
    [[ ${AXELOR_E2E_CONFIRM_RESET:-} == "$project" ]] || {
      echo "Set AXELOR_E2E_CONFIRM_RESET=$project to confirm." >&2; exit 1;
    }
    compose down
    docker volume rm "${project}_database" "${project}_attachments"
    bash "$0" install
    ;;
  *) echo 'Usage: install-axelor.sh {install|start|status|logs|ready|restart|stop|reset}' >&2; exit 2 ;;
esac
