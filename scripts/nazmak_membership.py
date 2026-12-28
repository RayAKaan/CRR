"""Bind or revoke a verified Supabase subject for an existing synthetic CRR actor."""

import argparse

from crr.identity import ROLES, manage


def main():
    from crr.database import SessionLocal
    from crr.nazmak import configuration

    parser = argparse.ArgumentParser(description="Manage an existing synthetic CRR actor")
    parser.add_argument("action", choices=(*ROLES, "revoke"))
    for field in ("subject", "organization", "actor", "administrator"):
        parser.add_argument("--" + field, required=True)
    args = parser.parse_args()
    provider = configuration()
    if not provider:
        parser.error("Configure Supabase first")
    with SessionLocal.begin() as db:
        manage(
            db,
            provider.url,
            args.subject,
            args.organization,
            args.actor,
            args.action,
            args.administrator,
        )


if __name__ == "__main__":
    main()
