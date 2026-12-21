# Code inspired from:
#   https://github.com/woctezuma/steam-market/blob/master/download_steam_card_exchange.py

import json
from pathlib import Path

import requests

from utils import HTTP_TIMEOUT_SECONDS, get_steamcardexchange_file_name


def get_steamcardexchange_api_url() -> str:
    url = "https://www.steamcardexchange.net/api/request.php"

    return url


def get_steamcardexchange_api_params() -> dict[str, str]:
    params = {
        "GetBoosterPrices": "",
    }

    return params


def get_steamcardexchange_api_response(
    steamcardexchange_file_name: str | None = None,
) -> dict:
    if steamcardexchange_file_name is None:
        steamcardexchange_file_name = get_steamcardexchange_file_name()

    print("Downloading response from SteamCardExchange.")

    try:
        response_data = requests.get(
            url=get_steamcardexchange_api_url(),
            params=get_steamcardexchange_api_params(),
            timeout=HTTP_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        raise RuntimeError(f"Download failed: {error}") from error

    status_code = response_data.status_code

    if status_code != 200:
        raise RuntimeError(f"Download failed with status code {status_code}.")

    try:
        response = response_data.json()
    except ValueError as error:
        raise RuntimeError("Download returned invalid JSON.") from error

    print(f"Saving response to {steamcardexchange_file_name}.")
    with open(steamcardexchange_file_name, "w", encoding="utf-8") as f:
        json.dump(response, f)

    return response


def parse_steamcardexchange_api_response(
    response: dict | None,
    verbose: bool = False,
) -> dict[str, dict]:
    if response is None:
        raise ValueError("Cannot parse an empty response from SteamCardExchange.")

    dico = {}

    if "data" in response:
        for app_info in response["data"]:
            app_id = str(app_info[0][0])
            app_name = app_info[0][1]

            dico[app_id] = {}
            dico[app_id]["app_id"] = int(app_id)
            dico[app_id]["name"] = app_name

    if verbose:
        print(f"Parsing response: {len(dico)} games have been found.")

    return dico


def load_data_from_steam_card_exchange(
    steamcardexchange_file_name: str | None = None,
    force_download: bool = False,
    verbose: bool = False,
    allow_stale_cache: bool = False,
) -> dict[str, dict]:
    if steamcardexchange_file_name is None:
        steamcardexchange_file_name = get_steamcardexchange_file_name()

    if force_download:
        try:
            response = get_steamcardexchange_api_response(steamcardexchange_file_name)
        except RuntimeError:
            if not allow_stale_cache or not Path(steamcardexchange_file_name).is_file():
                raise

            print(f"Download failed; using stale cached data from {steamcardexchange_file_name}.")
            with open(steamcardexchange_file_name, encoding="utf-8") as f:
                response = json.load(f)
    else:
        try:
            if verbose:
                print(f"Loading response from {steamcardexchange_file_name}.")

            with open(steamcardexchange_file_name, encoding="utf-8") as f:
                response = json.load(f)

        except FileNotFoundError:
            print(f"File {steamcardexchange_file_name} not found.")
            response = get_steamcardexchange_api_response(steamcardexchange_file_name)

    dico = parse_steamcardexchange_api_response(response, verbose=verbose)

    return dico


if __name__ == "__main__":
    dico = load_data_from_steam_card_exchange()
