"""Operator CLI: `opensite-admin --help`. Needs APP_OPERATOR_DATABASE_URL."""

import argparse
import os
import sys
from collections.abc import Sequence
from typing import NoReturn
from uuid import UUID

from app.auth.keys import generate_key
from app.db import DatabaseError
from app.db.operator import Operator, Row, operator_session


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        # argparse's message quotes the input, which could be a pasted key.
        self.print_usage(sys.stderr)
        self.exit(2, "error: invalid or missing arguments (values are not shown)\n")


def build_parser() -> Parser:
    parser = Parser(prog="opensite-admin")
    groups = parser.add_subparsers(dest="group", required=True)

    tenant = groups.add_parser("tenant").add_subparsers(dest="action", required=True)
    tenant.add_parser("create").add_argument("name")
    tenant.add_parser("list")
    tenant.add_parser("pause").add_argument("tenant_id", type=UUID)

    bot = groups.add_parser("bot").add_subparsers(dest="action", required=True)
    create_bot = bot.add_parser("create")
    create_bot.add_argument("--tenant", type=UUID, required=True)
    create_bot.add_argument("--mode", choices=["strict", "hybrid"], default="strict")
    bot.add_parser("list").add_argument("--tenant", type=UUID, required=True)

    key = groups.add_parser("key").add_subparsers(dest="action", required=True)
    create_key = key.add_parser("create")
    create_key.add_argument("--tenant", type=UUID, required=True)
    create_key.add_argument("--scope", choices=["chat", "admin"], required=True)
    create_key.add_argument("--bot", type=UUID)
    key.add_parser("list").add_argument("--tenant", type=UUID, required=True)
    key.add_parser("revoke").add_argument("key_id", type=UUID)
    return parser


def table(header: str, rows: list[Row]) -> list[str]:
    return [header] + ["\t".join("-" if v is None else str(v) for v in row) for row in rows]


def run(operator: Operator, args: argparse.Namespace) -> list[str]:
    match (args.group, args.action):
        case ("tenant", "create"):
            return [str(operator.create_tenant(args.name))]
        case ("tenant", "list"):
            return table("id\tname\tstatus\tdaily_spend_cap", operator.list_tenants())
        case ("tenant", "pause"):
            operator.pause_tenant(args.tenant_id)
            return ["paused"]
        case ("bot", "create"):
            return [str(operator.create_bot(args.tenant, args.mode))]
        case ("bot", "list"):
            return table("id\tmode", operator.list_bots(args.tenant))
        case ("key", "create"):
            new = generate_key()
            key_id = operator.add_secret_key(
                args.tenant, args.bot, args.scope, new.prefix, new.digest
            )
            return [f"id: {key_id}", f"key: {new.key}", "Store it now. It cannot be shown again."]
        case ("key", "list"):
            header = "id\tprefix\tscope\tbot_id\tcreated_at\trevoked_at"
            return table(header, operator.list_keys(args.tenant))
        case ("key", "revoke"):
            operator.revoke_key(args.key_id)
            return ["revoked"]
        case _:
            raise AssertionError("unhandled command")


def main(argv: Sequence[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    conninfo = os.environ.get("APP_OPERATOR_DATABASE_URL")
    if not conninfo:
        sys.exit("Set APP_OPERATOR_DATABASE_URL to a connection string for the operator role.")
    try:
        with operator_session(conninfo) as operator:
            output = run(operator, args)
    except DatabaseError as exc:
        sys.exit(f"error: {exc}")
    # Printed only after the commit, so a key is never shown unless it was saved.
    print("\n".join(output))


if __name__ == "__main__":
    main()
