# Objective: find games which appear on SteamCardExchange, but have been removed from Steam Points Shop.

import argparse
import sys

from download_steam_card_exchange import load_data_from_steam_card_exchange
from download_steam_points_shop import load_data_from_steam_points_shop
from utils import get_urls_for_markdown_display


def find_app_ids_removed_from_steam_points_shop(
    force_download: bool = False,
    verbose: bool = False,
    allow_stale_cache: bool = False,
) -> list[str]:
    steam_card_exchange_dico = load_data_from_steam_card_exchange(
        force_download=force_download,
        allow_stale_cache=allow_stale_cache,
    )
    steam_card_exchange_app_ids = set(steam_card_exchange_dico.keys())

    steam_points_shop_dico = load_data_from_steam_points_shop(
        force_download=force_download,
        allow_stale_cache=allow_stale_cache,
    )
    steam_points_shop_app_ids = set(steam_points_shop_dico.keys())

    removed_app_ids = steam_card_exchange_app_ids.difference(steam_points_shop_app_ids)

    removed_app_ids = sorted(removed_app_ids, key=int)

    print(f"# {len(removed_app_ids)} games removed from Steam Points Shop.")

    if verbose:
        for app_id in removed_app_ids:
            app_info = steam_card_exchange_dico[app_id]

            print(
                "-   {} (appID = {}): {}".format(
                    app_info["name"],
                    app_id,
                    get_urls_for_markdown_display(app_id),
                ),
            )

    return removed_app_ids


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Find games removed from the Steam Points Shop.",
    )
    parser.add_argument(
        "--force-download",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Download fresh data instead of using the cached files (default: enabled).",
    )
    parser.add_argument(
        "--verbose",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Print the list of removed games (default: enabled).",
    )
    parser.add_argument(
        "--allow-stale-cache",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Use cached data if a forced download fails (default: disabled).",
    )
    args = parser.parse_args(argv)

    try:
        find_app_ids_removed_from_steam_points_shop(
            force_download=args.force_download,
            verbose=args.verbose,
            allow_stale_cache=args.allow_stale_cache,
        )
    except (RuntimeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
