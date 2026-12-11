# Objective: find games which appear on Steam Points Shop, but are missing from SteamCardExchange.

import argparse

import steamspypi

from download_steam_card_exchange import load_data_from_steam_card_exchange
from download_steam_points_shop import load_data_from_steam_points_shop
from utils import get_urls_for_markdown_display


def find_app_ids_missing_from_steam_card_exchange(
    force_download: bool = False,
    verbose: bool = False,
) -> list[str]:
    steam_card_exchange_dico = load_data_from_steam_card_exchange(
        force_download=force_download,
    )
    steam_card_exchange_app_ids = set(steam_card_exchange_dico.keys())

    steam_points_shop_dico = load_data_from_steam_points_shop(
        force_download=force_download,
    )
    steam_points_shop_app_ids = set(steam_points_shop_dico.keys())

    missing_app_ids = steam_points_shop_app_ids.difference(steam_card_exchange_app_ids)

    missing_app_ids = sorted(missing_app_ids, key=int)

    print(f"# {len(missing_app_ids)} games missing from SteamCardExchange.")
    if verbose:
        steamspy_dico = steamspypi.load()

        for app_id in missing_app_ids:
            try:
                app_info = steamspy_dico[app_id]
            except KeyError:
                app_info = {"name": None}

            print(
                "-   {} (appID = {}): {}".format(
                    app_info["name"],
                    app_id,
                    get_urls_for_markdown_display(app_id),
                ),
            )

    return missing_app_ids


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Find games missing from SteamCardExchange.",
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
        help="Print the list of missing games (default: enabled).",
    )
    args = parser.parse_args()

    missing_app_ids = find_app_ids_missing_from_steam_card_exchange(
        force_download=args.force_download,
        verbose=args.verbose,
    )
