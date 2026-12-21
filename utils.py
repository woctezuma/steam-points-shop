# Code inspired from:
#   https://github.com/woctezuma/steam-market/blob/master/utils.py

from pathlib import Path

HTTP_TIMEOUT_SECONDS = 30


def get_data_folder() -> str:
    data_folder = "data/"
    Path(data_folder).mkdir(exist_ok=True)

    return data_folder


def get_steamcardexchange_file_name() -> str:
    steam_card_exchange_file_name = get_data_folder() + "steam_card_exchange.json"

    return steam_card_exchange_file_name


def get_steam_points_shop_file_name() -> str:
    steam_points_shop_file_name = get_data_folder() + "steam_points_shop.json"

    return steam_points_shop_file_name


def get_steamcardexchange_url(app_id) -> str:
    url = "https://www.steamcardexchange.net/index.php?gamepage-appid-{}/".format(
        app_id,
    )

    return url


def get_steam_db_url(app_id) -> str:
    url = f"https://steamdb.info/app/{app_id}/"

    return url


def get_steam_points_shop_url(app_id) -> str:
    url = f"https://store.steampowered.com/points/shop/app/{app_id}"

    return url


def get_urls_for_markdown_display(app_id) -> str:
    urls_for_markdown_display = (
        "[SteamDB]({}) ; [SteamCardExchange]({}) ; [Steam Points Shop]({})".format(
            get_steam_db_url(app_id),
            get_steamcardexchange_url(app_id),
            get_steam_points_shop_url(app_id),
        )
    )

    return urls_for_markdown_display
