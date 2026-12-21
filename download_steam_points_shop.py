import json
from pathlib import Path

import requests

from utils import HTTP_TIMEOUT_SECONDS, get_steam_points_shop_file_name


def get_steam_points_shop_api_url() -> str:
    url = "https://api.steampowered.com/ILoyaltyRewardsService/GetEligibleApps/v1/"

    return url


def get_steam_points_shop_api_response(
    steam_points_shop_file_name: str | None = None,
) -> dict:
    if steam_points_shop_file_name is None:
        steam_points_shop_file_name = get_steam_points_shop_file_name()

    print("Downloading response from Steam Points Shop.")

    try:
        response_data = requests.get(
            url=get_steam_points_shop_api_url(),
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

    print(f"Saving response to {steam_points_shop_file_name}.")
    with open(steam_points_shop_file_name, "w", encoding="utf-8") as f:
        json.dump(response, f)

    return response


def parse_steam_points_shop_api_response(
    response: dict | None,
    verbose: bool = False,
) -> dict[str, dict]:
    if response is None:
        raise ValueError("Cannot parse an empty response from Steam Points Shop.")

    dico = {}

    for app_info in response["response"]["apps"]:
        app_id = str(app_info["appid"])

        dico[app_id] = {}
        dico[app_id]["app_id"] = int(app_id)

    if verbose:
        print(f"Parsing response: {len(dico)} games have been found.")

    return dico


def load_data_from_steam_points_shop(
    steam_points_shop_file_name: str | None = None,
    force_download: bool = False,
    verbose: bool = False,
    allow_stale_cache: bool = False,
) -> dict[str, dict]:
    if steam_points_shop_file_name is None:
        steam_points_shop_file_name = get_steam_points_shop_file_name()

    if force_download:
        try:
            response = get_steam_points_shop_api_response(steam_points_shop_file_name)
        except RuntimeError:
            if not allow_stale_cache or not Path(steam_points_shop_file_name).is_file():
                raise

            print(f"Download failed; using stale cached data from {steam_points_shop_file_name}.")
            with open(steam_points_shop_file_name, encoding="utf-8") as f:
                response = json.load(f)
    else:
        try:
            if verbose:
                print(f"Loading response from {steam_points_shop_file_name}.")

            with open(steam_points_shop_file_name, encoding="utf-8") as f:
                response = json.load(f)

        except FileNotFoundError:
            print(f"File {steam_points_shop_file_name} not found.")
            response = get_steam_points_shop_api_response(steam_points_shop_file_name)

    dico = parse_steam_points_shop_api_response(response, verbose=verbose)

    return dico


if __name__ == "__main__":
    dico = load_data_from_steam_points_shop()
