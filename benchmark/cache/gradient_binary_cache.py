# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

GRADIENT_URL = "http://server"


def wait_until_cache_accepts_uploads() -> None:
    server.wait_for_unit("gradient-server.service")
    server.wait_for_open_port(80)


def log_in_as_admin() -> str:
    login = {"loginname": "admin", "password": "admin_password"}
    return str(call_api_from_vm(f"{GRADIENT_URL}/api/v1/auth/basic/login", "POST", login)["message"])


def get_upload_command() -> str:
    token = shlex.quote(log_in_as_admin())
    return f"env GRADIENT_SERVER={GRADIENT_URL} GRADIENT_TOKEN={token} gradient cache upload main"


def restart_cache_and_database() -> None:
    server.succeed("systemctl restart postgresql.service gradient-server.service")


def get_binary_cache_url() -> str:
    return f"{GRADIENT_URL}/cache/main"


def nix_signing_public_key() -> str:
    return str(call_api_from_vm(f"{GRADIENT_URL}/api/v1/caches/main/public-key")["message"])


def configure_cache_retention() -> None:
    pass


def delete_unused_cache_packages(used_packages: list[str]) -> None:
    last_run = "SELECT last_started_at, last_finished_at IS NOT NULL FROM fleet_pass_run WHERE pass = 15"
    query = f"runuser -u postgres -- psql --tuples-only --no-align gradient --command {shlex.quote(last_run)}"

    def read_last_run() -> list[str]:
        return str(server.succeed(query)).strip().split("|")

    previous_start = read_last_run()[0]
    headers = {"Authorization": f"Bearer {log_in_as_admin()}"}
    call_api_from_vm(f"{GRADIENT_URL}/api/v1/admin/maintenance/gc", "POST", headers=headers)
    wait_for_condition(lambda: (run := read_last_run())[0] != previous_start and run[1] == "t")
